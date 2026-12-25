"""Explain unmatched ET-hold acceleration intervals from the frozen Q-Motion run.

All intervals are scored, half-open ranges on the 10 Hz grid. A scored start
can be later than the raw model onset when labels were previously unavailable.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "website/public/data/v23"
MODEL = "ET-hold"
ACCEL = 1


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def tick(value):
    scaled = Decimal(value) * 10
    require(scaled.is_finite() and scaled >= 0 and int(scaled) == scaled, "Invalid 10 Hz tick")
    return int(scaled)


def classify(start, end, references):
    """Same-class overlap takes priority if several types intersect the alert."""
    require(0 <= start < end, "Invalid prediction interval")
    kind = "none"
    for lo, hi, label in references:
        require(0 <= lo < hi and label in (1, 2, 3), "Invalid reference interval")
        intersection = min(hi, end) - max(lo, start)
        if intersection <= 0:
            continue
        if label == ACCEL:
            # In this particular run no unmatched alert reached the threshold
            # and then lost a one-to-one tie. Never mislabel such a future case.
            union = max(hi, end) - min(lo, start)
            require(10 * intersection < 3 * union, "Unmatched alert reaches IoU threshold")
            kind = "same"
        elif kind == "none":
            kind = "other"
    return kind


def checked_csv(folder, name, hashes):
    source = folder / name
    require(hashlib.sha256(source.read_bytes()).hexdigest() == hashes[name],
            f"Frozen input changed: {name}")
    with source.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def extract(root=ROOT):
    results = root / "results/qm21"
    folder = results / "recognition"
    web = root / "website/public/data"
    lab = read_json(web / "lab.json")
    report = read_json(results / "verification.json")
    hashes = read_json(folder / "summary.json")["files"]
    require(report["status"] == "passed" and report["primary_iou"] == 0.3
            and lab["base_run"] == report["reference_run"] == "qmv1"
            and lab["run_id"] == report["run_id"] == "qm21", "Incompatible runs")
    require(report["inputs"]["qm21/recognition/metrics_per_class.csv"] == hashes["metrics_per_class.csv"],
            "Metrics differ from the verified run")
    metrics = checked_csv(folder, "metrics_per_class.csv", hashes)
    events = checked_csv(folder, "events.csv", hashes)
    refs = defaultdict(list)
    alarms = []
    for row in events:
        if row["model"] != MODEL:
            continue
        require(row["run_id"] == lab["run_id"] and row["partition"] == "test"
                and row["coverage"] == "known_ticks" and row["interval"] == "left_closed_right_open",
                "Wrong run or scoring protocol")
        key = (row["driver"], row["session"], int(row["seg"]), int(row["eval_block"]))
        if row["y"]:
            refs[key].append((tick(row["start_s"]), tick(row["end_s"]), int(Decimal(row["y"]))))
        if row["status"] == "false_alarm" and Decimal(row["pred"]) == ACCEL:
            start, end = tick(row["pred_start_s"]), tick(row["pred_end_s"])
            require(tick(row["detected_s"]) == start, "Replay time differs from the decision tick")
            alarms.append((key, start, end))
    truth = Counter((d, s, *ref) for (d, s, _, _), intervals in refs.items() for ref in intervals)
    exported = Counter((r["driver"], r["session"], r["start"], r["end"], r["label"]) for r in lab["events"])
    require(truth == exported, "Reference events do not agree with the web export")
    cases = []
    for key, start, end in sorted(alarms):
        driver, session, seg, block = key
        kind = classify(start, end, refs[key])
        # A stream can extend past the scored region. Replay must open on a
        # valid acceleration decision, not at the nearest labelled event.
        require(any(a <= start < end <= b and (start-a) % 2 == 0 and code == ACCEL
                    for a, b, code in lab["streams"][session][MODEL]), "Decision missing at replay tick")
        cases.append(dict(driver=driver, session=session, start=start, end=end,
                          seg=seg, block=block, kind=kind))
    require(len({(c["session"], c["start"]) for c in cases}) == len(cases), "Duplicate replay point")
    totals = Counter(c["driver"] for c in cases)
    expected = {r["driver"]: int(r["fp"]) for r in metrics if r["run_id"] == lab["run_id"]
                and r["model"] == MODEL and r["partition"] == "test"
                and r["unit"] == "event" and int(r["label"]) == ACCEL}
    require(expected.pop("pooled") == len(cases) and set(expected) == set(report["drivers"])
            and all(totals[d] == n for d, n in expected.items()), "Unmatched counts differ by driver")
    return dict(version="2.3", base_run=lab["base_run"], run_id=lab["run_id"], model=MODEL,
                label=ACCEL, iou=report["primary_iou"], source_sha256=hashes["events.csv"],
                counts=dict(Counter(c["kind"] for c in cases)), cases=cases)


if __name__ == "__main__":
    result = extract()
    DATA.mkdir(parents=True, exist_ok=True)
    output = DATA / "error_cases23.json"
    payload = json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    if not output.exists() or output.read_bytes() != payload:
        output.write_bytes(payload)
    print(f"{output.name}  {len(result['cases'])}  {result['counts']}")
