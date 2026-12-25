"""Kiểm thử tích hợp trên lần chạy thật qmv1, không gọi lại hàm chia hay chuẩn hóa."""
from pathlib import Path
import hashlib
import json

import joblib
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pytest


ROOT = Path(__file__).resolve().parents[1] / "results" / "qmv1"
FC = ROOT / "forecast"
RC = ROOT / "recognition"
DRIVERS = {"D1", "D2", "D3", "D4", "D5"}
AXES = ["acc_x", "acc_y", "acc_z", "gyro_x", "gyro_y", "gyro_z"]
pytestmark = pytest.mark.skipif(
    not all(p.is_file() for p in [ROOT / "freeze.json", RC / "summary.json", FC / "SUCCESS.json"]),
    reason="Cần lần chạy qmv1 đã hoàn tất cả hai nhánh trên Q-Motion",
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


@pytest.fixture(scope="module")
def real_data():
    lock = read(ROOT / "freeze.json")["manifest"]
    assert lock["run_id"] == "qmv1" and lock["scope"] == "out_of_fold"
    for name, digest in lock["inputs"].items():
        assert sha(ROOT / name) == digest
    rc_hashes = read(RC / "lock.json")["files"]
    fc_hashes = read(FC / "frozen.json")["hashes"]
    assert sha(RC / "protocol.json") == rc_hashes["protocol.json"]
    assert sha(FC / "plan.json") == fc_hashes["plan.json"]
    sources = read(FC / "plan.json")["data"]
    assert sources == read(RC / "protocol.json")["data_sha256"]
    assert set(sources) == {p.name for p in (ROOT / "data").glob("*.parquet")}
    frames = {}
    for fn, fingerprint in sources.items():
        f = ROOT / "data" / fn
        assert sha(f) == fingerprint
        d = pd.read_parquet(f, columns=[*AXES, "driver", "session", "seg", "idx", "t", "source_us", "label"])
        assert set(d.session) == {f.stem}
        assert d.driver.nunique() == 1 and d.driver.iloc[0] in DRIVERS
        assert (np.diff(d.idx) > 0).all()
        np.testing.assert_allclose(d.idx / 10, d.t, rtol=0, atol=1e-9)
        age = d.idx * 100_000 - d.source_us
        assert age.between(0, 50_000).all()
        frames[f.stem] = d
    return frames


def test_registered_folds_are_disjoint_and_exhaustive(real_data):
    split = pd.read_csv(ROOT / "audit" / "split.csv")
    assert set(split.fold) == {1, 2, 3, 4, 5}
    assert not split.duplicated(["fold", "session"]).any()
    assert split[split.partition == "test"].session.value_counts().eq(1).all()
    owners = {name: d.driver.iloc[0] for name, d in real_data.items()}
    assert set(owners.values()) == DRIVERS
    rc, fc = read(RC / "protocol.json")["splits"], read(FC / "plan.json")["folds"]
    for fold, rows in split.groupby("fold"):
        test, val = f"D{fold}", f"D{fold%5 + 1}"
        train = sorted(DRIVERS - {test, val})
        assert dict(zip(rows.session, rows.driver, strict=True)) == owners
        assert set(rows.partition) == {"test", "val", "train"}
        assert set(rows.loc[rows.partition == "train", "driver"]) == set(train)
        assert set(rows.loc[rows.partition == "val", "driver"]) == {val}
        assert set(rows.loc[rows.partition == "test", "driver"]) == {test}
        assert rc[str(fold)] == {"train": train, "validation": val, "test": test}
        assert fc[str(fold)] == {"train": train, "validation": [val], "test": [test]}


def segments(df):
    cuts = (np.diff(df.idx) != 1) | (np.diff(df.seg) != 0)
    return np.split(np.arange(len(df)), np.flatnonzero(cuts) + 1)


@pytest.fixture(scope="module")
def labelled_features(real_data):
    """Chỉ lấy đúng cửa sổ đã có nhãn tại mốc cuối để tính lại scaler LR."""
    cols = read(RC / "protocol.json")["features"]
    hashes = read(RC / "lock.json")["files"]
    inventory = pd.read_csv(RC / "inventory.csv")
    assert inventory.session.is_unique and set(inventory.session) == set(real_data)
    data = {driver: [] for driver in DRIVERS}
    for row in inventory.itertuples():
        fn = "samples/" + row.cache_file
        assert sha(RC / fn) == hashes[fn]
        features = pd.read_parquet(RC / fn)
        raw = real_data[row.session]
        ends = np.concatenate([s[19::2] for s in segments(raw)])
        assert set(features.driver) == {raw.driver.iloc[0]}
        assert set(features.session) == {row.session}
        np.testing.assert_array_equal(features.idx, raw.idx.to_numpy()[ends])
        np.testing.assert_array_equal(features.start_idx, raw.idx.to_numpy()[ends - 19])
        np.testing.assert_array_equal(features.seg, raw.seg.to_numpy()[ends])
        np.testing.assert_array_equal(features.y, raw.label.to_numpy()[ends])
        known = raw.label.to_numpy()[ends] >= 0
        if known.any():
            data[row.driver].append(features.loc[known, cols].to_numpy(dtype=float))
    return data


@pytest.mark.parametrize("fold", range(1, 6))
def test_train_only_scalers_for_both_tasks(real_data, labelled_features, fold):
    train = sorted(DRIVERS - {f"D{fold}", f"D{fold % 5 + 1}"})
    # LSTM chuẩn hóa theo toàn bộ điểm thuộc các đoạn dài ít nhất 50 + 20 mẫu.
    signals = [d[AXES].to_numpy()[s] for d in real_data.values() if d.driver.iloc[0] in train
               for s in segments(d) if len(s) >= 70]
    x = np.concatenate(signals)
    fn = f"fold{fold}/scaler.json"
    assert sha(FC / fn) == read(FC / "frozen.json")["hashes"][fn]
    scaler = read(FC / fn)
    assert (scaler["n"], scaler["segments"]) == (len(x), len(signals))
    np.testing.assert_allclose(scaler["mean"], x.mean(axis=0), atol=1e-10, rtol=1e-10)
    np.testing.assert_allclose(scaler["std"], x.std(axis=0), atol=1e-10, rtol=1e-10)
    z = np.concatenate([part for driver in train for part in labelled_features[driver]])
    fn = f"fold_{fold}_LR.joblib"
    assert sha(RC / fn) == read(RC / "lock.json")["files"][fn]
    standard = joblib.load(RC / fn)[0]
    assert standard.n_samples_seen_ == len(z)
    np.testing.assert_allclose(standard.mean_, z.mean(axis=0), atol=1e-10, rtol=1e-10)
    np.testing.assert_allclose(standard.var_, z.var(axis=0), atol=1e-10, rtol=1e-10)


def test_every_recognition_decision_is_out_of_fold(real_data):
    pred = pd.read_parquet(RC / "predictions.parquet")
    assert set(pred.run_id) == {"qmv1"} and set(pred.partition) == {"test"}
    assert set(pred.model) == {"LR", "RF", "Majority"}
    assert set(pred.session) == set(real_data)
    assert pred.driver.eq("D" + pred.fold.astype(str)).all()
    assert pred.scored.eq(pred.y >= 0).all()
    np.testing.assert_allclose(pred.idx / 10, pred.t, rtol=0, atol=1e-9)
    for name, rows in pred.groupby("session"):
        d = real_data[name]
        ends = np.concatenate([s[19::2] for s in segments(d)])
        assert set(rows.driver) == {d.driver.iloc[0]} and rows.model.nunique() == 3
        for _, part in rows.groupby("model"):
            np.testing.assert_array_equal(part.idx, d.idx.to_numpy()[ends])
            np.testing.assert_array_equal(part.start_idx, d.idx.to_numpy()[ends - 19])
            np.testing.assert_array_equal(part.y, d.label.to_numpy()[ends])


def test_all_target_timestamps_and_labels_match_held_out_trip(real_data):
    """Kiểm tra từng lô Parquet để không nạp hàng triệu dự đoán đồng thời."""
    file = pq.ParquetFile(FC / "predictions.parquet")
    seen = set()
    for k in range(file.num_row_groups):
        batch = file.read_row_group(k, columns=["session", "driver", "fold", "partition", "seg", "idx",
                                                "target_idx", "origin_t", "target_t", "h", "label", "y"])
        session, = pc.unique(batch["session"]).to_pylist()
        h, = pc.unique(batch["h"]).to_pylist()
        assert (session, h) not in seen
        seen.add((session, h))
        raw = real_data[session]
        driver = raw.driver.iloc[0]
        assert pc.unique(batch["driver"]).to_pylist() == [driver]
        assert pc.unique(batch["fold"]).to_pylist() == [int(driver[1:])]
        assert pc.unique(batch["partition"]).to_pylist() == ["test"]
        origins = np.concatenate([s[49:-h] for s in segments(raw)])
        # Persistence, AR, ARIMA và ba seed cho mỗi cấu hình LSTM.
        ix = np.tile(origins, 9)
        assert len(ix) == len(batch)
        np.testing.assert_array_equal(batch["seg"].to_numpy(), raw.seg.to_numpy()[ix])
        np.testing.assert_array_equal(batch["idx"].to_numpy(), raw.idx.to_numpy()[ix])
        np.testing.assert_array_equal(batch["target_idx"].to_numpy(), raw.idx.to_numpy()[ix+h])
        np.testing.assert_array_equal(batch["label"].to_numpy(), raw.label.to_numpy()[ix+h])
        np.testing.assert_array_equal(batch["y"].to_numpy(), raw.acc_x.to_numpy()[ix+h])
        np.testing.assert_array_equal(batch["origin_t"].to_numpy(), raw.t.to_numpy()[ix])
        np.testing.assert_array_equal(batch["target_t"].to_numpy(), raw.t.to_numpy()[ix+h])
        np.testing.assert_allclose(batch["target_t"].to_numpy() - batch["origin_t"].to_numpy(),
                                   h/10, atol=1e-9, rtol=0)
    assert seen == {(name, h) for name in real_data for h in (5, 10, 20)}
