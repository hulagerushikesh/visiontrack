"""Does the gate still cost more on slower video once it allows for the wider gaps? (study S7)

Frozen rules: docs/SLOW_VIDEO_GATE_PROTOCOL.md. Follows study S6, which thinned SVMOT
from 30 frames a second to 15 and 10 and left the tracker's settings alone. Here the gate
is widened in two fixed ways: the filter is told how much time has passed, or the allowed
miss grows with the gap. Frames, lines, counter, matching and the measure are those of S6
(experiments/frame_rate.py). Saved YOLOX-X detections only.

Steps, each run on its own, one data set at a time:
  python -m experiments.slow_video_gate labels --set svmot_test --root <root> --output <part json>
    (labelled boxes only: no detections and no tracker)
  python -m experiments.slow_video_gate labels --parts <json> <json> --output <json>
  python -m experiments.slow_video_gate check  --set svmot_test --root <root>
    (known results only: a widened gate never sees a lower rate)
  python -m experiments.slow_video_gate run    --set svmot_test --root <root> --output <part json>
  python -m experiments.slow_video_gate read   --parts <json> <json> --output <json>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import experiments.frame_rate as s6
import experiments.svmot_gate as svmot
from experiments.aspect_gate import GATE_3DOF, AspectFreeGateKalman
from experiments.camera_spread import scene_of
from visiontrack.core.geometry import iou_matrix, xyxy_to_xyah
from visiontrack.core.kalman import KalmanBoxTracker, chi2_gating_threshold
from visiontrack.detection.base import Detection
from visiontrack.tracking.config import TrackerConfig
from visiontrack.tracking.tracker import ByteTracker

PROTOCOL = "docs/SLOW_VIDEO_GATE_PROTOCOL.md"
S6_RESULT = Path(__file__).parent / "frame_rate_v1_result.json"
RATES = (15, 10)  # S6 could not read 5 frames a second, even with the gate off
TIMED_ON, TIMED_OFF = "timed_gate_on", "timed_gate_off"
TIMED_ASPECT_FREE, WIDE = "timed_aspect_free_gate", "wide_gate_on"
NEW = (TIMED_ON, TIMED_OFF, TIMED_ASPECT_FREE, WIDE)
# At 30 frames a second nothing is widened, so each new run must equal a published one.
SAME_AT_FULL_RATE = {TIMED_ON: s6.ON, TIMED_OFF: s6.OFF,
                     TIMED_ASPECT_FREE: s6.ASPECT_FREE, WIDE: s6.ON}
FULL_COST = 15.3  # S6: the gate's cost per 100 labelled crossings at 30 frames a second
S6_COST = {15: 45.7, 10: 67.5}
HALF = 0.5
READINGS = ("loss gone", "growth gone", "at most half", "still there")  # best for the gate first
# Each widened gate against no gate, with the same filter on both sides. Both decide.
DECIDE = {"timed": (TIMED_ON, TIMED_OFF), "wide": (WIDE, s6.OFF)}
BESIDE = {"timed_against_usual_gate_off": (TIMED_ON, s6.OFF),
          "timed_aspect_free": (TIMED_ASPECT_FREE, TIMED_OFF)}
# Written before the run: the cost per 100 crossings. Reported, decides nothing.
EXPECTED = {"timed": {15: (18.0, 38.0), 10: (22.0, 48.0)},
            "wide": {15: (1.0, 10.0), 10: (1.0, 10.0)}}


# --- the widened gates ----------------------------------------------------------------------

class _Timed:
    """The library's filter, stepped once for every original frame that has passed.

    Speeds stay in pixels per original frame. The uncertainty grows over the gap as it
    would for a vehicle that was not seen in the dropped frames. No number is tuned.
    """

    def __init__(self, steps: int) -> None:
        super().__init__()
        self.steps = steps

    def predict(self, mean, covariance):
        for _ in range(self.steps):
            mean, covariance = super().predict(mean, covariance)
        return mean, covariance


class TimedKalman(_Timed, KalmanBoxTracker):
    pass


class TimedAspectFreeKalman(_Timed, AspectFreeGateKalman):
    pass


def make(run: str, stride: int) -> ByteTracker:
    """The default tracker, with only the filter's clock or the gate's limit changed."""
    tracker = ByteTracker(TrackerConfig(use_mahalanobis_gating=run != TIMED_OFF))
    if run == WIDE:  # the usual filter; a miss may be ``stride`` times as large
        tracker._gate = tracker._gate * stride ** 2
    elif run == TIMED_ASPECT_FREE:
        tracker.kf, tracker._gate = TimedAspectFreeKalman(stride), GATE_3DOF
    elif run in (TIMED_ON, TIMED_OFF):
        tracker.kf = TimedKalman(stride)
    else:
        raise ValueError(f"unknown run: {run!r}")
    return tracker


def replay(run: str, frames: list[list[Detection]], stride: int) -> tuple[dict, s6.SplitRefusals]:
    """{(kept frame, id): box} for one run on frames that are already thinned."""
    if run in s6.RUNS:
        return s6.replay(run, frames, stride)
    tracker, refusals, boxes = make(run, stride), s6.SplitRefusals(), {}
    tracker._association_observer = refusals
    for n, detections in enumerate(frames, 1):
        for o in tracker.update(detections):
            boxes[(n, int(o.track_id))] = [float(v) for v in o.xyxy.tolist()]
    return boxes, refusals


# --- the labels step ------------------------------------------------------------------------

def new_track(before, after, stride: int, run: str) -> str:
    """Would a track started on ``before`` accept ``after``, ``stride`` frames later?"""
    a, b = np.asarray(before, dtype=float)[None], np.asarray(after, dtype=float)[None]
    if iou_matrix(a, b)[0, 0] < TrackerConfig().match_iou_thresh:
        return "overlap refuses"
    kf = KalmanBoxTracker() if run in (s6.ON, WIDE) else TimedKalman(stride)
    limit = chi2_gating_threshold(4) * (stride ** 2 if run == WIDE else 1)
    distance = kf.gating_distance(*kf.predict(*kf.initiate(xyxy_to_xyah(a)[0])), xyxy_to_xyah(b)[0])
    return "only the gate refuses" if distance[0] > limit else "accepted"


def labels(unit: dict) -> dict:
    """What a brand-new track accepts at the line, with the usual and the two wider gates."""
    out = {str(rate): {run: {} for run in (s6.ON, TIMED_ON, WIDE)} for rate in RATES}
    for event in s6.reference(unit, 1, 0):
        now = unit["truth"][(event["frame"], event["id"])]
        for rate in RATES:
            stride = s6.STRIDE[rate]
            before = unit["truth"].get((event["frame"] - stride, event["id"]))
            for run, row in out[str(rate)].items():
                answer = ("no earlier label" if before is None
                          else new_track(before, now, stride, run))
                row[answer] = row.get(answer, 0) + 1
    return out


def pool_labels(parts: list[dict]) -> dict:
    units = [u for part in parts for u in part["units"].values()]
    answers = ("accepted", "only the gate refuses", "overlap refuses", "no earlier label")
    return {"protocol": PROTOCOL, "sequences": len(units), "new_track_at_the_line": {
        str(rate): {run: {a: sum(u[str(rate)][run].get(a, 0) for u in units) for a in answers}
                    for run in (s6.ON, TIMED_ON, WIDE)} for rate in RATES}}


# --- check and run --------------------------------------------------------------------------

def measure(unit: dict, run: str, stride: int, start: int, truth: dict, ref: list[dict]) -> dict:
    """One run on one thinned sequence, replayed twice and byte-identical. As in S6."""
    frames = unit["frames"][start::stride]
    boxes, refusals = replay(run, frames, stride)
    digest = svmot.digest(boxes)
    if digest != svmot.digest(replay(run, frames, stride)[0]):
        raise ValueError(f"{unit['name']} {run}: repeatability mismatch")
    counted = svmot.match(ref, s6.count(svmot.centres_of(boxes), unit["line"], unit["mask"],
                                        stride, start), unit["max_px"])
    return {**{k: counted[k] for k in s6.COUNTS},
            "id_switches": svmot.id_switches(truth, boxes, len(frames)),
            **{f"{kind}_{what}": getattr(getattr(refusals, kind), what)
               for kind in ("new", "confirmed") for what in ("judged", "refused")},
            "output_sha256": digest}


def at_rate(unit: dict, rate: int, runs: tuple[str, ...]) -> list[dict]:
    """One row per starting frame."""
    out, stride = [], s6.STRIDE[rate]
    for start in range(stride):
        truth = s6.thin_boxes(unit["truth"], stride, start)
        ref = s6.reference(unit, stride, start)
        out.append({"reference": len(ref),
                    "runs": {run: measure(unit, run, stride, start, truth, ref) for run in runs}})
    return out


def controls(unit: dict, known: dict) -> None:
    """Two known results must come back before anything new runs.

    At 30 frames a second every new run equals its published twin. At 15 and 10 the usual
    gate on and gate off equal the ones recorded in S6.
    """
    name = unit["name"]
    full, saved = at_rate(unit, s6.FULL, NEW)[0], known[str(s6.FULL)][0]
    if full["reference"] != saved["reference"]:
        raise ValueError(f"{name}: reference differs from S6")
    for run, twin in SAME_AT_FULL_RATE.items():
        if full["runs"][run] != saved["runs"][twin]:
            raise ValueError(f"{name} {run}: differs from the published run at full rate")
    for rate in RATES:
        for row, past in zip(at_rate(unit, rate, (s6.ON, s6.OFF)), known[str(rate)], strict=True):
            if row != {"reference": past["reference"],
                       "runs": {run: past["runs"][run] for run in (s6.ON, s6.OFF)}}:
                raise ValueError(f"{name}, {rate} frames a second: differs from S6")


# --- the reading ----------------------------------------------------------------------------

def reading(cost: float, rate: int) -> str:
    """The first line of the protocol's table that fits."""
    fits = (cost < s6.MATTERS, cost < FULL_COST + s6.CHANGED, cost <= HALF * S6_COST[rate], True)
    return READINGS[fits.index(True)]


