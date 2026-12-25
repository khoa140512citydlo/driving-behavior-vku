"""XGB-hold thăm dò trên Q-Motion. Dùng lại bảng chia, 117 biến và cách chấm V2.1."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from . import et21 as et
from . import recognition as rc
from . import threshold23 as th
from .threshold23 import require, publish

OUT = th.ROOT / "results/v23/xgb"
DEPS = OUT.parent / "deps"
MODEL = "XGB-hold"
PARAMS = dict(objective="multi:softprob", eval_metric="mlogloss", n_estimators=160,
              learning_rate=.07, max_depth=5, min_child_weight=4, reg_lambda=2.,
              subsample=.9, colsample_bytree=.85, max_bin=128, tree_method="hist",
              random_state=42, n_jobs=3, device="cpu")


def library():
    sys.path.insert(0, str(DEPS))
    try:
        import xgboost
    finally:
        sys.path.pop(0)
    require(xgboost.__version__ == "3.0.5", "Cần xgboost==3.0.5")
    return xgboost


def protocol():
    upstream = th.protocol()
    return dict(version="2.3", model=MODEL, exploratory=True, base_run=upstream["base_run"],
                run_id=upstream["run_id"], source_lock=upstream["source_lock"],
                splits=upstream["folds"], params=PARAMS, xgboost=library().__version__,
                feature_names=et.FEATURES, weights="et21.weights", iou=rc.MIN_IOU,
                thresholds=list(et.THRESHOLDS), hold=True,
                selection=["max event macro_f1", "min false_alarms", "max threshold"],
                script=rc.sha(Path(__file__)), scorer=upstream["script"])


def best(trials):
    return max(trials, key=lambda r: (r["macro_f1"], -r["false_alarms"], r["threshold"]))


def input_table():
    inv = pd.read_csv(th.BASE / "audit/sessions.csv").dropna(subset=["driver"])
    hashes = rc.read_json(th.BASE / "audit/verified.json")["sessions"]
    require(set(inv.session) == set(hashes) and not inv.session.duplicated().any(), "Sai danh mục")
    return inv, hashes


def partition(samples, split):
    # Mô hình chỉ nhận ma trận tín hiệu. Nhãn xác thực chỉ được mở khi chấm.
    train = samples.loc[samples.driver.isin(split["train"]) & (samples.y >= 0)]
    val = samples.loc[samples.driver == split["validation"]]
    require(set(train.driver) == set(split["train"]) and set(val.driver) == {split["validation"]}
            and split["test"] not in set(train.driver) | set(val.driver)
            and not set(train.driver) & set(val.driver), "Tập người không tách biệt")
    return train, val


def save_checkpoint(model, filename):
    dest = OUT / filename
    with TemporaryDirectory(dir=OUT) as cache:
        temp = Path(cache) / filename
        # Dùng UBJ gốc. sklearn mới đã bỏ _estimator_type trong lớp bao của 3.0.5.
        model.get_booster().save_model(temp)
        if dest.exists():
            require(rc.sha(temp) == rc.sha(dest), "Kết quả huấn luyện lại khác bản đã khóa")
        else:
            temp.rename(dest)
    return rc.sha(dest)


def load_model(path):
    model = library().XGBClassifier(n_jobs=PARAMS["n_jobs"], device="cpu")
    model.load_model(path)
    require(model.n_features_in_ == len(et.FEATURES), "Sai số đặc trưng")
    return model


def train(plan):
    xgb = library()
    inv, hashes = input_table()
    samples = pd.concat([th.validation_rows(driver, inv, hashes) for driver in rc.DRIVERS],
                        ignore_index=True)
    checkpoints, grid = [], []
    for fold in th.FOLDS:
        split = plan["splits"][str(fold)]
        fitting, val = partition(samples, split)
        model = xgb.XGBClassifier(**PARAMS)
        w = et.weights(fitting)
        model.fit(fitting[et.FEATURES].to_numpy(dtype=np.float32), fitting.y.to_numpy(),
                  sample_weight=w, verbose=False)
        filename = f"fold_{fold}.ubj"
        checksum = save_checkpoint(model, filename)
        prob = et.predict(model, val[et.FEATURES])
        require(np.array_equal(prob, et.predict(load_model(OUT / filename), val[et.FEATURES])),
                "Điểm xác thực không khớp sau khi nạp lại mô hình")
        trials = []
        reset = et.boundaries(val)
        for level in et.THRESHOLDS:
            stats = th.scores(val, et.decode(prob, reset, level, True))
            trials.append(dict(fold=fold, threshold=level,
                               validation_driver=split["validation"], **stats))
        grid.extend(trials)
        threshold = best(trials)["threshold"]
        checkpoints.append(dict(fold=fold, driver=split["test"], validation_driver=split["validation"],
                                train_drivers=split["train"], train_windows=len(fitting),
                                threshold=threshold, file=filename, sha256=checksum))
        print("Xác thực", fold, split["validation"], "ngưỡng", threshold, flush=True)
    publish(OUT / "validation.json", grid)
    publish(OUT / "lock.json", dict(protocol=rc.sha(OUT / "protocol.json"),
                                     validation=rc.sha(OUT / "validation.json"), folds=checkpoints))
    print("Đã khóa 5 mô hình trước khi tính điểm kiểm thử.", flush=True)


def check_lock(plan):
    lock = rc.read_json(OUT / "lock.json")
    require(lock["protocol"] == rc.sha(OUT / "protocol.json")
            and lock["validation"] == rc.sha(OUT / "validation.json")
            and plan == rc.read_json(OUT / "protocol.json"), "Khóa cấu hình không hợp lệ")
    choices = lock["folds"]
    require([c["fold"] for c in choices] == list(th.FOLDS), "Chưa đủ năm mô hình")
    grid = rc.read_json(OUT / "validation.json")
    for c in choices:
        split = plan["splits"][str(c["fold"])]
        trials = [r for r in grid if r["fold"] == c["fold"]]
        require(c["file"] == f"fold_{c['fold']}.ubj" and rc.sha(OUT / c["file"]) == c["sha256"]
                and c["train_drivers"] == split["train"] and c["driver"] == split["test"]
                and c["validation_driver"] == split["validation"]
                and [t["threshold"] for t in trials] == list(et.THRESHOLDS)
                and all(t["validation_driver"] == c["validation_driver"] for t in trials)
                and c["threshold"] == best(trials)["threshold"], "Sai mô hình hoặc ngưỡng")
    return choices


def infer(c, inv, hashes):
    model = load_model(OUT / c["file"])
    parts = []
    for name in inv.loc[inv.driver == c["driver"], "session"]:
        path = th.BASE / "data" / f"{name}.parquet"
        require(rc.sha(path) == hashes[name], "Sai mã băm dữ liệu")
        frame = pd.read_parquet(path)
        require(frame.driver.eq(c["driver"]).all() and frame.session.eq(name).all(),
                "Sai người kiểm thử")
        parts.append(et.extract(frame))
    rows = pd.concat(parts, ignore_index=True)
    prob = et.predict(model, rows[et.FEATURES])
    pred = et.decode(prob, et.boundaries(rows), c["threshold"], True)
    table = rows[list(rc.META)].assign(pred=pred, model=MODEL, fold=c["fold"],
                                       threshold=c["threshold"], partition="test")
    table[["p0","p1","p2","p3"]] = prob
    return table


def evaluate(plan):
    choices = check_lock(plan)
    key = rc.sha(OUT / "lock.json")
    publish(OUT / "opened.json", dict(lock_sha256=key))
    require(et.checked(th.ET / "summary.json", th.ET, plan["source_lock"]), "Thiếu đối chứng")
    inv, hashes = input_table()
    old = pd.read_parquet(th.ET / "predictions.parquet", filters=[("model", "==", th.MODEL)])
    metrics = pd.read_csv(th.ET / "metrics.csv")
    ref = metrics[(metrics.model == th.MODEL) & (metrics.unit == "event")].set_index("driver")
    folds, tables = [], []
    index = ["session","seg","idx"]
    for c in choices:
        table = infer(c, inv, hashes).sort_values(index).reset_index(drop=True)
        other = old[old.fold == c["fold"]].sort_values(index).reset_index(drop=True)
        require(not table.duplicated(index).any(), "Lặp mốc")
        pd.testing.assert_frame_equal(table[list(rc.META)], other[list(rc.META)], check_exact=True)
        table["baseline"] = other.pred
        baseline = th.scores(table, table.baseline)
        th.compare(baseline, ref.loc[c["driver"]], c["driver"])
        folds.append(dict(**c, baseline=baseline, candidate=th.scores(table, table.pred)))
        tables.append(table)
    full = pd.concat(tables, ignore_index=True)
    require(len(full) == len(old) and len(inv) == full.session.nunique(), "Thiếu phiên kiểm thử")
    report = dict(version=plan["version"], model=MODEL, exploratory=True,
                  base_run=plan["base_run"], run_id=plan["run_id"], folds=folds,
                  decisions=len(full), lock_sha256=key)
    for name, preds in [("baseline", full.baseline), ("candidate", full.pred)]:
        stats = th.scores(full, preds)
        if name == "baseline":
            th.compare(stats, ref.loc["pooled"], "gộp")
        stats["macro_f1"] = sum(f[name]["macro_f1"] for f in folds) / len(folds)
        for field in ("support","detected","missed","false_alarms"):
            require(stats[field] == sum(f[name][field] for f in folds), "Sai tổng theo người")
        report[name] = stats
    dest = OUT / "predictions.parquet"
    if dest.exists():
        pd.testing.assert_frame_equal(full, pd.read_parquet(dest), check_exact=True)
    else:
        full.to_parquet(dest, compression="zstd", index=False)
    report["predictions_sha256"] = rc.sha(dest)
    publish(OUT / "summary.json", report)
    for label in ("baseline", "candidate"):
        v = report[label]
        print(label, "Macro-F1", round(v["macro_f1"], 4), "đúng", v["detected"],
              "báo nhầm", v["false_alarms"], "bỏ sót", v["missed"])


def run(phase):
    plan = protocol()
    OUT.mkdir(exist_ok=True, parents=True)
    publish(OUT / "protocol.json", plan)
    if phase != "test":
        train(plan)
    if phase != "train":
        evaluate(plan)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["train","test","all"], default="all")
    run(parser.parse_args().phase)
