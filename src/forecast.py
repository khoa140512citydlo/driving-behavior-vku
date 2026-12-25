"""Five fixed driver folds. Train/freeze first, then call --phase test."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import sys
from time import perf_counter
import traceback

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .fc_core import (split, check, Panel, H, CHANNELS, SEEDS, HISTORY, TRAIN_STRIDE,
                      validation_metrics, arima_map, arima_predict, fit_arima, select_ar, diagnostics)
from . import fc_neural as net


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    with path.open('rb') as f:
        h = sha256()
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
        return h.hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)


def save(path, obj):
    temp = path.with_suffix('.tmp')
    temp.write_text(encode(obj), encoding='utf8')
    temp.replace(path)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def verify(folder, files):
    for name, expected in files.items():
        path = folder / name
        check(path.is_file() and digest(path) == expected, f'Missing or changed: {path}')


def manifest(run, smoke):
    src = Path(__file__).parent
    versions = {k: version(k) for k in ['numpy', 'pandas', 'scipy', 'statsmodels', 'torch', 'pyarrow']}
    inputs = {f.name: digest(f) for f in sorted((run/'data').glob('*.parquet'))}
    check(inputs, f'No session data: {run}')
    return dict(run_id=run.name, smoke=smoke, data=inputs,
                files={f: digest(src/f) for f in ('forecast.py', 'fc_core.py', 'fc_neural.py')},
                folds={str(i): split(i) for i in (range(1, 2) if smoke else range(1, 6))},
                python=sys.version.split()[0], versions=versions,
                target='acc_x', channels=CHANNELS, hz=10, history=HISTORY, steps=H.tolist(),
                ar=[5, 10, 20, 50], arima=[[2, 0, 1], [2, 1, 1]],
                arima_fit='sum of per-segment Gaussian loglikelihoods. d=1 conditional on initial levels.',
                lstm=dict(seeds=[42] if smoke else list(SEEDS), epochs=1 if smoke else net.MAX_EPOCHS,
                          train_stride=TRAIN_STRIDE, patience=net.PATIENCE, min_delta=net.MIN_DELTA,
                          hidden=net.HIDDEN, lr=net.LEARNING_RATE, batch=net.BATCH),
                selection='Mean of 3 validation RMSEs, equal weights. Earliest improvement >1e-6 for LSTM. '
                          'ARIMA prefers converged candidates, otherwise finite fit with warning.',
                ablation='Validation, origins eligible for 100 samples. Reuse 50-point seed 42. '
                         'AR orders limited by available history. Extra LSTMs select on these same origins.',
                train_segments_min_points=70, additional_history=[20, 100] if not smoke else [],
                evaluation_stride=1, evaluation='validation only' if smoke else 'out-of-fold test',
                hypotheses=[
                    'Repeat-last baseline. Reject improvement if cross-driver mean gain is not positive.',
                    'Six inputs help only if paired RMSE decreases vs one input. Retain every seed.',
                    'Longer history helps if the validation mean RMSE decreases on shared 10s origins. '
                    'This comparison never replaces the fixed 5s main results.'])


def read_data(run, plan):
    fields = ['session', 'driver', 'seg', 'scenario', 'idx', 't', 'label'] + CHANNELS
    frames = []
    sessions, sampled = set(), set()
    for name in plan['data']:
        path = run/'data'/name
        key = pd.read_parquet(path, columns=['session', 'driver'])
        check(len(key) and key.session.nunique() == 1 and key.driver.nunique() == 1, f'Ambiguous {name}')
        session, driver = key.session.iat[0], key.driver.iat[0]
        check(session not in sessions, f'Duplicate session {session}')
        sessions.add(session)
        if plan['smoke'] and (driver == 'D1' or driver in sampled):
            continue
        frame = pd.read_parquet(path, columns=fields)
        if plan['smoke'] and len(Panel.from_frame(frame).origins(100, 20)[0]) < 20:
            continue
        frames.append(frame)
        sampled.add(driver)
    if plan['smoke']:
        check('D2' in sampled and sampled.intersection({'D3','D4','D5'}), 'Smoke needs D2 and a training driver')
    else:
        check(sampled == {'D1','D2','D3','D4','D5'}, 'Expected 5 drivers')
    return pd.concat(frames, ignore_index=True)


def panel(rows, drivers):
    return Panel.from_frame(rows[rows.driver.isin(drivers)])


def lock_origins(rows, folder, plan):
    # One file per driver is shared by all folds. Fold roles are in plan.json.
    for driver, part in rows.groupby('driver'):
        data = Panel.from_frame(part)
        ix, room = data.origins()
        points = data.rows.iloc[ix][['driver', 'session', 'seg', 'idx']].copy()
        for h in H:
            points[f'h{h}'] = room >= h
            check(points[f'h{h}'].any(), f'No eligible origins {driver}/{h}')
        for k in [20, 50, 100]:
            if k == 20:
                data.rows.iloc[net.train_ids(data,k)][['driver','session','seg','idx']].to_parquet(
                    folder/f'train_short_{driver}.parquet', index=False)
            else:
                points[f'train{k}'] = np.isin(ix, net.train_ids(data, k))
        points['eligible_100'] = np.isin(ix, data.origins(100)[0])
        points.to_parquet(folder/f'origins_{driver}.parquet', index=False)


def train_stats(folder, train, val, ids, room, smoke):
    saved = folder/'statistics.json'
    if saved.exists():
        obj = read(saved)
        verify(folder, obj['hashes'])
        return obj
    tic = perf_counter()
    series = train.training_series()
    windows = val.windows(ids, HISTORY)[:, :, 0]
    scores, candidates, (p, ar) = select_ar(series, val, ids, room, HISTORY)
    scores.append(dict(history=50, model='Persistence', order=0,
                       **validation_metrics(val, ids, room, np.repeat(windows[:, -1:], 3, axis=1))))
    models = []
    for d in (0, 1):
        info = arima_map(fit_arima(series, d), windows)
        metrics = validation_metrics(val, ids, room, arima_predict(info, windows))
        models.append(info | metrics)
        scores.append(dict(model='ARIMA', history=50, order=f'2,{d},1',
                           converged=info['converged'], n_checked=info['n_checked'],
                           max_abs_difference=info['max_abs_difference'], **metrics))
    winner = min(models, key=lambda x: (not x['converged'], x['score']))
    print(f'AR({p}), ARIMA(2,{winner["d"]},1) chosen by validation, '
          f'convergence: {[m["converged"] for m in models]}', flush=True)
    diags = diagnostics(train, ar, winner)
    pd.DataFrame(diags).to_csv(folder/'ljung_box.csv', index=False)
    ablations = []
    if not smoke:
        common, available = val.origins(100)
        for history in (20, 50, 100):
            grid, _, _ = select_ar(series, val, common, available, history, candidates)
            ablations.append(min(grid, key=lambda r: r['score']) | dict(
                n_5=int(sum(available>=5)), n_10=int(sum(available>=10)), n_20=int(sum(available>=20))))
    obj = dict(ar=ar.tolist(), order=p, arima=winner, all_arima=models, validation=scores,
               ablations=ablations, elapsed=perf_counter()-tic,
               hashes={'ljung_box.csv': digest(folder/'ljung_box.csv')})
    save(saved, obj)
    return obj


def taskname(channels, seed, history=HISTORY):
    return f'LSTM-{channels}_s{seed}_w{history}'


def train_fold(folder, fold, rows, plan, signature, device):
    folder.mkdir(exist_ok=True)
    start = perf_counter()
    parts = split(fold)
    train = panel(rows, parts['train'])
    val = panel(rows, parts['validation'])
    scaler = train.stats()
    save(folder/'scaler.json', scaler)
    ids, room = val.origins()
    print(f'Fold {fold} train {scaler["n"]} points in {scaler["segments"]} segments, '
          f'validation {len(ids)} origins', flush=True)
    stats = train_stats(folder, train, val, ids, room, plan['smoke'])
    extra, extra_room = val.origins(100)
    ablation = stats['ablations'].copy()
    jobs = [(ch, seed, 50) for ch in (1, 6) for seed in plan['lstm']['seeds']]
    jobs += [(1, 42, h) for h in plan['additional_history']]
    summaries, curves, validation = [], [], stats['validation'].copy()
    for channels, seed, history in jobs:
        tag = taskname(channels, seed, history)
        meta, checkpoint = folder/(tag+'.json'), folder/(tag+'.pt')
        if meta.exists():
            result = read(meta)
            check(digest(checkpoint) == result['sha256'], f'Invalid cached model {tag}')
        else:
            origins, available = (ids, room) if history == 50 else (extra, extra_room)
            result = net.fit(train, val, origins, available, scaler, checkpoint, channels, history,
                             seed, device, signature, max_epochs=plan['lstm']['epochs'])
            result['sha256'] = digest(checkpoint)
            save(meta, result)
        print(f'{fold}: {tag} best {result["best_epoch"]}/{result["epochs"]}, '
              f'val RMSE {result["val_rmse"]:.5f}, {result["seconds"]:.1f}s', flush=True)
        trace = result.pop('curve')
        curves.extend(dict(tag=tag, **r) for r in trace)
        summaries.append(result)
        if history == 50:
            validation.append(dict(model=result['model'], seed=seed, history=history,
                                   **trace[result['best_epoch']-1]))
        if channels == 1 and seed == 42 and not plan['smoke']:
            pred = net.predict(checkpoint, val, extra, scaler, history, channels, device)
            ablation.append(dict(model='LSTM-1', seed=seed, history=history,
                                 n_5=int(sum(extra_room>=5)), n_10=int(sum(extra_room>=10)),
                                 n_20=int(sum(extra_room>=20)), **validation_metrics(val, extra, extra_room, pred)))
    for name, records in [('lstm', summaries), ('curves', curves), ('validation', validation),
                          ('ablation', ablation)]:
        if records:
            pd.DataFrame(records).assign(fold=fold).to_csv(folder/f'{name}.csv', index=False)
    save(folder/'complete.json', dict(signature=signature, fold=fold, elapsed=perf_counter()-start,
                                    hashes={f.name: digest(f) for f in folder.iterdir() if f.is_file()}))


def run_phase(run, phase, smoke):
    start = perf_counter()
    folder = run/'forecast'
    folder.mkdir(exist_ok=True)
    plan = manifest(run, smoke)
    signature = sha256(encode(plan).encode('utf8')).hexdigest()
    if (folder/'plan.json').exists():
        check(plan == read(folder/'plan.json'), 'Forecast inputs/code changed. Preserve this run and start another run_id.')
    else:
        check(phase == 'train', 'First run --phase train')
        save(folder/'plan.json', plan)
        for name in plan['files']:
            shutil.copyfile(Path(__file__).with_name(name), folder/name)
    net.configure()
    frozen = folder/'frozen.json'
    if frozen.exists():
        obj = read(frozen)
        check(obj['signature'] == signature, 'Frozen plan changed')
        verify(folder, obj['hashes'])
        if phase == 'train':
            print('Forecast training cache verified', flush=True)
            return
        from .fc_eval import evaluate
        evaluate(folder, plan, read_data(run, plan), digest(frozen))
        return
    check(phase == 'train', 'No frozen models. Run training before evaluation.')
    rows = read_data(run, plan)
    lock_origins(rows, folder, plan)
    bench = folder/'benchmark.json'
    if not bench.exists():
        first = panel(rows, split(1)['train'])
        save(bench, net.benchmark(first, first.stats()))
    benchdata = read(bench)
    device = benchdata['device']
    print('Training on', device, benchdata['seconds'], flush=True)
    for fold in map(int, plan['folds']):
        root = folder/f'fold{fold}'
        if (root/'complete.json').exists():
            record = read(root/'complete.json')
            check(record['signature'] == signature, 'Invalid fold cache')
            verify(root, record['hashes'])
        else:
            train_fold(root, fold, rows, plan, signature, device)
    for name in ['validation', 'lstm', 'curves', 'ablation', 'ljung_box']:
        pieces = [pd.read_csv(f).assign(fold=int(f.parent.name[4:]))
                  for f in sorted(folder.glob(f'fold*/{name}.csv'))]
        if pieces:
            pd.concat(pieces, ignore_index=True).to_csv(folder/f'{name}.csv', index=False)
    check(manifest(run, smoke) == plan, 'Input changed during training')
    hashes = {f.relative_to(folder).as_posix(): digest(f) for f in folder.rglob('*')
              if f.is_file() and f.suffix in ('.json', '.pt', '.parquet', '.csv', '.py')}
    save(frozen, dict(created_at=now(), run_id=run.name, signature=signature, hashes=hashes,
                      seconds=perf_counter()-start, smoke=smoke))
    print('Frozen all forecast models', frozen, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', required=True, type=Path)
    parser.add_argument('--phase', choices=['train', 'test'], required=True)
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--resume', action='store_true', help='Verified resumption is automatic')
    args = parser.parse_args()
    try:
        with threadpool_limits(limits=1, user_api='blas'):
            run_phase(args.run_dir.resolve(), args.phase, args.smoke)
    except Exception:
        path = args.run_dir/'forecast'
        if path.is_dir():
            with (path/'errors.log').open('a', encoding='utf8') as f:
                print(now(), args.phase, file=f)
                traceback.print_exc(file=f)
        raise


if __name__ == '__main__':
    main()