def judge(starts: list[list[dict]], rate: int, on: str, off: str) -> dict:
    """The frozen reading for one widened gate at one rate, and for each starting frame alone."""
    rows = [r for start in starts for r in start]
    mean, each = s6.cost(rows, on, off), [s6.cost(start, on, off) for start in starts]
    counted = s6.total(rows, off)["tp"]
    return {"cost_per_100": round(mean, 1), "cost_by_start": [round(c, 1) for c in each],
            "readable": counted >= s6.WORKS * sum(r["reference"] for r in rows),
            "reading": reading(mean, rate), "reading_by_start": [reading(c, rate) for c in each],
            "share_of_s6_cost": round(mean / S6_COST[rate], 2)}


def overall(by_rate: dict[int, dict]) -> str:
    if not all(row["readable"] for row in by_rate.values()):
        return "no overall reading"
    found = {row["reading"] for row in by_rate.values()}
    return found.pop() if len(found) == 1 else "it depends on the rate"


def headline(found: dict[str, dict[int, dict]]) -> dict[int, dict]:
    """At each rate, the widened gate that costs least: our own finding gets no favours."""
    out = {}
    for rate in RATES:
        rows = {name: found[name][rate] for name in DECIDE if found[name][rate]["readable"]}
        best = min(rows, key=lambda name: rows[name]["cost_per_100"], default=None)
        out[rate] = {"readable": best is not None, "gate": best,
                     "reading": rows[best]["reading"] if best else None}
    return out


