"""Đọc kết quả đã khóa, xuất một đối tượng JSON cho bản trình bày thử."""
import csv
import json
from math import isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "website/public/data"
RUNS = ROOT / "results"
H = 10  # Dự báo trước 1 giây trên lưới 10 Hz


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with (RUNS / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def one(items, **keys):
    matches = [item for item in items if all(item[k] == v for k, v in keys.items())]
    if len(matches) != 1:
        raise ValueError(f"Cần đúng một bản ghi cho {keys}, nhận {len(matches)}")
    return matches[0]


def check(valid, detail):
    if not valid:
        raise ValueError(detail)


def demonstration(verified, ext):
    name = "20240730_Aggressive_ami_db_2_46680"
    origin = 2467
    target = origin + H
    p = one(verified["scenes"]["points"], session=name, driver="D1", model="LSTM-6",
            seed=42, origin=origin, h=H, target=target)
    trip = read(WEB / (name + ".json"))
    check(trip["session"] == name and trip["run_id"] == ext["base_run"], "Sai chuyến")
    start = origin - 49
    check(any(a <= start and target < b and seg == p["segment"]
              for a, b, seg in ext["segments"][name]), "Đoạn không liên tục")
    i, j = trip["idx"].index(start), trip["idx"].index(target)
    check(trip["idx"][i:j+1] == list(range(start, target+1)), "Thiếu mốc")
    values = trip["signals"][0][i:j+1]
    pred = trip["forecast"][f'LSTM-6:42:{H}'][j-H]
    check(isclose(p["pred"], pred, abs_tol=5.1e-8)
          and isclose(p["observed"], values[-1], abs_tol=5.1e-8)
          and isclose(p["abs_error"], abs(p["observed"] - p["pred"])), "Sai dự báo")
    return dict(driver=p["driver"], trip=name.split("_")[-1], origin=origin, target=target,
                pred=p["pred"], observed=p["observed"], error=p["abs_error"], values=values)


def events(ext):
    def scored(run, model):
        return one(rows(f"{run}/recognition/metrics.csv"), run_id=run, partition="test",
                   model=model, unit="event", driver="pooled")
    et = scored(ext["run_id"], "ET-hold")
    rf = scored(ext["base_run"], "RF")
    total = int(et["support"])
    hits, missed, false = (int(float(et[k])) for k in ("detected", "missed", "false_alarms"))
    check(total == hits + missed == int(rf["support"]), "Số sự kiện không khớp")
    for r in (et, rf):
        check(isclose(float(r["covered_hours"]) * 60, ext["scoredMinutes"]), "Sai số phút")
    return dict(total=total, hits=hits, missed=missed, false=false, reported=hits+false,
                rfHits=int(float(rf["detected"])), rfFalse=int(float(rf["false_alarms"])),
                minutes=ext["scoredMinutes"])


def forecast(ext):
    table = rows("qmv1/forecast/summary.csv")
    models = ("LSTM-6", "AR", "Persistence")
    scores = {}
    counts = set()
    for level in ("macro", "pooled"):
        group = [one(table, scope=level, driver="ALL", model=m, h=str(H)) for m in models]
        counts.update(int(r["n"]) for r in group)
        scores[level] = [float(r["rmse"]) for r in group]
        check(all(isclose(a, b) for a, b in zip(scores[level], ext["rmse"][level], strict=True)),
              "RMSE không khớp với bản web")
    scores["n"], = counts
    scores["d2"] = int(one(table, scope="driver", driver="D2", model=models[0], h=str(H))["n"])
    all_ticks = one(rows("qm21/bands/coverage.csv"), scope="pooled", driver="ALL", h=str(H))
    brake = one(rows("qm21/bands/by_label.csv"), scope="pooled", driver="ALL", h=str(H), label="2")
    (hits, n), (brake_hits, brake_n) = ext["coverage"]
    check(n == int(all_ticks["n"]) == scores["n"] and hits == int(all_ticks["hits"])
          and brake_n == int(brake["n"]) and brake_hits == int(brake["hits"]), "Sai độ phủ")
    return scores, dict(n=n, hits=hits, brakeN=brake_n, brakeHits=brake_hits)


def collect():
    index = read(WEB / "index.json")
    ext = read(WEB / "v22.json")
    verified = read(RUNS / "v22/verification.json")
    check(index["smoke"] is False and verified["status"] == "passed"
          and index["run_id"] == ext["base_run"] == verified["base_run"] == "qmv1"
          and ext["run_id"] == verified["run_id"] == "qm21", "Sai phiên bản dữ liệu")
    items = index["sessions"]
    info = dict(sessions=len(items), labeled=sum(s["annotated"] for s in items),
                drivers=len({s["driver"] for s in items}), samples=sum(s["points"] for s in items))
    stats = verified["overview"]
    check(info["sessions"] == stats["sessions"] and info["labeled"] == stats["labelled_sessions"]
          and info["drivers"] == ext["drivers"]["All"] and info["samples"] == stats["valid_ticks"],
          "Sai phạm vi tổng hợp")
    scores, coverage = forecast(ext)
    info.update(demo=demonstration(verified, ext), events=events(ext), scores=scores, coverage=coverage)
    brake = read(RUNS / "qmv1/lessons/braking.json")
    check(brake["run_id"] == index["run_id"] and brake["example"]["idx"] == info["demo"]["origin"]
          and brake["session"].endswith("_"+info["demo"]["trip"]) and brake["driver"] == info["demo"]["driver"]
          and brake["example"]["y"] == brake["example"]["pred"] == 2, "Sai minh họa phanh")
    check(brake["event"][0] <= brake["origin_s"] < brake["event"][1], "Mốc nằm ngoài sự kiện")
    return info


if __name__ == "__main__":
    print(json.dumps(collect(), ensure_ascii=True, separators=(",", ":"), allow_nan=False))
