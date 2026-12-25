"""Đối chiếu độc lập sau đánh giá, không gọi mã huấn luyện, ghép sự kiện hoặc xuất web.

Ví dụ: python -m src.rc_verify --run-dir results/qmv1
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


MODELS = ("Majority", "LR", "RF")
CLASSES = (0, 1, 2, 3)
UNKNOWN = {"absent", "gap", "", "nan", "<NA>"}


def check(condition, note):
    if not condition:
        raise ValueError(note)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compare(row, measures, name):
    for field, value in measures.items():
        found = row[field]
        if not np.isclose(float(found), float(value), atol=1e-9, rtol=1e-10, equal_nan=True):
            raise ValueError(f"{name} {field}: {found} khác {value}")


def source_tables(root, protocol):
    """Tạo chỉ số cửa sổ và vùng chấm độc lập từ nhãn trên lưới đầu vào."""
    rows, agreement = [], []
    for filename, fingerprint in protocol["data_sha256"].items():
        path = root / "data" / filename
        check(digest(path) == fingerprint, f"Đầu vào đã thay đổi: {filename}")
        data = pd.read_parquet(path, columns=[
            "session", "driver", "scenario", "seg", "idx", "label", "event_source", "rule"])
        if protocol["smoke"] and data.driver.iloc[0] == "D1":
            continue
        groups = ["driver", "session", "scenario", "event_source", "rule", "label"]
        agreement.append(data.groupby(groups, dropna=False).size().reset_index(name="ticks"))
        ticks = data.idx.to_numpy()
        breaks = np.flatnonzero((np.diff(ticks) != 1) | data.seg.diff().iloc[1:].ne(0).to_numpy())
        for indices in np.split(np.arange(len(data)), breaks + 1):
            if len(indices) < 20:
                continue
            ends = indices[19::2]
            part = data.iloc[ends][["driver", "session", "scenario", "seg", "idx", "label"]].copy()
            part["second"] = data.label.to_numpy()[np.minimum(ends + 1, indices[-1])]
            part.loc[ends == indices[-1], "second"] = -1
            rows.append(part)
    return pd.concat(rows, ignore_index=True), pd.concat(agreement, ignore_index=True)


def record_agreement(out, refs):
    """Tách riêng cột thiếu, chuỗi None và vùng không xác định."""
    by_class = refs.groupby(["event_source", "rule", "label"], dropna=False).ticks.sum().reset_index()
    for name, table in [("label_agreement", by_class), ("label_agreement_by_session", refs)]:
        table["duration_s"] = table.ticks / 10.
        table["comparable"] = (~table.event_source.fillna("").isin(UNKNOWN)
                               & ~table.rule.fillna("").isin(UNKNOWN))
        table["same_literal"] = table.event_source.eq(table.rule).where(table.comparable, pd.NA)
        table["scored_label"] = table.label >= 0
        table.to_csv(out / f"{name}.csv", index=False, encoding="utf-8-sig")
    both = by_class[by_class.comparable]
    return {"ticks": int(by_class.ticks.sum()), "comparable_ticks": int(both.ticks.sum()),
            "matching_ticks": int(both.loc[both.same_literal.eq(True), "ticks"].sum()),
            "note": "So sánh các giá trị event và rule_event cùng tick 10 Hz của các phiên "
                    "phát triển (smoke) hoặc toàn bộ (full), gồm cả nền. Đọc CSV với "
                    "keep_default_na=False để giữ chuỗi None. Đây là mức đồng thuận, không "
                    "phải độ chính xác. Không lấy rule_event làm đầu vào hoặc nhãn đích."}


def spans(ticks, labels):
    """Gộp từng tick đã biết thành khoảng nửa mở. Khoảng trống ngắt cả hai luồng."""
    events = []
    for t, label in zip(ticks, labels, strict=True):
        if label <= 0:
            continue
        if events and events[-1][0] == label and events[-1][2] == t:
            events[-1][2] += 1
        else:
            events.append([label, t, t + 1])
    return events


def rematch(ticks, truth, predicted):
    """Đối soát IoU bằng số tick nguyên, ghép theo IoU rồi thời gian xuất hiện."""
    reference, alerts = spans(ticks, truth), spans(ticks, predicted)
    pairs = []
    for i, (label, lo, hi) in enumerate(reference):
        for j, (other, left, right) in enumerate(alerts):
            if left >= hi:
                break
            if other != label or right <= lo:
                continue
            intersection = min(hi, right) - max(lo, left)
            union = hi - lo + right - left - intersection
            if intersection * 10 >= union * 3:
                # Quy tắc gốc xếp hạng theo giây thực. Giữ thứ tự ở trường hợp sát hoà.
                score = ((min(hi, right) / 10 - max(lo, left) / 10)
                         / (max(hi, right) / 10 - min(lo, left) / 10))
                pairs.append((-score, i, j))
    matched, fired = set(), set()
    for _, i, j in sorted(pairs):
        if i not in matched and j not in fired:
            matched.add(i)
            fired.add(j)
            yield ("matched", *reference[i], *alerts[j])
    for i, evt in enumerate(reference):
        if i not in matched:
            yield ("missed", *evt, -1, -1, -1)
    for j, evt in enumerate(alerts):
        if j not in fired:
            yield ("false_alarm", -1, -1, -1, *evt)


def reconstruct(pred, source, smoke):
    expected = source[source.driver == "D2"] if smoke else source
    keys = ["session", "seg", "idx"]
    expected = expected.set_index(keys).sort_index()
    check(expected.index.is_unique, "Trùng mốc trong dữ liệu nguồn")
    rebuilt = Counter()
    check(set(pred.model) == set(MODELS), "Sai danh sách mô hình")
    for name, group in pred.groupby("model"):
        actual = group.set_index(keys).sort_index()
        check(actual.index.is_unique, f"{name}: lặp dự đoán")
        check(actual.index.equals(expected.index), f"{name}: tập mốc khác dữ liệu gốc")
        for original, derived in [("driver", "driver"), ("scenario", "scenario"), ("label", "y"),
                                  ("second", "next_truth_only")]:
            np.testing.assert_array_equal(expected[original], actual[derived])
        np.testing.assert_array_equal(actual.fold, np.ones(len(actual)) if smoke
                                      else actual.driver.str[1:].astype(int))
        np.testing.assert_array_equal(group.idx - group.start_idx, 19)
        np.testing.assert_array_equal(group.scored, group.y >= 0)
        check(group.pred.isin(CLASSES).all(), "Dự đoán nằm ngoài tập lớp")
        valid = actual.loc[actual.scored].reset_index()
        for (session, seg), frame in valid.groupby(["session", "seg"]):
            ticks = np.column_stack((frame.idx, frame.idx + 1)).ravel()
            known = frame[["y", "next_truth_only"]].to_numpy(dtype=int).ravel()
            estimate = np.repeat(frame.pred.to_numpy(dtype=int), 2)
            ok = known >= 0
            for key in rematch(ticks[ok].tolist(), known[ok].tolist(), estimate[ok].tolist()):
                rebuilt[(name, session, seg, *key)] += 1
    return rebuilt


def verify_intervals(events, rebuilt):
    def tick(value):
        return -1 if pd.isna(value) else int(round(10 * value))

    observed = Counter()
    for row in events.itertuples():
        actual = (int(row.y) if pd.notna(row.y) else -1, tick(row.start_s), tick(row.end_s))
        guess = (int(row.pred) if pd.notna(row.pred) else -1, tick(row.pred_start_s), tick(row.pred_end_s))
        observed[(row.model, row.session, row.seg, row.status, *actual, *guess)] += 1
        check(tick(row.detected_s) == guess[1], "Thông báo đã bị dời mốc")
        if row.status == "matched":
            overlap = min(actual[2], guess[2]) - max(actual[1], guess[1])
            union = max(actual[2], guess[2]) - min(actual[1], guess[1])
            check(np.isclose(row.iou, overlap / union), "IoU khác đối soát")
            check(np.isclose(row.delay_s, (guess[1] - actual[1]) / 10.), "Độ trễ khác đối soát")
    check(rebuilt == observed, f"Khác ghép sự kiện {list((rebuilt-observed).items())[:2]}")


def independent_scores(group, events, unit):
    """Đếm trực tiếp các ô đúng, thừa và thiếu từ giao của hai mặt nạ."""
    valid = group[group.scored]
    matrix = np.zeros((4, 4), dtype=int)
    np.add.at(matrix, (valid.y.to_numpy(dtype=int), valid.pred.to_numpy(dtype=int)), 1)
    view = valid if unit == "window" else events
    classes = CLASSES if unit == "window" else CLASSES[1:]
    details = {}
    for label in classes:
        g = view.y.eq(label)
        p = view.pred.eq(label)
        hit, excess, missing = int((g & p).sum()), int((~g & p).sum()), int((g & ~p).sum())
        details[label] = dict(tp=hit, fp=excess, fn=missing, support=hit + missing,
                              predicted=hit + excess, precision=hit / (hit + excess) if p.any() else np.nan,
                              recall=hit / (hit + missing) if g.any() else np.nan,
                              f1=2 * hit / (2 * hit + excess + missing) if (p | g).any() else np.nan)
    f1 = [d["f1"] for d in details.values() if d["support"] > 0]
    result = dict(support=sum(r["support"] for r in details.values()), n_classes_present=len(f1),
                  macro_f1=float(np.mean(f1)) if f1 else np.nan)
    if unit == "window":
        result["accuracy"] = matrix.trace() / matrix.sum() if matrix.sum() else np.nan
    else:
        delays = events.loc[events.status.eq("matched"), "delay_s"]
        hours = (len(valid) + int(valid.next_truth_only.ge(0).sum())) / 36000
        false = int(events.status.eq("false_alarm").sum())
        result.update(detected=len(delays), missed=int(events.status.eq("missed").sum()),
                      false_alarms=false, covered_hours=hours, false_alarms_per_hour=false/hours if hours else np.nan,
                      delay_median_s=delays.median(), delay_p90_s=delays.quantile(.90),
                      early_alerts=int(delays.lt(0.).sum()))
    return result, details, matrix


def verify_metrics(folder, pred, events, smoke):
    drivers = ["D2"] if smoke else [f"D{i}" for i in range(1, 6)]
    def table(name, keys, length):
        rows = pd.read_csv(folder / f"{name}.csv")
        check(len(rows) == length, f"{name}: sai số dòng")
        indexed = rows.set_index(keys)
        check(indexed.index.is_unique, f"{name}: trùng khóa")
        return indexed

    count = len(MODELS) * (len(drivers) + 1)
    overall = table("metrics", ["model", "driver", "unit"], 2 * count)
    classes = table("metrics_per_class", ["model", "driver", "unit", "label"], 7 * count)
    confusion = table("confusion", ["model", "driver", "y", "pred"], 16 * count)
    by_scene = table("metrics_by_scenario", ["model", "scenario", "unit"],
                     2 * pred.scenario.nunique() * len(MODELS))
    averaged = table("scores_by_driver", ["model", "unit"], 2 * len(MODELS))
    verified = []
    for model, group in pred.groupby("model"):
        ev = events[events.model == model]
        for unit in ["window", "event"]:
            stats = []
            for driver in [*drivers, "pooled"]:
                part = group[group.driver == driver] if driver != "pooled" else group
                local = ev[ev.driver == driver] if driver != "pooled" else ev
                result, details, matrix = independent_scores(part, local, unit)
                key = (model, driver, unit)
                compare(overall.loc[key], result, key)
                for label, measures in details.items():
                    compare(classes.loc[(*key, label)], measures, (*key, label))
                if unit == "window":
                    for i, j in np.ndindex(matrix.shape):
                        compare(confusion.loc[(model, driver, i, j)], {"count": matrix[i,j]}, (model, driver, i, j))
                verified.append(dict(model=model, driver=driver, unit=unit, **result))
                if driver != "pooled" and np.isfinite(result["macro_f1"]):
                    stats.append(result)
            means = dict(drivers=len(stats), support=sum(r["support"] for r in stats),
                         macro_f1=np.mean([r["macro_f1"] for r in stats]) if stats else np.nan)
            if unit == "window":
                means["accuracy"] = np.mean([r["accuracy"] for r in stats]) if stats else np.nan
            compare(averaged.loc[(model, unit)], means, (model, "driver_mean", unit))
            for scene, part in group.groupby("scenario"):
                scene_result, _, _ = independent_scores(part, ev[ev.scenario == scene], unit)
                key = (model, scene, unit)
                compare(by_scene.loc[key], scene_result, key)
    return pd.DataFrame(verified)


def verify(root: Path):
    folder = root / "recognition"
    protocol = json.loads((folder / "protocol.json").read_text(encoding="utf-8"))
    check(protocol["mode"] == "continuous", "Kiểm chứng này dành cho nhãn liên tục Q-Motion")
    smoke = protocol["smoke"]
    refs, agreement = source_tables(root, protocol)
    pred = pd.read_parquet(folder / "predictions.parquet")
    check(set(pred.run_id) == {root.name}, "Lẫn mã lần chạy")
    check(set(pred.partition) == {"validation" if smoke else "test"}, "Sai tập đánh giá")
    events = pd.read_csv(folder / "events.csv")
    check(set(events.run_id) == {root.name}, "Sai mã lần chạy bảng sự kiện")
    check(set(events.partition) == set(pred.partition), "Sai tập đánh giá bảng sự kiện")
    owners = refs.drop_duplicates("session").set_index("session")
    for col in ["driver", "scenario"]:
        np.testing.assert_array_equal(events[col], events.session.map(owners[col]))
    np.testing.assert_array_equal(events.fold, np.ones(len(events)) if smoke
                                  else events.driver.str[1:].astype(int))
    verify_intervals(events, reconstruct(pred, refs, smoke))
    metrics = verify_metrics(folder, pred, events, smoke)
    out = folder / "verification"
    out.mkdir(exist_ok=True)
    metrics.to_csv(out / "metrics.csv", index=False, encoding="utf-8-sig")
    checks = dict(
        run_id=root.name, smoke=smoke, source_sha256=digest(Path(__file__)), status="passed",
        decisions_over_models=len(pred), scored_over_models=int(pred.scored.sum()),
        tested_event_records=len(events), agreement=record_agreement(out, agreement),
        checks=["raw_grid_to_windows", "known_mask", "holdout_driver", "one_to_one_iou",
                "delay_and_false_alert_rate", "confusion_and_class_metrics", "pooled",
                "per_driver", "equal_driver_weight", "per_scenario"],
        inputs={p.name: digest(p) for p in folder.glob("*") if p.is_file() and p.suffix
                in {".csv", ".parquet", ".json"}},
    )
    (out / "checks.json").write_text(json.dumps(checks, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Independent recognition verification {root.name}: {len(pred)} decisions, "
          f"{len(events)} event rows, {len(metrics)} metric rows OK")
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    verify(parser.parse_args().run_dir.resolve())
