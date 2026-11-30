"""Count-reliability study, Part A: tracking scores against counting errors.

Frozen rules: docs/COUNT_RELIABILITY_PART_A_PROTOCOL.md. Ten fixed tracker
settings are replayed on the saved detections of four finished venues. For
every camera unit and setting the runner records the counting errors (false
plus missed crossings, under the venue's own frozen counting rules) and three
tracking scores (HOTA, IDF1, MOTA). The decision step then asks, per camera,
whether a higher score goes with fewer counting errors.

Nothing is tuned and no detector runs. Datasets stay owner-local; only counts,
scores and hashes are published.

  python -m experiments.count_reliability_part_a run --venue roundabouthd \
      --root <roundabouthd root> --out <dir> [--max-minutes 35]
  python -m experiments.count_reliability_part_a run --venue svmot --root <svmot test root> ...
  python -m experiments.count_reliability_part_a run --venue gram-rtm --root <gram-rtm root> ...
  python -m experiments.count_reliability_part_a run --venue urban1 --root <gram-rtm root> ...
  python -m experiments.count_reliability_part_a decide --out <dir>

``run`` is resumable: finished (unit, setting) pairs are kept in
``<dir>/part_a.json`` and skipped, so a venue can be split into laptop-sized
sessions.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import numpy as np

import experiments.gram_rtm_gate as gram
import experiments.urban1_gate as urban1
from experiments import svmot_gate as svmot
from experiments.roundabouthd_gate import LINES, crossings
from experiments.roundabouthd_threshold import LINE as C002_LINE
from experiments.roundabouthd_threshold import load_detections
from experiments.roundabouthd_threshold import match as rhd_match
from experiments.vehicle_motion_settings_dev import build, setting
from visiontrack.detection.base import Detection
from visiontrack.eval.mot17 import evaluate_frames
from visiontrack.tracking.presets import preset
from visiontrack.tracking.tracker import ByteTracker

# --- frozen choices ----------------------------------------------------------

#: The ten settings, in a fixed order (the order also breaks ties in the pick check).
SETTINGS = (
    setting("gate_on"),
    setting("gate_off"),
    setting("aspect_free_gate"),
    setting("wh_box"),
    setting("scaled_ratio", ratio_ref=0.3),
    setting("scaled_ratio", ratio_ref=0.4),
    setting("scaled_ratio", ratio_ref=0.5),
    {"variant": "preset", "preset": "sort", "pixel_floor": None, "ratio_ref": None},
    {"variant": "preset", "preset": "bytetrack_giou", "pixel_floor": None, "ratio_ref": None},
    {"variant": "preset", "preset": "oc_sort", "pixel_floor": None, "ratio_ref": None},
)
SCORES = ("HOTA", "IDF1", "MOTA")
RHD_CAMERAS = ("c001", "c002", "c003", "c004")
# SVMOT's publisher scene map (by_scene.json, SHA-256 6d4f00b8...a3b371efeb, docs/SVMOT_INTAKE.md).
SVMOT_SCENES = {
    "scene_05": ("seq_22_morning", "seq_23_morning", "seq_24_morning", "seq_25_morning"),
    "scene_06": ("seq_26_evening", "seq_27_evening", "seq_28_evening", "seq_29_evening",
                 "seq_30_evening"),
}
UNITS = (tuple(f"roundabouthd/{c}" for c in RHD_CAMERAS) +
         tuple(f"svmot/{s}" for s in SVMOT_SCENES) +
         tuple(f"gram-rtm/{s}" for s in gram.SEQUENCES) + ("urban1/Urban1",))
USABLE = 0.7  # agreement at or above this on a camera: the score tracks count quality there
NOT_USABLE = 0.3  # agreement at or below this on a camera: it does not
MIN_DEFINED = 6  # cameras with a defined agreement needed for a verdict

# Earlier records the replays must reproduce before anything is decided.
# RoundaboutHD + SVMOT pooled (correct, false, missed): VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md.
DEV_POOLED = {
    "gate_on": (302, 7, 158), "gate_off": (428, 11, 32), "aspect_free_gate": (411, 9, 49),
    "wh_box": (430, 10, 30), "scaled_ratio ratio_ref=0.3": (411, 8, 49),
    "scaled_ratio ratio_ref=0.4": (404, 8, 56), "scaled_ratio ratio_ref=0.5": (396, 8, 64),
}
# Urban1 (correct, false, missed): GRAM_RTM_URBAN1_TEST_PROTOCOL.md, result of 2026-11-30.
URBAN1_RECORD = {"gate_on": (103, 8, 169), "gate_off": (160, 13, 112),
                 "aspect_free_gate": (129, 13, 143)}
REFERENCE_VARIANTS = ("gate_on", "gate_off", "aspect_free_gate")
SAVED_RESULTS = Path(__file__).parent
_SEQ_ID_OFFSET = 10_000_000


def label(s: dict) -> str:
    if s["variant"] == "preset":
        return f"preset {s['preset']}"
    parts = [s["variant"]]
    if s["ratio_ref"] is not None:
        parts.append(f"ratio_ref={s['ratio_ref']}")
    return " ".join(parts)


LABELS = tuple(label(s) for s in SETTINGS)


def make(s: dict):
    if s["variant"] == "preset":
        return ByteTracker(preset(s["preset"]))
    return build(s)


# --- replays -----------------------------------------------------------------

def _boxes_from(tracker, frames_of_detections) -> dict:
    boxes = {}
    for n, dets in frames_of_detections:
        for o in tracker.update(dets):
            boxes[(n, int(o.track_id))] = [float(v) for v in o.xyxy.tolist()]
    return boxes


def replay_rows(s: dict, frames: list[list[dict]]) -> dict:
    """RoundaboutHD-style per-frame rows -> {(frame, id): [x1, y1, x2, y2]}."""
    return _boxes_from(make(s), (
        (i + 1, [Detection(np.array(r["xyxy"]), r["score"], r["class_id"]) for r in rows])
        for i, rows in enumerate(frames)))


def replay_array(s: dict, array: np.ndarray, count: int) -> dict:
    """Saved (frame, x1, y1, x2, y2, score, class) rows -> {(frame, id): box}."""
    by_frame: dict[int, list[Detection]] = {}
    for n, x1, y1, x2, y2, score, c in array:
        by_frame.setdefault(int(n), []).append(
            Detection(np.array([x1, y1, x2, y2]), float(score), int(c)))
    return _boxes_from(make(s), ((n, by_frame.get(n, [])) for n in range(1, count + 1)))


def twice(fn, *args) -> dict:
    first = fn(*args)
    if svmot.digest(first) != svmot.digest(fn(*args)):
        raise ValueError("repeatability mismatch")
    return first


def centres_of(boxes: dict) -> dict:
    return {k: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for k, b in boxes.items()}


# --- tracking scores -----------------------------------------------------------

def frame_pairs(reference: dict, tracked: dict, frames: int, keep=None) -> list:
    """Per-frame (gt_ids, gt_boxes, tr_ids, tr_boxes). ``keep(x, y)`` drops boxes,
    labelled and tracked alike, whose centre lies where the venue does not count."""
    def per_frame(boxes):
        out = {n: ([], []) for n in range(1, frames + 1)}
        for (n, ident), b in sorted(boxes.items()):
            if 1 <= n <= frames and (keep is None or keep((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)):
                out[n][0].append(ident)
                out[n][1].append(b)
        return out

    gt, tr = per_frame(reference), per_frame(tracked)
    return [(np.asarray(gt[n][0], dtype=np.int64), np.asarray(gt[n][1], float).reshape(-1, 4),
             np.asarray(tr[n][0], dtype=np.int64), np.asarray(tr[n][1], float).reshape(-1, 4))
            for n in range(1, frames + 1)]


def tracking_scores(sequences: list[list]) -> dict:
    """HOTA, IDF1 and MOTA over one or more sequences' frame pairs, ids kept apart."""
    pooled = []
    for si, frames in enumerate(sequences):
        offset = (si + 1) * _SEQ_ID_OFFSET
        pooled += [(g + offset, gb, t + offset, tb) for g, gb, t, tb in frames]
    metrics = evaluate_frames(pooled)
    return {k: round(float(metrics[k]), 4) for k in SCORES}


