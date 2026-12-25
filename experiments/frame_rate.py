"""Does the motion gate cost more, or start to help, at lower frame rates? (study S6)

Frozen rules: docs/FRAME_RATE_PROTOCOL.md. SVMOT at 30 frames a second is thinned
to 15, 10 and 5 by keeping every second, third or sixth frame, once for every
possible starting frame. Lines, counter and matching are those of the finished
tests, and their time limits stay in seconds. Saved YOLOX-X detections only.

Steps, each run on its own, one data set at a time:
  python -m experiments.frame_rate labels --set svmot_test --root <root> --output <part json>
    (labelled boxes only: no detections and no tracker)
  python -m experiments.frame_rate labels --parts <json> <json> --output <json>
  python -m experiments.frame_rate check  --set svmot_test --root <root>
    (30 frames a second only, against the published results)
  python -m experiments.frame_rate run    --set svmot_test --root <root> --output <part json>
  python -m experiments.frame_rate read   --parts <json> <json> --output <json>
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Iterator
from math import ceil
from pathlib import Path

import numpy as np

import experiments.svmot_extra_scenes as extra
import experiments.svmot_gate as svmot
from experiments.aspect_gate import make_tracker
from experiments.camera_spread import scene_of
from experiments.crossing_rules import cancel_reversals
from experiments.gate_width import Refusals
from experiments.gram_rtm_gate import keep_outside
from experiments.roundabouthd_gate import crossings
from visiontrack.core.geometry import iou_matrix, xyxy_to_xyah
from visiontrack.core.kalman import KalmanBoxTracker, chi2_gating_threshold
from visiontrack.detection.base import Detection
from visiontrack.tracking.config import TrackerConfig

PROTOCOL = "docs/FRAME_RATE_PROTOCOL.md"
HERE = Path(__file__).parent
FULL = 30
STRIDE = {30: 1, 15: 2, 10: 3, 5: 6}  # frames a second -> keep every n-th frame
LOW = (15, 10, 5)
SETS = {"svmot_test": ("svmot_gate_v1_result.json", svmot.TEST_SEQUENCES),
        "svmot_extra": ("svmot_extra_scenes_v1_result.json", extra.SEQUENCES)}
ON, OFF, ASPECT_FREE = "gate_on", "gate_off", "aspect_free_gate"
SECONDS = "_seconds"  # the same gate, with the tracker's frame counts kept in seconds
CONTROL = (ON, OFF, ASPECT_FREE)
RUNS = (*CONTROL, ON + SECONDS, OFF + SECONDS)
COUNTS = ("tp", "fp", "fn")
# Labelled crossings left at each rate, one number per starting frame. From labels alone.
REFERENCE = {30: (556,), 15: (555, 552), 10: (551, 551, 546), 5: (540, 538, 535, 543, 542, 538)}
MATTERS = 2.0  # errors per 100 labelled crossings: the smallest cost or help worth a name
CHANGED = 5.0  # and the smallest change from 30 frames a second
WORKS = 0.5  # with the gate off, the tracker must still count half of the crossings
# Written before the run: the gate's cost per 100 crossings. Reported, decides nothing.
EXPECTED = {15: (18.0, 35.0), 10: (30.0, 55.0), 5: (15.0, 45.0)}


# --- fewer frames ---------------------------------------------------------------------------

def thin_boxes(boxes: dict, stride: int, start: int) -> dict:
    """Keep every ``stride``-th frame from ``start`` (0-based) and renumber them 1, 2, 3, ..."""
    return {((n - 1 - start) // stride + 1, ident): box for (n, ident), box in boxes.items()
            if n > start and (n - 1 - start) % stride == 0}


def count(centres: dict, line, mask: np.ndarray, stride: int, start: int) -> list[dict]:
    """The finished tests' counter on thinned frames.

    Crossings are found between neighbouring *kept* frames, then put back on the
    original frame numbers, so one second and 0.2 seconds mean the same at every rate.
    """
    events = keep_outside(crossings(centres, line), ~mask)
    original = [{**e, "frame": start + (e["frame"] - 1) * stride + 1} for e in events]
    return cancel_reversals(original, svmot.WINDOW)


def settings(run: str, stride: int) -> TrackerConfig:
    """Library defaults, or the same waiting times in seconds for a ``_seconds`` run."""
    default = TrackerConfig()
    if not run.endswith(SECONDS):
        return default
    return TrackerConfig(n_init=1 + ceil((default.n_init - 1) / stride),
                         max_age=ceil(default.max_age / stride))


class SplitRefusals:
    """The gate's refusals, kept apart for new tracks and confirmed tracks."""

    def __init__(self) -> None:
        self.new, self.confirmed = Refusals(), Refusals()

    def __call__(self, cost, max_cost, tracks, *rest) -> None:
        (self.confirmed if tracks[0].is_confirmed else self.new)(cost, max_cost, tracks, *rest)


