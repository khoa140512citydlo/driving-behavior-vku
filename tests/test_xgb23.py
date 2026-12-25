"""Đối soát XGB-hold theo cấu hình đã khóa và theo dữ liệu đã xuất."""
import numpy as np
import pandas as pd
import pytest

from src import xgb23 as xg

real = pytest.mark.skipif(not (xg.OUT / "summary.json").exists(),
                          reason="Chưa chạy thí nghiệm XGB-hold")


def test_partition_without_unknown_labels_for_training():
    data = pd.DataFrame({"driver": np.repeat(xg.rc.DRIVERS, 3), "y": [-1, 0, 1] * 5})
    split = xg.rc.fold_split(1)
    fitting, val = xg.partition(data, split)
    assert len(fitting) == 6 and fitting.y.ge(0).all()
    assert val.driver.eq("D2").all() and list(val.y) == [-1, 0, 1]
    assert "D1" not in set(fitting.driver) | set(val.driver)
    with pytest.raises(ValueError):
        xg.partition(data, {**split, "validation":"D1"})


def test_order_uses_f1_then_alarms_then_threshold():
    trials = [dict(macro_f1=f, false_alarms=a, threshold=t) for f, a, t in
              [(0.3, 7, 0.35), (0.4, 9, 0.50), (0.4, 8, 0.40), (0.4, 8, 0.45)]]
    assert xg.best(trials)["threshold"] == .45
    assert not set(xg.et.FEATURES).intersection(xg.rc.META)
    assert len(set(xg.et.FEATURES)) == 117


@real
def test_xgb_all_locks_and_holdout_protocol():
    plan = xg.rc.read_json(xg.OUT / "protocol.json")
    records = xg.check_lock(plan)
    opened = xg.rc.read_json(xg.OUT / "opened.json")
    summary = xg.rc.read_json(xg.OUT / "summary.json")
    assert summary["model"] == "XGB-hold" and summary["exploratory"]
    assert summary["lock_sha256"] == opened["lock_sha256"] == xg.rc.sha(xg.OUT / "lock.json")
    assert xg.rc.sha(xg.OUT / "predictions.parquet") == summary["predictions_sha256"]
    assert plan["params"]["device"] == "cpu"
    assert plan["feature_names"] == xg.et.FEATURES
    trials = pd.DataFrame(xg.rc.read_json(xg.OUT / "validation.json"))
    assert len(trials) == 50
    for record in records:
        split = xg.rc.fold_split(record["fold"])
        assert set(record["train_drivers"]) == set(split["train"])
        assert record["driver"] == split["test"]
        assert record["validation_driver"] == split["validation"]
        rows = trials.loc[trials.fold == record["fold"]]
        assert rows.validation_driver.eq(split["validation"]).all()
        assert list(rows.threshold) == list(xg.et.THRESHOLDS)
        winner = rows.sort_values(["macro_f1","false_alarms","threshold"],
                                  ascending=[False,True,False]).iloc[0]
        assert winner.threshold == record["threshold"]


@real
def test_xgb_event_score_recomputed_over_same_decisions():
    summary = xg.rc.read_json(xg.OUT / "summary.json")
    df = pd.read_parquet(xg.OUT / "predictions.parquet")
    src = pd.read_parquet(xg.th.ET / "predictions.parquet", filters=[("model","==","ET-hold")])
    keys = ["session","seg","idx"]
    assert df.model.eq("XGB-hold").all() and not df.duplicated(keys).any()
    assert len(df) == summary["decisions"] == len(src)
    index = [*xg.rc.META, "baseline"]
    pd.testing.assert_frame_equal(df[index].sort_values(keys, ignore_index=True),
                                  src.rename(columns={"pred":"baseline"})[index].sort_values(keys, ignore_index=True))
    for fold in summary["folds"]:
        rows = df[df.driver == fold["driver"]]
        assert rows.fold.eq(fold["fold"]).all()
        p = rows[["p0","p1","p2","p3"]].to_numpy()
        np.testing.assert_allclose(p.sum(axis=1), 1, atol=2e-7)
        pred = xg.et.decode(p, xg.et.boundaries(rows), fold["threshold"], True)
        np.testing.assert_array_equal(pred, rows.pred.to_numpy())
        truth, found, seconds = xg.rc.event_streams(rows)
        stats, classes, _ = xg.rc.detection_metrics(truth, found, xg.rc.TARGETS, seconds)
        assert classes[0] == fold["candidate"]["acceleration"]
        for key in xg.th.METRICS:
            assert stats[key] == pytest.approx(fold["candidate"][key])
    for name in ("baseline","candidate"):
        totals = summary[name]
        for key in ("support","detected","missed","false_alarms"):
            assert totals[key] == sum(v[name][key] for v in summary["folds"])
        assert totals["macro_f1"] == pytest.approx(np.mean([v[name]["macro_f1"] for v in summary["folds"]]))


@real
@pytest.mark.skipif(not (xg.DEPS/"xgboost").exists(), reason="Cần thư viện XGBoost cục bộ")
def test_locked_checkpoint_never_sees_future_or_truth():
    name = "20240730_Aggressive_ami_db_2_46680"
    rows = pd.read_parquet(xg.th.BASE / "data" / f"{name}.parquet").iloc[:400].copy()
    model = xg.load_model(xg.OUT / "fold_1.ubj")
    original = xg.et.extract(rows)
    before = original.idx <= 170
    pred = xg.et.predict(model, original[xg.et.FEATURES])
    stored = pd.read_parquet(xg.OUT / "predictions.parquet",
                             filters=[("session","==",name), ("idx","<=",170)])
    np.testing.assert_array_equal(pred[before], stored[["p0","p1","p2","p3"]].to_numpy())
    rows.loc[rows.idx > 170, list(xg.rc.CHANNELS)] = 0
    altered = xg.et.extract(rows.assign(label=-1))
    changed = xg.et.predict(model, altered[xg.et.FEATURES])
    np.testing.assert_array_equal(pred[before], changed[before])
