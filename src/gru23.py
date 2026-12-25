"""Exploratory GRU against the locked Q-Motion V2 time origins and split."""
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .forecast import (HISTORY, H, SEEDS, check, digest, now, panel, read, read_data,
                       save, split, validation_metrics, verify)
from . import fc_neural as nn0
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'results/qmv1'
REF = BASE/'forecast'
OUT = ROOT/'results/v23/gru'


class DirectGRU(nn.Module):
    def __init__(self):
        super().__init__()
        self.gru = nn.GRU(6, nn0.HIDDEN, batch_first=True)
        self.head = nn.Linear(nn0.HIDDEN, len(H))

    def forward(self, inputs):
        return self.head(self.gru(inputs)[0][:, -1, :])


def fit(train, val, seed, config, device, path):
    """Same inputs, objective, patience and minibatch order as the original LSTM."""
    start = perf_counter()
    subset = nn0.train_ids(train, HISTORY)
    tx = nn0.inputs(train, subset, config, HISTORY, 6, device)
    ty = nn0.targets(train, subset, config, device)
    vi, available = val.origins()
    vx = nn0.inputs(val, vi, config, HISTORY, 6, device)
    torch.manual_seed(seed)
    model = DirectGRU().to(device)
    opt = nn0._optimizer(model, device)
    curve, captured = [], {}
    best, chosen = float('inf'), 0
    for epoch in range(1, nn0.MAX_EPOCHS + 1):
        loss = nn0._train_epoch(model, opt, tx, ty, 1000 * seed + epoch, captured)
        y = nn0._predict(model, vx)*config['std'][0]+config['mean'][0]
        metrics = validation_metrics(val, vi, available, y)
        check(np.isfinite(loss) and np.isfinite(metrics['score']), 'Invalid metric')
        curve.append(dict(epoch=epoch, train_loss=loss, **metrics))
        if metrics['score'] < best - nn0.MIN_DELTA:
            best, chosen = metrics['score'], epoch
            nn0.atomic_save(model.state_dict(), path)
        if epoch-chosen >= nn0.PATIENCE:
            break
    return dict(validation_rmse=best, epoch=chosen, curve=curve, n=len(subset),
                parameters=sum(t.numel() for t in model.parameters()),
                sha256=digest(path), seconds=perf_counter()-start)