def replay(run: str, frames: list[list[Detection]], stride: int) -> tuple[dict, SplitRefusals]:
    """{(kept frame, id): box} for one run on frames that are already thinned."""
    tracker = make_tracker(run.removesuffix(SECONDS), settings(run, stride))
    refusals = SplitRefusals()
    tracker._association_observer = refusals
    boxes = {}
    for n, detections in enumerate(frames, 1):
        for o in tracker.update(detections):
            boxes[(n, int(o.track_id))] = [float(v) for v in o.xyxy.tolist()]
    return boxes, refusals


# --- data -----------------------------------------------------------------------------------

def labelled(name: str, root: Path) -> Iterator[dict]:
    """One row per sequence, from the road mask and the labels only."""
    saved = json.loads((HERE / SETS[name][0]).read_text())["sequences"]
    if set(saved) != set(SETS[name][1]):
        raise ValueError("the published result covers other sequences")
    for seq in SETS[name][1]:
        frames, width, _ = svmot.seq_info(root, seq)
        mask = svmot.road_mask(root, seq)
        line_info = svmot.line_from_mask(mask)
        if line_info != saved[seq]["line"]:
            raise ValueError(f"{seq}: the line differs from the published run")
        yield {"name": seq, "count": frames, "max_px": svmot.PX_FRACTION * width, "mask": mask,
               "line": tuple(tuple(p) for p in line_info["line"]),
               "truth": svmot.gt_boxes(svmot.load_gt(root, seq)), "published": saved[seq]}


def with_detections(unit: dict, root: Path) -> dict:
    path = root / "gate-cache" / f"{unit['name']}-detections.npy"
    if svmot.sha256(path) != unit["published"]["detections"]["detections_sha256"]:
        raise ValueError(f"{unit['name']}: detections differ from the published run")
    frames: list[list[Detection]] = [[] for _ in range(unit["count"])]
    for n, x1, y1, x2, y2, score, c in np.load(path):
        frames[int(n) - 1].append(Detection(np.array([x1, y1, x2, y2]), float(score), int(c)))
    return {**unit, "frames": frames}


def reference(unit: dict, stride: int, start: int) -> list[dict]:
    truth = thin_boxes(unit["truth"], stride, start)
    return count(svmot.centres_of(truth), unit["line"], unit["mask"], stride, start)


# --- the labels step ------------------------------------------------------------------------

def new_track(before, after, kf: KalmanBoxTracker | None = None) -> str:
    """Would a track started on ``before`` accept ``after``? The first check that says no."""
    kf = kf or KalmanBoxTracker()
    a, b = np.asarray(before, dtype=float)[None], np.asarray(after, dtype=float)[None]
    if iou_matrix(a, b)[0, 0] < TrackerConfig().match_iou_thresh:
        return "overlap refuses"
    mean, cov = kf.predict(*kf.initiate(xyxy_to_xyah(a)[0]))
    refused = kf.gating_distance(mean, cov, xyxy_to_xyah(b)[0])[0] > chi2_gating_threshold(4)
    return "only the gate refuses" if refused else "accepted"


def labels(unit: dict) -> dict:
    """Crossings left at each rate, and what a brand-new track accepts at the line."""
    left = {str(rate): [len(reference(unit, stride, start)) for start in range(stride)]
            for rate, stride in STRIDE.items()}
    if left[str(FULL)] != [unit["published"]["crossings"]["reference"]]:
        raise ValueError(f"{unit['name']}: reference differs from the published run")
    kf, starts = KalmanBoxTracker(), {str(rate): {} for rate in STRIDE}
    for event in reference(unit, 1, 0):
        now = unit["truth"][(event["frame"], event["id"])]
        for rate, stride in STRIDE.items():
            before = unit["truth"].get((event["frame"] - stride, event["id"]))
            answer = "no earlier label" if before is None else new_track(before, now, kf)
            row = starts[str(rate)]
            row[answer] = row.get(answer, 0) + 1
    return {"crossings_left": left, "new_track_at_the_line": starts}


