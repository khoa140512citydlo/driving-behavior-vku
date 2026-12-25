"""Kiểm tra nhận dạng với tín hiệu kiểm thử nhỏ, tách hẳn khỏi báo cáo thực nghiệm."""
import json
from pathlib import Path
import zipfile

import joblib
import numpy as np
import pandas as pd
import pytest

from src import recognition as rec
from src.ingest import align, sensor


def session(driver="D1", length=140):
    ticks = np.arange(length)
    data = pd.DataFrame({
        "session": "trip_" + driver, "driver": driver, "scenario": "test",
        "idx": ticks, "t": ticks / 10, "seg": 0, "label": (ticks // 10) % 4,
    })
    for a, name in enumerate(rec.CHANNELS):
        data[name] = int(driver[1]) + np.sin(ticks * 0.05 * (a+1))
    return data


def test_fixed_splits_and_train_only_scaler():
    tested = set()
    for fold in range(1, 6):
        split = rec.fold_split(fold)
        assert split["test"] == f"D{fold}"
        assert split["validation"] == f"D{fold % 5 + 1}"
        assert len(set([*split["train"], split["validation"], split["test"]])) == 5
        tested.add(split["test"])
    assert tested == set(rec.DRIVERS)
    train, _ = rec.make_samples(session("D4"), "continuous")
    val, _ = rec.make_samples(session("D2"), "continuous")
    model = rec.fit_model("LR", train[rec.FEATURES].to_numpy(), train.y)
    rec.decisions(model, val)
    np.testing.assert_allclose(model[0].mean_, train[rec.FEATURES].mean(), atol=1e-12)
    assert model[0].n_samples_seen_ == len(train)


def test_boundary_stride_and_jerk():
    f = session()
    f.loc[f.idx >= 70, "seg"] = 1
    f = f[f.idx != 100]
    samples, _ = rec.make_samples(f, "continuous")
    assert samples.idx.iloc[0] == 19
    assert (samples.idx - samples.start_idx == 19).all()
    assert not ((samples.start_idx < 70) & (samples.idx >= 70)).any()
    assert not ((samples.start_idx < 100) & (samples.idx >= 100)).any()
    assert (samples.idx.diff().dropna() >= 2).all()
    x = np.zeros((1, 20, 6))
    x[0, :, 0] = np.arange(20) / 10
    feats = dict(zip(rec.FEATURES, rec.features(x)[0], strict=True))
    assert len(feats) == 63
    assert feats["jerk_rms_acc_x"] == pytest.approx(1.)
    assert feats["corr_acc_x_acc_y"] == 0
    assert feats["energy_acc_x"] == pytest.approx(1.235)


def test_unlabelled_future_does_not_change_features_or_predictions():
    f = session()
    old, _ = rec.make_samples(f, "continuous")
    changed, _ = rec.make_samples(f.assign(label=-1, scenario="other", driver="D3"), "continuous")
    pd.testing.assert_frame_equal(old[rec.FEATURES], changed[rec.FEATURES])
    assert len(old) == len(changed)
    model = rec.fit_model("RF", old[rec.FEATURES].to_numpy(), old.y, smoke=True)
    before = rec.thresholded(rec.decisions(model, old), 0.35, 3)
    after = rec.thresholded(rec.decisions(model, changed), 0.35, 3)
    assert before.pred.equals(after.pred)
    assert (after.y == -1).all()
    assert rec.event_streams(after) == ([], [], 0.)


@pytest.mark.parametrize("test_time", [3.9, 6.9, 11.2, 14.8])
def test_raw_filter_and_locked_prediction_ignore_future(test_time, tmp_path):
    # 0–7 s puis 7.2–15 s. Comparer les deux côtés de la coupure et les extrémités.
    us = np.arange(0, 15_000_000, 2000)
    us = us[(us < 7_000_000) | (us >= 7_200_000)]
    signal = np.column_stack([np.sin(us / (80_000 * j)) for j in range(1, 7)])

    def rebuild(raw):
        grid, _ = align(us, raw[:, :3], us, raw[:, 3:])
        grid = grid.assign(session="held", driver="D2", scenario="test", label=0)
        return rec.make_samples(grid, "continuous")[0]

    sources, _ = rec.make_samples(session("D3"), "continuous")
    model = rec.fit_model("RF", sources[rec.FEATURES].to_numpy(), sources.y, smoke=True)
    path = tmp_path / "locked.joblib"
    joblib.dump(model, path)
    original = rebuild(signal)
    signal[us > round(test_time * 1e6)] += 500
    modified = rebuild(signal)
    assert test_time in original.t.to_numpy()
    before = original[original.t <= test_time]
    after = modified[modified.t <= test_time]
    pd.testing.assert_frame_equal(before, after)
    for n in [1, 3]:
        p1 = rec.thresholded(rec.decisions(joblib.load(path), original), 0.35, n)
        p2 = rec.thresholded(rec.decisions(joblib.load(path), modified), 0.35, n)
        pd.testing.assert_frame_equal(p1[p1.t <= test_time], p2[p2.t <= test_time])


def test_segment_mode_one_decision_at_inclusive_end():
    f = session(length=13)
    f.label = [-1, 1, 1, 1, 0, 2, 2, -1, 2, 2, 2, 0, 3]
    samples, skipped = rec.make_samples(f, "segment")
    assert samples[["start_idx", "idx", "y"]].values.tolist() == [[1, 3, 1], [5, 6, 2], [8, 10, 2]]
    assert skipped[0]["idx"] == 12
    assert samples.t.tolist() == [0.3, 0.6, 1.0]


def test_streak_confirmation_does_not_backdate_or_cross_hole():
    rows = pd.DataFrame(dict(session=["a"]*7 + ["b"]*2, seg=0, idx=[19, 21, 23, 25, 31, 33, 35, 37, 39],
                             y=1, pred=1, confidence=[1., 1., 1., 0.2, 1., 1., 1., 1., 1.],
                             next_truth_only=1))
    actual = rec.thresholded(rows, 0.5, 3)
    assert actual.pred.tolist() == [0, 0, 1, 0, 0, 0, 1, 0, 0]
    _, predicted, _ = rec.event_streams(actual)
    assert [p.alert for p in predicted] == [2.3, 3.5]


def test_known_mask_splits_events_at_single_tick():
    df = pd.DataFrame(dict(session="a", seg=0, idx=[19, 21, 23, 25, 27],
                           y=[1, 1, 1, -1, 1], next_truth_only=[1, -1, 1, -1, 1], pred=1))
    truth, pred, duration = rec.event_streams(df)
    assert len(truth) == len(pred) == 3
    assert duration == pytest.approx(.7)
    assert [(e.start, e.end) for e in truth] == [(1.9, 2.2), (2.3, 2.5), (2.7, 2.9)]


def test_greedy_iou_one_to_one_with_negative_delay_and_misses():
    truth = [rec.Event("s", 0, 0, 2, 1., 5.), rec.Event("s", 0, 0, 1, 5., 8.)]
    predicted = [
        rec.Event("s", 0, 0, 2, 1., 2.5, 1.), rec.Event("s", 0, 0, 2, .6, 4.5, .6),
        rec.Event("s2", 0, 0, 1, 5., 8., 5.), rec.Event("s", 0, 1, 1, 5., 8., 5.),
        rec.Event("s", 1, 0, 1, 5., 8., 5.), rec.Event("s", 0, 0, 3, 5., 8., 5.),
    ]
    m, details, (pairs, misses, extras) = rec.detection_metrics(truth, predicted, rec.TARGETS, 1800)
    assert pairs[0][:2] == (0, 1)
    assert misses == [1] and extras == [0, 2, 3, 4, 5]
    assert m["false_alarms_per_hour"] == 10
    assert m["delay_median_s"] == m["delay_p90_s"] == -.4
    assert m["early_alerts"] == 1
    assert details[2]["recall"] is None


def test_iou_accepts_exact_cutoff_but_rejects_less():
    g = rec.Event("s", 0, 0, 1, 0., 10.)
    p = rec.Event("s", 0, 0, 1, 0., 3., 0.)
    q = rec.Event("s", 0, 0, 1, 0., 2.9, 0.)
    assert rec.match_events([g], [p])[0] == [(0, 0, .3)]
    assert not rec.match_events([g], [q])[0]


def test_missing_validation_labels_use_default_rule():
    rows = pd.DataFrame(dict(session=["a"], seg=0, idx=19, y=-1, pred=2,
                             next_truth_only=-1, confidence=0.9))
    value, count, trials = rec.choose_threshold("RF", rows, "continuous")
    assert (value, count) == (0., 1)
    assert all(r["macro_f1"] is None and r["false_alarms_per_hour"] is None for r in trials)
    assert sum(r["selected"] for r in trials) == 1


@pytest.mark.parametrize("mode, smoke", [("segment", False), ("continuous", True)])
def test_phase_lock_resume_and_data_invalidation(tmp_path, mode, smoke):
    root = tmp_path / "run"
    data = root / "data"
    data.mkdir(parents=True)
    out = root / "recognition"
    for driver in rec.DRIVERS:
        session(driver).to_parquet(data / f"{driver}.parquet", index=False)
    with pytest.raises(ValueError):
        rec.evaluate(root, mode, smoke)
    rec.train(root, mode, smoke)
    assert not (out / "predictions.parquet").exists()
    lock = json.loads((out / "lock.json").read_text())
    assert len(lock["folds"]) == (1 if smoke else 5)
    rec.evaluate(root, mode, smoke)
    pred = pd.read_parquet(out / "predictions.parquet")
    if smoke:
        assert set(pred.driver) == {"D2"}
        assert set(pred.partition) == {"validation"}
    else:
        assert set(pred.driver) == set(rec.DRIVERS)
        assert (pred.driver == "D" + pred.fold.astype(str)).all()
    assert pred.groupby(["session", "seg", "idx"]).size().eq(3).all()
    stamp = (out / "summary.json").stat().st_mtime_ns
    rec.train(root, mode, smoke)
    rec.evaluate(root, mode, smoke)
    assert (out / "summary.json").stat().st_mtime_ns == stamp
    session("D3", 160).to_parquet(data / "D3.parquet", index=False)
    with pytest.raises(ValueError):
        rec.evaluate(root, mode, smoke)
    with pytest.raises(ValueError):
        rec.train(root, mode, smoke)


def test_real_validation_replay_raw_to_locked_models():
    """Đổi tín hiệu thô sau một mốc phanh thật rồi đối chiếu tất cả quyết định đã phát."""
    root = Path(__file__).resolve().parents[1]
    out = root / "results" / "smoke" / "recognition"
    archive = root / "data" / "raw" / "data.zip"
    if not ((out / "summary.json").exists() and archive.is_file()):
        pytest.skip("Kiểm tra tích hợp cần kết quả smoke và ZIP gốc")
    assert rec.cache_valid(out / "lock.json", rec.sha(out / "protocol.json"), out)
    assert rec.cache_valid(out / "summary.json", rec.sha(out / "lock.json"), out)
    predictions = pd.read_parquet(out / "predictions.parquet")
    predictions = predictions.loc[predictions.session.str.endswith("_46684")]
    assert set(predictions.driver) == {"D2"} and set(predictions.partition) == {"validation"}
    session_id = predictions.session.iloc[0]
    with zipfile.ZipFile(archive) as z:
        channels = []
        for typ in ("acc", "gyr"):
            filename, = [p for p in z.namelist() if p.startswith("data/original_data/")
                         and p.endswith(f"/{typ}_46684_SMC.csv")]
            t, values, _ = sensor(z, filename, typ)
            channels.extend([t, values])
    tick = 4121
    raw, origin = align(*channels)
    for t, values in (channels[:2], channels[2:]):
        values[t > origin + tick * 100_000] += 100.
    changed, _ = align(*channels)
    assert not np.allclose(raw.acc_x, changed.acc_x)
    pd.testing.assert_frame_equal(raw[raw.idx <= tick], changed[changed.idx <= tick])
    features, _ = rec.make_samples(changed.assign(
        session=session_id, driver="D2", scenario="Aggressive Driving", label=-1
    ), "continuous")
    before = features.loc[features.idx <= tick]
    assert before.idx.iloc[-1] == tick
    checkpoints = json.loads((out / "fold_1.json").read_text())["models"]
    for name in rec.MODELS:
        cfg = checkpoints[name]
        model = joblib.load(out / cfg["path"])
        replay = rec.thresholded(rec.decisions(model, before), cfg["threshold"], cfg["min_streak"])
        saved = predictions.loc[(predictions.model == name) & (predictions.idx <= tick)]
        np.testing.assert_array_equal(replay.idx, saved.idx)
        np.testing.assert_array_equal(replay.pred, saved.pred)
        np.testing.assert_allclose(replay.confidence, saved.confidence, atol=1e-12, rtol=0.)
