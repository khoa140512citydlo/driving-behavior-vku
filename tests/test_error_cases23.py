"""Verify the ET-hold drilldown independently from the CSV overlap classifier."""
from collections import Counter, defaultdict
from hashlib import sha256

import pytest

from src.error_cases23 import DATA, checked_csv, classify, extract, read_json, tick


def test_touching_intervals_do_not_overlap():
    assert classify(20, 40, [(0, 20, 1), (40, 45, 2)]) == "none"
    assert classify(20, 40, [(19, 21, 2), (39, 45, 3)]) == "other"
    assert classify(20, 40, [(19, 21, 2), (39, 45, 1)]) == "same"
    assert classify(20, 40, [(19, 21, 1), (39, 45, 2)]) == "same"


def test_exact_iou_boundary_is_not_mislabeled_as_an_insufficient_overlap():
    assert classify(20, 120, [(20, 49, 1)]) == "same"
    for end in (50, 51, 120):
        with pytest.raises(ValueError, match="IoU threshold"):
            classify(20, 120, [(20, end, 1)])
    with pytest.raises(ValueError, match="prediction interval"):
        classify(20, 20, [])
    assert tick("150.4") == 1504
    with pytest.raises(ValueError, match="10 Hz"):
        tick("150.46")


def test_changed_input_is_rejected(tmp_path):
    path = tmp_path / "events.csv"
    path.write_bytes(b"model\nET-hold\n")
    hashes = {path.name: sha256(path.read_bytes()).hexdigest()}
    assert checked_csv(tmp_path, path.name, hashes) == [{"model": "ET-hold"}]
    path.write_bytes(b"model\nET\n")
    with pytest.raises(ValueError, match="Frozen input changed"):
        checked_csv(tmp_path, path.name, hashes)


def test_export_agrees_with_raw_tick_labels_and_decisions():
    result = read_json(DATA / "error_cases23.json")
    assert result == extract()
    assert result["counts"] == {"none": 115, "other": 31, "same": 12}
    assert len(result["cases"]) == 158
    assert Counter(a["driver"] for a in result["cases"]) == dict(D1=18, D2=104, D3=28, D5=8)
    lab = read_json(DATA.parent / "lab.json")
    sessions = defaultdict(list)
    for case in result["cases"]:
        sessions[case["session"]].append(case)
    clipped = 0
    for session, cases in sessions.items():
        detail = read_json(DATA.parent / (session + ".json"))
        labels = dict(zip(detail["idx"], detail["label"], strict=True))
        stream = lab["streams"][session]["ET-hold"]
        starts = {a for a, _, k in stream if k == 1}
        decisions = {t for a, b, k in stream if k == 1 for t in range(a, b, 2)}
        events = [e for e in lab["events"] if e["session"] == session and e["label"] == 1]
        for case in cases:
            a, b = case["start"], case["end"]
            assert a in decisions
            clipped += a not in starts
            ticks = set(range(a, b))
            observed = {labels[t] for t in ticks}
            assert -1 not in observed
            expected = "same" if 1 in observed else "none" if observed == {0} else "other"
            assert case["kind"] == expected
            same = [set(range(e["start"], e["end"])) for e in events]
            best = max((len(ticks & other)/len(ticks | other) for other in same), default=0)
            assert best < .3 and (best > 0) == (expected == "same")
    # The first scored tick can differ from the onset of a longer model stream.
    assert clipped == 17