def mask_keep(mask: np.ndarray):
    """True where ``mask`` is True, looked up at the (clipped) centre pixel."""
    h, w = mask.shape
    return lambda x, y: bool(mask[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))])


# --- venues ------------------------------------------------------------------
# Each venue yields (unit, prepare) pairs; prepare() loads one unit's data and
# returns evaluate(setting) -> record. One unit is held in memory at a time.

def load_rhd_boxes(path: Path) -> dict:
    """RoundaboutHD labels -> {(frame, id): box}, clipped to 4K; duplicate rows averaged."""
    rows: dict[tuple[int, int], list[list[float]]] = {}
    for line in path.read_text().splitlines():
        t = re.split(r"[ \t,]+", line.strip())
        if len(t) < 6:
            continue
        x1, y1, x2, y2 = (float(v) for v in t[2:6])
        x1, x2 = (min(3840.0, max(0.0, v)) for v in (x1, x2))
        y1, y2 = (min(2160.0, max(0.0, v)) for v in (y1, y2))
        rows.setdefault((int(float(t[0])), int(float(t[1]))), []).append([x1, y1, x2, y2])
    return {k: [sum(b[i] for b in v) / len(v) for i in range(4)] for k, v in rows.items()}


def roundabouthd_units(root: Path):
    lines = dict(LINES, c002=C002_LINE)
    for cam in RHD_CAMERAS:
        def prepare(cam=cam):
            frames = load_detections(root / "detection" / cam / "labels_xy")
            ref_boxes = load_rhd_boxes(root / "labels" / f"images{cam}_SCT_GT.txt")
            reference = crossings(centres_of(ref_boxes), lines[cam])

            def evaluate(s):
                boxes = twice(replay_rows, s, frames)
                c = rhd_match(reference, crossings(centres_of(boxes), lines[cam]))
                return ({k: c[k] for k in ("tp", "fp", "fn")} | {"reference": len(reference)} |
                        tracking_scores([frame_pairs(ref_boxes, boxes, len(frames))]) |
                        {"output_sha256": {cam: svmot.digest(boxes)}})
            return evaluate
        yield f"roundabouthd/{cam}", prepare


