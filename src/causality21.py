"""Replay the frozen ET detectors after altering future SMC measurements in memory."""
from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from . import et21 as et
from . import ingest
from .recognition import read_json, sha, write_json
from .rc_verify import check


SESSION = "20240730_Aggressive_ami_db_2_46680"
GAP_US = (40_000_000, 40_200_000)
KEYS = ["seg", "start_idx", "idx", "t"]
PROBS = ["p0", "p1", "p2", "p3"]
ATOL = 1e-12  # Summing 240 trees on parallel workers can change the last few bits.


def load_frozen(base, out):
    folder = out / "recognition"
    key = sha(folder / "plan.json")
    lock = sha(folder / "lock.json")
    check(et.checked(folder / "lock.json", folder, key), "Missing frozen ET model")
    check(et.checked(folder / "summary.json", folder, lock), "Missing ET results")
    check(read_json(folder / "opened.json")["key"] == lock, "Different model at evaluation")
    plan = read_json(folder / "plan.json")
    fold = read_json(folder / "fold_1.json")
    check(plan["run_id"] == out.name and plan["base"] == base.name, "Wrong run IDs")
    check(plan["base_hash"] == sha(base / "freeze.json") and
          plan["software"] == sha(Path(et.__file__)), "Changed ET or base manifest")
    check(fold["key"] == key and fold["split"] == plan["splits"]["1"] == et.rc.fold_split(1),
          "Wrong held-out driver")
    check(plan["features"] == et.FEATURES and len(set(et.FEATURES)) == 117, "Wrong features")
    manifest = read_json(base / "freeze.json")["manifest"]
    for path, expected in manifest["source"].items():
        if Path(path).name in {"ingest.py", "recognition.py"}:
            check(sha(Path(path)) == expected, "Changed preprocessing or features")
    stamp = base / "audit/verified.json"
    stored = base / "data" / f"{SESSION}.parquet"
    check(sha(stamp) == manifest["inputs"]["audit/verified.json"] and
          sha(stored) == read_json(stamp)["sessions"][SESSION], "Changed base session")
    checkpoint = folder / "fold_1.joblib"
    check(sha(checkpoint) == fold["files"][checkpoint.name], "Unexpected model weights")
    model = joblib.load(checkpoint)
    check(model.n_features_in_ == 117, "Unexpected number of features")
    hashes = dict(lock=lock, model=sha(checkpoint), plan=key, session=sha(stored),
                  predictions=sha(folder / "predictions.parquet"), script=sha(Path(__file__)))
    return model, fold["thresholds"], hashes


def drop_gap(raw, start):
    """Omit both streams on [40.0, 40.2) seconds, keeping the original clock."""
    source = []
    for ts, x in (raw[:2], raw[2:]):
        keep = (ts < start + GAP_US[0]) | (ts >= start + GAP_US[1])
        check(not keep.all(), "Gap did not remove any samples")
        source.extend((ts[keep], x[keep]))
    return tuple(source)


def perturb(raw, cutoff_us, *, before=False):
    """Only alter values strictly after cutoff or, for the reset check, strictly before."""
    changed, counts = [], {}
    for (ts, x), name, shift in zip((raw[:2], raw[2:]), ("acc", "gyro"), (30., -5.)):
        mask = ts < cutoff_us if before else ts > cutoff_us
        check(mask.any() and not mask.all(), "Perturbation requires samples on both sides")
        y = x.copy()
        y[mask] += shift
        counts[name] = int(mask.sum())
        changed.extend((ts, y))
    return tuple(changed), counts


def replay(source, spec, model, thresholds):
    data, start = ingest.align(*source)
    check(start == max(source[0][0], source[2][0]), "Changed time origin")
    # No reference labels are passed to the classifier, including at the next tick.
    rows = et.extract(data.assign(session=spec["session"], driver=spec["driver"],
                                  scenario=spec["scenario"], label=-1))
    check(not rows.empty and rows.idx.is_unique, "Missing or duplicate decisions")
    probability = et.predict(model, rows)
    reset = et.boundaries(rows)
    rows[PROBS] = probability
    rows["reset"] = reset
    for name in et.MODELS:
        rows[name] = et.decode(probability, reset, thresholds[name], name == "ET-hold")
    return data, rows


def difference(a, b, cols, tolerance=0.):
    left = a[cols].to_numpy(dtype=float)
    right = b[cols].to_numpy(dtype=float)
    check(len(left) > 0 and left.shape == right.shape, "Different or empty decision grids")
    delta = np.abs(left - right)
    maximum = float(delta.max())
    check(maximum <= tolerance, f"Difference in {cols[delta.argmax() % len(cols)]}: {maximum}")
    return maximum


def check_saved(rows, saved, thresholds, run_id):
    check(set(saved.model) == set(et.MODELS) and saved.run_id.eq(run_id).all() and
          saved.session.eq(SESSION).all() and saved.driver.eq("D1").all() and
          saved.partition.eq("test").all() and saved.fold.eq(1).all() and saved.seed.eq(42).all(),
          "Wrong saved session, run or fold")
    delta = {}
    for name in et.MODELS:
        match = saved[saved.model == name].sort_values("idx")
        check(match.threshold.eq(thresholds[name]).all(), "Changed decision threshold")
        difference(rows, match, KEYS)
        delta[name] = difference(rows, match, PROBS, ATOL)
        check(np.array_equal(rows[name], match.pred), f"Stored {name} decisions differ")
    return delta


