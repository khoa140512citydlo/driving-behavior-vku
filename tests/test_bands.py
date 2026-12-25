"""Technical checks for descriptive error bands. Fixtures never reach the demo."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from src import bands


def radii():
    return [dict(fold=f, driver=f'D{f}', cal_driver=f'D{f%5+1}', h=int(h), q=1., cal_n=100)
            for f in bands.FOLDS for h in bands.H]


def test_quantile_is_abs_and_higher_not_linear():
    assert bands.quantile([-9., 0., -1.]) == 9.
    assert bands.quantile(np.arange(-10, 11)) == 9.
    assert bands.quantile([0., 0.]) == 0.
    for x in ([], [np.nan], [np.inf]):
        with pytest.raises(ValueError):
            bands.quantile(x)


def test_calibration_lock_needs_every_driver_and_horizon():
    bands.validate_radii(radii())
    for wrong in [radii()[:-1], radii()[:-1] + radii()[:1]]:
        with pytest.raises(ValueError):
            bands.validate_radii(wrong)
    wrong = radii()
    wrong[-1]['cal_driver'] = 'D5'
    with pytest.raises(ValueError):
        bands.validate_radii(wrong)


def test_calibration_uses_only_validation_and_all_horizon_specific_origins(tmp_path, monkeypatch):
    calls = []
    def invoke(base, plan, spec, fold, role):
        calls.append((fold, role))
        truth = np.zeros((120,6))
        # The last origin only supports 0.5 s, the middle one supports all.
        origins, room = np.array([49, 90, 114]), np.array([70, 29, 5])
        predictions = np.array([[1., 1., 1.], [1., 1., 1.], [1., 200., 300.]])
        meta = dict(curve=[dict(rmse_5=1., rmse_10=1., rmse_20=1.)], best_epoch=1)
        return SimpleNamespace(x=truth), origins, room, predictions, meta
    monkeypatch.setattr(bands, 'rerun', invoke)
    bands.save(tmp_path/'protocol.json', {'test':True})
    rows = bands.calibrate(None, tmp_path, {}, {})
    assert calls == [(i, 'validation') for i in range(1, 6)]
    assert [r['cal_n'] for r in rows] == [3, 2, 2] * 5
    assert all(r['q']==1. for r in rows)
    assert bands.calibrate(None, tmp_path, {}, {}) == rows
    assert len(calls)==5
    assert not (tmp_path/'opened.json').exists()
    (tmp_path/'calibration.csv').write_text('changed', encoding='utf8')
    with pytest.raises(ValueError, match='changed'):
        bands.calibrate(None, tmp_path, {}, {})


def test_pooled_counts_and_label_groups():
    data = pd.DataFrame({'driver':['D1']+['D2']*9,'h':5,'hit':[True]+[False]*9,'label':[2]+[-1]*9})
    overall = bands.coverage_table(data, radii(), False)
    pooled = overall.query("scope == 'pooled'").iloc[0]
    assert pooled.coverage == .1 and pooled.n == 10 and pooled.hits == 1
    assert pd.isna(pooled.q)
    by_label = bands.coverage_table(data, radii(), True)
    assert sorted(by_label.label.unique()) == [-1,2]
    assert by_label.query("label == 2").coverage.eq(1).all()


def test_replay_checks_every_test_session_and_inclusive_boundary(monkeypatch):
    frame = pd.DataFrame(dict(session=['A']*70+['B']*70, seg=0, idx=np.tile(np.arange(70), 2), label=-1))
    data = SimpleNamespace(x=np.zeros((140,6)), rows=frame)
    origins, room = np.array([49,119]), np.array([20,20])
    predictions = np.array([[1., 1., 1.],[-1., -1., -1.]])
    monkeypatch.setattr(bands,'rerun',lambda *args: (data, origins, room, predictions, {}))
    stored = pd.DataFrame([dict(session=s, seg=0, idx=49, h=h, fold=1, target_idx=49+h, label=-1,
                                partition='test', y=0., pred=predictions[i,k])
                           for i,s in enumerate(['A','B']) for k,h in enumerate(bands.H)])
    monkeypatch.setattr(pd, 'read_parquet', lambda *args, **kwargs: stored.assign(driver='D1'))
    q = {('D1', h):1. for h in bands.H}
    scores, matches = bands.check_fold(bands.Path('.'), {}, {}, 1, q)
    assert scores.hit.all() and len(scores)==6
    assert matches.session.nunique()==2 and matches.max_abs_difference.eq(0).all()
    stored.loc[0,'pred'] += 1.
    with pytest.raises(AssertionError):
        bands.check_fold(bands.Path('.'), {}, {}, 1, q)

