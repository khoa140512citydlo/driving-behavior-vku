"""Small synthetic fixtures only. Production inference always consumes Q-Motion."""
import numpy as np
import pandas as pd
import pytest
from statsmodels.tsa.arima.model import ARIMA

from src.fc_core import (Panel, CHANNELS, H, split, fit_arima, arima_map, arima_predict,
                         direct_arima, fit_ar, ar_predict)
from src import fc_neural as neural


def frame(driver='D3', seed=1):
    rng = np.random.default_rng(seed)
    idx = np.r_[np.arange(171), np.arange(200, 430), np.arange(430, 710)]
    return pd.DataFrame(dict(session=driver+'a', driver=driver, seg=np.repeat([1, 2, 3], [171, 230, 280]),
                             idx=idx, scenario='Baseline', label=-1, t=idx/10,
                             **{c: rng.normal(size=len(idx)) for c in CHANNELS}))


def test_driver_exclusion_and_unique_sessions():
    held = []
    for f in range(1, 6):
        groups = split(f)
        ids = sum(groups.values(), [])
        assert len(ids) == len(set(ids)) == 5
        held.extend(groups['test'])
    assert len(set(held)) == 5
    with pytest.raises(ValueError, match='Duplicate'):
        Panel.from_frame(pd.concat([frame(), frame()]))


@pytest.mark.parametrize('history', [20, 50, 100])
def test_origin_bounds(history):
    raw = frame()
    raw['seg'] = np.where(raw.idx >= 430, 2, 1)  # gap in segment plus contiguous segment boundary
    panel = Panel.from_frame(pd.concat([raw, frame('D4')]))
    origins, room = panel.origins(history)
    for h in H:
        selected = origins[room >= h]
        targets = selected + h
        left = selected - history + 1
        assert (panel.rows.session.values[targets] == panel.rows.session.values[left]).all()
        assert (panel.rows.seg.values[targets] == panel.rows.seg.values[left]).all()
        np.testing.assert_allclose(panel.rows.t.values[targets] - panel.rows.t.values[selected], h/10)
        assert (panel.rows.idx.values[targets]-panel.rows.idx.values[left] == h+history-1).all()


def test_lstm_input_scaler_and_resume_fixture(tmp_path):
    neural.configure()
    train, val = Panel.from_frame(frame()), Panel.from_frame(frame('D2', 15))
    scaler = train.stats()
    np.testing.assert_allclose(scaler['mean'], train.x.mean(axis=0))
    np.testing.assert_allclose(scaler['std'], train.x.std(axis=0))
    checkpoint = tmp_path / 'model.pt'
    ids, room = val.origins()
    trained = neural.fit(train, val, ids, room, scaler, checkpoint, 6, 50, 42, 'cpu', 'test', max_epochs=2)
    assert trained['epochs'] == 2 and trained['parameters'] == 1587
    assert scaler == train.stats()
    at = np.array([170, 171+49, 400, 401+49])
    original = neural.predict(checkpoint, val, at, scaler, 50, 6, 'cpu')
    for k, origin in enumerate(at):
        changed = val.rows.copy()
        changed.loc[origin+1:, CHANNELS] = 1e6
        new = Panel.from_frame(changed)
        np.testing.assert_array_equal(val.windows(np.array([origin]), 50, 6),
                                      new.windows(np.array([origin]), 50, 6))
        np.testing.assert_allclose(neural.predict(checkpoint, new, at, scaler, 50, 6, 'cpu')[k],
                                   original[k], atol=1e-7)


@pytest.mark.parametrize('d', [0, 1])
def test_arima_joint_loglikelihood_and_affine_verification(d):
    train = Panel.from_frame(frame()).training_series()
    info = fit_arima(train, d)
    reference = 0.
    for y in train:
        data = np.diff(y) if d else y
        reference += ARIMA(data, order=(2, 0, 1), trend='n' if d else 'c').loglike(info['params'])
    assert np.isclose(info['llf'], reference, atol=1e-6, rtol=1e-8)
    val = Panel.from_frame(frame('D2', 2))
    histories = val.windows(val.origins()[0], 50)[:, :, 0]
    verified = arima_map(info, histories)
    assert verified['affine'] and verified['n_checked'] >= 20
    assert verified['max_abs_difference'] <= 1e-6
    pred = arima_predict(verified, histories)
    np.testing.assert_allclose(pred[32], direct_arima(info, histories[32]), atol=1e-6)