def compare(reference, modified, tick, *, suffix=False):
    """Compare every decision up to and including tick, or the full post-gap segment."""
    def select(frame):
        return frame[frame.idx >= tick] if suffix else frame[frame.idx <= tick]

    sensors, rows = map(select, reference)
    new_sensors, new_rows = map(select, modified)
    check(tick in rows.idx.values, "Cutoff is not a decision time")
    difference(sensors, new_sensors, ["idx", "seg", "t", "source_us", "skew_us"])
    difference(rows, new_rows, [*KEYS, "reset"])
    signals = difference(sensors, new_sensors, ingest.CHANNELS + ingest.RAW_NAMES)
    features = difference(rows, new_rows, et.FEATURES)
    probs = difference(rows, new_rows, PROBS, ATOL)
    changes = {m: int((rows[m].to_numpy() != new_rows[m].to_numpy()).sum()) for m in et.MODELS}
    check(not any(changes.values()), f"Changed predictions: {changes}")
    return dict(decisions_per_model=len(rows), max_abs_signal_change=signals,
                max_abs_feature_change=features, max_abs_probability_change=probs,
                changed_decisions=changes)


def audit(base: Path, out: Path):
    from .fc_cases import get_real_session

    base, out = base.resolve(), out.resolve()
    check(base != out and not out.is_relative_to(base), "Keep base results untouched")
    model, thresholds, hashes = load_frozen(base, out)
    spec, raw = get_real_session(base, SESSION)
    check(spec["driver"] == "D1" and spec["session"] == SESSION, "Unexpected SMC session")
    start = int(max(raw[0][0], raw[2][0]))
    args = spec, model, thresholds
    original = replay(raw, *args)
    data, rows = original
    stored = pd.read_parquet(base / "data" / f"{SESSION}.parquet")
    difference(data, stored, list(data.columns))
    difference(rows, et.extract(stored), [*KEYS, *et.FEATURES])
    saved = pd.read_parquet(out / "recognition/predictions.parquet", filters=[("session", "=", SESSION)])
    saved_delta = check_saved(rows, saved, thresholds, out.name)
    cases = []
    for gap in (False, True):
        source = drop_gap(raw, start) if gap else raw
        current = replay(source, *args) if gap else original
        sensors, decisions = current
        if gap:
            check(sensors.seg.nunique() == 2 and decisions.reset.sum() == 2,
                  "Gap did not reset the filter and decoder")
            after = decisions[decisions.reset].iloc[-1]
            tick_after = int(after.idx)
            tick_before = int(decisions.loc[decisions.idx < tick_after, "idx"].max())
            check(tick_before * 100_000 < GAP_US[0] and
                  int(after.start_idx) * 100_000 >= GAP_US[1] + 2_000_000,
                  "A window used missing or warming-up samples")
            # Disturb the entire past before the dropout. A clean reset must erase it.
            past, _ = perturb(source, start + GAP_US[0], before=True)
            post = replay(past, *args)
            reset = compare(current, post, tick_after, suffix=True)
            reset["first_filtered_idx"] = int(sensors.loc[sensors.seg == after.seg, "idx"].min())
            reset["first_decision_idx"] = tick_after
            ticks = [("before_gap", tick_before), ("after_gap", tick_after)]
        else:
            ticks = [("first", int(rows.idx.min())), ("at_151_3", 1513),
                     ("at_246_7", 2467), ("last", int(rows.idx.max()))]
        for name, tick in ticks:
            altered, counts = perturb(source, start + tick * 100_000)
            modified = replay(altered, *args)
            diff = compare(current, modified, tick)
            later = decisions.idx > tick
            if later.any():
                check(not np.array_equal(decisions.loc[later, et.FEATURES],
                                         modified[1].loc[later, et.FEATURES]),
                      "No effect on later windows")
            at = decisions[decisions.idx == tick].iloc[0]
            cases.append(dict(case=name, idx=tick, t=tick/10, artificial_gap=gap,
                              altered_raw_samples=counts, later_decisions=int(later.sum()),
                              predictions={m: int(at[m]) for m in et.MODELS}, **diff))
    return dict(status="passed", run_id=out.name, reference_run=base.name, session=SESSION,
                driver="D1", fold=1, thresholds=thresholds, features=len(et.FEATURES),
                saved_decisions_per_model=len(rows), saved_max_abs_probability_error=saved_delta,
                probability_atol=ATOL, cases=cases, gap_reset=reset, sha256=hashes,
                method="Add 30 to each raw accelerometer axis and subtract 5 from each gyro axis "
                       "strictly after t. For the gap, omit [40.0,40.2) s in memory only. "
                       "Separately perturb the pre-gap history to check state reset. "
                       "The last decision has later raw samples but no later decisions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=Path("results/qmv1"))
    parser.add_argument("--out", type=Path, default=Path("results/qm21"))
    args = parser.parse_args()
    result = audit(args.base, args.out)
    write_json(args.out / "causality.json", result)
    print(result["session"], result["status"], len(result["cases"]), "cases,",
          result["saved_decisions_per_model"], "verified decisions per model")
