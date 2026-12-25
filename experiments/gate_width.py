"""How much of the motion gate's cost comes from its limit? Five fixed limits.

Frozen rules: docs/GATE_WIDTH_PROTOCOL.md. Everything but the limit is the
library default, and the lines, counters and matching are those of the finished
gate tests. Saved YOLOX-X detections only: no detector runs, nothing is
downloaded, and no value is recommended from the result.

Steps, each run on its own, one data set at a time:
  python -m experiments.gate_width check --set svmot_test --root <root>
    (published settings only; a new limit is never built)
  python -m experiments.gate_width run   --set svmot_test --root <root> --output <part json>
  python -m experiments.gate_width read  --parts <json> <json> <json> --output <json>
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Iterator
from pathlib import Path

import numpy as np

import experiments.svmot_extra_scenes as extra
import experiments.svmot_gate as svmot
from experiments.count_reliability_part_a import RHD_CAMERAS, load_rhd_boxes
from experiments.roundabouthd_gate import LINES, crossings
from experiments.roundabouthd_threshold import LINE as C002_LINE
from experiments.roundabouthd_threshold import load_detections
from experiments.roundabouthd_threshold import match as rhd_match
from experiments.vehicle_motion_settings_confirm import PREFER_MARGIN
from visiontrack.detection.base import Detection
from visiontrack.tracking.config import TrackerConfig
from visiontrack.tracking.tracker import ByteTracker

PROTOCOL = "docs/GATE_WIDTH_PROTOCOL.md"
HERE = Path(__file__).parent
TODAY, NO_GATE = "9.4877", "no gate"
NEW = {"13.28": 13.28, "18.47": 18.47, "50": 50.0}  # the only new limits that may run
LIMITS = (TODAY, *NEW, NO_GATE)
PUBLISHED_AS = {TODAY: "gate_on", NO_GATE: "gate_off"}
SETS = ("roundabouthd", "svmot_test", "svmot_extra")
DEVELOPMENT = "c002"  # shown apart: the aspect-free gate was developed on it
WIDEST, TEXTBOOK = "50", "18.47"
NEARLY_ALL, HALF = 0.9, 0.5
# Written before the run: expected share recovered. Reported, decides nothing.
EXPECTED = {"13.28": (0.25, 0.45), "18.47": (0.35, 0.60), "50": (0.70, 0.90)}
COUNTS = ("tp", "fp", "fn")


def make(limit: str) -> ByteTracker:
    """The default tracker with one thing changed: the gate's limit."""
    if limit == NO_GATE:
        return ByteTracker(TrackerConfig(use_mahalanobis_gating=False))
    tracker = ByteTracker()
    if limit != TODAY:
        tracker._gate = NEW[limit]
    return tracker


class Refusals:
    """Counts the pairings the gate judged, and those only the gate refused."""

    def __init__(self) -> None:
        self.judged = self.refused = 0

    def __call__(self, cost, max_cost, tracks, dets, ious, iou_thresh, class_mismatch,
                 gating_d2, gate_thresh, result) -> None:
        if gate_thresh is None:
            return
        eligible = ious >= iou_thresh
        if class_mismatch is not None:
            eligible = eligible & ~class_mismatch
        self.judged += int(eligible.sum())
        self.refused += int((eligible & (gating_d2 > gate_thresh)).sum())


def replay(limit: str, frames: list[list[Detection]]) -> tuple[dict, Refusals]:
    """{(frame, id): box} for one limit, from per-frame detections."""
    tracker, refusals = make(limit), Refusals()
    tracker._association_observer = refusals
    boxes = {}
    for n, detections in enumerate(frames, 1):
        for o in tracker.update(detections):
            boxes[(n, int(o.track_id))] = [float(v) for v in o.xyxy.tolist()]
    return boxes, refusals


# --- data: one row per camera or sequence ---------------------------------------------------

def _published_row(crossing: dict, digest: str, switches: int | None = None) -> dict:
    return {"counts": {k: crossing[k] for k in COUNTS}, "digest": digest, "switches": switches}


