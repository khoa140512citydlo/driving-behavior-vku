"""Bảo vệ phép gộp và dữ liệu xuất ra màn hình Thí nghiệm."""
import pytest

from src import study23 as app


@pytest.fixture
def source():
    paths = (app.WEB/"lab.json", app.th.OUT/"summary.json", app.xg.OUT/"summary.json")
    if not all(p.is_file() for p in paths):
        pytest.skip("Thiếu kết quả V2.3")
    return tuple(app.read_json(p) for p in paths)


def test_exact_export_and_replay(source):
    bundle = app.build()
    assert app.read_json(app.DEST) == bundle
    assert set(bundle) == {"version","base_run","run_id","exploratory","rows"}
    rows = bundle["rows"]
    assert [r["driver"] for r in rows] == ["All","D1","D2","D3","D4","D5"]
    for pos,r in enumerate(rows):
        for key in ("baseline","tuned","xgb"):
            assert set(r[key]) == {"support","detected","missed","false_alarms","macro_f1","precision","recall"}
        if pos:
            assert r["validation_driver"] == app.th.rc.fold_split(pos)["validation"]
            assert r["base_threshold"] <= r["accel_threshold"]
            assert r["threshold"] in app.th.et.THRESHOLDS
    lab = source[0]
    base = [r for r in lab["scores"] if r["model"] == "ET-hold" and r["driver"] != "All"]
    assert rows[0]["baseline"]["macro_f1"] == pytest.approx(sum(v["f1"] for v in base)/5)
    assert rows[0]["baseline"]["support"] == len(lab["events"])


def test_changed_lab_event_rejected(source):
    source[0]["events"].pop()
    with pytest.raises(ValueError, match="lab.json"):
        app.combine(*source)


def test_stale_model_lock_rejected(source):
    _,tuned,xgb = source
    xgb["folds"][0]["threshold"] += .05
    with pytest.raises(ValueError, match="cấu hình"):
        app.check_locks(tuned,xgb)


def test_stale_driver_or_source_rejected(source):
    lab,tuned,xgb = source
    tuned["folds"].reverse()
    with pytest.raises(ValueError, match="nguồn"):
        app.combine(lab,tuned,xgb)
    tuned["folds"].reverse()
    xgb["run_id"] = "other"
    with pytest.raises(ValueError, match="nguồn"):
        app.combine(lab,tuned,xgb)


def test_incorrect_pooled_average_rejected(source):
    _,tuned,_ = source
    tuned["candidate"]["macro_f1"] = tuned["candidate"]["pooled_macro_f1"]
    with pytest.raises(ValueError, match="Macro-F1"):
        app.combine(*source)


def test_reject_precision_with_incorrect_denominator(source):
    lab,tuned,xgb = source
    stats = xgb["candidate"]
    stats["precision"] = stats["detected"]/stats["support"]
    with pytest.raises(ValueError, match="chỉ số"):
        app.combine(lab,tuned,xgb)
