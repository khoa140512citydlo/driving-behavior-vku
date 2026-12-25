"""V2.1 empirical error bands for a previously frozen point forecast.

This is a post-hoc description, not a coverage guarantee. Calibration reuses
the validation driver used for checkpoint selection. No model is refitted.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from . import fc_neural as neural
from .fc_core import CHANNELS, H, HISTORY, Panel, check, split
from .forecast import digest, now, read, save, taskname, verify

MODEL, SEED, CHANNEL_COUNT = 'LSTM-6', 42, 6
TAG = taskname(CHANNEL_COUNT, SEED, HISTORY)
FOLDS = range(1, 6)
LEVEL = .90
TOL = 1e-5  # CPU fallback vs CUDA float32 inference
PAIR_KEYS = {(f'D{fold}', int(h)) for fold in FOLDS for h in H}


def declare(base, out):
    """Only inspect source, split and training artifacts before calibration."""
    check(not out.resolve().is_relative_to(base.resolve()), 'Output must be separate from V2')
    fc = base/'forecast'
    master = read(base/'freeze.json')['manifest']
    check(master['scope'] == 'out_of_fold' and master['run_id'] == base.name, 'Full OOF base required')
    verify(base, {'forecast/frozen.json': master['inputs']['forecast/frozen.json']})
    lock = read(fc/'frozen.json')
    verify(fc, lock['hashes'])
    plan = read(fc/'plan.json')
    check(plan['run_id'] == base.name and not plan['smoke'], 'Wrong training run')
    verify(Path(__file__).parent, plan['files'])
    check(plan['folds'] == {str(f): split(f) for f in FOLDS}, 'Unexpected driver split')
    check(plan['history'] == 50 and plan['steps'] == [5, 10, 20] and plan['hz'] == 10
          and plan['channels'] == CHANNELS and plan['target'] == 'acc_x', 'Incompatible input protocol')
    device = read(fc/'benchmark.json')['device']
    if device == 'cuda' and not neural.torch.cuda.is_available():
        device = 'cpu'
    spec = dict(
        base_run=base.name, run_id=out.parent.name, model=MODEL, seed=SEED, device=device,
        history=HISTORY, steps=H.tolist(), hz=10, target='acc_x', unit='m/s²',
        folds=plan['folds'], quantile=LEVEL, method='higher', tolerance=TOL,
        question='Dải dự báo ±q90 trên người xác thực bao phủ bao nhiêu mốc của người kiểm thử?',
        hypothesis='Độ phủ trên người khác có thể lệch 90%. Ghi chênh lệch theo tài xế, '
                   'chân trời, nhãn đích và kết quả gộp, không chỉnh ngưỡng sau khi xem kết quả.',
        calibration='Mỗi lượt và chân trời dùng mọi mốc xác thực hợp lệ cho đúng chân trời đó. '
                    'q90 = np.quantile(abs(y - pred), 0.90, method="higher"). '
                    'Khóa đủ 15 giá trị trước khi mở bảng dự đoán kiểm thử trong lần chạy này.',
        evaluation='Giá trị thực nằm trong dải nếu |y - pred| ≤ q90. Dải có sẵn khi phát dự báo. '
                   'Nhãn tại đích chỉ để phân tầng sau khi đánh giá. -1 là chưa biết. '
                   'Độ phủ gộp = tổng số trúng / tổng số mốc. Không dùng một q chung cho mọi người.',
        limitations='Thực nghiệm mô tả trên tập kiểm thử V2 đã xem. Xác thực từng dùng để chọn epoch. '
                    'Các cửa sổ chồng lấn, tài xế và phân bố khác nhau. Không bảo đảm xác suất 90%.',
        frozen_sha256=digest(fc/'frozen.json'), script_sha256=digest(Path(__file__)),
        versions={'torch':str(neural.torch.__version__), 'numpy':np.__version__, 'pandas':pd.__version__})
    out.mkdir(parents=True, exist_ok=True)
    path = out/'protocol.json'
    if path.exists():
        previous = read(path)
        check(previous['spec'] == spec, 'Different protocol. Preserve this run and use a new output directory.')
    else:
        check(not any(out.iterdir()), 'Cannot initialize protocol in a nonempty output directory')
        save(path, dict(created_at=now(), spec=spec))
    return spec, plan


def driver_panel(base, plan, driver, labels=False):
    """Read one driver only, re-create the eligible windows and check frozen keys."""
    frozen_ids = pd.read_parquet(base/'forecast'/f'origins_{driver}.parquet')
    files = [s+'.parquet' for s in sorted(frozen_ids.session.unique())]
    verify(base/'data', {name:plan['data'][name] for name in files})
    fields = ['driver','session','scenario','seg','idx','t', *CHANNELS]
    if labels:
        fields.append('label')
    frames = [pd.read_parquet(base/'data'/file, columns=fields) for file in files]
    data = Panel.from_frame(pd.concat(frames, ignore_index=True))
    check(data.rows.driver.eq(driver).all(), 'Unexpected driver in partition')
    origins, room = data.origins()
    for name in ('driver', 'session', 'seg', 'idx'):
        np.testing.assert_array_equal(data.rows[name].to_numpy()[origins], frozen_ids[name])
    for h in H:
        np.testing.assert_array_equal(room >= h, frozen_ids[f'h{h}'])
    return data, origins, room


def rerun(base, plan, spec, fold, role):
    driver = plan['folds'][str(fold)][role][0]
    data, ids, room = driver_panel(base, plan, driver, labels=role=='test')
    folder = base/'forecast'/f'fold{fold}'
    ckpt = folder/f'{TAG}.pt'
    meta = read(folder/f'{TAG}.json')
    check(meta['sha256'] == digest(ckpt) and meta['seed'] == SEED and meta['channels'] == CHANNEL_COUNT,
          'Wrong locked checkpoint')
    pred = neural.predict(ckpt, data, ids, read(folder/'scaler.json'), HISTORY, CHANNEL_COUNT, spec['device'])
    check(pred.shape == (len(ids), len(H)) and np.isfinite(pred).all(), 'Invalid forecast')
    return data, ids, room, pred, meta


def quantile(errors):
    """No interpolation. For n rows use zero-based sorted position ceil(0.9*(n-1))."""
    errors = np.asarray(errors, dtype=np.float64)
    check(errors.ndim == 1 and errors.size > 0 and np.isfinite(errors).all(), 'Invalid errors')
    values = np.abs(errors)
    q = float(np.quantile(values, LEVEL, method='higher'))
    index = math.ceil((len(values)-1)*LEVEL)
    check(np.partition(values, index)[index] == q, 'Quantile convention mismatch')
    return q


def validate_radii(rows):
    check(len(rows)==15 and {(r['driver'],r['h']) for r in rows} == PAIR_KEYS,
          'Need all 15 radii before test access')
    for r in rows:
        fold = split(r['fold'])
        check(r['driver'] == fold['test'][0] and r['cal_driver'] == fold['validation'][0],
              'Calibration driver mismatch')
        check(r['cal_n'] > 0 and np.isfinite(r['q']) and r['q'] >= 0, 'Invalid radius')


def calibrate(base, out, spec, plan):
    lock = out/'frozen.json'
    if not lock.exists():
        check(not (out/'opened.json').exists(), 'Test already opened but calibration lock missing')
        rows = []
        for fold in FOLDS:
            data, ids, room, pred, meta = rerun(base, plan, spec, fold, 'validation')
            best = meta['curve'][meta['best_epoch']-1]
            for k, h in enumerate(H):
                valid = room >= h
                errors = data.x[ids[valid]+h, 0] - pred[valid, k]
                rmse = float(np.sqrt(np.mean(errors**2)))
                np.testing.assert_allclose(rmse, best[f'rmse_{h}'], rtol=TOL, atol=TOL)
                q = quantile(errors)
                rows.append(dict(fold=fold, driver=split(fold)['test'][0], h=int(h), q=q,
                                 cal_driver=split(fold)['validation'][0], cal_n=len(errors),
                                 cal_hits=int(np.sum(np.abs(errors)<=q)), cal_rmse=rmse,
                                 epoch=meta['best_epoch']))
        validate_radii(rows)
        pd.DataFrame(rows).to_csv(out/'calibration.csv', index=False)
        save(lock, dict(created_at=now(), protocol=digest(out/'protocol.json'),
                        calibration=digest(out/'calibration.csv'), radii=rows))
    frozen = read(lock)
    check(frozen['protocol'] == digest(out/'protocol.json')
          and frozen['calibration'] == digest(out/'calibration.csv'), 'Calibration artifacts changed')
    validate_radii(frozen['radii'])
    pd.testing.assert_frame_equal(pd.DataFrame(frozen['radii']), pd.read_csv(out/'calibration.csv'),
                                  check_like=True, rtol=1e-14, atol=0)
    return frozen['radii']


def coverage_table(frame, radii, group_label):
    """Pooled statistics are weighted by origin counts, never by averaging drivers."""
    group = ['h', 'label'] if group_label else ['h']
    stats = frame.groupby(['driver', *group], as_index=False).agg(n=('hit', 'size'), hits=('hit','sum'))
    pooled = stats.groupby(group, as_index=False)[['n','hits']].sum().assign(driver='ALL', scope='pooled')
    info = ['driver','fold','h','cal_driver','cal_n','q']
    drivers = stats.merge(pd.DataFrame(radii)[info], on=['driver','h'], validate='many_to_one')
    check(len(drivers) == len(stats), 'Unmatched origin group')
    result = pd.concat([drivers.assign(scope='driver'), pooled], ignore_index=True)
    result['coverage'] = result.hits/result.n
    result['delta_pp'] = (result.coverage-LEVEL)*100
    result['width'] = 2 * result.q
    result[['fold','cal_n']] = result[['fold','cal_n']].astype('Int64')
    return result[['scope','driver','fold',*group,'cal_driver','cal_n','q','width','n','hits','coverage','delta_pp']]


def check_fold(base, plan, spec, fold, radii):
    """Recompute every test forecast and join each band on the frozen driver and horizon."""
    data, ids, room, pred, _ = rerun(base, plan, spec, fold, 'test')
    driver = split(fold)['test'][0]
    frame = pd.read_parquet(base/'forecast'/'predictions.parquet',
                            filters=[('model','=',MODEL), ('seed','=',SEED), ('driver','=',driver)])
    check(frame.partition.eq('test').all() and frame.fold.eq(fold).all() and frame.h.isin(H).all(),
          'Unexpected forecast role')
    check(not frame.duplicated(['session','seg','idx','h']).any(), 'Duplicate point forecasts')
    evidence, scores = [], []
    for k, h in enumerate(H):
        ix = ids[room >= h]
        target = ix+h
        stored = frame[frame.h==h].sort_values(['session','idx']).reset_index(drop=True)
        for key in ['session','seg','idx']:
            np.testing.assert_array_equal(stored[key], data.rows[key].to_numpy()[ix])
        np.testing.assert_array_equal(stored.target_idx, data.rows.idx.to_numpy()[target])
        np.testing.assert_array_equal(stored.label, data.rows.label.to_numpy()[target])
        np.testing.assert_array_equal(stored.y, data.x[target,0])
        replay = pred[room>=h,k]
        np.testing.assert_allclose(replay, stored.pred, atol=TOL, rtol=TOL)
        check(np.isfinite(stored.y).all() and np.isfinite(stored.pred).all(), 'Invalid stored predictions')
        diff = np.abs(replay-stored.pred.to_numpy())
        summary = pd.DataFrame(dict(session=stored.session, difference=diff)).groupby('session').difference
        evidence.append(summary.agg(n='size', max_abs_difference='max').reset_index().assign(
            fold=fold, driver=driver, h=int(h)))
        q = radii[(driver,int(h))]
        hit = (stored.y-stored.pred).abs() <= q
        scores.append(stored[['driver', 'h', 'label']].assign(hit=hit))
    return pd.concat(scores, ignore_index=True), pd.concat(evidence, ignore_index=True)


def run(base, out):
    spec, plan = declare(base, out)
    neural.configure()
    radii = calibrate(base, out, spec, plan)
    lock = digest(out/'frozen.json')
    print('Frozen 15 validation radii', lock, flush=True)
    opened = out/'opened.json'
    if opened.exists():
        check(read(opened)['frozen'] == lock, 'Cannot change thresholds after opening test')
    else:
        save(opened, dict(created_at=now(), frozen=lock, prior_point_forecasts_already_evaluated=True))
    # First access to test predictions or evaluation metadata is below this line.
    fc = base/'forecast'
    status = read(fc/'SUCCESS.json')
    check(status['frozen'] == spec['frozen_sha256'], 'Predictions refer to a different model lock')
    predictions_hash = status['hashes']['predictions.parquet']
    verify(fc, {'predictions.parquet':predictions_hash})
    marker = out/'SUCCESS.json'
    if marker.exists():
        done = read(marker)
        check(done['predictions'] == predictions_hash and done['frozen'] == lock, 'Input digest changed')
        verify(out, done['hashes'])
        print('Band cache verified', flush=True)
        return
    q = {(r['driver'], r['h']): r['q'] for r in radii}
    rows, evidence = zip(*(check_fold(base, plan, spec, f, q) for f in FOLDS))
    replay = pd.concat(evidence, ignore_index=True)
    check(replay.fold.nunique() == len(FOLDS), 'Replay missing a fold')
    replay.to_csv(out/'verified_sessions.csv', index=False)
    frame = pd.concat(rows, ignore_index=True)
    coverage = coverage_table(frame, radii, False)
    strata = coverage_table(frame, radii, True)
    np.testing.assert_array_equal(strata.groupby(['driver','h'])[['n','hits']].sum(),
                                  coverage.set_index(['driver','h'])[['n','hits']].sort_index())
    coverage.to_csv(out/'coverage.csv', index=False)
    strata.to_csv(out/'by_label.csv', index=False)
    fields = ['driver','h','q','cal_driver','cal_n','n','hits','coverage']
    web = coverage.loc[coverage.scope.eq('driver'),fields].sort_values(['driver','h']).to_dict('records')
    check(len(web)==15 and {(r['driver'],r['h']) for r in web}==PAIR_KEYS, 'Incomplete band summary')
    save(out/'web.json', web)
    files = ['protocol.json','calibration.csv','frozen.json','opened.json','verified_sessions.csv',
             'coverage.csv','by_label.csv','web.json']
    result = dict(created_at=now(), frozen=lock, predictions=predictions_hash,
                  model=MODEL, seed=SEED, rows=len(frame), sessions=int(replay.session.nunique()),
                  max_abs_difference=float(replay.max_abs_difference.max()),
                  hashes={name:digest(out/name) for name in files})
    save(marker, result)
    print(coverage[['driver','h','n','hits','coverage','q']].to_string(index=False))
    print(f"{result['sessions']} sessions verified. Max |difference| = {result['max_abs_difference']:.3g}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    with threadpool_limits(limits=1, user_api='blas'):
        run(args.base.resolve(), args.out.resolve())

