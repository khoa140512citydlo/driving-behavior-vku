"""Small direct multihorizon LSTM. Only training and validation panels enter fit()."""
from __future__ import annotations
import os
import time

import numpy as np
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import torch
from torch import nn

from .fc_core import check, H, HISTORY, TRAIN_STRIDE, validation_metrics

BATCH = 128
HIDDEN = 16
LEARNING_RATE = .001
PATIENCE = 10
MAX_EPOCHS = 60
MIN_DELTA = 1.e-6


class Direct(nn.Module):
    def __init__(self, channels):
        super().__init__()
        self.lstm = nn.LSTM(channels, HIDDEN, batch_first=True)
        self.output = nn.Linear(HIDDEN, len(H))

    def forward(self, x):
        return self.output(self.lstm(x)[0][:, -1, :])


def configure():
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True


def _model(channels, seed, device):
    torch.manual_seed(seed)
    return Direct(channels).to(device)


def _optimizer(net, device):
    return torch.optim.Adam(net.parameters(), lr=LEARNING_RATE, fused=device == 'cuda',
                            capturable=device == 'cuda')


def _train_epoch(net, optimizer, x, y, seed, captured=None):
    def update(ids):
        optimizer.zero_grad(set_to_none=True)
        xb, yb = x.index_select(0, ids), y.index_select(0, ids)
        loss = nn.functional.mse_loss(net(xb), yb)
        loss.backward()
        optimizer.step()
        return loss.detach()

    net.train()
    rng = torch.Generator(device=x.device).manual_seed(seed)
    order = torch.randperm(len(x), generator=rng, device=x.device)
    total = torch.zeros((), device=x.device)
    for i, ids in enumerate(order.split(BATCH)):
        if captured is None or not x.is_cuda or len(ids) < BATCH or (i < 3 and not captured):
            loss = update(ids)
        else:
            # Capture one fixed-size training step only after Adam warm-up.
            # The recording is replayed once for the current batch as well.
            if not captured:
                buf = ids.clone()
                graph = torch.cuda.CUDAGraph()
                with torch.cuda.graph(graph):
                    recorded_loss = update(buf)
                captured.update(ids=buf, graph=graph, loss=recorded_loss)
            captured['ids'].copy_(ids)
            captured['graph'].replay()
            loss = captured['loss']
        total += loss * len(ids)
    return (total / len(x)).item()


@torch.no_grad()
def _predict(net, x):
    net.eval()
    return torch.cat([net(b) for b in x.split(4096)], dim=0).cpu().numpy().astype(float)


def _tensor(x, device):
    return torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).to(device)


def inputs(panel, origins, scaler, history, channels, device):
    windows = panel.windows(origins, history, channels)
    windows -= np.asarray(scaler['mean'][:channels])
    windows /= np.asarray(scaler['std'][:channels])
    return _tensor(windows, device)


def targets(panel, origins, scaler, device):
    truth = panel.x[origins[:, None]+H, 0]
    return _tensor((truth-scaler['mean'][0])/scaler['std'][0], device)


def benchmark(train, scaler):
    """Compare on the same real training subset, including host/device transfers."""
    configure()
    ids = train.origins(HISTORY, int(max(H)), TRAIN_STRIDE)[0][:8192]
    check(len(ids) > 0, 'No train windows for benchmark')
    x = inputs(train, ids, scaler, HISTORY, 6, 'cpu')
    y = targets(train, ids, scaler, 'cpu')
    available = torch.cuda.is_available()
    record = dict(cuda=available, cpu=os.environ.get('PROCESSOR_IDENTIFIER', 'unknown'),
                  cuda_name=torch.cuda.get_device_name(0) if available else None,
                  pytorch=str(torch.__version__), cuda_version=torch.version.cuda, threads=torch.get_num_threads(),
                  seed=42, channels=6, history=HISTORY, training_windows=len(ids),
                  timed='two passes, median. Includes model and data transfer, one optimization epoch and inference.',
                  seconds={}, runs={}, errors={})
    for device in (['cpu', 'cuda'] if available else ['cpu']):
        try:
            times = []
            for i in range(3):
                tic = time.perf_counter()
                net = _model(6, 42, device)
                opt = _optimizer(net, device)
                xb, yb = x.to(device), y.to(device)
                loss = _train_epoch(net, opt, xb, yb, 42, {})
                pred = _predict(net, xb)
                seconds = time.perf_counter()-tic
                check(np.isfinite(loss) and np.isfinite(pred).all(), 'Benchmark non-finite')
                if i:
                    times.append(seconds)
            record['runs'][device] = times
            record['seconds'][device] = float(np.median(times))
        except RuntimeError as exc:
            if device == 'cpu':
                raise
            record['errors'][device] = str(exc)
    record['device'] = min(record['seconds'], key=record['seconds'].get)
    return record


