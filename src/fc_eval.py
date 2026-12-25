"""Evaluation-only stage. Called after verifying all fold and input checksums."""
from __future__ import annotations

from pathlib import Path
import shutil
from time import perf_counter
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from . import fc_neural as net
from .fc_core import check, split, ar_predict, arima_predict, H, HZ, HISTORY
from .forecast import save, read, taskname, panel, verify, digest, now


def forecasts(folder, data, seeds, device, ids):
    """Prediction path takes no labels. Nothing after a supplied index is read."""
    stats = read(folder/'statistics.json')
    scaler = read(folder/'scaler.json')
    history = data.windows(ids, HISTORY)[:, :, 0]
    out = {
        ('Persistence', 0): np.repeat(history[:, -1:], 3, axis=1),
        ('AR', 0): ar_predict(np.asarray(stats['ar']), history),
        ('ARIMA', 0): arima_predict(stats['arima'], history)}
    for c in (1, 6):
        for seed in seeds:
            checkpoint = folder/(taskname(c, seed)+'.pt')
            out[(f'LSTM-{c}', seed)] = net.predict(checkpoint, data, ids, scaler, HISTORY, c, device)
    for pred in out.values():
        check(pred.shape == (len(ids), 3) and np.isfinite(pred).all(), 'Invalid forecast')
    return out


def statistics(rows, extra=()):
    """Sufficient statistics per seed and driver -> driver, macro and pooled.

    Driver macro averages the gains themselves to weight each driver equally.
    Pooling uses the sums of individual square/absolute errors, never the mean
    of window RMSEs. Seed SD is across scores of individual networks.
    """
    keys = [*extra, 'model', 'seed', 'h']
    cols = ['mae', 'rmse', 'gain_pct']
    raw = pd.DataFrame(rows)
    check(not raw.duplicated(['driver']+keys).any(), 'Duplicate driver metrics')
    by_driver = raw.assign(scope='driver', drivers=1)
    pooled = raw.groupby(keys, as_index=False).agg(n=('n','sum'), sse=('sse','sum'),
                                                   sae=('sae','sum'), drivers=('driver','nunique'))
    pooled['driver'] = 'ALL'
    pooled['scope'] = 'pooled'
    df = pd.concat([by_driver, pooled], ignore_index=True)
    df['mae'] = df.sae / df.n
    df['rmse'] = np.sqrt(df.sse / df.n)
    pair = [*extra, 'scope', 'driver', 'h']
    ref = df.loc[df.model.eq('Persistence'), pair+['rmse','n']].rename(columns={'rmse':'base','n':'base_n'})
    df = df.merge(ref, on=pair, how='left', validate='many_to_one')
    check((df.base_n == df.n).all(), 'Different origins vs Persistence')
    df['gain_pct'] = 100 * (1 - df.rmse / df.base.where(df.base > 0))
    macro = df[df.scope.eq('driver')].groupby(keys, as_index=False).agg(
        n=('n','sum'), drivers=('driver','nunique'), mae=('mae','mean'), rmse=('rmse','mean'),
        gain_pct=('gain_pct', lambda x: x.mean(skipna=False)))
    macro['driver'], macro['scope'] = 'ALL', 'macro'
    order = ['scope', 'driver', *keys, 'n', 'drivers', *cols]
    scores = pd.concat([df[order], macro[order]], ignore_index=True).sort_values(order[:-5])
    summary_by = ['scope', 'driver', *extra, 'model', 'h']
    grouped = scores.groupby(summary_by, sort=True)
    check(grouped.n.nunique().eq(1).all(), 'Seed origin support differs')
    how = {'n':('n','first'), 'drivers':('drivers','first'), 'seeds':('seed','nunique')}
    for c in cols:
        how[c] = (c, 'mean')
        how[c+'_sd'] = (c, 'std')
    return scores, grouped.agg(**how).reset_index()


def record_scores(store, truth, forecast, label, scenario, driver, model, seed, horizon):
    err = forecast - truth
    def add(name, errors, **kwargs):
        store[name].append(dict(driver=driver, model=model, seed=seed, h=int(horizon),
                                n=len(errors), sse=float(errors@errors), sae=float(np.abs(errors).sum()),
                                **kwargs))
    add('', err)
    for value in np.unique(label):
        add('event_', err[label == value], label=int(value))
    for value in np.unique(scenario):
        add('scenario_', err[scenario == value], scenario=str(value))