def pool_labels(parts: list[dict]) -> dict:
    """Totals over both sets, with no label frames or IDs."""
    units = [u for part in parts for u in part["units"].values()]
    left = {str(rate): [sum(u["crossings_left"][str(rate)][start] for u in units)
                        for start in range(stride)] for rate, stride in STRIDE.items()}
    if {rate: tuple(left[str(rate)]) for rate in STRIDE} != REFERENCE:
        raise ValueError("labelled crossings differ from the rules")
    answers = ("accepted", "only the gate refuses", "overlap refuses", "no earlier label")
    return {"protocol": PROTOCOL, "sequences": len(units), "crossings_left": left,
            "new_track_at_the_line": {str(rate): {
                a: sum(u["new_track_at_the_line"][str(rate)].get(a, 0) for u in units)
                for a in answers} for rate in STRIDE}}


# --- check and run --------------------------------------------------------------------------

def measure(unit: dict, run: str, stride: int, start: int, truth: dict, ref: list[dict]) -> dict:
    """One run on one thinned sequence, replayed twice and byte-identical."""
    frames = unit["frames"][start::stride]
    boxes, refusals = replay(run, frames, stride)
    digest = svmot.digest(boxes)
    if digest != svmot.digest(replay(run, frames, stride)[0]):
        raise ValueError(f"{unit['name']} {run}: repeatability mismatch")
    counted = svmot.match(ref, count(svmot.centres_of(boxes), unit["line"], unit["mask"],
                                     stride, start), unit["max_px"])
    return {**{k: counted[k] for k in COUNTS},
            "id_switches": svmot.id_switches(truth, boxes, len(frames)),
            **{f"{kind}_{what}": getattr(getattr(refusals, kind), what)
               for kind in ("new", "confirmed") for what in ("judged", "refused")},
            "output_sha256": digest}


def at_rate(unit: dict, rate: int, runs: tuple[str, ...]) -> list[dict]:
    """One row per starting frame."""
    out, stride = [], STRIDE[rate]
    for start in range(stride):
        truth, ref = thin_boxes(unit["truth"], stride, start), reference(unit, stride, start)
        out.append({"reference": len(ref),
                    "runs": {run: measure(unit, run, stride, start, truth, ref) for run in runs}})
    return out


def one_unit(unit: dict, lower_rates: bool) -> dict:
    """The lower rates run only after all three published settings match at the full rate."""
    full, saved = at_rate(unit, FULL, CONTROL), unit["published"]
    if full[0]["reference"] != saved["crossings"]["reference"]:
        raise ValueError(f"{unit['name']}: reference differs from the published run")
    for run, row in full[0]["runs"].items():
        if (row["output_sha256"], {k: row[k] for k in COUNTS}, row["id_switches"]) != (
                saved["output_sha256"][run], {k: saved["crossings"][run][k] for k in COUNTS},
                saved["id_switches"][run]):
            raise ValueError(f"{unit['name']} {run}: differs from the published run")
    rates = {str(FULL): full}
    if lower_rates:
        rates |= {str(rate): at_rate(unit, rate, RUNS) for rate in LOW}
    return rates


# --- the reading ----------------------------------------------------------------------------

def total(rows: list[dict], run: str) -> dict:
    picked = [r["runs"][run] for r in rows]
    out = {k: sum(p[k] for p in picked) for k in picked[0] if k != "output_sha256"}
    return {**out, "errors": out["fp"] + out["fn"]}


def cost(rows: list[dict], on: str = ON, off: str = OFF) -> float:
    """Extra errors with the gate on, per 100 labelled crossings. Below zero, the gate helps."""
    extra_errors = total(rows, on)["errors"] - total(rows, off)["errors"]
    return 100 * extra_errors / sum(r["reference"] for r in rows)


def judge(starts: list[list[dict]], full_cost: float, on: str = ON, off: str = OFF) -> dict:
    """The frozen readings for one rate. ``starts`` holds the sequences of each starting frame."""
    rows = [r for start in starts for r in start]
    mean, each = cost(rows, on, off), [cost(start, on, off) for start in starts]
    readable = total(rows, off)["tp"] >= WORKS * sum(r["reference"] for r in rows)
    return {"cost_per_100": round(mean, 1), "cost_by_start": [round(c, 1) for c in each],
            "readable": readable,
            "gate": ("costs" if mean >= MATTERS and min(each) > 0 else
                     "helps" if mean <= -MATTERS and max(each) < 0 else "no clear difference"),
            "against_full_rate": (
                "costs more" if mean - full_cost >= CHANGED and min(each) > full_cost else
                "costs less" if full_cost - mean >= CHANGED and max(each) < full_cost else
                "about the same")}


