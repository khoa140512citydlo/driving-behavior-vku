"""Post-freeze case checks on real SMC samples and per-session errors.

Run after both tasks have been evaluated. All changes to future values and
the artificial dropout are in memory only and never enter reported scores.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import zipfile

import joblib
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

from . import recognition as rec
from . import fc_neural as lstm
from .fc_core import H, CHANNELS, Panel, check
from .fc_eval import forecasts
from .forecast import digest, read, save, verify
from .ingest import align, sensor, DEST


def session_errors(folder):
    """Per-session contributions to total squared error, retaining every origin."""
    data = pq.ParquetFile(folder/'predictions.parquet')
    results = []
    keys = ['driver', 'session', 'scenario', 'fold', 'partition', 'model', 'seed', 'h']
    fields = ['seg', 'idx', 'target_idx', 'origin_t', 'target_t', 'label', 'y', 'pred']
    for i in range(data.num_row_groups):
        block = data.read_row_group(i, columns=keys+fields).to_pandas()
        for key, part in block.groupby(keys, sort=False):
            error = (part.pred-part.y).to_numpy()
            index = int(np.abs(error).argmax())
            problem = part.iloc[index]
            results.append(dict(zip(keys, key)) | dict(
                n=len(part), mae=float(np.abs(error).mean()),
                sse=float(np.square(error).sum()), rmse=float(np.sqrt(np.square(error).mean())),
                worst_abs_error=float(abs(error[index]))) |
                {'worst_'+f: problem[f] for f in fields})
    tail = pd.DataFrame(results)
    group = ['driver', 'model', 'seed', 'h']
    tail['driver_n'] = tail.groupby(group).n.transform('sum')
    tail['driver_sse'] = tail.groupby(group).sse.transform('sum')
    tail['n_pct'] = tail.n / tail.driver_n * 100
    tail['sse_pct'] = tail.sse / tail.driver_sse.where(tail.driver_sse > 0) * 100
    tail = tail.sort_values(group+['session'])
    check(not tail.duplicated(keys).any(), 'Session spans multiple Parquet groups unexpectedly')
    actual = tail.groupby(group).agg(sse=('sse','sum'), n=('n','sum'))
    driver_scores = pd.read_csv(folder/'metrics.csv').query("scope=='driver'").set_index(group).sort_index()
    pd.testing.assert_index_equal(actual.index, driver_scores.index, exact=False)
    np.testing.assert_array_equal(actual.n, driver_scores.n)
    np.testing.assert_allclose(np.sqrt(actual.sse/actual.n), driver_scores.rmse, atol=1e-12)
    return tail


def get_real_session(run, session):
    spec = read(run/'audit'/(session+'.json'))
    prefix = 'data/original_data/'+spec['folder']+'/'
    suffix = '_'+spec['smc']+'_SMC.csv'
    with zipfile.ZipFile(DEST) as archive:
        at, av, _ = sensor(archive, prefix+'acc'+suffix, 'acc')
        gt, gv, _ = sensor(archive, prefix+'gyr'+suffix, 'gyr')
    return spec, (at, av, gt, gv)


def raw_to_panel(raw, spec):
    data, _ = align(*raw)
    return Panel.from_frame(data.assign(driver=spec['driver'], session=spec['session'],
                                        scenario=spec['scenario'], label=-1))


def classify(classifiers, panel):
    windows, _ = rec.make_samples(panel.rows, 'continuous')
    out = {}
    for name, (model, spec) in classifiers.items():
        scores = rec.decisions(model, windows)
        decisions = rec.thresholded(scores, spec['threshold'], spec['min_streak'])
        out[name] = decisions.set_index('idx')[['pred','confidence']]
    return windows.set_index('idx')[rec.FEATURES], out


def run_check(run):
    folder, rc = run/'forecast', run/'recognition'
    out = folder/'qa'
    out.mkdir(exist_ok=True)
    freeze = read(run/'freeze.json')['manifest']
    check(run.name == freeze['run_id'], 'Wrong run')
    verify(run, freeze['inputs'])
    meta = read(folder/'SUCCESS.json')
    check(meta['frozen'] == digest(folder/'frozen.json'), 'Mismatched forecast checkpoint set')
    verify(folder, meta['hashes'])
    verify(folder, read(folder/'frozen.json')['hashes'])
    lock = read(rc/'lock.json')
    verify(rc, lock['files'])
    check(lock['mode'] == 'continuous', 'Real-case audit requires continuous recognition')
    smoke = meta['smoke']
    check((freeze['scope'] == 'validation') == smoke, 'Smoke mismatch')
    events = read(rc/'fold_1.json')['models']
    classifiers = {name: (joblib.load(rc/spec['path']), spec) for name, spec in events.items()}
    seed_list = read(folder/'plan.json')['lstm']['seeds']
    session = ('20240730_Aggressive_ami_db_4_46684' if smoke else '20240730_Aggressive_ami_db_2_46680')
    spec, raw = get_real_session(run, session)
    check(spec['driver'] == ('D2' if smoke else 'D1'), 'Unexpected development or test driver')
    at,av,gt,gv = raw
    start = int(max(at[0],gt[0]))
    data = pd.read_parquet(run/'data'/(session+'.parquet')).set_index('idx')
    fc_saved = pd.read_parquet(folder/'predictions.parquet', filters=[('session','=',session)])
    rc_saved = pd.read_parquet(rc/'predictions.parquet', filters=[('session','=',session)])
    check(len(fc_saved)>0 and len(rc_saved)>0 and (rc_saved.run_id==run.name).all(), 'Session not in exports')
    # Select a real RF decision at a braking timestamp for an interpretable example.
    braking = rc_saved.query("model=='RF' and y==2 and pred==2 and idx>=100")
    if braking.empty:
        braking = rc_saved.query("model=='RF' and y==2 and idx>=100")
    brake_tick = int(braking.idx.iloc[0])
    lstm.configure()
    cases = []
    for gap in (False, True):
        if gap:
            # Delete a 200 ms chunk of sensor arrivals solely in memory to stress
            # the exact filter reset behavior even on a trip with no real gaps.
            a = (at<start+40_000_000) | (at>=start+40_200_000)
            g = (gt<start+40_000_000) | (gt>=start+40_200_000)
            source = (at[a],av[a],gt[g],gv[g])
        else:
            source = raw
        base = raw_to_panel(source, spec)
        features, cls = classify(classifiers, base)
        eligible = base.rows.iloc[base.origins(50,20)[0]].idx
        shared = eligible[eligible.isin(features.index)]
        if gap:
            check(len(base.intervals)==2, 'Artificial gap did not cause a state reset')
            ticks = [int(shared[shared < 400].max()), int(shared[shared > 402].min())]
        else:
            np.testing.assert_allclose(base.x, data[CHANNELS].to_numpy(), rtol=0, atol=1e-12)
            ticks = [int(shared.min()), brake_tick, int(shared.max())]
        for tick in ticks:
            # Disturb BOTH sensors strictly beyond the tested tick. Use constants
            # large enough that non-causal interpolation would be easy to detect.
            ta,va,tg,vg = source
            va,vg = va.copy(),vg.copy()
            va[ta>start+tick*100_000] += 30
            vg[tg>start+tick*100_000] -= 5
            new = raw_to_panel((ta,va,tg,vg), spec)
            pos = np.flatnonzero(base.rows.idx.to_numpy()==tick)
            check(len(pos)==1, 'Invalid test tick')
            j = int(pos[0])
            np.testing.assert_array_equal(base.rows.idx, new.rows.idx)
            np.testing.assert_allclose(base.x[:j+1], new.x[:j+1], rtol=0, atol=1e-12)
            check(np.max(np.abs(base.x[j+1:]-new.x[j+1:])) > 1., 'Future perturbation ineffective')
            altered_features, altered_cls = classify(classifiers, new)
            np.testing.assert_allclose(features.loc[:tick], altered_features.loc[:tick], rtol=0, atol=1e-10)
            recognition = {}
            for name, original in cls.items():
                np.testing.assert_array_equal(original.loc[:tick,'pred'], altered_cls[name].loc[:tick,'pred'])
                np.testing.assert_allclose(original.loc[:tick,'confidence'], altered_cls[name].loc[:tick,'confidence'],
                                           rtol=0, atol=1e-10)
                recognition[name] = int(original.loc[tick,'pred'])
                if not gap:
                    stored = rc_saved[(rc_saved.model==name) & (rc_saved.idx==tick)]
                    check(len(stored)==1 and stored.pred.iat[0]==recognition[name], 'Stored label mismatch')
            frozen = folder/'fold1'
            pred = forecasts(frozen, base, seed_list, 'cpu', pos)
            after = forecasts(frozen, new, seed_list, 'cpu', pos)
            observed = base.x[j+H,0]
            maximum = max(float(np.abs(v-after[k]).max()) for k,v in pred.items())
            check(maximum <= 1e-8, 'Locked forecasts changed')
            if not gap:
                for (m,seed), values in pred.items():
                    ref = fc_saved[(fc_saved.model==m)&(fc_saved.seed==seed)&(fc_saved.idx==tick)].sort_values('h')
                    np.testing.assert_array_equal(ref.h,H)
                    np.testing.assert_allclose(ref.y, observed, atol=1e-10)
                    # CUDA batch vs CPU single example may differ in final FP32 digits.
                    np.testing.assert_allclose(ref.pred, values[0], atol=1e-5, rtol=1e-5)
            forecasts_42 = pred[('LSTM-6',42)][0]
            cases.append(dict(session=session, tick=tick, t=tick/10, artificial_gap=gap,
                              class_at_t=int(data.loc[tick,'label']), recognition=recognition,
                              raw_acc_x=float(data.loc[tick,'raw_acc_x']), acc_x=float(base.x[j,0]),
                              source_us=int(base.rows.source_us.iat[j]),
                              history_start_idx=int(base.rows.idx.iat[j-49]),
                              forecast_combinations=len(pred), max_prediction_change=maximum,
                              horizons_steps=H.tolist(), target_acc_x=observed.tolist(),
                              lstm6_seed42=forecasts_42.tolist(),
                              lstm6_abs_error=(np.abs(forecasts_42-observed)).tolist()))
    table = session_errors(folder)
    table.to_csv(out/'session_errors.csv', index=False)
    d2 = table.query("driver=='D2' and model=='LSTM-6' and seed==42 and h==5")
    worst = d2.nlargest(1, 'worst_abs_error').to_dict('records')[0]
    report = dict(run_id=run.name, scope=freeze['scope'], driver=spec['driver'],
                  status='verified', raw_session=session, models=list(classifiers), seeds=seed_list,
                  raw_modification='Add 30 to each acceleration and subtract 5 from each gyro value after t. '
                                   'The two artificial-gap cases omit [40.0,40.2) seconds solely in memory.',
                  max_abs_forecast_change=max(c['max_prediction_change'] for c in cases),
                  cases=cases, session_error_rows=len(table), worst_D2_lstm6_seed42_05s=worst,
                  script_sha256=digest(Path(__file__)), session_errors_sha256=digest(out/'session_errors.csv'))
    save(out/'perturbation.json', report)
    print(run.name, report['status'], session, len(cases), 'cases, maximum change',
          report['max_abs_forecast_change'], 'D2 failure', worst['session'], worst['worst_idx'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    with threadpool_limits(limits=1, user_api='blas'):
        run_check(parser.parse_args().run_dir)