def svmot_units(root: Path):
    cache = root / "gate-cache"
    for scene, seqs in SVMOT_SCENES.items():
        def prepare(seqs=seqs):
            data = {}
            for seq in seqs:
                frames, width, _ = svmot.seq_info(root, seq)
                receipt = json.loads((cache / f"{seq}-detections.json").read_text())
                path = cache / f"{seq}-detections.npy"
                if svmot.sha256(path) != receipt["detections_sha256"]:
                    raise ValueError("detections changed since they were computed")
                mask = svmot.road_mask(root, seq)
                line = tuple(tuple(p) for p in svmot.line_from_mask(mask)["line"])
                ref_boxes = svmot.gt_boxes(svmot.load_gt(root, seq))
                data[seq] = {"array": np.load(path), "frames": frames, "width": width,
                             "mask": mask, "line": line, "ref_boxes": ref_boxes,
                             "reference": svmot.count(centres_of(ref_boxes), line, mask)}

            def evaluate(s):
                out = {"tp": 0, "fp": 0, "fn": 0, "reference": 0, "output_sha256": {}}
                pairs = []
                for seq, d in data.items():
                    boxes = twice(replay_array, s, d["array"], d["frames"])
                    c = svmot.match(d["reference"], svmot.count(centres_of(boxes), d["line"],
                                                                 d["mask"]),
                                    svmot.PX_FRACTION * d["width"])
                    for k in ("tp", "fp", "fn"):
                        out[k] += c[k]
                    out["reference"] += len(d["reference"])
                    out["output_sha256"][seq] = svmot.digest(boxes)
                    pairs.append(frame_pairs(d["ref_boxes"], boxes, d["frames"],
                                             mask_keep(d["mask"])))
                return out | tracking_scores(pairs)
            return evaluate
        yield f"svmot/{scene}", prepare


