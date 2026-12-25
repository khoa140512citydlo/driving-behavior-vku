"""Đối chiếu bản trình bày độc lập với phiên đã xuất và bảng chấm gốc."""
import csv

import pytest

from src import story24 as app


@pytest.fixture(scope="module")
def story():
    return app.read(app.OUT)


@pytest.fixture(scope="module")
def trip():
    return app.read(app.WEB / f"{app.SESSION}.json")


def test_exact_export(story):
    assert app.encode(app.build()) == app.OUT.read_bytes()
    assert story["driver"] == "D1"
    assert story["session"] == "20240730_Aggressive_ami_db_2_46680"
    assert [story[k] for k in ("trips", "drivers", "annotated", "events")] == [80, 5, 12, 226]
    assert story["hours"] == pytest.approx(13.180556)
    assert [c["kind"] for c in story["clips"]] == ["accel", "brake", "turn", "miss"]


@pytest.mark.parametrize("pos,bounds,tick,truth,rf", [
    (0, (9331, 9397), 9391, 1, 1),
    (1, (2459, 2475), 2467, 2, 2),
    (2, (6047, 6101), 6081, 3, 3),
    (3, (4467, 4493), 4473, 1, 0),
])
def test_every_filtered_sample_and_decision(story, trip, pos, bounds, tick, truth, rf):
    c = story["clips"][pos]
    assert (c["start"], c["end"]) == bounds
    assert c["tick"] == tick
    assert c["truth"][tick - c["first"]] == truth
    assert c["rf"][tick - c["first"]] == rf
    assert c["first"] <= bounds[0] - 50
    stop = c["first"] + len(c["truth"])
    assert stop >= bounds[1] + 20
    i = trip["idx"].index(c["first"])
    window = slice(i, i + len(c["truth"]))
    assert trip["idx"][window] == list(range(c["first"], stop))
    assert c["truth"] == trip["label"][window]
    assert -1 in c["rf"] and c["rf"] == trip["pred"]["RF"][window]
    for k, axis in enumerate(("x", "y", "z", "gx", "gy", "gz")):
        assert c[axis] == pytest.approx(trip["signals"][k][window], abs=5.01e-7)


def test_origin_target_and_absolute_error(story, trip):
    brake = story["clips"][1]
    pred = trip["forecast"]["LSTM-6:42:10"][trip["idx"].index(2467)]
    obs = trip["signals"][0][trip["idx"].index(2477)]
    assert story["prediction"] == round(pred, 6)
    assert brake["x"][2477 - brake["first"]] == round(obs, 6)
    assert round(abs(pred - obs), 3) == 1.776


def test_ranking_and_event_denominators(story):
    with (app.ROOT / "results/qmv1/forecast/summary.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["scope"] == "macro" and r["h"] == "10"]
    gru = app.read(app.ROOT / "results/v23/gru/summary.json")
    ref, = [r for r in gru["results"] if r["scope"] == "macro" and r["h"] == 10]
    values = {r["model"]: round(float(r["rmse"]), 6) for r in rows}
    values["GRU-6"] = round(ref["rmse"], 6)
    assert len(values) == 6
    assert [dict(model=k, rmse=v) for k, v in sorted(values.items(), key=lambda x: x[1])] == story["ranking"]
    assert {int(r["n"]) for r in rows} == {story["n"]} == {ref["n"]} == {469780}
    lab = app.read(app.WEB / "lab.json")
    by_fold = [r for r in lab["scores"] if r["driver"] != "All" and r["model"] == "ET-hold"]
    assert sum(r["detected"] for r in by_fold) == story["detected"] == 119
    assert sum(r["detected"] + r["false_alarms"] for r in by_fold) == story["alarms"] == 416
    assert story["allCoverage"] == .891043
    assert story["brakeCoverage"] == .471048


def test_reject_gap_and_missing_seed(trip):
    broken = dict(trip, idx=trip["idx"].copy())
    broken["idx"].remove(2466)
    with pytest.raises(ValueError, match="mốc bị mất"):
        app.clip(broken, app.read(app.WEB / "lab.json")["events"], app.SCENES[1])
    gru = app.read(app.WEB / "v23/gru/index.json")
    gru["forecast"] = [row for row in gru["forecast"] if row["seed"] != 44]
    with pytest.raises(ValueError, match="seed"):
        app.ranking(app.read(app.WEB / "index.json"), gru, app.read(app.ROOT / "results/v23/gru/summary.json"))
