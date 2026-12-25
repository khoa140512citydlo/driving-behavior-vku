"""Đối soát V2.1 sau suy luận, giữ cố định dự đoán và thay duy nhất IoU khi chấm.

    python -m src.verify_upgrade --base results/qmv1 --out results/qm21

Không nhập mã huấn luyện hoặc hàm ghép sự kiện dùng để tạo bảng gốc.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import rc_verify as audit


BASE_MODELS = ("LR", "RF")
UPGRADE_MODELS = ("ET", "ET-hold")
DRIVERS = ("D1", "D2", "D3", "D4", "D5")
IOU = (.1, .3, .5)
PRIMARY = .3
KEY = ["session", "seg", "idx"]
ALIGN = [*KEY, "driver", "scenario", "fold", "start_idx", "t", "y", "next_truth_only", "scored"]
FIELDS = [*ALIGN, "pred", "model", "seed", "partition", "run_id"]
FILES = ("predictions.parquet", "metrics.csv", "metrics_per_class.csv", "scores_by_driver.csv")


def aligned_rows(frame, name, run_id, reference=None):
    """So với toàn bộ mốc RF, gồm cả các quyết định không được chấm."""
    check = audit.check
    check(not frame.empty and not frame[FIELDS].isna().any().any(), f"{name}: thiếu dữ liệu")
    check(frame.run_id.eq(run_id).all() and frame.model.eq(name).all(), f"{name}: lẫn lần chạy")
    check(frame.seed.eq(42).all() and frame.partition.eq("test").all(), f"{name}: sai seed/tập")
    check(set(frame.driver) == set(DRIVERS), f"{name}: thiếu tài xế")
    check(frame.fold.eq(frame.driver.str[1:].astype(int)).all(), f"{name}: khác lượt kiểm thử")
    check(frame.groupby("session").driver.nunique().eq(1).all(), f"{name}: phiên trùng tài xế")
    check(not frame.duplicated(KEY).any(), f"{name}: trùng mốc")
    check(frame[["y", "next_truth_only"]].isin([-1, 0, 1, 2, 3]).all().all()
          and frame.pred.isin([0, 1, 2, 3]).all(), f"{name}: mã lớp không hợp lệ")
    check(frame.scored.eq(frame.y >= 0).all(), f"{name}: sai vùng chấm")
    check(frame.idx.eq(frame.idx.astype("int64")).all() and (frame.idx-frame.start_idx).eq(19).all(),
          f"{name}: sai cửa sổ 20 mẫu")
    check(np.allclose(frame.t, frame.idx / 10, atol=1e-9, rtol=0), f"{name}: sai thời gian")
    rows = frame.sort_values(KEY, ignore_index=True)
    if reference is not None:
        check(len(rows) == len(reference), f"{name}: số mốc khác RF")
        for field in ALIGN:
            check(np.array_equal(rows[field], reference[field]), f"{name}: {field} khác RF")
    rows["scored"] = rows.scored.astype(bool)
    return rows


def pair_events(truth, calls, threshold):
    """Ghép tham lam từng lớp trên một phiên, một đoạn, theo thời gian nửa mở."""
    pairs = []
    for gi, (c, g0, g1) in enumerate(truth):
        for pi, (k, p0, p1) in enumerate(calls):
            if p0 >= g1:
                break
            if k != c or p1 <= g0:
                continue
            overlap = min(p1, g1) - max(p0, g0)
            union = max(p1, g1) - min(p0, g0)
            # Dùng số tick nguyên để giữ chính xác các trường hợp bằng ngưỡng.
            if 10 * overlap < round(10 * threshold) * union:
                continue
            # Xếp hạng theo giây như giao thức V2. Hoà thì ưu tiên mốc sớm hơn.
            score = ((min(g1, p1) / 10 - max(g0, p0) / 10)
                     / (max(g1, p1) / 10 - min(g0, p0) / 10))
            pairs.append((-score, gi, pi))
    matched, fired = set(), set()
    for _, gi, pi in sorted(pairs):
        if gi not in matched and pi not in fired:
            matched.add(gi)
            fired.add(pi)
            yield "matched", truth[gi][0], calls[pi][0], (calls[pi][1] - truth[gi][1])/10
    for gi, (label, _, _) in enumerate(truth):
        if gi not in matched:
            yield "missed", label, -1, np.nan
    for pi, (label, _, _) in enumerate(calls):
        if pi not in fired:
            yield "false_alarm", -1, label, np.nan


def events_for_thresholds(known):
    """Tái tạo đoạn từ từng tick, không dùng events.csv hay biên sự kiện có sẵn."""
    records = {threshold: [] for threshold in IOU}
    for (driver, _, _), group in known.groupby(["driver", "session", "seg"], sort=False):
        tick = np.column_stack((group.idx, group.idx + 1)).ravel()
        y = group[["y", "next_truth_only"]].to_numpy(dtype=int).ravel()
        pred = np.repeat(group.pred.to_numpy(dtype=int), 2)
        keep = y >= 0
        valid = tick[keep].tolist()
        truth = audit.spans(valid, y[keep].tolist())
        calls = audit.spans(valid, pred[keep].tolist())
        for threshold in IOU:
            records[threshold].extend((driver, *a) for a in pair_events(truth, calls, threshold))
    columns = ["driver", "status", "y", "pred", "delay_s"]
    return {threshold: pd.DataFrame(rows, columns=columns).astype({"delay_s": float})
            for threshold, rows in records.items()}


def tables(root, names):
    """Chỉ đọc bảng sau khi có dự đoán, kiểm tra từng khóa trước khi so chỉ số."""
    def load(name, keys, n):
        raw = pd.read_csv(root / "recognition" / f"{name}.csv")
        view = raw.loc[raw.model.isin(names)]
        audit.check(len(view) == n * len(names), f"{name}: sai số dòng")
        audit.check(view.run_id.eq(root.name).all() and view.partition.eq("test").all()
                    and view.seed.eq(42).all(), f"{name}: sai lần chạy, tập hoặc seed")
        if "driver" in keys:
            expected = view.driver.map({"pooled": 0, **{d: int(d[1:]) for d in DRIVERS}})
            audit.check(view.fold.eq(expected).all(), f"{name}: sai lượt")
        result = view.set_index(keys)
        audit.check(result.index.is_unique, f"{name}: trùng khóa")
        return result

    keys = ["model", "driver", "unit"]
    return (load("metrics", keys, 12), load("metrics_per_class", [*keys, "label"], 42),
            load("scores_by_driver", ["model", "unit"], 2))


def verify_model(rows, source_tables):
    """Đối chiếu điểm tại IoU 0,3. Các IoU khác chỉ để phân tích độ nhạy."""
    model = rows.model.iloc[0]
    run = rows.run_id.iloc[0]
    overall, classes, means = source_tables
    known = rows.loc[rows.scored]
    events = events_for_thresholds(known)
    sensitivity = []
    macro = {"window": [], "event": []}
    for driver in (*DRIVERS, "pooled"):
        decisions = known if driver == "pooled" else known.loc[known.driver.eq(driver)]
        for threshold, all_events in events.items():
            local = all_events if driver == "pooled" else all_events.loc[all_events.driver.eq(driver)]
            score, detail, _ = audit.independent_scores(decisions, local, "event")
            sensitivity.append(dict(run_id=run, model=model, driver=driver, iou=threshold, **score))
            if threshold != PRIMARY:
                continue
            win_score, win_detail, _ = audit.independent_scores(decisions, local, "window")
            for unit, stats, breakdown in [("window", win_score, win_detail), ("event", score, detail)]:
                key = (model, driver, unit)
                audit.compare(overall.loc[key], stats, key)
                for label, by_class in breakdown.items():
                    audit.compare(classes.loc[(*key, label)], by_class, (*key, label))
                if driver != "pooled" and np.isfinite(stats["macro_f1"]):
                    macro[unit].append(stats)
    for unit, values in macro.items():
        expected = dict(drivers=len(values), support=sum(s["support"] for s in values),
                        macro_f1=np.mean([s["macro_f1"] for s in values]) if values else np.nan)
        if unit == "window":
            expected["accuracy"] = np.mean([s["accuracy"] for s in values]) if values else np.nan
        audit.compare(means.loc[(model, unit)], expected, (model, "driver_mean", unit))
    return sensitivity


def verify(base: Path, out: Path):
    base, out = Path(base).resolve(), Path(out).resolve()
    audit.check(base != out and not out.is_relative_to(base), "Không ghi kết quả vào thư mục gốc")
    for root in (base, out):
        if not (root / "recognition" / "predictions.parquet").is_file():
            raise FileNotFoundError(f"Chưa có dự đoán tại {root / 'recognition'}")
    inputs = {f"{root.name}/recognition/{name}": audit.digest(root / "recognition" / name)
              for root in (base, out) for name in FILES}
    marker = base / "recognition" / "summary.json"
    saved = json.loads(marker.read_text(encoding="utf-8"))["files"]
    for name in FILES:
        audit.check(inputs[f"{base.name}/recognition/{name}"] == saved[name], f"Bản gốc đã đổi: {name}")
    reference, scores = None, []
    for root, names in [(base, BASE_MODELS), (out, UPGRADE_MODELS)]:
        records = tables(root, names)
        for name in reversed(names):
            data = pd.read_parquet(root / "recognition" / "predictions.parquet",
                                   filters=[("model", "=", name)], columns=FIELDS)
            rows = aligned_rows(data, name, root.name, reference)
            if name == "RF":
                reference = rows[ALIGN].copy()
            scores.extend(verify_model(rows, records))
    result = pd.DataFrame(scores).sort_values(["model", "iou", "driver"])
    macros = result[result.driver.ne("pooled")].groupby(["model", "iou"]).macro_f1.mean()
    means = {m: {str(i): float(macros[m, i]) if pd.notna(macros[m, i]) else None for i in IOU}
             for m in BASE_MODELS + UPGRADE_MODELS}
    report = dict(
        status="passed", run_id=out.name, reference_run=base.name, primary_iou=PRIMARY,
        rows_per_model=len(reference), scored_per_model=int(reference.scored.sum()),
        sessions=int(reference.session.nunique()), drivers=sorted(reference.driver.unique().tolist()),
        checks=["same_driver_fold_session_clock_as_RF", "same_labels_and_mask_as_RF",
                "window_and_event_metrics", "single_use_temporal_iou", "per_class",
                "per_driver", "pooled", "equal_driver_weights"],
        macro_f1_by_iou=means, sensitivity_rows=len(result), inputs=inputs,
        implementation_sha256={p.name: audit.digest(p) for p in [Path(__file__), Path(audit.__file__)]},
        interpretation="Đổi ngưỡng ghép IoU sau khi khóa dự đoán. Báo cáo chính dùng 0,3. "
                       "Không dùng độ nhạy này để chọn mô hình, ngưỡng phát hoặc cấu hình.",
    )
    table = out / "sensitivity.csv"
    result.to_csv(table.with_suffix(".csv.tmp"), index=False, encoding="utf-8-sig")
    table.with_suffix(".csv.tmp").replace(table)
    report["sensitivity_sha256"] = audit.digest(table)
    dest = out / "verification.json"
    temp = dest.with_suffix(".json.tmp")
    temp.write_text(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf-8")
    temp.replace(dest)
    print(f"Verified {out.name}: {len(reference)} ticks/model, {len(result)} sensitivity rows")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    verify(args.base, args.out)