def roundabouthd(root: Path) -> Iterator[dict]:
    saved = json.loads((HERE / "count_reliability_part_a_v1_result.json").read_text())["results"]
    lines = dict(LINES, c002=C002_LINE)
    for cam in RHD_CAMERAS:
        rows = load_detections(root / "detection" / cam / "labels_xy")
        truth = load_rhd_boxes(root / "labels" / f"images{cam}_SCT_GT.txt")
        reference = crossings(svmot.centres_of(truth), lines[cam])
        published = {limit: saved[f"roundabouthd/{cam}"][name]
                     for limit, name in PUBLISHED_AS.items()}
        if len(reference) != published[TODAY]["reference"]:
            raise ValueError(f"{cam}: reference differs from the published run")
        yield {"name": cam, "reference": len(reference),
               "frames": [[Detection(np.array(r["xyxy"]), r["score"], r["class_id"])
                           for r in frame] for frame in rows],
               "count": lambda b, ref=reference, line=lines[cam]:
                   rhd_match(ref, crossings(svmot.centres_of(b), line)),
               "switches": None,
               "published": {limit: _published_row(row, row["output_sha256"][cam])
                             for limit, row in published.items()}}


def _svmot(root: Path, result_file: str, sequences: tuple[str, ...]) -> Iterator[dict]:
    saved = json.loads((HERE / result_file).read_text())["sequences"]
    if set(saved) != set(sequences):
        raise ValueError("the published result covers other sequences")
    for seq in sequences:
        row, path = saved[seq], root / "gate-cache" / f"{seq}-detections.npy"
        if svmot.sha256(path) != row["detections"]["detections_sha256"]:
            raise ValueError(f"{seq}: detections differ from the published run")
        count, width, _ = svmot.seq_info(root, seq)
        frames: list[list[Detection]] = [[] for _ in range(count)]
        for n, x1, y1, x2, y2, score, c in np.load(path):
            frames[int(n) - 1].append(
                Detection(np.array([x1, y1, x2, y2]), float(score), int(c)))
        mask = svmot.road_mask(root, seq)
        line_info = svmot.line_from_mask(mask)
        line = tuple(tuple(p) for p in line_info["line"])
        truth = svmot.gt_boxes(svmot.load_gt(root, seq))
        reference = svmot.count(svmot.centres_of(truth), line, mask)
        if line_info != row["line"] or len(reference) != row["crossings"]["reference"]:
            raise ValueError(f"{seq}: line or reference differs from the published run")
        yield {"name": seq, "reference": len(reference), "frames": frames,
               "count": lambda b, ref=reference, line=line, mask=mask, width=width:
                   svmot.match(ref, svmot.count(svmot.centres_of(b), line, mask),
                               svmot.PX_FRACTION * width),
               "switches": lambda b, truth=truth, count=count:
                   svmot.id_switches(truth, b, count),
               "published": {limit: _published_row(row["crossings"][v], row["output_sha256"][v],
                                                   row["id_switches"][v])
                             for limit, v in PUBLISHED_AS.items()}}


def units(name: str, root: Path) -> Iterator[dict]:
    if name == "roundabouthd":
        return roundabouthd(root)
    if name == "svmot_test":
        return _svmot(root, "svmot_gate_v1_result.json", svmot.TEST_SEQUENCES)
    return _svmot(root, "svmot_extra_scenes_v1_result.json", extra.SEQUENCES)


# --- check and run --------------------------------------------------------------------------

def measure(unit: dict, limit: str) -> dict:
    """One limit on one unit, replayed twice and byte-identical."""
    boxes, refusals = replay(limit, unit["frames"])
    digest = svmot.digest(boxes)
    if digest != svmot.digest(replay(limit, unit["frames"])[0]):
        raise ValueError(f"{unit['name']} {limit}: repeatability mismatch")
    counted = unit["count"](boxes)
    return {**{k: counted[k] for k in COUNTS},
            "id_switches": unit["switches"](boxes) if unit["switches"] else None,
            "judged": refusals.judged, "refused": refusals.refused, "output_sha256": digest}


def one_unit(unit: dict, new_limits: bool) -> dict:
    """The new limits run only after both published settings match."""
    rows = {}
    for limit in PUBLISHED_AS:
        row, saved = measure(unit, limit), unit["published"][limit]
        if (row["output_sha256"], {k: row[k] for k in COUNTS}, row["id_switches"]) != (
                saved["digest"], saved["counts"], saved["switches"]):
            raise ValueError(f"{unit['name']} {limit}: differs from the published run")
        rows[limit] = row
    if new_limits:
        rows |= {limit: measure(unit, limit) for limit in NEW}
    return {"reference": unit["reference"],
            "limits": {limit: rows[limit] for limit in LIMITS if limit in rows}}


def replay_set(name: str, root: Path, new_limits: bool) -> dict:
    out = {}
    for unit in units(name, root):
        out[unit["name"]] = one_unit(unit, new_limits)
        print(unit["name"], "matches the published run", flush=True)  # no counts are shown here
    return out


