"""Trích bốn đoạn tín hiệu thật cho màn trình bày độc lập. Chỉ dùng thư viện chuẩn."""
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website/public/data"
OUT = ROOT / "website/src/story24.json"
SESSION = "20240730_Aggressive_ami_db_2_46680"
CHANNELS = ("x", "y", "z", "gx", "gy", "gz")
# Các mốc minh họa cửa sổ riêng lẻ. Chỉ phanh và vào cua còn khớp theo IoU.
SCENES = (("accel", 9391, 1, 1), ("brake", 2467, 2, 2),
          ("turn", 6081, 3, 3), ("miss", 4473, 1, 0))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, checksum=None):
    data = path.read_bytes()
    if checksum is not None:
        check(sha256(data).hexdigest() == checksum, f"Nguồn thay đổi {path.name}")
    return json.loads(data)


def clip(data, events, spec):
    kind, tick, truth, pred = spec
    source, = [v for v in data["events"] if v["start"] <= tick <= v["end"]]
    # Bảng phiên dùng cả hai đầu. Bảng chấm dùng [start, end).
    start, end = source["start"], source["end"] + 1
    ref, = [v for v in events if v["session"] == SESSION and v["start"] == start]
    check(ref["end"] == end and ref["driver"] == "D1"
          and ref["label"] == source["label"] == truth, "Sai nhãn hoặc biên sự kiện")
    first, stop = start - 50, end + 21
    i = data["idx"].index(first)
    sl = slice(i, i + stop - first)
    check(data["idx"][sl] == list(range(first, stop)), "Đoạn có mốc bị mất")
    labels, rf = data["label"][sl], data["pred"]["RF"][sl]
    check(labels[start-first:end-first] == [truth] * (end-start)
          and rf[tick-first] == pred and len(rf) == len(labels) == stop-first,
          "Không đối chiếu được nhãn với RF tại mốc đã chọn")
    if kind == "miss":
        check(ref["matches"]["RF"] is None and truth not in rf[start-first:end-first],
              "Đoạn không còn là ví dụ bỏ sót")
    result = dict(kind=kind, start=start, end=end, tick=tick, first=first)
    for axis, values in zip(CHANNELS, data["signals"], strict=True):
        window = values[sl]
        check(len(window) == stop-first and all(map(isfinite, window)), "Thiếu mẫu tín hiệu")
        result[axis] = [round(v, 6) for v in window]
    return dict(**result, truth=labels, rf=rf)


def ranking(index, gru, summary):
    ref, = [v for v in summary["results"] if v["scope"] == "macro" and v["h"] == 10]
    expected = {**ref["reference"], "GRU-6": ref["rmse"]}
    rows = [v for src in (index, gru) for v in src["forecast"] if v["driver"] == "Mean"
            and v["scenario"] == "All" and v["h"] == 10 and v["label"] == -2]
    check({v["model"] for v in rows} == set(expected) and len(expected) == 6
          and {v["n"] for v in rows} == {ref["n"]}, "Sai tập mốc hoặc mô hình")
    ranks = []
    for model, value in expected.items():
        group = [v for v in rows if v["model"] == model]
        seeds = [42,43,44] if model.startswith(("LSTM-", "GRU-")) else [0]
        check(sorted(v["seed"] for v in group) == seeds, "Thiếu hoặc lặp seed")
        metric = mean(v["rmse"] for v in group)
        check(isclose(metric, value, abs_tol=1e-12), "Sai RMSE trung bình tài xế")
        ranks.append(dict(model=model, rmse=round(metric, 6)))
    return sorted(ranks, key=lambda r: r["rmse"]), ref["n"]


def build():
    manifest = read(ROOT / "results/v22/before.json")
    index, lab, trip = [read(WEB / (name + ".json"), manifest[f"website/public/data/{name}.json"])
                        for name in ("index", "lab", SESSION)]
    gru = read(WEB / "v23/gru/index.json")
    summary = read(ROOT / "results/v23/gru/summary.json", gru["export_id"])
    sessions = index["sessions"]
    meta, = [v for v in sessions if v["session"] == SESSION]
    check(not index["smoke"] and trip["run_id"] == index["run_id"] == lab["base_run"]
          == gru["base_run"] == summary["base_run"] == "qmv1" and trip["session"] == SESSION
          and meta["driver"] == "D1" and lab["run_id"] == "qm21"
          and gru["run_id"] == "gru23" and gru["exploratory"] and summary["exploratory"]
          and {v["session"] for v in sessions} == set(gru["sessions"]), "Sai nguồn")
    clips = [clip(trip, lab["events"], spec) for spec in SCENES]
    issued = clips[1]["tick"]
    pred = trip["forecast"]["LSTM-6:42:10"][trip["idx"].index(issued)]
    check(isfinite(pred) and trip["label"][trip["idx"].index(issued+10)] == 0,
          "Không đối chiếu được dự báo")
    ranks, n = ranking(index, gru, summary)
    score, = [r for r in lab["scores"] if r["driver"] == "All" and r["model"] == "ET-hold"]
    events = len(lab["events"])
    check(events == sum(s["events"] for s in sessions) == score["detected"]+score["missed"]
          and score["detected"] == sum(v["matches"]["ET-hold"] is not None for v in lab["events"]),
          "Sai số sự kiện")
    bands = [v for v in lab["bands"] if v["h"] == 10]
    check(sum(v["n"] for v in bands) == n, "Độ phủ khác tập mốc")
    brake, = [v for v in lab["by_label"] if v["driver"] == "All" and v["h"] == 10 and v["label"] == 2]
    return dict(session=SESSION, driver=meta["driver"], trips=len(sessions),
                drivers=len({s["driver"] for s in sessions}), annotated=sum(s["annotated"] for s in sessions),
                events=events, hours=round(index["quality"]["validHours"], 6), clips=clips,
                prediction=round(pred, 6), ranking=ranks, n=n, detected=score["detected"],
                alarms=score["detected"]+score["false_alarms"],
                allCoverage=round(sum(v["hits"] for v in bands)/n, 6),
                brakeCoverage=round(brake["hits"]/brake["n"], 6))


def encode(data):
    return json.dumps(data, separators=(",", ":"), allow_nan=False).encode("utf-8")


if __name__ == "__main__":
    payload = encode(build())
    if not OUT.exists() or OUT.read_bytes() != payload:
        OUT.write_bytes(payload)
    print(f"{OUT.name} · {len(payload)} byte")