def generate(folder, rows, plan, store):
    device = read(folder/'benchmark.json')['device']
    if device == 'cuda' and not net.torch.cuda.is_available():
        device = 'cpu'
    for f in map(int, plan['folds']):
        role = 'validation' if plan['smoke'] else 'test'
        driver = split(f)[role][0]
        part = panel(rows, [driver])
        ids, room = part.origins()
        locked = pd.read_parquet(folder/f'origins_{driver}.parquet')
        for field in ('driver', 'session', 'seg', 'idx'):
            check(np.array_equal(locked[field].to_numpy(), part.rows[field].to_numpy()[ids]),
                  f'Frozen {field} key mismatch')
        predictions = forecasts(folder/f'fold{f}', part, plan['lstm']['seeds'], device, ids)
        frame = part.rows
        print(f'Forecast evaluation {role} {driver}, {len(ids)} origins', flush=True)
        for k, h in enumerate(H):
            chosen = np.flatnonzero(room >= h)
            check(np.array_equal(locked[f'h{h}'].to_numpy(), room >= h), 'Horizon mismatch')
            origin = ids[chosen]
            end = origin + h
            tick = frame.idx.to_numpy()[origin]
            target = frame.idx.to_numpy()[end]
            check(np.array_equal(tick+h, target), f'Wrong timestamp at +{h}')
            session = frame.session.to_numpy()[origin]
            seg = frame.seg.to_numpy()[origin]
            scenario = frame.scenario.to_numpy()[origin]
            label = frame.label.to_numpy()[end]
            truth = part.x[end, 0]
            check(np.array_equal(session, frame.session.to_numpy()[end]) and
                  np.array_equal(seg, frame.seg.to_numpy()[end]), 'Forecast crosses a segment')
            for (model, seed), output in predictions.items():
                record_scores(store, truth, output[chosen, k], label, scenario, driver, model, seed, h)
            # One row group per trip and horizon. The exporter can request one
            # trip without materializing millions of rows from the other trips.
            bounds = np.r_[0, np.flatnonzero(session[1:] != session[:-1])+1, len(origin)]
            for left, right in zip(bounds, bounds[1:]):
                pick = slice(left, right)
                length = right - left
                size = length * len(predictions)
                def tile(values, dtype):
                    return np.tile(values[pick].astype(dtype), len(predictions))
                yield pa.table(dict(
                    dataset=pa.array(['Q-Motion-v1']*size), session=pa.array([session[left]]*size),
                    driver=pa.array([driver]*size), fold=np.full(size, f, 'int8'), partition=pa.array([role]*size),
                    scenario=pa.array([scenario[left]]*size), seg=tile(seg, 'int32'),
                    idx=tile(tick, 'int64'), target_idx=tile(target, 'int64'),
                    origin_t=tile(tick, 'float64')/HZ, target_t=tile(target, 'float64')/HZ,
                    label=tile(label, 'int8'), h=np.full(size, h, 'int8'),
                    model=pa.array([m for m,s in predictions for _ in range(length)]),
                    seed=np.repeat([s for m,s in predictions], length).astype('int16'),
                    y=tile(truth, 'float64'),
                    pred=np.concatenate([m[chosen[pick], k] for m in predictions.values()])))


def evaluate(folder, plan, rows, frozen_hash):
    start = perf_counter()
    marker = folder/'SUCCESS.json'
    if marker.exists():
        obj = read(marker)
        check(obj['frozen'] == frozen_hash and obj['hashes']['fc_eval.py'] == digest(Path(__file__)),
              'Evaluation code or frozen inputs changed. Preserve this run and use another run_id.')
        verify(folder, obj['hashes'])
        print('Forecast evaluation cache verified', flush=True)
        return
    shutil.copyfile(__file__, folder/'fc_eval.py')
    store = {'': [], 'event_': [], 'scenario_': []}
    iterator = generate(folder, rows, plan, store)
    first = next(iterator)
    count = len(first)
    path = folder/'predictions.parquet'
    temp = path.with_suffix('.tmp')
    with pq.ParquetWriter(temp, first.schema, compression='zstd') as writer:
        writer.write_table(first)
        for table in iterator:
            writer.write_table(table)
            count += len(table)
    check(pq.ParquetFile(temp).metadata.num_rows == count, 'Incomplete prediction file')
    temp.replace(path)
    files = ['fc_eval.py', path.name]
    for prefix, extra in [('', ()), ('event_', ('label',)), ('scenario_', ('scenario',))]:
        scores, summary = statistics(store[prefix], extra)
        for name, frame in [('metrics', scores), ('summary', summary)]:
            filename = prefix+name+'.csv'
            frame.to_csv(folder/filename, index=False)
            files.append(filename)
    save(marker, dict(created_at=now(), run_id=plan['run_id'], smoke=plan['smoke'],
                      rows=count, frozen=frozen_hash, seconds=perf_counter()-start,
                      hashes={f: digest(folder/f) for f in files}))
    print('Verified forecast exports', count, 'predictions', flush=True)

