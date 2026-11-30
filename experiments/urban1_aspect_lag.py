"""Why the aspect-free gate trails gate off on Urban1 (December plan item B3).

Explains a result that already exists; it tests nothing and changes no verdict.
It replays the saved Urban1 detections through the aspect-free-gate tracker
exactly as the frozen run did, and records every association that gate refused
although the boxes overlapped enough to match and the classes agreed. Each
refusal is split into the three terms the aspect-free gate tests: centre x,
centre y and height. Then, for every reference crossing that gate off caught
and the aspect-free gate missed, it looks for a refusal on that vehicle in the
second before the crossing and records the vehicle's speed and box height.

The replay is checked against the frozen run: the aspect-free and gate-off
output digests and their missed-crossing counts must equal the saved result,
or the script stops.

  python -m experiments.urban1_aspect_lag --root <gram-rtm-intake folder> \
      --output experiments/urban1_aspect_lag_v1_result.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import experiments.urban1_gate as u
from experiments.aspect_gate import GATE_3DOF, GATE_DIMS, AspectFreeGateKalman
from experiments.gate_miss_explanation import LOOKBACK, VEHICLE_IOU, RecordingTracker
from experiments.svmot_gate import digest, replay
from visiontrack.core.geometry import iou_matrix, xyah_to_xyxy
from visiontrack.detection.base import Detection
from visiontrack.tracking.config import TrackerConfig

TERMS = ("centre_x", "centre_y", "height")


class RecordingAspectFreeKalman(AspectFreeGateKalman):
    """The aspect-free gate filter, unchanged, that also keeps every refusal."""

    def __init__(self, cfg: TrackerConfig, **kwargs) -> None:
        super().__init__(**kwargs)
        self.cfg = cfg
        self.frame = 0
        self.refusals: list[dict] = []
        self.diagonal_error = 0.0
        self.classes: tuple[list, list] = ([], [])

    def gating_distance_batch(self, means, covariances, measurements):
        d2 = super().gating_distance_batch(means, covariances, measurements)
        rows, cols = np.nonzero(d2 > GATE_3DOF)
        if len(rows):
            dims = list(GATE_DIMS)
            predicted = xyah_to_xyxy(means[:, :4])
            boxes = xyah_to_xyxy(np.asarray(measurements))
            overlap = iou_matrix(predicted, boxes)
            track_classes, det_classes = self.classes
            for t, d in zip(rows.tolist(), cols.tolist(), strict=True):
                if overlap[t, d] < self.cfg.match_iou_thresh:
                    continue  # the overlap test alone would refuse this pair
                a, b = track_classes[t], det_classes[d]
                if self.cfg.class_aware and a != b and a != -1 and b != -1:
                    continue  # the class test alone would refuse this pair
                proj_mean, proj_cov = self.project(means[t], covariances[t])
                cov = proj_cov[np.ix_(dims, dims)]
                off = cov - np.diag(np.diag(cov))
                self.diagonal_error = max(self.diagonal_error,
                                          float(np.abs(off).max() / np.diag(cov).min()))
                innovation = (np.asarray(measurements[d]) - proj_mean)[dims]
                parts = innovation ** 2 / np.diag(cov)
                self.refusals.append({
                    "frame": self.frame, "d2": float(d2[t, d]), "iou": float(overlap[t, d]),
                    "box": [float(v) for v in boxes[d]],
                    "terms": {name: float(p) for name, p in zip(TERMS, parts, strict=True)}})
        return d2


def aspect_free_replay(array: np.ndarray, frames: int) -> tuple[dict, RecordingAspectFreeKalman]:
    """{(frame, id): [x1, y1, x2, y2]} of the aspect-free-gate tracker, plus its refusals."""
    cfg = TrackerConfig()
    tracker = RecordingTracker(cfg)
    scale = cfg.kf_noise_scale
    kf = RecordingAspectFreeKalman(cfg, std_weight_position=(1.0 / 20.0) * scale,
                                   std_weight_velocity=(1.0 / 160.0) * scale)
    tracker.kf = kf
    tracker._gate = GATE_3DOF
    by_frame: dict[int, list[Detection]] = {}
    for n, x1, y1, x2, y2, s, c in array:
        by_frame.setdefault(int(n), []).append(
            Detection(np.array([x1, y1, x2, y2]), float(s), int(c)))
    boxes = {}
    for n in range(1, frames + 1):
        kf.frame = n
        for o in tracker.update(by_frame.get(n, [])):
            boxes[(n, int(o.track_id))] = [float(v) for v in o.xyxy.tolist()]
    return boxes, kf


def nearest_refusal(ref_boxes: dict, event: dict, by_frame: dict) -> dict | None:
    f, ident = event["frame"], event["id"]
    for frame in range(f, f - LOOKBACK - 1, -1):
        truth = ref_boxes.get((frame, ident))
        if truth is None:
            continue
        for item in by_frame.get(frame, []):
            if iou_matrix(np.array([truth]), np.array([item["box"]]))[0, 0] >= VEHICLE_IOU:
                return item
    return None


def describe(ref_boxes: dict, event: dict, found: dict | None) -> dict:
    f, ident = event["frame"], event["id"]
    now, before = ref_boxes.get((f, ident)), ref_boxes.get((f - 1, ident))
    speed = height = None
    if now is not None:
        height = float(now[3] - now[1])
        if before is not None:
            (ax, ay), (bx, by) = u.centres_of({0: before})[0], u.centres_of({0: now})[0]
            speed = float(np.hypot(bx - ax, by - ay))
    row = {"frame": f, "id": ident, "line": event["line"], "dir": event["dir"],
           "speed_px_per_frame": speed, "height_px": height, "refusal": None}
    if found:
        total = sum(found["terms"].values())
        row["refusal"] = {
            "frames_before_crossing": f - found["frame"], "d2": found["d2"],
            "iou": found["iou"], "share": {k: v / total for k, v in found["terms"].items()},
            "driver": max(found["terms"], key=found["terms"].get)}
    return row


def median(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return float(np.median(values)) if values else None


def run(root: Path, saved: dict) -> dict:
    array = np.load(root / "gate-cache" / f"{u.SEQ}-detections.npy")
    excluded = u.excluded_mask(root)
    lines = {k: tuple(tuple(p) for p in v) for k, v in u.two_lines(~excluded)["lines"].items()}
    ref_boxes = u.reference_boxes(u.load_labels(root), saved["offset"])
    reference = {k: u.count(u.centres_of(ref_boxes), line, excluded) for k, line in lines.items()}
    max_px = u.PX_FRACTION * u.WIDTH

    free_boxes, kf = aspect_free_replay(array, u.FRAMES)
    off_boxes = replay(array, u.FRAMES, "gate_off")
    for name, boxes in (("aspect_free_gate", free_boxes), ("gate_off", off_boxes)):
        if digest(boxes) != saved["output_sha256"][name]:
            raise ValueError(f"{name}: replay differs from the frozen run")

    hits: dict[str, dict[str, set]] = {"aspect_free_gate": {}, "gate_off": {}}
    for name, boxes in (("aspect_free_gate", free_boxes), ("gate_off", off_boxes)):
        centres = u.centres_of(boxes)
        for line_name, line in lines.items():
            predicted = u.count(centres, line, excluded)
            pairs = u.match_pairs(reference[line_name], predicted, max_px)
            hits[name][line_name] = {i for i, _ in pairs}
        missed = sum(len(reference[k]) - len(hits[name][k]) for k in lines)
        if missed != saved["crossings"][name]["fn"]:
            raise ValueError(f"{name}: missed count differs from the frozen run")

    by_frame: dict[int, list[dict]] = {}
    for item in kf.refusals:
        by_frame.setdefault(item["frame"], []).append(item)

    groups = {"caught_by_gate_off_only": [], "caught_by_aspect_free_only": [],
              "missed_by_both": []}
    for line_name in lines:
        free, off = hits["aspect_free_gate"][line_name], hits["gate_off"][line_name]
        for i, event in enumerate(reference[line_name]):
            event = {**event, "line": line_name}
            if i in off and i not in free:
                key = "caught_by_gate_off_only"
            elif i in free and i not in off:
                key = "caught_by_aspect_free_only"
            elif i not in free and i not in off:
                key = "missed_by_both"
            else:
                continue
            found = nearest_refusal(ref_boxes, event, by_frame) \
                if key != "caught_by_aspect_free_only" else None
            groups[key].append(describe(ref_boxes, event, found))

    def summary(rows: list[dict]) -> dict:
        explained = [r for r in rows if r["refusal"]]
        drivers = dict.fromkeys(TERMS, 0)
        for r in explained:
            drivers[r["refusal"]["driver"]] += 1
        return {"crossings": len(rows), "with_refusal": len(explained),
                "driver": drivers,
                "median_driver_share": median([r["refusal"]["share"][r["refusal"]["driver"]]
                                               for r in explained]),
                "median_height_px": median([r["height_px"] for r in rows]),
                "median_speed_px_per_frame": median([r["speed_px_per_frame"] for r in rows]),
                "median_speed_heights_per_frame": median(
                    [r["speed_px_per_frame"] / r["height_px"] for r in rows
                     if r["speed_px_per_frame"] is not None and r["height_px"]])}

    all_drivers = dict.fromkeys(TERMS, 0)
    for item in kf.refusals:
        all_drivers[max(item["terms"], key=item["terms"].get)] += 1
    return {"plan_item": "B3", "explains": "docs/GRAM_RTM_URBAN1_TEST_PROTOCOL.md",
            "lookback_frames": LOOKBACK, "vehicle_iou": VEHICLE_IOU,
            "replay_matches_frozen_run": True,
            "diagonal_error": kf.diagonal_error,
            "all_refusals": len(kf.refusals), "driver_of_all_refusals": all_drivers,
            "summary": {k: summary(v) for k, v in groups.items()},
            "groups": groups}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True,
                        help="aggregate counts only, safe to publish")
    parser.add_argument("--rows", type=Path,
                        help="per-crossing rows (label frames and IDs): keep owner-local")
    args = parser.parse_args()
    saved = json.loads((args.root / "urban1-gate-result.json").read_text())["result"]
    result = run(args.root, saved)
    if args.rows:
        args.rows.write_text(json.dumps(result["groups"], indent=1) + "\n")
    published = {k: v for k, v in result.items() if k != "groups"}
    args.output.write_text(json.dumps(published, indent=1) + "\n")
    print(json.dumps({k: result[k] for k in ("all_refusals", "driver_of_all_refusals",
                                             "diagonal_error", "summary")}, indent=1))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
