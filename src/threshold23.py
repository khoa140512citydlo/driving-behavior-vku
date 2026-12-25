"""Thăm dò ngưỡng riêng cho tăng tốc. Không học lại cây hoặc thay đổi V2.1."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from . import et21 as et
from . import recognition as rc

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/qmv1"
ET = ROOT / "results/qm21/recognition"
OUT = ROOT / "results/v23/thresholds"
FOLDS = range(1, 6)
RAISE = (0, 5, 10, 15, 20)  # điểm phần trăm điểm lớp
RECALL_FLOOR = .02
EPS = 1e-12
MODEL = "ET-hold"
METRICS = ("support", "detected", "missed", "false_alarms", "covered_hours",
           "macro_f1", "false_alarms_per_hour", "delay_median_s")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def publish(path, data):
    """Từ chối ghi đè thí nghiệm đã công bố. Chạy lại phải ra cùng kết quả."""
    payload = (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        require(path.read_bytes() == payload, f"Kết quả khác bản đã ghi tại {path.name}")
        return
    with path.open("xb") as file:
        file.write(payload)


def decode(prob, reset, base, accel):
    """ET-hold nhân quả, chỉ điều chỉnh ngưỡng khởi phát và giữ của lớp 1."""
    require(prob.shape == (len(reset), 4) and np.isfinite(prob).all(),
            "Điểm lớp không hợp lệ")
    require(0 < base <= accel <= 1, "Ngưỡng không hợp lệ")
    if base == accel:
        return et.decode(prob, reset, base, True)
    levels = np.array([0., accel, base, base])
    strongest = np.argmax(prob[:, 1:], axis=1) + 1
    result = np.zeros(len(reset), dtype=np.int8)
    state = weak = 0
    for i, label in enumerate(strongest):
        if reset[i]:
            state = weak = 0
        if prob[i, label] >= levels[label]:
            state, weak = label, 0
        elif state:
            weak = 0 if prob[i, state] >= levels[state] / 2 else weak + 1
            if weak > 2:
                state = weak = 0
        result[i] = state
    return result


def scores(rows, pred):
    """Nhãn chỉ dùng sau khi tính xong quyết định cho mọi mốc."""
    truth, found, seconds = rc.event_streams(rows[list(rc.META)].assign(pred=pred))
    stats, classes, _ = rc.detection_metrics(truth, found, rc.TARGETS, seconds)
    hits = stats["detected"]
    require(stats["support"] and seconds > 0, "Thiếu sự kiện được chấm")
    return dict(**stats, recall=hits / stats["support"],
                precision=rc.ratio(hits, hits + stats["false_alarms"]),
                acceleration=classes[0], pooled_macro_f1=stats["macro_f1"])


def select(trials):
    original = trials[0]
    require(original["delta_pp"] == 0, "Thiếu ngưỡng đối chứng")
    valid = [t for t in trials if
             t["recall"] + RECALL_FLOOR + EPS >= original["recall"] and
             t["macro_f1"] + EPS >= original["macro_f1"]]
    return min(valid, key=lambda t: (t["false_alarms"], -t["macro_f1"], t["delta_pp"]))


def compare(stats, reference, where):
    for key in METRICS:
        require(math.isclose(stats[key], reference[key], abs_tol=EPS, rel_tol=EPS),
                f"ET-hold lệch {key} trên {where}")


def protocol():
    plan = rc.read_json(ET / "plan.json")
    require(plan["base"] == BASE.name and plan["run_id"] == "qm21" and
            plan["mode"] == "continuous" and not plan["smoke"], "Sai thí nghiệm nguồn")
    require(plan["splits"] == {str(i): rc.fold_split(i) for i in FOLDS}, "Sai bảng chia")
    require(et.checked(ET / "lock.json", ET, rc.sha(ET / "plan.json")),
            "Thiếu khóa ET-hold")
    require(plan["features"] == et.FEATURES and plan["sklearn"] == sklearn.__version__
            and plan["software"] == rc.sha(Path(et.__file__))
            and plan["base_hash"] == rc.sha(BASE / "freeze.json")
            and plan["protocol"] == rc.sha(ROOT / "PROTOCOL_21.md"), "Thay đổi mã hoặc dữ liệu")
    manifest = rc.read_json(BASE / "freeze.json")["manifest"]
    for name in ("audit/verified.json", "audit/sessions.csv", "audit/split.csv"):
        require(rc.sha(BASE / name) == manifest["inputs"][name], f"Tệp gốc đã thay đổi {name}")
    require(rc.sha(Path(rc.__file__)) == manifest["source"]["src\\recognition.py"],
            "Thay đổi cách chấm")
    return dict(base_run=BASE.name, run_id=plan["run_id"], version="2.3", exploratory=True,
                source_lock=rc.sha(ET / "lock.json"), script=rc.sha(Path(__file__)),
                model=MODEL, folds=plan["splits"], iou_min=rc.MIN_IOU,
                accel_delta_pp=list(RAISE), exit_ratio=.5, grace_steps=2,
                max_recall_drop=RECALL_FLOOR, min_macro_f1_change=0,
                priority=["min false_alarms", "max macro_f1", "min delta_pp"])


def validation_rows(driver, inventory, hashes):
    sessions = inventory.loc[(inventory.driver == driver) & (inventory.known_rows > 0), "session"]
    parts = []
    for session in sessions:
        source = BASE / "data" / f"{session}.parquet"
        require(rc.sha(source) == hashes[session], "Phiên xác thực đã thay đổi")
        frame = pd.read_parquet(source)
        require(frame.session.eq(session).all() and frame.driver.eq(driver).all(),
                "Sai phiên hoặc người xác thực")
        parts.append(et.extract(frame))
    return pd.concat(parts, ignore_index=True)


def validate(plan):
    inv = pd.read_csv(BASE / "audit/sessions.csv").dropna(subset=["driver"])
    hashes = rc.read_json(BASE / "audit/verified.json")["sessions"]
    require(not inv.session.duplicated().any() and set(inv.session) == set(hashes), "Sai danh mục")
    choices, grid = [], []
    for fold in FOLDS:
        record = rc.read_json(ET / f"fold_{fold}.json")
        split = plan["folds"][str(fold)]
        require(record["split"] == split, "Sai phân hoạch mô hình")
        rows = validation_rows(split["validation"], inv, hashes)
        model = joblib.load(ET / f"fold_{fold}.joblib")
        model.n_jobs = 1
        prob = et.predict(model, rows[et.FEATURES])
        reset = et.boundaries(rows)
        base = record["thresholds"][MODEL]
        expected, = [t for t in record["trials"] if t["selected"] and t["model"] == MODEL]
        require(base == expected["threshold"], "Sai ngưỡng V2.1")
        trials = []
        for delta in RAISE:
            threshold = round(base + delta / 100, 2)
            stats = scores(rows, decode(prob, reset, base, threshold))
            trials.append(dict(fold=fold, validation_driver=split["validation"],
                               delta_pp=delta, accel_threshold=threshold, **stats))
        compare(trials[0], expected, f"xác thực lượt {fold}")
        choice = select(trials)
        grid.extend(trials)
        choices.append(dict(fold=fold, driver=split["test"], validation_driver=split["validation"],
                            base_threshold=base, accel_threshold=choice["accel_threshold"]))
    publish(OUT / "validation.json", grid)
    publish(OUT / "lock.json", dict(protocol=rc.sha(OUT / "protocol.json"),
                                     validation=rc.sha(OUT / "validation.json"), folds=choices))
    print("Đã khóa năm lượt và đối soát 25 cấu hình xác thực.")


def load_lock(plan):
    frozen = rc.read_json(OUT / "lock.json")
    require(frozen["protocol"] == rc.sha(OUT / "protocol.json") and
            frozen["validation"] == rc.sha(OUT / "validation.json"), "Sai khóa xác thực")
    require([f["fold"] for f in frozen["folds"]] == list(FOLDS), "Thiếu lượt")
    grid = rc.read_json(OUT / "validation.json")
    for f in frozen["folds"]:
        split = plan["folds"][str(f["fold"])]
        trials = [v for v in grid if v["fold"] == f["fold"]]
        require(f["driver"] == split["test"] and f["validation_driver"] == split["validation"]
                and [v["delta_pp"] for v in trials] == list(RAISE)
                and all(v["validation_driver"] == split["validation"] for v in trials)
                and f["base_threshold"] == trials[0]["accel_threshold"]
                and f["accel_threshold"] == select(trials)["accel_threshold"], "Sai quyết định khóa")
    return frozen["folds"]


def evaluate(plan):
    choices = load_lock(plan)
    # Không đọc dự đoán kiểm thử hoặc điểm kiểm thử trước khi kiểm tra khóa.
    require(et.checked(ET / "summary.json", ET, plan["source_lock"]), "Thiếu kết quả gốc")
    data = pd.read_parquet(ET / "predictions.parquet", filters=[("model", "==", MODEL)])
    require(data.run_id.eq(plan["run_id"]).all() and data.partition.eq("test").all()
            and set(data.fold) == set(FOLDS) and not data.duplicated(["session", "seg", "idx"]).any(),
            "Sai tập mốc kiểm thử")
    old = pd.read_csv(ET / "metrics.csv")
    reference = old[(old.model == MODEL) & (old.unit == "event")].set_index("driver")
    output, decisions = [], []
    for f in choices:
        rows = data[data.fold == f["fold"]].sort_values(["session", "seg", "idx"]).copy()
        require(rows.driver.eq(f["driver"]).all() and rows.threshold.eq(f["base_threshold"]).all(),
                "Sai người kiểm thử hoặc ngưỡng gốc")
        prob = rows[["p0","p1","p2","p3"]].to_numpy()
        reset = et.boundaries(rows)
        base = f["base_threshold"]
        original = decode(prob, reset, base, base)
        require(np.array_equal(original, rows.pred.to_numpy()), "Lệch quyết định gốc")
        new = decode(prob, reset, base, f["accel_threshold"])
        baseline = scores(rows, original)
        compare(baseline, reference.loc[f["driver"]], f"kiểm thử {f['driver']}")
        output.append(dict(**f, baseline=baseline, candidate=scores(rows, new)))
        decisions.append(rows[list(rc.META)].assign(baseline=original, candidate=new))
    all_rows = pd.concat(decisions, ignore_index=True)
    aggregate = {}
    for name in ("baseline", "candidate"):
        overall = scores(all_rows, all_rows[name].to_numpy())
        if name == "baseline":
            compare(overall, reference.loc["pooled"], "kiểm thử gộp")
        for key in ("support","detected","missed","false_alarms"):
            require(overall[key] == sum(row[name][key] for row in output), "Lệch khi gộp")
        overall["macro_f1"] = sum(row[name]["macro_f1"] for row in output) / len(output)
        aggregate[name] = overall
    result = dict(version=plan["version"], run_id=plan["run_id"], base_run=plan["base_run"],
                  exploratory=True, lock_sha256=rc.sha(OUT / "lock.json"),
                  source_scores_sha256=rc.sha(ET / "summary.json"), folds=output,
                  decisions=len(all_rows), changed_decisions=int((all_rows.baseline != all_rows.candidate).sum()),
                  **aggregate)
    publish(OUT / "summary.json", result)
    for name, stats in aggregate.items():
        print(name, "Macro-F1", round(stats["macro_f1"], 4), "đúng", stats["detected"],
              "báo nhầm", stats["false_alarms"], "bỏ sót", stats["missed"])


def run(phase):
    plan = protocol()
    OUT.mkdir(exist_ok=True, parents=True)
    publish(OUT / "protocol.json", plan)
    if phase != "test":
        validate(plan)
    if phase != "validate":
        evaluate(plan)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["validate", "test", "all"], default="all")
    run(parser.parse_args().phase)