def gram_rtm_units(root: Path):
    cache = root / "gate-cache"
    for seq, (frames, width, height) in gram.SEQUENCES.items():
        def prepare(seq=seq, frames=frames, width=width, height=height):
            receipt = json.loads((cache / f"{seq}-detections.json").read_text())
            path = cache / f"{seq}-detections.npy"
            if gram.sha256(path) != receipt["detections_sha256"]:
                raise ValueError("detections changed since they were computed")
            array = np.load(path)
            ref_boxes = {(k + gram.EXPECTED_OFFSET, ident): b
                         for k, rows in gram.load_labels(root, seq).items() for ident, b in rows}
            excluded = gram.excluded_mask(root, seq)
            line = ((0.0, 0.5 * height), (float(width), 0.5 * height))  # the main line
            reference = gram.count(centres_of(ref_boxes), line, excluded)["cancel"]

            def evaluate(s):
                boxes = twice(replay_array, s, array, frames)
                centres = centres_of(boxes)
                c = gram.match(reference, gram.count(centres, line, excluded)["cancel"],
                               gram.PX_FRACTION * width)
                return (c | {"reference": len(reference)} |
                        tracking_scores([frame_pairs(ref_boxes, boxes, frames,
                                                     mask_keep(~excluded))]) |
                        {"output_sha256": {seq: gram.digest(centres)}})
            return evaluate
        yield f"gram-rtm/{seq}", prepare


def urban1_units(root: Path):
    def prepare():
        cache = root / "gate-cache"
        receipt = json.loads((cache / f"{urban1.SEQ}-detections.json").read_text())
        path = cache / f"{urban1.SEQ}-detections.npy"
        if gram.sha256(path) != receipt["detections_sha256"]:
            raise ValueError("detections changed since they were computed")
        array = np.load(path)
        excluded = urban1.excluded_mask(root)
        lines = {k: tuple(tuple(p) for p in v)
                 for k, v in urban1.two_lines(~excluded)["lines"].items()}
        ref_boxes = urban1.reference_boxes(urban1.load_labels(root), urban1.EXPECTED_OFFSET)
        ref_centres = centres_of(ref_boxes)
        kinds = urban1.classify_tracks(ref_centres)
        reference = {k: urban1.count(ref_centres, ln, excluded) for k, ln in lines.items()}

        def evaluate(s):
            boxes = twice(replay_array, s, array, urban1.FRAMES)
            centres = centres_of(boxes)
            predicted = {k: urban1.count(centres, ln, excluded) for k, ln in lines.items()}
            c = urban1.score(reference, predicted, kinds, urban1.PX_FRACTION * urban1.WIDTH)
            return ({k: c[k] for k in ("tp", "fp", "fn")} |
                    {"reference": sum(map(len, reference.values()))} |
                    tracking_scores([frame_pairs(ref_boxes, boxes, urban1.FRAMES,
                                                 mask_keep(~excluded))]) |
                    {"output_sha256": {urban1.SEQ: svmot.digest(boxes)}})
        return evaluate
    yield "urban1/Urban1", prepare


VENUES = {"roundabouthd": roundabouthd_units, "svmot": svmot_units,
          "gram-rtm": gram_rtm_units, "urban1": urban1_units}


# --- reproduction checks ---------------------------------------------------------

def check_reproduced(results: dict) -> dict:
    """Every earlier record the replays touch must come out exactly as recorded."""
    problems = []
    rhd_sv = [u for u in UNITS if u.startswith(("roundabouthd/", "svmot/"))]
    for name, expected in DEV_POOLED.items():
        got = tuple(sum(results[u][name][k] for u in rhd_sv) for k in ("tp", "fp", "fn"))
        if got != expected:
            problems.append(f"RoundaboutHD+SVMOT {name}: {got} != {expected}")
    svmot_saved = json.loads((SAVED_RESULTS / "svmot_gate_v1_result.json").read_text())
    gram_saved = json.loads((SAVED_RESULTS / "gram_rtm_gate_v1_result.json").read_text())
    for v in REFERENCE_VARIANTS:
        for scene in SVMOT_SCENES:
            for seq, digest in results[f"svmot/{scene}"][v]["output_sha256"].items():
                if digest != svmot_saved["sequences"][seq]["output_sha256"][v]:
                    problems.append(f"SVMOT {seq} {v}: output differs from the gate test")
        for seq in gram.SEQUENCES:
            r, saved = results[f"gram-rtm/{seq}"][v], gram_saved["sequences"][seq]
            if r["output_sha256"][seq] != saved["output_sha256"][v]:
                problems.append(f"GRAM-RTM {seq} {v}: output differs from the gate test")
            if {k: r[k] for k in ("tp", "fp", "fn")} != saved["main"]["cancel"][v]:
                problems.append(f"GRAM-RTM {seq} {v}: counts differ from the gate test")
        got = tuple(results["urban1/Urban1"][v][k] for k in ("tp", "fp", "fn"))
        if got != URBAN1_RECORD[v]:
            problems.append(f"Urban1 {v}: {got} != {URBAN1_RECORD[v]}")
    return {"reproduced": not problems, "problems": problems}


