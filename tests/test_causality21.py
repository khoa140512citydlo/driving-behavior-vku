"""Kiểm thử thay đổi dữ liệu sau t và đặt lại trạng thái sau mất mẫu."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import causality21 as check


def test_future_is_strict_and_raw_samples_stay_unchanged():
    ts = np.array([101, 102, 103])
    x = np.zeros((3, 3))
    source = (ts, x, ts, x)
    modified, counts = check.perturb(source, 102)
    assert counts == {"acc": 1, "gyro": 1}
    np.testing.assert_array_equal(modified[1], [[0]*3, [0]*3, [30]*3])
    np.testing.assert_array_equal(modified[3], [[0]*3, [0]*3, [-5]*3])
    np.testing.assert_array_equal(x, 0)
    with pytest.raises(ValueError, match="samples on both sides"):
        check.perturb(source, 103)


def test_gap_is_half_open_on_both_sensors():
    start = 12890
    times = start + np.array([39_999_999, 40_000_000, 40_199_999, 40_200_000])
    x = np.arange(12).reshape(4, 3)
    a, ax, g, gx = check.drop_gap((times, x, times, x), start)
    for ts, values in ((a, ax), (g, gx)):
        np.testing.assert_array_equal(ts, times[[0, 3]])
        np.testing.assert_array_equal(values, x[[0, 3]])


def test_hold_does_not_continue_across_reset():
    rows = pd.DataFrame(dict(session=["a"]*4, seg=[0, 0, 1, 1], idx=[397, 399, 442, 444]))
    prob = np.array([[.1, .9, 0, 0], [.6, .4, 0, 0], [.6, .4, 0, 0], [.6, .4, 0, 0]])
    resets = check.et.boundaries(rows)
    np.testing.assert_array_equal(resets, [True, False, True, False])
    np.testing.assert_array_equal(check.et.decode(prob, resets, .55, True), [1, 1, 0, 0])


@pytest.fixture
def simulated():
    class ConstantModel:
        classes_ = np.arange(4)

        def predict_proba(self, features):
            assert features.shape[1] == 117
            return np.tile([.55, .45, 0., 0.], (len(features), 1))

    ts = np.arange(0, 5_000_000, 2000)
    x = np.zeros((len(ts), 3))
    spec = dict(session=check.SESSION, driver="D1", scenario="test")
    return check.replay((ts, x, ts, x), spec, ConstantModel(), {"ET": .4, "ET-hold": .55})


@pytest.mark.parametrize("column", [check.et.FEATURES[0], check.et.FEATURES[-1], "p2", "ET", "ET-hold"])
def test_reject_earlier_change_even_if_prediction_at_cutoff_is_unchanged(simulated, column):
    signals, rows = simulated
    altered = rows.copy()
    altered.loc[0, column] += 1
    with pytest.raises(ValueError):
        check.compare(simulated, (signals, altered), 41)
    altered = rows.copy()
    altered.loc[2, column] += 1
    assert check.compare(simulated, (signals, altered), 41)["decisions_per_model"] == 2


def test_stored_probabilities_and_decisions_are_both_required(simulated):
    _, rows = simulated
    thresholds = {"ET": .4, "ET-hold": .55}
    stored = pd.concat([rows.assign(model=m, pred=rows[m], run_id="new", partition="test",
                                    fold=1, seed=42, threshold=t) for m, t in thresholds.items()],
                       ignore_index=True)
    assert check.check_saved(rows, stored, thresholds, "new") == {"ET": 0., "ET-hold": 0.}
    for column in ["pred", "p0", "idx", "threshold"]:
        changed = stored.copy()
        changed.loc[len(stored)-1, column] += 1
        with pytest.raises(ValueError):
            check.check_saved(rows, changed, thresholds, "new")


def test_locked_qm21_sensor_replay_when_available():
    base, out = Path("results/qmv1"), Path("results/qm21")
    if not all(p.is_file() for p in (check.ingest.DEST, base / "freeze.json",
                                      out / "recognition/summary.json")):
        pytest.skip("Cần bản dữ liệu gốc và kết quả qmv1, qm21 đã khóa")
    report = check.audit(base, out)
    assert report["status"] == "passed" and report["features"] == 117
    assert report["saved_decisions_per_model"] == 5736
    assert sorted(c["idx"] for c in report["cases"]) == [39, 399, 442, 1513, 2467, 11509]
    for case in [*report["cases"], report["gap_reset"]]:
        assert case["max_abs_feature_change"] == 0
        assert case["max_abs_probability_change"] <= check.ATOL
        assert case["changed_decisions"] == {"ET": 0, "ET-hold": 0}
