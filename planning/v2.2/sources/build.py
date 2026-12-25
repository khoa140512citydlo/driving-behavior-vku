"""Build an offline, read-only teaching example from the two published local runs."""
import base64
import csv
import json
import math
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESULTS = ROOT / "results"
WEB = ROOT / "website"
SESSION = "20240730_Aggressive_ami_db_2_46680"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def rows(path):
    return list(csv.DictReader(read(RESULTS / path).splitlines()))


def one(items, **fields):
    matches = [r for r in items if all(r[k] == str(v) for k, v in fields.items())]
    if len(matches) != 1:
        raise ValueError((fields, len(matches)))
    return matches[0]


def extract():
    public = WEB / "public/data"
    session = json.loads(read(public / (SESSION + ".json")))
    index = json.loads(read(public / "index.json"))
    assert index["run_id"] == session["run_id"] == "qmv1" and not index["smoke"]
    assert session["session"] == SESSION
    audit = rows("qmv1/audit/coverage_by_driver.csv")
    assert len(audit) == 5 and sum(int(r["sessions"]) for r in audit) == len(index["sessions"]) == 80
    assert sum(int(r["sessions_with_labels"]) for r in audit) == 12
    assert all(s["scenario"] == "Aggressive Driving" for s in index["sessions"] if s["annotated"])
    assert sum(int(r["valid_ticks"]) for r in audit) == 474500
    assert math.isclose(sum(float(r["scored_minutes"]) for r in audit), 133.665)
    i = session["idx"].index(2467)
    assert session["label"][i] == 2 and session["label"][i+10] == 0
    assert int(one(audit,driver="D2")["origins_10_steps"]) == 193519
    x = session["signals"][0][i-49:i+11]
    assert session["idx"][i-49:i+11] == list(range(2418, 2478)) and all(map(math.isfinite, x))
    yhat = session["forecast"]["LSTM-6:42:10"][i]
    pred, = pq.read_table(RESULTS / "qmv1/forecast/predictions.parquet",
                         columns=["y", "pred", "target_idx", "partition"],
                         filters=[("session", "=", SESSION), ("idx", "=", 2467), ("h", "=", 10),
                                  ("model", "=", "LSTM-6"), ("seed", "=", 42)]).to_pylist()
    assert pred["partition"] == "test" and pred["target_idx"] == 2477
    assert abs(pred["y"] - x[-1]) < 5.1e-8 and abs(pred["pred"] - yhat) < 5.1e-8
    assert round(abs(x[-1]-yhat), 6) == 1.775821
    summary = rows("qmv1/forecast/summary.csv")
    rmse = {}
    for scope in ("macro", "pooled"):
        rmse[scope] = []
        for model in ("LSTM-6", "AR", "Persistence"):
            r = one(summary, scope=scope, driver="ALL", h=10, model=model)
            assert int(r["n"]) == 469780 and int(r["drivers"]) == 5
            assert int(r["seeds"]) == (3 if model == "LSTM-6" else 1)
            rmse[scope].append(float(r["rmse"]))
    assert rmse["macro"][0] < rmse["macro"][1] and rmse["pooled"][0] > rmse["pooled"][1]
    bars, intervals = [], []
    for model in ("RF", "ET", "ET-hold"):
        run = "qmv1" if model == "RF" else "qm21"
        events = [r for r in rows(run+"/recognition/events.csv") if r["model"] == model]
        metrics = [r for r in rows(run+"/recognition/metrics.csv")
                   if r["model"] == model and r["unit"] == "event" and r["partition"] == "test"]
        pooled = one(metrics, driver="pooled", run_id=run)
        per_driver = [float(one(metrics, driver=f"D{j}")["macro_f1"]) for j in range(1, 6)]
        tp, fp, fn = [sum(r["status"] == s for r in events)
                      for s in ("matched", "false_alarm", "missed")]
        assert tp + fn == 226 and float(pooled["false_alarms"]) == fp
        assert tp == float(pooled["detected"]) and math.isclose(float(pooled["covered_hours"]), 2.22775)
        assert math.isclose(fp / 2.22775, float(pooled["false_alarms_per_hour"]))
        bars.append(dict(model=model, f=mean(per_driver), tp=tp, fp=fp, fn=fn, rate=fp/2.22775))
        if model == "ET":
            continue
        ref = one(events, session=SESSION, start_s=150.4, y=2.0)
        issued = one(events, session=SESSION, pred_start_s=151.3, pred=2.0)
        a, b, c, d = map(float, (ref["start_s"], ref["end_s"], issued["pred_start_s"], issued["pred_end_s"]))
        overlap = max(0, min(b, d) - max(a, c))
        union = b-a + d-c - overlap
        iou = overlap / union
        assert b == 153.2
        if model == "RF":
            assert ref["status"] == "missed" and issued["status"] == "false_alarm" and iou < .3
            intervals.append([a, b, 1])
        else:
            assert issued == ref and ref["status"] == "matched" and math.isclose(iou, float(ref["iou"]))
        intervals.append([c, d, iou])
    assert [r["tp"] for r in bars] == [45, 103, 119] and [r["fp"] for r in bars] == [169, 456, 297]
    all_ticks = one(rows("qm21/bands/coverage.csv"), scope="pooled", h=10)
    labels = rows("qm21/bands/by_label.csv")
    brake = one(labels, scope="pooled", label=2, h=10)
    coverage = [[int(r["hits"]), int(r["n"])] for r in [all_ticks, brake]]
    assert coverage == [[418594, 469780], [1627, 3454]]
    return dict(x=x, forecast=yhat, rmse=rmse, bars=bars, intervals=intervals, coverage=coverage)


def main():
    data = extract()
    terms = json.loads(read(HERE / "terms.vi.json"))
    ids = {term["id"] for term in terms}
    needed = "axis hz label window iou rf et-hold precision recall macro-f1 false-hour rmse mae ar lstm persistence horizon pooled coverage seed accuracy".split()
    assert ids.issuperset(needed) and len(ids) == len(terms)
    assert all(all(t[key].strip() for key in ("id", "group", "name", "meaning", "how", "example", "caution")) for t in terms)
    font = WEB / "node_modules/@fontsource-variable/manrope"
    css = read(font / "index.css").split("/* manrope-vietnamese-")[-1]
    css = "/* manrope-vietnamese-" + css
    for name in ("vietnamese", "latin-ext", "latin"):
        src = "files/manrope-" + name + "-wght-normal.woff2"
        css = css.replace("./"+src, "data:font/woff2;base64," + base64.b64encode((font/src).read_bytes()).decode())
    assert "url(./" not in css
    doc = read(HERE / "book.template.html")
    for token, value in {
        "FONT": css, "LICENSE": read(font/"LICENSE").replace("--", "—"),
        "MARK": read(WEB / "src/mark.svg"),
        "STYLE": read(HERE/"book.css"), "CODE": read(HERE/"book.js"),
        "INPUT": json.dumps(dict(**data, terms=terms), ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    }.items():
        assert doc.count("@@"+token+"@@") == 1
        doc = doc.replace("@@"+token+"@@", value)
    out = HERE.parent / "LUYEN_TRINH_BAY.html"
    out.write_text(doc, encoding="utf-8", newline="\n")
    print(f"{out.name} | {len(terms)} terms | 5 scenes | OK")


if __name__ == "__main__":
    main()