def atomic_save(obj, path):
    temp = path.with_suffix('.tmp')
    torch.save(obj, temp)
    temp.replace(path)


def predict(checkpoint, panel, origins, scaler, history, channels, device):
    net = _model(channels, 42, device)
    net.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True))
    x = inputs(panel, origins, scaler, history, channels, device)
    return _predict(net, x)*scaler['std'][0] + scaler['mean'][0]


def train_ids(train, history):
    ix = train.origins(history, int(max(H)), TRAIN_STRIDE)[0]
    if history < HISTORY:
        mask = np.zeros(len(train.rows), dtype=bool)
        for left, right in train.segments():
            mask[left:right] = True
        ix = ix[mask[ix]]
    return ix


def fit(train, val, val_origins, room, scaler, checkpoint, channels, history,
        seed, device, signature, max_epochs=MAX_EPOCHS):
    check(device in ('cuda', 'cpu'), 'Unknown training device')
    train_origins = train_ids(train, history)
    tx = inputs(train, train_origins, scaler, history, channels, device)
    ty = targets(train, train_origins, scaler, device)
    vx = inputs(val, val_origins, scaler, history, channels, device)
    net = _model(channels, seed, device)
    opt = _optimizer(net, device)
    seed_base = seed * 1000
    rows = []
    best, chosen, elapsed = float('inf'), 0, 0.
    best_state = None
    recovery = checkpoint.with_suffix('.resume')
    if recovery.exists():
        saved = torch.load(recovery, map_location=device, weights_only=True)
        check(saved['signature'] == signature, 'Resume inputs have changed')
        net.load_state_dict(saved['model'])
        opt.load_state_dict(saved['optimizer'])
        best, chosen, elapsed = saved['best'], saved['chosen'], saved['elapsed']
        best_state, rows = saved['best_state'], saved['rows']
    start = time.perf_counter()
    captured = {}
    for epoch in range(1+len(rows), max_epochs+1):
        if epoch - 1 - chosen >= PATIENCE:
            break
        loss = _train_epoch(net, opt, tx, ty, seed_base + epoch, captured)
        pred = _predict(net, vx) * scaler['std'][0] + scaler['mean'][0]
        metrics = validation_metrics(val, val_origins, room, pred)
        score = metrics['score']
        check(np.isfinite(score) and np.isfinite(loss), f'Nonfinite LSTM result {checkpoint}')
        rows.append(dict(epoch=epoch, train_mse_scaled=loss, **metrics))
        if score < best - MIN_DELTA:
            best, chosen = score, epoch
            best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
        atomic_save(dict(model=net.state_dict(), optimizer=opt.state_dict(), elapsed=elapsed+time.perf_counter()-start,
                         rows=rows, best=best, chosen=chosen, best_state=best_state,
                         signature=signature), recovery)
    check(chosen > 0, 'No checkpoint selected')
    atomic_save(best_state, checkpoint)
    recovery.unlink(missing_ok=True)
    return dict(history=history, seed=seed, model=f'LSTM-{channels}', channels=channels,
                best_epoch=chosen, epochs=len(rows), val_rmse=best, training_windows=len(tx),
                seconds=elapsed+time.perf_counter()-start, parameters=sum(p.numel() for p in net.parameters()),
                curve=rows)

