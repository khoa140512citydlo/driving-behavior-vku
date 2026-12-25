"""Kiểm tra độc lập ngưỡng ghép trên các dự đoán giữ nguyên."""
import json

import numpy as np
import pandas as pd
import pytest

from src import recognition as original
from src import verify_upgrade as check


def fixture_rows(run, model):
    # Mỗi người có một sự kiện 1 giây. Phát hiện 0,4 giây đầu, IoU = 0,4.
    return pd.DataFrame([
        dict(session=f"trip_{driver}", driver=driver, scenario="test", fold=i, seg=0,
             idx=t, start_idx=t-19, t=t/10, y=1 if t < 29 else -1,
             next_truth_only=1 if t < 29 else -1, pred=int(t < 23), model=model,
             seed=42, partition="test", run_id=run, scored=t < 29)
        for i, driver in enumerate(check.DRIVERS, start=1)
        for t in (19, 21, 23, 25, 27, 29)
    ])


@pytest.mark.parametrize("field,value", [("y", 2), ("next_truth_only", 3), ("seg", 8),
                                         ("t", 2.5), ("scored", False), ("fold", 2), ("seed", 43)])
def test_reject_changed_keys_masks_labels_and_seed(field, value):
    reference = fixture_rows("base", "RF")
    upgraded = fixture_rows("new", "ET")
    upgraded.loc[0, field] = value
    with pytest.raises(ValueError):
        check.aligned_rows(upgraded, "ET", "new", reference)


def test_check_unscored_rows_too():
    reference = fixture_rows("base", "RF")
    upgraded = fixture_rows("new", "ET")
    with pytest.raises(ValueError, match="số mốc"):
        check.aligned_rows(upgraded[upgraded.scored], "ET", "new", reference)
    with pytest.raises(ValueError, match="trùng"):
        check.aligned_rows(pd.concat([upgraded, upgraded.iloc[-1:]]), "ET", "new", reference)


@pytest.mark.parametrize("n", [1, 3, 5])
def test_exact_boundary_and_negative_delay(n):
    truth = [[1, 5, 5+n]]
    calls = [[1, 4, 14]]
    assert list(check.pair_events(truth, calls, n/10)) == [("matched", 1, 1, -.1)]


def test_highest_iou_first_and_same_class_once():
    truth = [[1, 10, 20]]
    calls = [[1, 10, 13], [1, 14, 20], [2, 16, 17]]
    pairs = list(check.pair_events(truth, calls, .3))
    assert pairs[0] == ("matched", 1, 1, .4)
    assert [p[0] for p in pairs] == ["matched", "false_alarm", "false_alarm"]


def test_excluded_tick_splits_both_event_streams():
    rows = fixture_rows("new", "ET")
    part = rows[rows.driver.eq("D1") & rows.scored].copy()
    part.loc[part.idx.eq(19), "next_truth_only"] = -1
    events = check.events_for_thresholds(part)
    assert list(events[.3].status) == ["matched", "missed", "false_alarm"]
    assert list(events[.1].status) == ["matched", "matched"]


def test_no_predictions_no_output(tmp_path):
    with pytest.raises(FileNotFoundError):
        check.verify(tmp_path / "base", tmp_path / "new")
    assert not (tmp_path / "new").exists()


def test_verify_complete_comparison_and_reject_tampering(tmp_path, monkeypatch):
    base, out = tmp_path / "base", tmp_path / "new"
    for run, models in [(base, check.BASE_MODELS), (out, check.UPGRADE_MODELS)]:
        folder = run / "recognition"
        folder.mkdir(parents=True)
        data = pd.concat([fixture_rows(run.name, name) for name in models], ignore_index=True)
        data.to_parquet(folder / "predictions.parquet", index=False)
        # Dùng bộ chấm gốc để tạo bảng, đối soát bằng thuật toán riêng.
        monkeypatch.setattr(original, "MODELS", models)
        original.build_reports(folder, data, dict(mode="continuous", run_id=run.name,
                                                dataset="fixture", smoke=False,
                                                splits={str(i): original.fold_split(i) for i in range(1, 6)}))
        hashes = {name: check.audit.digest(folder / name) for name in check.FILES}
        (folder / "summary.json").write_text(json.dumps({"files": hashes}), encoding="utf-8")
    reference = {p.name: check.audit.digest(p) for p in (base / "recognition").iterdir()}
    report = check.verify(base, out)
    sensitivity = pd.read_csv(out / "sensitivity.csv")
    assert len(sensitivity) == 72
    assert report["macro_f1_by_iou"]["ET-hold"] == {"0.1": 1., "0.3": 1., "0.5": 0.}
    pooled = sensitivity[(sensitivity.driver == "pooled") & (sensitivity.iou == .5)]
    np.testing.assert_array_equal(pooled.false_alarms, 5)
    np.testing.assert_array_equal(pooled.missed, 5)
    assert {p.name: check.audit.digest(p) for p in (base / "recognition").iterdir()} == reference
    csv = out / "recognition" / "metrics_per_class.csv"
    rows = pd.read_csv(csv)
    rows.loc[rows.unit.eq("event") & rows.label.eq(1), "tp"] += 1
    rows.to_csv(csv, index=False)
    with pytest.raises(ValueError, match="tp"):
        check.verify(base, out)
