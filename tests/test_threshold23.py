"""Bài kiểm tra riêng cho thí nghiệm ngưỡng, không ghi lại mô hình hoặc kết quả."""
import numpy as np
import pandas as pd
import pytest

from src import threshold23 as th


def test_raise_only_acceleration_causal_hold_and_reset():
    prob = np.array([[.4,.6,0,0], [.35,.65,0,0], [.7,.3,0,0], [.7,.3,0,0], [.7,.3,0,0],
                     [.4,0,.6,0], [.7,0,.3,0], [.4,0,0,.6], [.7,0,0,.3]])
    reset = np.array([True] + [False]*7 + [True])
    new = th.decode(prob, reset, .55, .65)
    assert new.tolist() == [0,1,1,1,0,2,2,3,0]
    assert th.decode(prob, reset, .55, .55).tolist() == [1,1,1,1,1,2,2,3,0]
    for i in range(1, len(prob)):
        np.testing.assert_array_equal(new[:i], th.decode(prob[:i], reset[:i], .55, .65))
    with pytest.raises(ValueError):
        th.decode(prob, reset, .55, .50)


def test_select_requires_both_floors_and_stable_tie_breaks():
    fields = ["delta_pp", "recall", "macro_f1", "false_alarms"]
    trials = [dict(zip(fields, values, strict=True)) for values in [
        (0,.5,.4,8), (5,.479,.5,1), (10,.5,.399,2), (15,.48,.4,5), (20,.48,.4,5)
    ]]
    assert th.select(trials)["delta_pp"] == 15
    trials[-1]["macro_f1"] = .41
    assert th.select(trials)["delta_pp"] == 20
    assert th.select(trials[:3])["delta_pp"] == 0


def test_unknown_labels_excluded_from_scoring():
    frame = pd.DataFrame({
        "idx":[19,21,23], "seg":[0]*3, "start_idx":[0,2,4], "t":[1.9,2.1,2.3],
        "session":["a"]*3, "driver":["D1"]*3, "scenario":["x"]*3,
        "y":[1,-1,0], "next_truth_only":[1,-1,0],
    })
    out = th.scores(frame, np.array([1,1,1]))
    assert out["detected"] == 1 and out["false_alarms"] == 1
    assert out["covered_hours"] == pytest.approx(.4/3600)
    assert out["recall"] == 1 and out["precision"] == .5


def test_do_not_open_test_data_with_changed_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(th, "OUT", tmp_path)
    th.publish(tmp_path/"protocol.json", {})
    th.publish(tmp_path/"validation.json", [])
    th.publish(tmp_path/"lock.json", {"protocol":th.rc.sha(tmp_path/"protocol.json"),
                                      "validation":"changed"})
    with pytest.raises(ValueError, match="khóa xác thực"):
        th.evaluate({})
    with pytest.raises(ValueError, match="Kết quả khác"):
        th.publish(tmp_path/"validation.json", [{"replaced":True}])
    assert th.rc.read_json(tmp_path/"validation.json") == []


@pytest.mark.skipif(not (th.OUT/"summary.json").exists(), reason="Chưa chạy thí nghiệm V2.3")
def test_all_folds_independent_replay():
    plan = th.protocol()
    assert plan == th.rc.read_json(th.OUT/"protocol.json")
    lock = th.load_lock(plan)
    report = th.rc.read_json(th.OUT/"summary.json")
    assert report["exploratory"] is True
    assert report["lock_sha256"] == th.rc.sha(th.OUT/"lock.json")
    assert report["source_scores_sha256"] == th.rc.sha(th.ET/"summary.json")
    actual = pd.read_parquet(th.ET/"predictions.parquet", filters=[("model","==","ET-hold")])
    assert len(actual) == report["decisions"] and set(actual.driver) == set(th.rc.DRIVERS)
    changed = 0
    for entry, result in zip(lock, report["folds"], strict=True):
        assert all(result[k] == v for k, v in entry.items())
        split = th.rc.fold_split(entry["fold"])
        assert split["validation"] == entry["validation_driver"] != entry["driver"] == split["test"]
        rows = actual[actual.driver == entry["driver"]].sort_values(["session","seg","idx"])
        assert rows.threshold.eq(entry["base_threshold"]).all()
        reset = th.et.boundaries(rows)
        base = entry["base_threshold"]
        for name, level in [("baseline", base), ("candidate", entry["accel_threshold"])]:
            p = rows[["p0","p1","p2","p3"]].to_numpy(copy=True)
            # Với năm ngưỡng gốc ≥ 0,50, kiểm tra độc lập bằng việc đổi tỷ lệ
            # điểm tăng tốc rồi áp dụng bộ giải mã dùng ngưỡng chung của V2.1.
            assert base >= .5
            p[:,1] *= base / level
            pred = th.et.decode(p, reset, base, True)
            if name == "baseline":
                np.testing.assert_array_equal(pred, rows.pred)
            else:
                changed += int((pred != rows.pred.to_numpy()).sum())
            truth, found, seconds = th.rc.event_streams(rows.assign(pred=pred))
            stats, by_class, _ = th.rc.detection_metrics(truth, found, th.rc.TARGETS, seconds)
            assert by_class[0] == result[name]["acceleration"]
            for key in th.METRICS:
                assert stats[key] == pytest.approx(result[name][key])
    assert changed == report["changed_decisions"]
    for name in ("baseline", "candidate"):
        t = report[name]
        assert t["macro_f1"] == pytest.approx(np.mean([f[name]["macro_f1"] for f in report["folds"]]))
        assert t["precision"] == pytest.approx(t["detected"]/(t["detected"]+t["false_alarms"]))
        assert t["recall"] == pytest.approx(t["detected"]/t["support"])
        for key in ("support","detected","missed","false_alarms"):
            assert t[key] == sum(f[name][key] for f in report["folds"])
