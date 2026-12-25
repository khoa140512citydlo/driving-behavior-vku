"""Xuất đối chiếu V2.3 sau khi xác minh lại khóa, mốc và điểm sự kiện."""
from pathlib import Path
from math import isclose

import numpy as np
import pandas as pd

from . import threshold23 as th
from . import xgb23 as xg
from .recognition import DRIVERS, META, read_json, sha
from .threshold23 import require

WEB = th.ROOT / "website/public/data"
DEST = WEB / "v23/study.json"
CONTEXT = dict(version="2.3", base_run="qmv1", run_id="qm21", exploratory=True)
COUNTS = ("support", "detected", "missed", "false_alarms")
FIELDS = (*COUNTS, "macro_f1", "precision", "recall")


def check_locks(tuned, xgb):
    plan = th.protocol()
    xplan = read_json(xg.OUT / "protocol.json")
    require(xplan["script"] == sha(Path(xg.__file__)) and xplan["scorer"] == plan["script"]
            and xplan["source_lock"] == plan["source_lock"] and xplan["splits"] == plan["folds"]
            and xplan["params"] == xg.PARAMS and xplan["feature_names"] == th.et.FEATURES
            and xgb["model"] == xplan["model"] == xg.MODEL
            and plan == read_json(th.OUT / "protocol.json"), "Sai cấu hình nguồn")
    for folder, result, locked in [(th.OUT,tuned,th.load_lock(plan)), (xg.OUT,xgb,xg.check_lock(xplan))]:
        require(result["lock_sha256"] == sha(folder / "lock.json"), "Sai mã băm khóa")
        for selected, fold in zip(locked, result["folds"], strict=True):
            require(all(fold[k] == v for k,v in selected.items()), "Khác cấu hình đã chọn")
    require(read_json(xg.OUT / "opened.json")["lock_sha256"] == xgb["lock_sha256"]
            and sha(xg.OUT / "predictions.parquet") == xgb["predictions_sha256"]
            and tuned["source_scores_sha256"] == sha(th.ET / "summary.json")
            and th.et.checked(th.ET / "summary.json", th.ET, plan["source_lock"]),
            "Sai bảng dự đoán nguồn")


def replay(tuned, xgb):
    old = pd.read_parquet(th.ET / "predictions.parquet", filters=[("model","==",th.MODEL)])
    new = pd.read_parquet(xg.OUT / "predictions.parquet")
    keys = ["session","seg","idx"]
    require(len(new) == len(old) == tuned["decisions"] == xgb["decisions"]
            and new.model.eq(xg.MODEL).all() and new.partition.eq("test").all()
            and not new.duplicated(keys).any(), "Sai số mốc dự đoán")
    for a, b in zip(tuned["folds"], xgb["folds"], strict=True):
        d = a["driver"]
        src = old[old.driver == d].sort_values(keys).reset_index(drop=True)
        dst = new[new.driver == d].sort_values(keys).reset_index(drop=True)
        cols = [*META,"fold"]
        require(src[cols].equals(dst[cols]) and src.pred.equals(dst.baseline)
                and src.threshold.eq(a["base_threshold"]).all()
                and dst.threshold.eq(b["threshold"]).all(), "Không cùng tập chấm")
        reset = th.et.boundaries(src)
        probs = ["p0","p1","p2","p3"]
        changed = th.decode(src[probs].to_numpy(), reset, a["base_threshold"], a["accel_threshold"])
        boosted = th.et.decode(dst[probs].to_numpy(), reset, b["threshold"], True)
        require(np.array_equal(boosted, dst.pred.to_numpy()), "Quyết định XGB-hold khác bản lưu")
        for pred, saved in [(src.pred, a["baseline"]), (changed,a["candidate"]), (boosted,b["candidate"])]:
            computed = th.scores(src, pred)
            require(all(computed[k] == saved[k] for k in FIELDS), f"Điểm đã thay đổi trên {d}")


def stats(x):
    require(all(type(x[k]) is int and x[k] >= 0 for k in COUNTS)
            and x["support"] == x["detected"] + x["missed"] and x["support"] > 0
            and x["detected"] + x["false_alarms"] > 0 and 0 <= x["macro_f1"] <= 1
            and isclose(x["precision"], x["detected"]/(x["detected"] + x["false_alarms"]))
            and isclose(x["recall"], x["detected"]/x["support"]), "Sai chỉ số sự kiện")
    return {k:x[k] for k in FIELDS}


def combine(lab, tuned, xgb):
    for obj in (tuned,xgb):
        require(all(obj[k] == v for k,v in CONTEXT.items()) and obj["exploratory"] is True
                and [r["driver"] for r in obj["folds"]] == list(DRIVERS), "Sai nguồn thí nghiệm")
    require(lab["run_id"] == CONTEXT["run_id"] and lab["base_run"] == CONTEXT["base_run"],
            "Sai lần chạy thí nghiệm")
    rows = []
    for driver, a, b in zip(("All", *DRIVERS), (tuned,*tuned["folds"]), (xgb,*xgb["folds"]), strict=True):
        ref, = [s for s in lab["scores"] if s["model"] == th.MODEL and s["driver"] == driver]
        events = [e for e in lab["events"] if driver == "All" or e["driver"] == driver]
        base = a["baseline"]
        require(base == b["baseline"] and base["support"] == len(events)
                and base["detected"] == sum(e["matches"][th.MODEL] is not None for e in events)
                and all(base[k] == ref[k] for k in COUNTS[1:])
                and isclose(base["pooled_macro_f1"], ref["f1"]), "Đối chứng khác lab.json")
        row = dict(driver=driver, baseline=stats(base), tuned=stats(a["candidate"]), xgb=stats(b["candidate"]))
        require(row["baseline"]["support"] == row["tuned"]["support"] == row["xgb"]["support"],
                "Số sự kiện khác nhau")
        if driver != "All":
            require(a["validation_driver"] == b["validation_driver"] != driver, "Sai người xác thực")
            row.update(validation_driver=a["validation_driver"], base_threshold=a["base_threshold"],
                       accel_threshold=a["accel_threshold"], threshold=b["threshold"])
        rows.append(row)
    for name in ("baseline","tuned","xgb"):
        total = rows[0][name]
        require(all(total[k] == sum(r[name][k] for r in rows[1:]) for k in COUNTS)
                and isclose(total["macro_f1"], sum(r[name]["macro_f1"] for r in rows[1:]) / len(DRIVERS)),
                "Sai tổng theo người hoặc Macro-F1")
    return dict(**CONTEXT, rows=rows)


def build():
    audit = read_json(th.ET.parent / "web_check.json")
    require(audit["status"] == "passed" and audit["sha256"] == sha(WEB/"lab.json")
            and audit["index_sha256"] == sha(WEB/"index.json"), "Sai dữ liệu web")
    tuned = read_json(th.OUT / "summary.json")
    xgb = read_json(xg.OUT / "summary.json")
    check_locks(tuned,xgb)
    result = combine(read_json(WEB/"lab.json"), tuned,xgb)
    replay(tuned,xgb)
    return result


if __name__ == "__main__":
    data = build()
    DEST.parent.mkdir(parents=True, exist_ok=True)
    th.publish(DEST, data)
    print(f"Đã đối soát {len(data['rows'])} dòng trên ba phương án. {DEST}")