# --- analysis (frozen) -------------------------------------------------------------

def average_ranks(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values))
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and values[order[j + 1]] == values[order[i]]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(x, y) -> float | None:
    """Rank correlation with average ranks for ties; None if either side is constant."""
    rx, ry = average_ranks(x), average_ranks(y)
    if np.ptp(rx) == 0 or np.ptp(ry) == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def agreement(rows: dict, score: str) -> float | None:
    """Minus the rank correlation between a score and counting errors across settings:
    +1 means a higher score always goes with fewer errors."""
    rho = spearman([rows[n][score] for n in LABELS],
                   [rows[n]["fp"] + rows[n]["fn"] for n in LABELS])
    return None if rho is None else round(-rho, 4)


def pick_check(rows: dict, score: str) -> dict:
    """Errors of the setting a score would pick, against the fewest any setting made."""
    best = max(rows[n][score] for n in LABELS)
    top = next(n for n in LABELS if rows[n][score] == best)  # ties: first in SETTINGS
    errors = {n: rows[n]["fp"] + rows[n]["fn"] for n in LABELS}
    return {"picked": top, "picked_errors": errors[top], "fewest_errors": min(errors.values()),
            "extra_errors": errors[top] - min(errors.values())}


def verdict(values: list[float | None]) -> dict:
    defined = [v for v in values if v is not None]
    high = sum(v >= USABLE for v in defined)
    low = sum(v <= NOT_USABLE for v in defined)
    if len(defined) < MIN_DEFINED:
        outcome = "inconclusive"
    elif high > len(defined) / 2:
        outcome = "usable stand-in"
    elif low > len(defined) / 2:
        outcome = "not a stand-in"
    else:
        outcome = "mixed"
    return {"defined": len(defined), "at_or_above_0.7": high, "at_or_below_0.3": low,
            "median": round(float(np.median(defined)), 4) if defined else None,
            "outcome": outcome}


def decide(results: dict) -> dict:
    missing = [(u, n) for u in UNITS for n in LABELS if n not in results.get(u, {})]
    if missing:
        raise ValueError(f"{len(missing)} (unit, setting) pairs not run yet, e.g. {missing[0]}")
    check = check_reproduced(results)
    if not check["reproduced"]:
        return {"stopped": "earlier records not reproduced", **check}
    per_unit = {u: {s: agreement(results[u], s) for s in SCORES} for u in UNITS}
    return {
        "reproduction": check,
        "agreement": per_unit,
        "verdicts": {s: verdict([per_unit[u][s] for u in UNITS]) for s in SCORES},
        "pick_check": {u: {s: pick_check(results[u], s) for s in SCORES} for u in UNITS},
        "pick_check_pooled": {s: sum(pick_check(results[u], s)["extra_errors"] for u in UNITS)
                              for s in SCORES},
    }


# --- driver --------------------------------------------------------------------------

def run(venue: str, root: Path, out: Path, max_minutes: float | None = None) -> dict:
    path = out / "part_a.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    start = time.monotonic()
    for unit, prepare in VENUES[venue](root):
        todo = [s for s in SETTINGS if label(s) not in results.get(unit, {})]
        if not todo:
            continue
        evaluate = prepare()
        for s in todo:
            if max_minutes and (time.monotonic() - start) / 60 > max_minutes:
                print("stopping: time limit reached", flush=True)
                return results
            results.setdefault(unit, {})[label(s)] = evaluate(s)
            path.write_text(json.dumps(results, indent=1))
            r = results[unit][label(s)]
            print(unit, label(s), {k: r[k] for k in ("tp", "fp", "fn", *SCORES)}, flush=True)
    print(venue, "complete", flush=True)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("run", "decide"))
    parser.add_argument("--venue", choices=tuple(VENUES))
    parser.add_argument("--root", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-minutes", type=float)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.step == "run":
        if args.venue is None or args.root is None:
            parser.error("run needs --venue and --root")
        run(args.venue, args.root, args.out, args.max_minutes)
    else:
        result = decide(json.loads((args.out / "part_a.json").read_text()))
        (args.out / "decision.json").write_text(json.dumps(result, indent=1))
        print(json.dumps(result.get("verdicts", result), indent=1))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