def overall(by_rate: dict[int, dict]) -> str:
    found = [r["against_full_rate"] for r in by_rate.values() if r["readable"]]
    if len(found) < 2:
        return "no overall reading"
    return found[0] if len(set(found)) == 1 else "it depends on the rate"


def against_expectation(by_rate: dict[int, dict]) -> dict:
    out = {}
    for rate, (low, high) in EXPECTED.items():
        value = by_rate[rate]["cost_per_100"]
        out[str(rate)] = "below" if value < low else "above" if value > high else "as expected"
    return out


def share(part: int, whole: int) -> float | None:
    return round(part / whole, 3) if whole > 0 else None


def table(starts: list[list[dict]]) -> dict:
    """Totals per run at one rate, over all starting frames."""
    rows, out = [r for start in starts for r in start], {}
    for run in rows[0]["runs"]:
        out[run] = total(rows, run)
        for kind in ("new", "confirmed"):
            judged, refused = (out[run][f"{kind}_{k}"] for k in ("judged", "refused"))
            out[run][f"{kind}_refused_per_1000"] = (round(1000 * refused / judged, 1)
                                                    if judged else None)
    gain = out[OFF]["tp"] - out[ON]["tp"]
    return {"reference": sum(r["reference"] for r in rows), "runs": out, "gate_off_gain": gain,
            "aspect_free_share_recovered": share(out[ASPECT_FREE]["tp"] - out[ON]["tp"], gain)}


def read(parts: list[dict]) -> dict:
    by_name = {p["set"]: p["units"] for p in parts}
    if len(parts) != len(SETS) or set(by_name) != set(SETS):
        raise ValueError("the reading needs one part from each data set")
    units = {seq: rates for part in by_name.values() for seq, rates in part.items()}
    if {n: set(p) for n, p in by_name.items()} != {n: set(s) for n, (_, s) in SETS.items()}:
        raise ValueError("sequences are missing")
    starts = {}
    for rate, stride in STRIDE.items():
        runs = CONTROL if rate == FULL else RUNS
        rows = [u.get(str(rate), []) for u in units.values()]
        if any(len(r) != stride or any(tuple(s["runs"]) != runs for s in r) for r in rows):
            raise ValueError(f"{rate} frames a second: a starting frame or a run is missing")
        starts[rate] = [[r[start] for r in rows] for start in range(stride)]
        if tuple(sum(r["reference"] for r in s) for s in starts[rate]) != REFERENCE[rate]:
            raise ValueError(f"{rate} frames a second: labelled crossings differ from the rules")
    full = cost(starts[FULL][0])
    main = {rate: judge(starts[rate], full) for rate in LOW}
    in_seconds = {rate: judge(starts[rate], full, ON + SECONDS, OFF + SECONDS) for rate in LOW}
    scenes = sorted({scene_of(seq) for seq in units})
    return {"protocol": PROTOCOL, "cost_at_full_rate": round(full, 1),
            "reading": overall(main), "by_rate": {str(k): v for k, v in main.items()},
            "against_expectation": against_expectation(main),
            "settings_in_seconds": {"reading": overall(in_seconds),
                                    "by_rate": {str(k): v for k, v in in_seconds.items()}},
            "cost_by_scene": {scene: {str(rate): round(cost(
                [r for seq, u in units.items() if scene_of(seq) == scene
                 for r in u[str(rate)]]), 1) for rate in STRIDE} for scene in scenes},
            "pooled": {str(rate): table(starts[rate]) for rate in STRIDE}, "units": units}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("labels", "check", "run", "read"))
    parser.add_argument("--set", choices=tuple(SETS))
    parser.add_argument("--root", type=Path)
    parser.add_argument("--parts", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.step == "read":
        result = read([json.loads(p.read_text()) for p in args.parts])
        print(result["reading"], json.dumps(result["by_rate"]))
    elif args.step == "labels" and args.parts:
        result = pool_labels([json.loads(p.read_text()) for p in args.parts])
        print(json.dumps(result["new_track_at_the_line"]))
    else:
        rows = {}
        for unit in labelled(args.set, args.root):
            if args.step == "labels":
                rows[unit["name"]] = labels(unit)
            else:
                rows[unit["name"]] = one_unit(with_detections(unit, args.root),
                                              lower_rates=args.step == "run")
                print(unit["name"], "matches the published run", flush=True)  # no counts here
        result = {"protocol": PROTOCOL, "step": args.step, "set": args.set, "units": rows}
        print(args.step, args.set, "finished:", len(rows))
    if args.output:
        args.output.write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