def place(value: float, span: tuple[float, float]) -> str:
    return "below" if value < span[0] else "above" if value > span[1] else "as expected"


def table(starts: list[list[dict]]) -> dict:
    """Totals per run at one rate, over all starting frames."""
    rows, out = [r for start in starts for r in start], {}
    for run in rows[0]["runs"]:
        out[run] = s6.total(rows, run)
        for kind in ("new", "confirmed"):
            judged, refused = (out[run][f"{kind}_{k}"] for k in ("judged", "refused"))
            out[run][f"{kind}_refused_per_1000"] = (round(1000 * refused / judged, 1)
                                                    if judged else None)
    return {"reference": sum(r["reference"] for r in rows), "runs": out}


def read(parts: list[dict], known: dict) -> dict:
    """``known`` is the recorded S6 result; its two usual runs sit beside the new ones."""
    by_name = {p["set"]: p["units"] for p in parts}
    if len(parts) != len(s6.SETS) or {n: set(u) for n, u in by_name.items()} != {
            n: set(sequences) for n, (_, sequences) in s6.SETS.items()}:
        raise ValueError("the reading needs every sequence of both data sets, once")
    units = {seq: rates for part in by_name.values() for seq, rates in part.items()}
    starts = {}
    for rate in RATES:
        joined = {}
        for seq, rates in units.items():
            rows, past = rates.get(str(rate), []), known["units"][seq][str(rate)]
            if len(rows) != s6.STRIDE[rate] or any(tuple(r["runs"]) != NEW for r in rows):
                raise ValueError(f"{rate} frames a second: a starting frame or a run is missing")
            if [r["reference"] for r in rows] != [p["reference"] for p in past]:
                raise ValueError(f"{rate} frames a second: labelled crossings differ from S6")
            joined[seq] = [{"reference": r["reference"],
                            "runs": {**r["runs"], **{k: p["runs"][k] for k in (s6.ON, s6.OFF)}}}
                           for r, p in zip(rows, past, strict=True)]
        starts[rate] = [[rows[start] for rows in joined.values()]
                        for start in range(s6.STRIDE[rate])]
        if round(s6.cost([r for start in starts[rate] for r in start]), 1) != S6_COST[rate]:
            raise ValueError(f"{rate} frames a second: the S6 cost differs from the rules")
    found = {view: {rate: judge(starts[rate], rate, *pair) for rate in RATES}
             for view, pair in (DECIDE | BESIDE).items()}
    best, scenes = headline(found), sorted({scene_of(seq) for seq in units})
    return {"protocol": PROTOCOL, "reading": overall(best),
            "best_by_rate": {str(rate): row for rate, row in best.items()},
            "against_expectation": {view: {str(rate): place(found[view][rate]["cost_per_100"], span)
                                           for rate, span in spans.items()}
                                    for view, spans in EXPECTED.items()},
            "views": {view: {"reading": overall(rows),
                             "by_rate": {str(rate): row for rate, row in rows.items()}}
                      for view, rows in found.items()},
            "cost_by_scene": {view: {scene: {str(rate): round(s6.cost(
                [start[i] for start in starts[rate] for i, seq in enumerate(units)
                 if scene_of(seq) == scene], *pair), 1) for rate in RATES} for scene in scenes}
                for view, pair in DECIDE.items()},
            "pooled": {str(rate): table(starts[rate]) for rate in RATES}, "units": units}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("labels", "check", "run", "read"))
    parser.add_argument("--set", choices=tuple(s6.SETS))
    parser.add_argument("--root", type=Path)
    parser.add_argument("--parts", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    known = json.loads(S6_RESULT.read_text())
    if args.step == "read":
        result = read([json.loads(p.read_text()) for p in args.parts], known)
        print(result["reading"], json.dumps({v: result["views"][v] for v in DECIDE}))
    elif args.step == "labels" and args.parts:
        result = pool_labels([json.loads(p.read_text()) for p in args.parts])
        print(json.dumps(result["new_track_at_the_line"], indent=1))
    else:
        rows = {}
        for unit in s6.labelled(args.set, args.root):
            name = unit["name"]
            if args.step == "labels":
                rows[name] = labels(unit)
                continue
            unit = s6.with_detections(unit, args.root)
            controls(unit, known["units"][name])
            print(name, "matches the known results", flush=True)  # no counts here
            rows[name] = ({str(rate): at_rate(unit, rate, NEW) for rate in RATES}
                          if args.step == "run" else "matches")
        result = {"protocol": PROTOCOL, "step": args.step, "set": args.set, "units": rows}
        print(args.step, args.set, "finished:", len(rows))
    if args.output:
        args.output.write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