# --- the reading ----------------------------------------------------------------------------

def pool(rows: list[dict]) -> dict:
    """Totals per limit, and the share of the no-gate gain each limit recovers."""
    out = {}
    for limit in LIMITS:
        picked = [r["limits"][limit] for r in rows]
        total = {k: sum(p[k] for p in picked) for k in (*COUNTS, "judged", "refused")}
        switches = [p["id_switches"] for p in picked]
        total["errors"] = total["fp"] + total["fn"]
        total["id_switches"] = None if None in switches else sum(switches)
        out[limit] = total
    gain = out[NO_GATE]["tp"] - out[TODAY]["tp"]
    for total in out.values():
        judged = total["judged"]
        total["refused_per_1000"] = round(1000 * total["refused"] / judged, 1) if judged else None
        total["recovered"] = total["tp"] - out[TODAY]["tp"]
        total["share_recovered"] = round(total["recovered"] / gain, 3) if gain > 0 else None
    return {"reference": sum(r["reference"] for r in rows), "gain": gain, "limits": out}


def judge(pooled: dict) -> dict:
    """The three frozen readings for one group of units."""
    gain, limits = pooled["gain"], pooled["limits"]
    if gain <= 0:
        raise ValueError("switching the gate off recovers nothing here, so there is no share")
    widest, none = limits[WIDEST]["recovered"], limits[NO_GATE]
    missed = [limits[limit]["fn"] for limit in LIMITS]
    return {
        "main": ("only the limit" if widest >= NEARLY_ALL * gain else
                 "the gate itself" if widest < HALF * gain else "both"),
        "textbook_limit_recovers_half": limits[TEXTBOOK]["recovered"] >= HALF * gain,
        "beats_no_gate": [limit for limit in LIMITS[:-1]
                          if limits[limit]["errors"] <= PREFER_MARGIN * none["errors"]
                          and limits[limit]["fp"] <= none["fp"]],
        "missed_never_rises": all(b <= a for a, b in zip(missed, missed[1:], strict=False))}


def against_expectation(pooled: dict) -> dict:
    out = {}
    for limit, (low, high) in EXPECTED.items():
        share = pooled["limits"][limit]["recovered"] / pooled["gain"]
        out[limit] = "below" if share < low else "above" if share > high else "as expected"
    return out


def expected_units() -> dict:
    return {"roundabouthd": set(RHD_CAMERAS), "svmot_test": set(svmot.TEST_SEQUENCES),
            "svmot_extra": set(extra.SEQUENCES)}


def read(parts: list[dict]) -> dict:
    by_name = {p["set"]: p["units"] for p in parts}
    if len(parts) != len(SETS) or set(by_name) != set(SETS):
        raise ValueError("the reading needs one part from each data set")
    for name, rows in by_name.items():
        if set(rows) != expected_units()[name]:
            raise ValueError(f"{name}: cameras or sequences are missing")
        if any(tuple(r["limits"]) != LIMITS for r in rows.values()):
            raise ValueError(f"{name}: a limit is missing")
    tests = {name: [r for unit, r in by_name[name].items() if unit != DEVELOPMENT]
             for name in SETS}
    groups = {"all": [r for rows in tests.values() for r in rows], **tests}
    pooled = {name: pool(rows) for name, rows in groups.items()}
    readings = {name: judge(p) for name, p in pooled.items()}
    return {"protocol": PROTOCOL, "limits": list(LIMITS), "reading": readings["all"],
            "against_expectation": against_expectation(pooled["all"]),
            "sets_agree": len({readings[name]["main"] for name in SETS}) == 1,
            "readings_by_set": {name: readings[name] for name in SETS},
            "pooled": pooled,
            "development_only": {DEVELOPMENT: pool([by_name["roundabouthd"][DEVELOPMENT]])},
            "units": {name: by_name[name] for name in SETS}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("check", "run", "read"))
    parser.add_argument("--set", choices=SETS)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--parts", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.step == "read":
        result = read([json.loads(p.read_text()) for p in args.parts])
        print(json.dumps(result["reading"]), "| sets agree:", result["sets_agree"])
    else:
        rows = replay_set(args.set, args.root, new_limits=args.step == "run")
        result = {"protocol": PROTOCOL, "step": args.step, "set": args.set, "units": rows}
        print(args.step, args.set, "finished:", len(rows))
    if args.output:
        args.output.write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