def test_ar_pooled_separate_lags_recursive():
    series = Panel.from_frame(frame()).training_series()
    coef = fit_ar(series, 5)
    lagged = np.vstack([np.lib.stride_tricks.sliding_window_view(s, 6) for s in series])
    np.testing.assert_allclose(coef, np.linalg.lstsq(
        np.column_stack((np.ones(len(lagged)), lagged[:, :5])), lagged[:, 5], rcond=None)[0])
    state = series[0][:50].tolist()
    pred = ar_predict(coef, np.asarray([state]))
    for _ in range(20):
        state.append(coef[0] + np.dot(coef[1:], state[-5:]))
    np.testing.assert_allclose(pred[0], np.array(state)[49+H])


def test_score_pooling_and_zero_reference():
    from src.fc_eval import statistics
    rows = []
    for d, n, rmse in [('D1', 1, 1.), ('D2', 9, 3.)]:
        for m, e in [('Persistence', 0.), ('AR', rmse)]:
            rows.append(dict(driver=d, model=m, seed=0, h=5, n=n, sse=n*e*e, sae=n*e))
    scores, summary = statistics(rows)
    assert scores.gain_pct.isna().all()
    ar = summary[summary.model == 'AR'].set_index('scope')
    assert ar.loc['macro', 'rmse'] == 2
    assert ar.loc['pooled', 'rmse'] == pytest.approx(np.sqrt(8.2))


def test_interrupted_epoch_recovers_identically(tmp_path, monkeypatch):
    train, val = Panel.from_frame(frame()), Panel.from_frame(frame('D2', 6))
    neural.configure()
    ckpt, other = tmp_path/'resume.pt', tmp_path/'control.pt'
    def run(file):
        return neural.fit(train, val, *val.origins(), train.stats(), file, 1, 50, 42, 'cpu', 'sig', 3)
    original = neural.atomic_save
    def interrupt(obj, path):
        original(obj, path)
        raise InterruptedError('power loss after epoch')
    monkeypatch.setattr(neural, 'atomic_save', interrupt)
    with pytest.raises(InterruptedError):
        run(ckpt)
    assert ckpt.with_suffix('.resume').exists() and not ckpt.exists()
    monkeypatch.setattr(neural, 'atomic_save', original)
    assert run(ckpt)['curve'] == run(other)['curve']


def test_frozen_raw_future_and_cache(tmp_path, monkeypatch):
    """End-to-end perturbation across filter, gap, histories and every locked model."""
    from src.forecast import run_phase
    from src.fc_eval import forecasts
    from src.fc_verify import audit
    from src.ingest import align

    monkeypatch.setattr(neural, 'benchmark', lambda *a: {'seconds':{'cpu':1}, 'device':'cpu'})
    run = tmp_path/'smoke'
    (run/'data').mkdir(parents=True)
    for i in range(1, 6):
        df = frame('D'+str(i), i)
        df.to_parquet(run/'data'/f'D{i}a.parquet', index=False)
    with pytest.raises(ValueError, match='train'):
        run_phase(run, 'test', True)
    run_phase(run, 'train', True)
    folder = run/'forecast'
    assert not (folder/'predictions.parquet').exists()
    run_phase(run, 'test', True)
    assert audit(run)['status'] == 'verified'
    stamp = (folder/'predictions.parquet').stat().st_mtime_ns
    run_phase(run, 'train', True)
    run_phase(run, 'test', True)
    assert (folder/'predictions.parquet').stat().st_mtime_ns == stamp
    us = np.arange(0, 24_000_000, 2000, dtype=np.int64)
    us = us[(us < 11_000_000) | (us >= 12_000_000)]
    signals = np.column_stack([np.sin(us/(i*120_000.)) for i in range(1, 7)])

    def predict(raw, tick):
        aligned, _ = align(us, raw[:, :3], us, raw[:, 3:])
        data = Panel.from_frame(aligned.assign(scenario='test', driver='D2', session='held', label=-1))
        index = np.flatnonzero(data.rows.idx.to_numpy() == tick)
        assert len(index) == 1
        return data.windows(index, 50, 6), forecasts(folder/'fold1', data, [42], 'cpu', index)

    for tick in (69, 109, 190, 238):
        changed = signals.copy()
        changed[us > tick*100_000] += 1000
        before, p = predict(signals, tick)
        after, q = predict(changed, tick)
        np.testing.assert_allclose(before, after, atol=1e-12)
        assert len(p) == 5
        for key in p:
            np.testing.assert_allclose(p[key], q[key], atol=1e-10)
    incompatible = frame('D3', 88)
    incompatible.to_parquet(run/'data'/'D3a.parquet', index=False)
    for phase in ('train','test'):
        with pytest.raises(ValueError, match='changed'):
            run_phase(run, phase, True)