def score(rows, device):
    details = []
    ref_scores = pd.read_csv(REF/'summary.csv')
    for fold in range(1, 6):
        sid = split(fold)['test'][0]
        test = panel(rows, [sid])
        ids, available = test.origins()
        sources = pd.read_parquet(REF/f'origins_{sid}.parquet')
        keys = ['driver','session','seg','idx']
        xy = test.rows.iloc[ids][keys].reset_index(drop=True)
        pd.testing.assert_frame_equal(xy, sources[keys], check_dtype=False)
        for h in H:
            check(np.array_equal(sources[f'h{h}'].to_numpy(), available >= h), 'Mismatched horizons')
        cfg = read(REF/f'fold{fold}/scaler.json')
        x = nn0.inputs(test, ids, cfg, HISTORY, 6, device)
        for seed in SEEDS:
            model = DirectGRU().to(device)
            model.load_state_dict(torch.load(OUT/f'f{fold}_{seed}.pt', map_location=device, weights_only=True))
            yhat = nn0._predict(model, x)*cfg['std'][0]+cfg['mean'][0]
            data = xy.copy()
            for k,h in enumerate(H):
                keep = available >= h
                forecast = yhat[keep, k]
                actual = test.x[ids[keep]+h,0]
                diff = forecast-actual
                check(np.isfinite(diff).all(), 'Non-finite forecasts')
                data.loc[keep, f'y_{h}'] = actual
                data.loc[keep, f'pred_{h}'] = forecast
                details.append(dict(driver=sid, seed=seed, h=int(h), n=int(keep.sum()),
                                   sse=float(diff@diff), sae=float(abs(diff).sum()),
                                   rmse=float(np.sqrt(np.mean(diff**2))), mae=float(np.mean(abs(diff)))))
            data.to_parquet(OUT/f'pred_{sid}_{seed}.parquet', index=False)
        print('Test',sid,'passed',flush=True)
    metrics = pd.DataFrame(details)
    metrics.to_csv(OUT/'metrics.csv',index=False)
    results = []
    for h in H:
        m = metrics.loc[metrics.h==h]
        by_seed = m.groupby('seed').sum(numeric_only=True)
        totals = by_seed.n.unique()
        check(len(m)==15 and len(totals)==1, 'Missing seed or driver')
        n = int(totals[0])
        for scope in ['macro','pooled']:
            if scope=='macro':
                values = m.groupby('seed').rmse.mean()
                mae = m.mae.mean()
            else:
                values = np.sqrt(by_seed.sse/n)
                mae = (by_seed.sae/n).mean()
            ref = ref_scores.loc[(ref_scores.scope==scope)&(ref_scores.h==h)]
            check(len(ref)==5 and ref.n.eq(n).all(), 'Reference count mismatch')
            results.append(dict(h=int(h),scope=scope,n=n,mae=float(mae),rmse=float(values.mean()),
                                sd=float(values.std(ddof=1)),reference=dict(zip(ref.model,ref.rmse))))
    return results


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    plan = read(REF/'plan.json')
    check(not plan['smoke'] and plan['run_id']=='qmv1' and plan['lstm']['seeds']==list(SEEDS),
          'Need full locked qmv1 dataset')
    verify(BASE/'data',plan['data'])
    verify(REF,read(REF/'frozen.json')['hashes'])
    nn0.configure()
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    spec = dict(base='qmv1',exploratory=True, model='GRU-6', seed=list(SEEDS),
                history=HISTORY,h=H.tolist(),config=plan['lstm'],split=plan['folds'],
                score='Unweighted mean of three validation RMSEs, per fold and seed',
                torch=str(torch.__version__), device=device, plan_sha=digest(REF/'plan.json'),
                reference_sha=digest(REF/'summary.csv'),source=digest(Path(__file__)))
    if (OUT/'plan.json').exists():
        check(read(OUT/'plan.json')==spec, 'GRU configuration changed. Preserve this experiment.')
    else:
        save(OUT/'plan.json',spec)
    print('GRU-6',device,'15 fold/seed fits',flush=True)
    locked = OUT/'locked.json'
    if locked.exists():
        verify(OUT,read(locked)['files'])
        if (OUT/'summary.json').exists():
            verify(OUT,read(OUT/'summary.json')['outputs'])
            print('Existing result verified')
            return
    rows = read_data(BASE,plan)
    if not locked.exists():
        files = [OUT/'plan.json']
        for f in range(1,6):
            parts=split(f)
            check(plan['folds'][str(f)]==parts, 'Changed split')
            train, val=panel(rows,parts['train']), panel(rows,parts['validation'])
            cfg=train.stats()
            check(cfg==read(REF/f'fold{f}/scaler.json'), 'Train-only scaler drift')
            for seed in SEEDS:
                model = OUT/f'f{f}_{seed}.pt'
                summary = model.with_suffix('.json')
                if not summary.exists():
                    save(summary,fit(train,val,seed,cfg,device,model))
                tr = read(summary)
                check(digest(model)==tr['sha256'], 'Missing or changed GRU model')
                files += [model,summary]
                print(f'Fold {f} seed {seed} epoch {tr["epoch"]} val {tr["validation_rmse"]:.5f}',flush=True)
        check(len(files)==31,'Missing fits')
        save(locked,dict(time=now(),files={p.name:digest(p) for p in files}))
    verify(OUT,read(locked)['files'])
    results=score(rows,device)
    outputs = [OUT/'metrics.csv',locked,*OUT.glob('pred_*.parquet')]
    save(OUT/'summary.json',dict(version='2.3',base_run='qmv1',model='GRU-6',exploratory=True,
                                results=results,outputs={p.name:digest(p) for p in outputs}))
    print('GRU results:',results,flush=True)


if __name__=='__main__':
    main()
