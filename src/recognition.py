"""Nhận dạng Q-Motion, với đánh giá tách theo người lái.

Ở chế độ đoạn, bộ trích đặc trưng cần ranh giới do người chú thích cung cấp.
Ở chế độ liên tục, tạo mọi cửa sổ từ tín hiệu trước khi áp mặt nạ chấm điểm.
Mỗi quyết định thuộc một tài xế duy nhất, tuyệt đối không học theo tên phiên.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import platform
import time
from typing import Iterable

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits


HZ = 10
WINDOW = 20
STRIDE = 2
SEED = 42
MIN_IOU = 0.30
THRESHOLDS = (0., 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95)
MIN_STREAKS = (1, 3)
MODELS = ("Majority", "LR", "RF")
TARGETS = (1, 2, 3)
CHANNELS = ("acc_x", "acc_y", "acc_z", "gyro_x", "gyro_y", "gyro_z")
META = ("session", "driver", "scenario", "seg", "start_idx", "idx", "t", "y", "next_truth_only")
DRIVERS = tuple(f"D{i}" for i in range(1, 6))


def features(windows: np.ndarray) -> np.ndarray:
    """[n, số mẫu, 6] → các hàng độc lập, không chuẩn hoá giữa các cửa sổ."""
    x = np.asarray(windows, dtype=np.float64)
    if x.ndim != 3 or x.shape[2] != 6 or x.shape[1] < 2 or not np.isfinite(x).all():
        raise ValueError("Cần ≥2 mẫu hợp lệ trên 6 kênh cho mỗi quyết định")
    mean = x.mean(axis=1)
    z = x - mean[:, None, :]
    std = np.sqrt((z * z).mean(axis=1))
    energy = (x * x).mean(axis=1)
    jerk = np.diff(x[:, :, :3], axis=1) * HZ
    blocks = [mean, std, x.min(axis=1), x.max(axis=1), x[:, -1] - x[:, 0],
              np.sqrt(energy), energy, np.abs(jerk).mean(axis=1),
              np.sqrt((jerk * jerk).mean(axis=1))]
    for a, b in combinations(range(6), 2):
        scale = std[:, a] * std[:, b]
        cov = (z[:, :, a] * z[:, :, b]).mean(axis=1)
        corr = np.divide(cov, scale, out=np.zeros_like(cov), where=scale > 1e-12)
        blocks.append(corr.clip(-1., 1.)[:, None])
    return np.column_stack(blocks)


def feature_names(channels: Iterable[str]) -> list[str]:
    axes = tuple(channels)
    names = [f"{stat}_{a}" for stat in ("mean", "std", "min", "max", "change", "rms", "energy")
             for a in axes]
    names += [f"{stat}_{a}" for stat in ("jerk_abs_mean", "jerk_rms") for a in axes[:3]]
    return names + [f"corr_{a}_{b}" for a, b in combinations(axes, 2)]


FEATURES = feature_names(CHANNELS)


def fold_split(fold: int):
    if not 1 <= fold <= 5:
        raise ValueError("Lượt đánh giá phải thuộc 1..5")
    test, val = DRIVERS[fold - 1], DRIVERS[fold % 5]
    train = [driver for driver in DRIVERS if driver not in {test, val}]
    return dict(train=train, validation=val, test=test)


def make_samples(frame: pd.DataFrame, mode: str):
    """Một phiên vào, một bảng mốc quyết định và danh sách đoạn không chấm được ra."""
    if mode not in {"continuous", "segment"}:
        raise ValueError("Chế độ nhận dạng không hợp lệ")
    if frame.empty or any(frame[c].nunique(dropna=False) != 1 for c in ["session", "driver", "scenario"]):
        raise ValueError("Mỗi Parquet phải chứa đúng một phiên, tài xế và kịch bản")
    if frame.driver.iloc[0] not in DRIVERS:
        raise ValueError("Thiếu mã tài xế D1..D5")
    if not frame.label.isin([-1, 0, *TARGETS]).all():
        raise ValueError("Không suy diễn lớp từ nhãn không rõ")
    signal = frame.loc[:, CHANNELS].to_numpy(dtype=float)
    y = frame.label.to_numpy(dtype=int)
    ticks = frame.idx.to_numpy(dtype=np.int64)
    if not np.allclose(frame.t, ticks / HZ, atol=1e-7, rtol=0) or (np.diff(ticks) <= 0).any():
        raise ValueError("Chỉ số mẫu phải tăng nghiêm ngặt trên lưới 10 Hz")
    if not np.isfinite(signal).all():
        raise ValueError("Dữ liệu thiếu phải được đánh dấu khoảng trống trước khi nhận dạng")
    seg = frame.seg.to_numpy(dtype=int)
    cuts = (np.diff(ticks) != 1) | (np.diff(seg) != 0)
    if mode == "segment":
        cuts |= (np.diff(y) != 0)
    bounds = np.r_[0, np.flatnonzero(cuts) + 1, len(y)]
    output, skipped = [], []
    for lo, hi in zip(bounds[:-1], bounds[1:]):
        if mode == "segment" and y[lo] not in TARGETS:
            continue
        if hi - lo < (2 if mode == "segment" else WINDOW):
            skipped.append(dict(session=frame.session.iloc[0], driver=frame.driver.iloc[0],
                                seg=int(seg[lo]), start_idx=int(ticks[lo]), idx=int(ticks[hi-1]),
                                y=int(y[lo]), reason="shorter_than_min_length"))
            continue
        if mode == "segment":
            starts, ends = np.array([lo]), np.array([hi - 1])
            feats = features(signal[None, lo:hi])
        else:
            # Xây cửa sổ theo tín hiệu và khoảng mất mẫu, không dựa vào nhãn.
            starts = np.arange(lo, hi - WINDOW + 1, STRIDE)
            ends = starts + WINDOW - 1
            view = np.lib.stride_tricks.sliding_window_view(signal[lo:hi], WINDOW, axis=0)
            feats = features(view[::STRIDE].transpose(0, 2, 1))
        meta = frame.iloc[ends][["session", "driver", "scenario", "seg", "idx", "t"]].reset_index(drop=True)
        meta["start_idx"] = ticks[starts]
        meta["y"] = y[ends]
        # Nhãn của tick phụ chỉ dùng để tính IoU sau dự đoán, không thuộc FEATURES.
        next_truth = np.full(len(ends), -1, dtype=int)
        if mode == "continuous":
            keep = ends + 1 < hi
            next_truth[keep] = y[ends[keep] + 1]
        meta["next_truth_only"] = next_truth
        output.append(pd.concat([meta.loc[:, META], pd.DataFrame(feats, columns=FEATURES)], axis=1))
    samples = pd.concat(output, ignore_index=True) if output else pd.DataFrame(columns=[*META, *FEATURES])
    return samples, skipped


def fit_model(name, x, y, smoke=False):
    """Các siêu tham số cố định. Chỉ ngưỡng phát hiện được chọn trên validation."""
    if len(y) == 0:
        raise ValueError("Không có dữ liệu huấn luyện")
    if name == "Majority":
        model = DummyClassifier(strategy="most_frequent")
    elif name == "LR":
        model = make_pipeline(
            StandardScaler(),
            LogisticRegression(C=1., max_iter=2000, class_weight="balanced", random_state=SEED),
        )
    elif name == "RF":
        model = RandomForestClassifier(
            n_estimators=24 if smoke else 200, max_features="sqrt", min_samples_leaf=2,
            class_weight="balanced_subsample", random_state=SEED, n_jobs=2,
        )
    else:
        raise ValueError(f"Mô hình không hỗ trợ: {name}")
    with threadpool_limits(limits=1):
        return model.fit(x, y)


@dataclass(frozen=True)
class Event:
    """Khoảng nửa mở [start, end) theo giây. alert là lúc thực sự xuất quyết định."""
    session: str
    segment: int
    block: int
    label: int
    start: float
    end: float
    alert: float | None = None

    @property
    def key(self):
        return self.session, self.segment, self.block, self.label


def match_events(truth: list[Event], predicted: list[Event]):
    """Ghép một-một theo IoU giảm dần. Nếu hoà, ưu tiên đoạn thật rồi cảnh báo sớm hơn."""
    candidates = []
    index = {}
    for j, p in enumerate(predicted):
        index.setdefault(p.key, []).append(j)
    for i, g in enumerate(truth):
        for j in index.get(g.key, ()):
            p = predicted[j]
            intersection = min(g.end, p.end) - max(g.start, p.start)
            if intersection <= 0:
                continue
            iou = intersection / (max(g.end, p.end) - min(g.start, p.start))
            if iou >= MIN_IOU - 1e-12:
                candidates.append((-iou, g.start, p.start, i, j))
    pairs, matched_true, matched_pred = [], set(), set()
    for neg_iou, _, _, i, j in sorted(candidates):
        if i not in matched_true and j not in matched_pred:
            matched_true.add(i)
            matched_pred.add(j)
            pairs.append((i, j, -neg_iou))
    misses = [i for i in range(len(truth)) if i not in matched_true]
    extras = [j for j in range(len(predicted)) if j not in matched_pred]
    return pairs, misses, extras


def ratio(a, b):
    return a / b if b else None


def class_metrics(label, n_true, n_predicted, tp):
    """Khi thiếu mẫu thật, recall không xác định. F1 dùng 2TP/(2TP+FP+FN)."""
    return dict(label=label, support=n_true, predicted=n_predicted, tp=tp,
                fp=n_predicted - tp, fn=n_true - tp, precision=ratio(tp, n_predicted),
                recall=ratio(tp, n_true), f1=ratio(2 * tp, n_true + n_predicted))


def macro(rows):
    values = [r["f1"] for r in rows if r["support"] > 0]
    return float(np.mean(values)) if values else None


def classify_metrics(truth, predicted, labels):
    """Ma trận luôn giữ các lớp vắng mặt, Macro-F1 tính trên lớp có mẫu thật."""
    truth_count, pred_count = Counter(truth), Counter(predicted)
    cells = Counter(zip(truth, predicted, strict=True))
    details = [class_metrics(c, truth_count[c], pred_count[c], cells[c, c]) for c in labels]
    matrix = [[cells[a, b] for b in labels] for a in labels]
    if sum(map(sum, matrix)) != len(truth):
        raise ValueError("Nhãn không nằm trong danh sách đã khoá")
    summary = dict(support=len(truth), accuracy=ratio(sum(d["tp"] for d in details), len(truth)),
                   macro_f1=macro(details), n_classes_present=sum(d["support"] > 0 for d in details))
    return summary, details, matrix


def detection_metrics(truth, predicted, labels, covered_seconds):
    """Trễ có dấu. Nếu cảnh báo trước lúc bắt đầu và IoU đạt yêu cầu, giữ số âm."""
    pairs, misses, extras = match_events(truth, predicted)
    delays = [round(predicted[j].alert - truth[i].start, 8) for i, j, _ in pairs]
    nt, npred = Counter(t.label for t in truth), Counter(p.label for p in predicted)
    tp = Counter(truth[i].label for i, _, _ in pairs)
    details = [class_metrics(c, nt[c], npred[c], tp[c]) for c in labels]
    summary = dict(
        support=len(truth), detected=len(pairs), missed=len(misses), false_alarms=len(extras),
        covered_hours=covered_seconds / 3600., false_alarms_per_hour=ratio(len(extras)*3600., covered_seconds),
        delay_median_s=float(np.median(delays)) if delays else None,
        delay_p90_s=float(np.percentile(delays, 90)) if delays else None,
        early_alerts=sum(d < 0 for d in delays), macro_f1=macro(details),
        n_classes_present=sum(d["support"] > 0 for d in details),
    )
    return summary, details, (pairs, misses, extras)


def event_streams(rows: pd.DataFrame):
    """Áp mặt nạ sau suy luận, giữ quyết định tối đa 0,2 s.

    Mốc thứ hai chỉ được chấm nếu cả hai tick đều biết nhãn. Cùng một khối
    đánh giá phải liên tục về thời gian, phiên, nhãn đã biết và đoạn tín hiệu.
    """
    if rows.empty:
        return [], [], 0.
    scored = rows.loc[rows.y >= 0].sort_values(["session", "seg", "idx"])
    if scored.empty:
        return [], [], 0.
    session = np.repeat(scored.session.to_numpy(), 2)
    seg = np.repeat(scored.seg.to_numpy(dtype=int), 2)
    idx = np.repeat(scored.idx.to_numpy(dtype=int), 2)
    tick = idx.copy()
    tick[1::2] += 1
    y = scored[["y", "next_truth_only"]].to_numpy(dtype=int).reshape(-1)
    predicted = np.repeat(scored.pred.to_numpy(dtype=int), 2)
    mask = y >= 0
    tick, idx, session, seg, y, predicted = (a[mask] for a in (tick, idx, session, seg, y, predicted))
    cuts = (session[1:] != session[:-1]) | (np.diff(seg) != 0) | (np.diff(tick) != 1)
    block = np.r_[0, np.cumsum(cuts)]

    def runs(labels, alert):
        bounds = np.r_[0, 1 + np.flatnonzero(cuts | (np.diff(labels) != 0)), len(tick)]
        return [
            Event(session[lo], int(seg[lo]), int(block[lo]), int(labels[lo]),
                  float(tick[lo] / HZ), float((tick[hi - 1] + 1) / HZ),
                  float(idx[lo] / HZ) if alert else None)
            for lo, hi in zip(bounds[:-1], bounds[1:]) if labels[lo] > 0
        ]

    return runs(y, False), runs(predicted, True), len(tick) / HZ


def decisions(model, rows):
    """Chỉ 63 đặc trưng tín hiệu. Không truyền mã người, phiên, nhãn hoặc thời điểm."""
    out = rows.loc[:, META].copy().reset_index(drop=True)
    if rows.empty:
        return out.assign(pred=pd.Series(dtype=int), confidence=pd.Series(dtype=float))
    with threadpool_limits(limits=1):
        probs = model.predict_proba(rows.loc[:, FEATURES].to_numpy(dtype=float))
    out["pred"] = model.classes_[probs.argmax(axis=1)]
    out["confidence"] = probs.max(axis=1)
    return out


def thresholded(rows, threshold, min_streak=1):
    """Xác nhận sau N lần liên tiếp, không dời thông báo lùi về lúc bắt đầu."""
    result = rows.copy()
    result.loc[result.confidence < threshold, "pred"] = 0
    if min_streak > 1 and not result.empty:
        pred = result.pred.to_numpy(dtype=int)
        session = result.session.to_numpy()
        cuts = ((np.diff(pred) != 0) | (np.diff(result.idx) != STRIDE)
                | (np.diff(result.seg) != 0) | (session[1:] != session[:-1]))
        pos = np.arange(len(pred))
        age = pos - np.maximum.accumulate(np.where(np.r_[True, cuts], pos, 0)) + 1
        result.loc[age < min_streak, "pred"] = 0
    return result


def choose_threshold(name, decisions_val, mode):
    """Không tìm ngưỡng cho bài toán đã phân đoạn hoặc cho mô hình dự báo lớp phổ biến."""
    trials = []
    if mode == "segment":
        score, _, _ = classify_metrics(decisions_val.y, decisions_val.pred, TARGETS)
        return 0., 1, [dict(threshold=0., min_streak=1, selected=True, unit="segment", **score)]
    grid = product(MIN_STREAKS, THRESHOLDS) if name != "Majority" else [(1, 0.)]
    for streak, value in grid:
        valid = thresholded(decisions_val, value, streak)
        true, pred, seconds = event_streams(valid)
        score, _, _ = detection_metrics(true, pred, TARGETS, seconds)
        trials.append(dict(threshold=value, min_streak=streak, selected=False, unit="event", **score))
    # Khi hoà hoặc thiếu nhãn thật ưu tiên ít chờ rồi ngưỡng thấp hơn.
    win = max(trials, key=lambda t: -1 if t["macro_f1"] is None else t["macro_f1"])
    win["selected"] = True
    return win["threshold"], win["min_streak"], trials


def sha(path: Path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, content):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(content, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    temp.replace(path)


def csv(path, rows):
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")


def make_plan(run_dir, mode, smoke):
    """Khóa nguồn, môi trường, quy tắc đánh giá và tệp đầu vào trước khi học."""
    folds = (1,) if smoke else range(1, 6)
    inputs = {p.name: sha(p) for p in sorted((run_dir / "data").glob("*.parquet"))}
    if not inputs:
        raise FileNotFoundError(f"Không có phiên ở {run_dir / 'data'}")
    return {
        "run_id": run_dir.name, "dataset": "Q-Motion V1", "smoke": smoke, "mode": mode,
        "source_sha256": sha(Path(__file__)), "data_sha256": inputs,
        "versions": {"python": platform.python_version(), "numpy": np.__version__,
                     "pandas": pd.__version__, "sklearn": sklearn.__version__,
                     "joblib": joblib.__version__},
        "splits": {str(fold): fold_split(fold) for fold in folds},
        "question": "Đặc trưng IMU có giúp phân biệt tăng tốc, phanh và vào cua ở người lái khác?",
        "hypothesis": "RF đạt Macro-F1 trung bình theo người lái cao hơn Majority.",
        "reject_if": "RF không cao hơn Majority trên các lượt cùng có nhãn thật.",
        "unit": "event" if mode == "continuous" else "segment",
        "fixed": "Cùng tài xế, đoạn, mốc, nhãn và sáu kênh SMC. Chỉ đổi mô hình và ngưỡng validation.",
        "models": list(MODELS), "seed": SEED, "features": FEATURES,
        "reference": "event = acceleration, braking, curve. Nền chỉ khi event là chuỗi None "
                     "kèm driving_behaviour = normal. Không kiểm chứng được độ phủ độc lập. "
                     "Không dùng rule_event. Báo nhầm chỉ tính theo nhãn tham chiếu.",
        "labels": {"-1": "unknown", "0": "background", "1": "acceleration",
                   "2": "braking", "3": "curve"},
        "macro_f1": "Trung bình các lớp có support thật >0. Không xác định nếu không có nhãn.",
        "energy": "Trung bình bình phương theo thời gian, tránh dùng độ dài đoạn làm đặc trưng.",
        "scoring": (
            {"history_ticks": WINDOW, "stride_ticks": STRIDE, "hz": HZ,
             "iou": MIN_IOU, "thresholds": list(THRESHOLDS), "min_streaks": list(MIN_STREAKS),
             "rule": "Đặt về nền nếu xác suất argmax dưới ngưỡng. Cần 1 hoặc 3 lần liên tiếp "
                     "cùng lớp mới thông báo ở mốc hiện tại. Tối đa Macro-F1 sự kiện trên validation. "
                     "Nếu hoà chọn số lần ít hơn rồi ngưỡng nhỏ hơn. Nếu thiếu nhãn dùng 1 lần, "
                     "ngưỡng 0. Majority cố định.",
             "coverage": "Giữ quyết định trên [t,t+0.2), chấm tick 0.1 s liên tục đã biết "
                         "từ mốc quyết định. Cắt tại chỗ thiếu nhãn hoặc mất mẫu.",
             "delay": "Giây từ đầu khoảng thật đến thông báo. Giữ dấu âm khi phát sớm."}
            if mode == "continuous" else
            {"rule": "Một quyết định tại mẫu cuối đoạn 1–3 liên tục ≥2 mẫu. Cần ranh giới có sẵn.",
             "bounds": "start_idx và idx đều thuộc đoạn, thời điểm phát quyết định = idx/10."}
        ),
    }


def cache_valid(path, key, folder):
    if not path.exists():
        return False
    meta = read_json(path)
    return meta.get("key") == key and all(
        (folder / name).is_file() and sha(folder / name) == expected
        for name, expected in meta["files"].items()
    )


def extract_all(run_dir, folder, plan, key):
    """Lưu đặc trưng theo phiên, kiểm tra SHA cả khi tiếp tục sau gián đoạn."""
    cache = folder / "samples"
    cache.mkdir(exist_ok=True)
    files, seen, skipped, inventory = [], set(), [], []
    for i, name in enumerate(plan["data_sha256"]):
        raw = run_dir / "data" / name
        part = cache / f"{i:03d}.parquet"
        marker = part.with_suffix(".json")
        if not cache_valid(marker, key, cache):
            frame = pd.read_parquet(raw, columns=["session", "driver", "scenario", "seg",
                                                 "idx", "t", *CHANNELS, "label"])
            if plan["smoke"] and frame.driver.iloc[0] == "D1":
                continue
            samples, too_short = make_samples(frame, plan["mode"])
            samples.to_parquet(part, index=False)
            write_json(marker, {
                "key": key, "files": {part.name: sha(part)}, "skipped": too_short,
                "info": dict(session=str(frame.session.iloc[0]), driver=str(frame.driver.iloc[0]),
                             decisions=len(samples), scored=int((samples.y >= 0).sum()),
                             skipped=len(too_short), cache_file=part.name),
            })
        meta = read_json(marker)
        info = meta["info"]
        if info["session"] in seen:
            raise ValueError(f"Phiên trùng: {info['session']}")
        seen.add(info["session"])
        skipped.extend(meta["skipped"])
        inventory.append(info)
        files += [marker, part]
    csv(folder / "inventory.csv", inventory)
    pd.DataFrame(skipped, columns=["session", "driver", "seg", "start_idx", "idx", "y", "reason"]
                 ).to_csv(folder / "skipped.csv", index=False, encoding="utf-8-sig")
    return files + [folder / "inventory.csv", folder / "skipped.csv"]


def load_samples(folder):
    records = pd.read_csv(folder / "inventory.csv")
    parts = [pd.read_parquet(folder / "samples" / row.cache_file)
             for row in records.itertuples() if row.decisions]
    if not parts:
        return pd.DataFrame(columns=[*META, *FEATURES])
    return pd.concat(parts, ignore_index=True)


def train_fold(folder, key, number, split, samples, plan):
    """Luôn dùng cùng tập mốc cho ba mô hình. Chỉ scaler của LR được học trên train."""
    path = folder / f"fold_{number}.json"
    if cache_valid(path, key, folder):
        return read_json(path)
    start = time.perf_counter()
    train = samples.loc[samples.driver.isin(split["train"]) & (samples.y >= 0)]
    val = samples.loc[samples.driver == split["validation"]]
    x, y = train[FEATURES].to_numpy(dtype=float), train.y.to_numpy(dtype=int)
    result = dict(key=key, fold=number, files={}, trials=[], models={})
    for model_name in MODELS:
        if not len(train) or (model_name == "LR" and len(np.unique(y)) < 2):
            result["models"][model_name] = {"status": "no_train_labels" if not len(train)
                                            else "only_one_train_class"}
            continue
        ts = time.perf_counter()
        model = fit_model(model_name, x, y, plan["smoke"])
        val_rows = decisions(model, val)
        threshold, min_streak, trials = choose_threshold(model_name, val_rows, plan["mode"])
        checkpoint = folder / f"fold_{number}_{model_name}.joblib"
        joblib.dump(model, checkpoint, compress=2)
        result["files"][checkpoint.name] = sha(checkpoint)
        result["models"][model_name] = dict(status="ok", threshold=threshold, min_streak=min_streak,
                                            path=checkpoint.name, seconds=time.perf_counter()-ts)
        result["trials"].extend(dict(fold=number, driver=split["validation"], model=model_name,
                                     **entry) for entry in trials)
    result["seconds"] = time.perf_counter() - start
    write_json(path, result)
    print(f"recognition fold={number} n_train={len(train)} n_val={int((val.y>=0).sum())}"
          f" seconds={result['seconds']:.2f}", flush=True)
    return result


def train(run_dir: Path, mode: str, smoke=False):
    folder = run_dir / "recognition"
    folder.mkdir(parents=True, exist_ok=True)
    plan = make_plan(run_dir, mode, smoke)
    protocol, frozen = folder / "protocol.json", folder / "lock.json"
    if protocol.exists() and read_json(protocol) != plan:
        raise ValueError("Nguồn, môi trường hoặc cấu hình thay đổi. Dùng run_id mới.")
    if not protocol.exists():
        write_json(protocol, plan)
    key = sha(protocol)
    if frozen.exists():
        if not cache_valid(frozen, key, folder):
            raise ValueError("Mốc khóa đã thay đổi, cần run_id mới để giữ kết quả cũ.")
        print("recognition: verified training cache", flush=True)
        return
    if (folder / "opened.json").exists():
        raise ValueError("Đã mở test, không huấn luyện lại trong cùng lần chạy.")
    files = [protocol, *extract_all(run_dir, folder, plan, key)]
    samples = load_samples(folder)
    support, trials = [], []
    for fold, split in plan["splits"].items():
        n = int(fold)
        part = train_fold(folder, key, n, split, samples, plan)
        trials.extend(part["trials"])
        files += [folder / name for name in part["files"]] + [folder / f"fold_{n}.json"]
        for driver in DRIVERS:
            if smoke and driver == split["test"]:
                continue
            role = "train" if driver in split["train"] else (
                "validation" if driver == split["validation"] else "test")
            view = samples.loc[samples.driver == driver]
            for label in ([0, *TARGETS] if mode == "continuous" else TARGETS):
                keep = view.y == label
                support.append(dict(fold=n, role=role, driver=driver, label=label,
                                    sessions=view.loc[keep, "session"].nunique(), support=int(keep.sum())))
    csv(folder / "support.csv", support)
    csv(folder / "validation.csv", trials)
    files += [folder / "support.csv", folder / "validation.csv"]
    if make_plan(run_dir, mode, smoke) != plan:
        raise ValueError("Nguồn hoặc tập dữ liệu đã thay đổi trong lúc huấn luyện.")
    write_json(frozen, dict(key=key, folds=list(plan["splits"]), mode=mode, run_id=run_dir.name,
                            files={path.relative_to(folder).as_posix(): sha(path) for path in files}))


def event_rows(context, rows, truth, predicted, pairs_and_leftovers):
    """Một dòng cho mỗi cặp, mỗi lần bỏ sót hoặc báo nhầm, kể cả trùng một phần."""
    pairs, misses, extras = pairs_and_leftovers
    scenario = dict(zip(rows.session, rows.scenario))

    def row(g, p, status, iou=None):
        event = g if g is not None else p
        return dict(**context, session=event.session, scenario=scenario[event.session],
                    seg=event.segment, eval_block=event.block, status=status,
                    y=g.label if g else None, pred=p.label if p else None,
                    start_s=g.start if g else None, end_s=g.end if g else None,
                    pred_start_s=p.start if p else None, pred_end_s=p.end if p else None,
                    detected_s=p.alert if p else None, iou=iou,
                    delay_s=round(p.alert - g.start, 8) if g and p else None,
                    label_source="event + driving_behaviour", coverage="known_ticks",
                    interval="left_closed_right_open")

    for i, j, iou in pairs:
        yield row(truth[i], predicted[j], "matched", iou)
    for i in misses:
        yield row(truth[i], None, "missed")
    for j in extras:
        yield row(None, predicted[j], "false_alarm")


def build_reports(folder, pred, plan):
    metrics, classes, confusion, events, by_driver, scenarios = [], [], [], [], [], []
    mode = plan["mode"]
    labels = (0, *TARGETS) if mode == "continuous" else TARGETS
    unit = "window" if mode == "continuous" else "segment"
    split_map = {int(i): v["validation" if plan["smoke"] else "test"]
                 for i, v in plan["splits"].items()}
    common = dict(run_id=plan["run_id"], dataset=plan["dataset"], seed=SEED,
                  partition="validation" if plan["smoke"] else "test")
    for model in MODELS:
        subset = pred[pred.model == model]
        for scenario, group in subset.groupby("scenario"):
            valid = group.loc[group.y >= 0]
            stats, _, _ = classify_metrics(valid.y, valid.pred, labels)
            details = dict(**common, model=model, scenario=scenario, sessions=group.session.nunique(),
                           decisions=len(group), scored_sessions=valid.session.nunique(),
                           scored_drivers=valid.driver.nunique())
            scenarios.append(dict(**details, unit=unit, **stats))
            if mode == "continuous":
                truth, estimate, seconds = event_streams(group)
                stats, _, _ = detection_metrics(truth, estimate, TARGETS, seconds)
                scenarios.append(dict(**details, unit="event", **stats))
        for n, driver in [*split_map.items(), (0, "pooled")]:
            rows = subset[subset.fold == n] if n else subset
            context = dict(**common, model=model, driver=driver, fold=n)
            valid = rows[rows.y >= 0]
            summary, details, matrix = classify_metrics(valid.y, valid.pred, labels)
            metrics.append(dict(**context, unit=unit, **summary))
            classes.extend(dict(**context, unit=unit, **entry) for entry in details)
            confusion.extend(dict(**context, unit=unit, y=g, pred=p, count=matrix[i][j])
                             for i, g in enumerate(labels) for j, p in enumerate(labels))
            if mode == "continuous":
                true, predicted, seconds = event_streams(rows)
                summary, details, assignments = detection_metrics(true, predicted, TARGETS, seconds)
                metrics.append(dict(**context, unit="event", **summary))
                classes.extend(dict(**context, unit="event", **entry) for entry in details)
                if n:
                    events.extend(event_rows(context, rows, true, predicted, assignments))
            elif n:
                for row in valid.itertuples():
                    events.append(dict(**context, session=row.session, scenario=row.scenario, seg=row.seg,
                                       status="correct" if row.y == row.pred else "incorrect",
                                       y=row.y, pred=row.pred, start_s=row.start_idx/HZ, end_s=row.t,
                                       detected_s=row.t, label_source="event", coverage="labelled_segment",
                                       interval="inclusive_ticks"))
        for kind in ([unit, "event"] if mode == "continuous" else [unit]):
            group = [row for row in metrics if row["model"] == model and row["unit"] == kind
                     and row["fold"] and row["macro_f1"] is not None]
            by_driver.append(dict(**common, model=model, unit=kind, drivers=len(group),
                                  support=sum(row["support"] for row in group),
                                  macro_f1=float(np.mean([row["macro_f1"] for row in group]))
                                  if group else None,
                                  accuracy=float(np.mean([row["accuracy"] for row in group]))
                                  if group and kind != "event" else None))
    csv(folder / "metrics.csv", metrics)
    csv(folder / "metrics_per_class.csv", classes)
    csv(folder / "confusion.csv", confusion)
    csv(folder / "scores_by_driver.csv", by_driver)
    csv(folder / "metrics_by_scenario.csv", scenarios)
    if events:
        csv(folder / "events.csv", events)
    else:
        pd.DataFrame(columns=[*common, "model", "driver", "fold", "session", "seg", "status",
                              "y", "pred", "start_s", "end_s", "detected_s", "coverage",
                              "label_source"]).to_csv(folder / "events.csv", index=False)
    return by_driver, [m for m in metrics if not m["fold"]]


def verify_predictions(folder, samples, mode):
    """Đối chiếu độc lập từ Parquet đã ghi, không dựa vào JSON giao diện."""
    predictions = pd.read_parquet(folder / "predictions.parquet")
    metric_rows = pd.read_csv(folder / "metrics.csv")
    events = pd.read_csv(folder / "events.csv")
    verified = []
    for model in MODELS:
        scored = predictions.loc[(predictions.model == model) & predictions.scored]
        pooled = metric_rows[(metric_rows.model == model) & (metric_rows.driver == "pooled")]
        row = pooled.loc[pooled.unit != "event"].iloc[0]
        if int(row.support) != len(scored):
            raise ValueError("Sai số mẫu khi đối chiếu")
        if not scored.empty:
            yt, yp = scored.y.to_numpy(dtype=int), scored.pred.to_numpy(dtype=int)
            direct = f1_score(yt, yp, labels=np.unique(yt), average="macro", zero_division=0)
            if not np.isclose(direct, row.macro_f1) or not np.isclose((yt == yp).mean(), row.accuracy):
                raise ValueError("Sai F1 hoặc Accuracy khi đối chiếu")
        if mode == "continuous":
            e = events[events.model == model]
            row = pooled.loc[pooled.unit == "event"].iloc[0]
            correct = int((e.status == "matched").sum())
            if correct != row.detected or (e.status == "missed").sum() != row.missed or (
                    e.status == "false_alarm").sum() != row.false_alarms:
                raise ValueError("Sai số lượng sự kiện")
            scores = []
            for cls in TARGETS:
                n = int((e.y == cls).sum())
                if n:
                    tp = int(((e.y == cls) & (e.pred == cls)).sum())
                    scores.append(2 * tp / (n + int((e.pred == cls).sum())))
            if scores and not np.isclose(np.mean(scores), row.macro_f1):
                raise ValueError("Không tái lập được Macro-F1 sự kiện từ bảng ghép")
        verified.append(dict(model=model, scored=len(scored)))
    if predictions.duplicated(["session", "seg", "idx", "model"]).any():
        raise ValueError("Mốc dự đoán bị lặp")
    for driver, df in predictions.groupby("driver"):
        cols = ["session", "seg", "idx", "start_idx", "y"]
        expected = samples.loc[samples.driver == driver, cols].reset_index(drop=True)
        for _, decisions_by_model in df.groupby("model"):
            observed = decisions_by_model[cols].reset_index(drop=True)
            pd.testing.assert_frame_equal(expected, observed, check_dtype=False)
    return verified


def evaluate(run_dir, mode, smoke=False):
    folder = run_dir / "recognition"
    protocol, frozen = folder / "protocol.json", folder / "lock.json"
    plan = make_plan(run_dir, mode, smoke)
    if not protocol.is_file() or read_json(protocol) != plan or not cache_valid(frozen, sha(protocol), folder):
        raise ValueError("Chưa khóa tất cả các lượt hoặc đầu vào đã thay đổi")
    if cache_valid(folder / "summary.json", sha(frozen), folder):
        print("recognition: verified evaluation cache", flush=True)
        return
    ts = time.perf_counter()
    partition = "validation" if smoke else "test"
    if not (folder / "opened.json").exists():
        write_json(folder / "opened.json", {"lock": sha(frozen), "partition": partition,
                                            "first_access_unix_s": time.time()})
    samples = load_samples(folder)
    chunks = []
    for fold, split in plan["splits"].items():
        meta = read_json(folder / f"fold_{fold}.json")
        driver = split[partition]
        part = samples.loc[samples.driver == driver]
        for name in MODELS:
            spec = meta["models"][name]
            if spec["status"] != "ok":
                continue
            model = joblib.load(folder / spec["path"])
            scores = decisions(model, part)
            threshold = spec["threshold"]
            rows = thresholded(scores, threshold, spec["min_streak"])
            rows["argmax"] = scores.pred
            rows["scored"] = rows.y >= 0
            rows["threshold"] = threshold
            rows["min_streak"] = spec["min_streak"]
            rows["model"], rows["seed"], rows["fold"] = name, SEED, int(fold)
            rows["run_id"], rows["dataset"] = run_dir.name, plan["dataset"]
            rows["partition"] = partition
            chunks.append(rows)
    pred = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame(
        columns=[*META, "pred", "argmax", "confidence", "scored", "threshold", "model", "seed",
                 "fold", "run_id", "dataset", "partition", "min_streak"])
    pred.to_parquet(folder / "predictions.parquet", index=False)
    by_driver, pooled = build_reports(folder, pred, plan)
    checks = verify_predictions(folder, samples, mode)
    names = ["predictions.parquet", "metrics.csv", "metrics_per_class.csv", "confusion.csv",
             "events.csv", "scores_by_driver.csv", "metrics_by_scenario.csv", "opened.json"]
    write_json(folder / "summary.json", {
        "key": sha(frozen), "mode": mode, "run_id": run_dir.name, "partition": partition,
        "scores_by_driver": by_driver, "pooled": pooled, "recalculation": checks,
        "seconds": time.perf_counter() - ts, "files": {name: sha(folder / name) for name in names},
    })
    for row in by_driver:
        print(f"recognition {partition} {row['unit']} {row['model']} "
              f"drivers={row['drivers']} macro_f1={row['macro_f1']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--phase", choices=["train", "test"], required=True)
    parser.add_argument("--mode", choices=["continuous", "segment"], required=True)
    parser.add_argument("--smoke", action="store_true", help="Lượt 1, chấm D2 validation, không mở test")
    args = parser.parse_args()
    function = train if args.phase == "train" else evaluate
    function(args.run_dir.resolve(), args.mode, args.smoke)


if __name__ == "__main__":
    main()
