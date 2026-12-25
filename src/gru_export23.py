"""Publish the locked, exploratory GRU in a separate V2.3 web data directory.

Run with python -m src.gru_export23 after python -m src.gru23.
The original V2.2 index and session files are read-only inputs.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .fc_core import H, HISTORY, SEEDS, check, split
from .fc_eval import record_scores, statistics
from .forecast import digest, panel, read, read_data, verify

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'results/qmv1'
REF = BASE / 'forecast'
GRU = ROOT / 'results/v23/gru'
WEB = ROOT / 'website/public/data'
DEST = WEB / 'v23/gru'
MODEL = 'GRU-6'
KEYS = ['driver', 'session', 'seg', 'idx']
META = dict(version='2.3', base_run='qmv1', run_id='gru23', model=MODEL, exploratory=True)


def locked_inputs():
    summary = read(GRU / 'summary.json')
    check(all(summary[k] == META[k] for k in ('version', 'base_run', 'model', 'exploratory')),
          'Wrong experiment')
    expected = {f'pred_D{fold}_{s}.parquet' for fold in range(1, 6) for s in SEEDS}
    check(set(summary['outputs']) == expected | {'metrics.csv', 'locked.json'}, 'Incomplete GRU outputs')
    verify(GRU, summary['outputs'])
    locked = read(GRU / 'locked.json')['files']
    check('plan.json' in locked and len(locked) == 31, 'Incomplete GRU training lock')
    verify(GRU, locked)
    spec, plan = read(GRU/'plan.json'), read(REF/'plan.json')
    check(spec['model'] == MODEL and spec['base'] == plan['run_id'] == 'qmv1' and
          not plan['smoke'] and spec['exploratory'] and spec['seed'] == list(SEEDS) and
          spec['history'] == HISTORY and spec['h'] == H.tolist() and
          spec['split'] == plan['folds'] and spec['plan_sha'] == digest(REF/'plan.json')
          and spec['reference_sha'] == digest(REF/'summary.csv'), 'Incompatible reference or split')
    verify(BASE/'data', plan['data'])
    verify(REF, read(REF/'frozen.json')['hashes'])
    index = read(WEB/'index.json')
    names = [s['session'] for s in index['sessions']]
    check(not index['smoke'] and index['run_id'] == 'qmv1' and
          len(set(names)) == len(names) == len(plan['data']) and
          {s+'.parquet' for s in names} == set(plan['data']), 'Incompatible web index')
    return plan, index, summary


def match_origins(pred, expected, room, x, ids):
    """Check each driver/trip/segment/tick and all three target masks before joining."""
    check(len(pred) == len(expected) and all(np.array_equal(pred[k], expected[k]) for k in KEYS),
          'Wrong driver, trip, segment or origin tick')
    for h in H:
        keep = room >= h
        for col in (f'pred_{h}', f'y_{h}'):
            arr = pred[col].to_numpy()
            check(np.isfinite(arr[keep]).all() and np.isnan(arr[~keep]).all(),
                  f'Missing or ineligible point at horizon {h}')
        check(np.array_equal(pred[f'y_{h}'].to_numpy()[keep], x[ids[keep]+h]),
              f'Incorrect target at horizon {h}')


def web_series(values):
    """Only round after scores have been calculated from the original predictions."""
    return np.where(np.isnan(values), None, values.round(7)).tolist()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf8')


def process_driver(driver, rows, info, store, meta, output):
    part = panel(rows, [driver])
    data = part.rows
    x = part.x[:, 0]
    ids, room = part.origins()
    expected = data.iloc[ids][KEYS]
    frozen = pd.read_parquet(REF/f'origins_{driver}.parquet')
    check(all(np.array_equal(expected[k], frozen[k]) for k in KEYS), 'Reference origins changed')
    series = {}
    for h in H:
        check(np.array_equal(frozen[f'h{h}'], room >= h), 'Reference target mask changed')
    for seed in SEEDS:
        pred = pd.read_parquet(GRU/f'pred_{driver}_{seed}.parquet')
        match_origins(pred, expected, room, x, ids)
        for h in H:
            valid = room >= h
            a = ids[valid]
            b = a + h
            check(np.array_equal(data.idx.to_numpy()[a]+h, data.idx.to_numpy()[b]) and
                  np.array_equal(data.session.to_numpy()[a], data.session.to_numpy()[b]) and
                  np.array_equal(data.seg.to_numpy()[a], data.seg.to_numpy()[b]),
                  'Target crosses a gap or a trip boundary')
            prediction = pred[f'pred_{h}'].to_numpy()[valid]
            # Labels at b are for retrospective scoring only, never model inputs.
            labels = data.label.to_numpy()[b]
            scenario = data.scenario.to_numpy()[a]
            record_scores(store, x[b], prediction, labels, scenario, driver, MODEL, seed, h)
            if seed == SEEDS[0]:
                record_scores(store, x[b], x[a], labels, scenario, driver, 'Persistence', 0, h)
            values = np.full(len(data), np.nan)
            values[a] = prediction
            series[f'{MODEL}:{seed}:{h}'] = values

    for trip, ix in data.groupby('session', sort=False).indices.items():
        source = read(WEB/(trip+'.json'))
        ticks = data.idx.to_numpy()[ix].tolist()
        check(info[trip]['driver'] == driver and info[trip]['points'] == len(ix) and
              info[trip]['scenario'] == data.scenario.iloc[ix[0]] and trip == source['session'] and
              source['run_id'] == meta['base_run'] and source['idx'] == ticks and
              np.array_equal(source['signals'][0], x[ix].round(7)) and
              np.array_equal(source['label'], data.label.to_numpy()[ix]), 'Incompatible session input')
        forecasts = {}
        for key, values in series.items():
            ref = source['forecast'][key.replace(MODEL, 'LSTM-6')]
            sub = values[ix]
            check(np.array_equal(np.isnan(sub), np.isnan(np.asarray(ref, dtype=float))),
                  'GRU/LSTM origins differ')
            forecasts[key] = web_series(sub)
        output[trip+'.json'] = encode(dict(**meta, session=trip, driver=driver, idx=ticks,
                                            forecast=forecasts))


def score_rows(store, base_rows, results):
    fields = ['driver','model','seed','n','mae','rmse','gain','label','scenario','h']
    output = []
    for name, extra in [('', ()), ('event_', ('label',)), ('scenario_', ('scenario',))]:
        scores, summary = statistics(store[name], extra)
        if not name:
            check(len(results) == 2*len(H) and
                  {(r['scope'],r['h']) for r in results} == {(s,h) for s in ['macro','pooled'] for h in H},
                  'Missing aggregate GRU reference')
            for ref in results:
                sel = summary.loc[(summary.model == MODEL) & (summary.h == ref['h']) &
                                  (summary.scope == ref['scope'])]
                record = sel.iloc[0]
                check(len(sel) == 1 and record.n == ref['n'] and record.seeds == len(SEEDS) and
                      np.allclose([record.rmse,record.mae,record.rmse_sd],
                                  [ref['rmse'],ref['mae'],ref['sd']], rtol=0, atol=1e-11),
                      'Aggregate mismatch with locked GRU summary')
        scores = scores[scores.model == MODEL].copy()
        scores.loc[scores.scope == 'macro','driver'] = 'Mean'
        scores.loc[scores.scope == 'pooled','driver'] = 'All'
        if 'label' not in scores:
            scores['label'] = -2
        if 'scenario' not in scores:
            scores['scenario'] = 'All'
        scores['gain'] = scores.gain_pct.astype(object).where(scores.gain_pct.notna(), None)
        output.extend(scores[fields].to_dict('records'))

    def support(records):
        return sorted((r['driver'], r['seed'], r['h'], r['scenario'], r['label'], r['n']) for r in records)
    check(support(output) == support(r for r in base_rows if r['model'] == 'LSTM-6'),
          'GRU scores do not cover all LSTM groups')
    return output


def publish(dest, output):
    """Only fill missing files in an identical export. Publish the index last."""
    dest.mkdir(parents=True, exist_ok=True)
    for name, payload in output.items():
        path = dest / name
        check(not path.exists() or path.read_bytes() == payload, f'Changed export, preserving {path}')
    for name, payload in output.items():
        path = dest / name
        if not path.exists():
            with path.open('xb') as stream:
                stream.write(payload)


def main():
    plan, index, summary = locked_inputs()
    info = {s['session']:s for s in index['sessions']}
    meta = dict(**META, export_id=digest(GRU/'summary.json'))
    rows = read_data(BASE, plan)
    store, output = {'':[], 'event_':[], 'scenario_':[]}, {}
    with threadpool_limits(limits=1):
        for fold in range(1,6):
            driver = split(fold)['test'][0]
            check(plan['folds'][str(fold)] == split(fold), 'Incompatible test driver')
            process_driver(driver, rows, info, store, meta, output)
            print('Verified', driver, 'trips so far', len(output), flush=True)
    check(set(output) == {s+'.json' for s in info}, 'Incomplete per-trip export')
    forecast = score_rows(store, index['forecast'], summary['results'])
    output['index.json'] = encode(dict(**meta, sessions=list(info), forecast=forecast))
    publish(DEST, output)
    print('Published', len(info), 'trips,', len(forecast), 'score rows,',
          sum(map(len,output.values())), 'bytes. All horizons and scopes verified.')


if __name__ == '__main__':
    main()

