"""Count RoundaboutHD again on the labels its authors corrected on 11 December 2026.

Rules: docs/ROUNDABOUTHD_CORRECTED_LABELS_PROTOCOL.md. Labels are not a tracker
input, so ``replay`` reads detections only and stores each variant's crossings.
``compare`` first reproduces every published count on the old labels; without
``--new`` it stops there.

    python -m experiments.roundabouthd_corrected_labels replay --old <root> \
        --rows <local dir> --cameras c001 c003
    python -m experiments.roundabouthd_corrected_labels compare --old <root> --new <data> \
        --rows <local dir> --limits-rows <gate-limits-v1> --width-rows <gate-width-v1> \
        --output <result.json>

``--old`` is the November folder. ``--new`` holds ``roundabouthd-intake-v1/labels``
with the corrected files. Both stay owner-local, and so do the rows.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import numpy as np

import experiments.svmot_gate as svmot
from experiments import camera_spread, gate_limits, gate_width
from experiments.count_reliability_part_a import centres_of, load_rhd_boxes, replay_rows
from experiments.gate_miss_explanation import match_pairs
from experiments.roundabouthd_gate import LINES, crossings, decide
from experiments.roundabouthd_threshold import (
    DEV,
    MAX_FRAMES,
    MAX_PX,
    load_detections,
    match,
    replay,
)
from experiments.roundabouthd_threshold import LINE as C002_LINE
from experiments.second_tracker import FPS, OfficialByteTrack
from experiments.vehicle_motion_settings_dev import setting
from visiontrack.detection.base import Detection

HERE = Path(__file__).resolve().parent
PROTOCOL = "docs/ROUNDABOUTHD_CORRECTED_LABELS_PROTOCOL.md"
PART_A = "count_reliability_part_a_v1_result.json"
BYTETRACK = "second_tracker_v1_result.json"
CAMERAS = (*LINES, "c002")
ALL_LINES = {**LINES, "c002": C002_LINE}
FIX = "scaled_ratio ratio_ref=0.3"
GATES = {"gate_on": True, "gate_off": False}
COUNTS = ("tp", "fp", "fn")
CHECK_FRAMES = range(1000, 1100)


def saved(name: str) -> dict:
    return json.loads((HERE / name).read_text())


# --- replay: detections only ------------------------------------------------------------

def variants(camera: str, frames: list[list[dict]]) -> Iterator[tuple[str, dict, str | None]]:
    """(name, centres, output hash) of every tracker setting the paper or its plan uses."""
    fix = setting("scaled_ratio", ratio_ref=0.3)
    for name, s in {**{v: setting(v) for v in GATES}, FIX: fix}.items():
        boxes = replay_rows(s, frames)
        yield name, centres_of(boxes), svmot.digest(boxes)
    detections = [[Detection(np.array(r["xyxy"]), r["score"], r["class_id"])
                   for r in frame] for frame in frames]
    for limit in gate_width.NEW:
        boxes, _ = gate_width.replay(limit, detections)
        yield f"limit {limit}", centres_of(boxes), svmot.digest(boxes)
    if camera in LINES:
        for name, gate in GATES.items():
            tracker = OfficialByteTrack(gate, FPS["roundabouthd"])
            yield f"bytetrack {name}", replay(tracker, frames), None


def published_digests(camera: str) -> dict:
    row = saved(PART_A)["results"][f"roundabouthd/{camera}"]
    out = {v: row[v]["output_sha256"][camera] for v in (*GATES, FIX)}
    limits = saved("gate_width_v1_result.json")["units"]["roundabouthd"][camera]["limits"]
    return out | {f"limit {k}": limits[k]["output_sha256"] for k in gate_width.NEW}


def replay_camera(root: Path, camera: str) -> dict:
    """Every setting's crossings, after checking that its output is the published one."""
    published, out = published_digests(camera), {}
    frames = load_detections(root / "detection" / camera / "labels_xy")
    for name, centres, digest in variants(camera, frames):
        if digest != published.get(name):
            raise ValueError(f"{camera} {name}: output differs from the published run")
        out[name] = crossings(centres, ALL_LINES[camera])
    return out


# --- labels -----------------------------------------------------------------------------

def label_path(root: Path, camera: str) -> Path:
    return root / "labels" / f"images{camera}_SCT_GT.txt"


def best_shift(boxes: dict, frames: list[list[dict]]) -> int:
    """Frame shift (-1, 0 or 1) at which labels lie closest to the detections."""
    centres = {n: np.array([[(r["xyxy"][0] + r["xyxy"][2]) / 2, (r["xyxy"][1] + r["xyxy"][3]) / 2]
                            for r in frames[n - 1]])
               for n in range(CHECK_FRAMES[0] - 1, CHECK_FRAMES[-1] + 2)}
    labels = [(n, p) for (n, _), p in centres_of(boxes).items() if n in CHECK_FRAMES]
    if not labels:
        raise ValueError("no labels in the frames used for the check")

    def distance(shift: int) -> float:
        return float(np.median([np.hypot(*(centres[n + shift] - p).T).min()
                                for n, p in labels if len(centres[n + shift])]))
    return min((0, -1, 1), key=distance)


def label_changes(old: dict, new: dict, camera: str) -> dict:
    """What the correction did, as totals. Crossings are paired by place and time."""
    before, after = (crossings(centres_of(b), ALL_LINES[camera]) for b in (old, new))
    kept = match(before, after)
    return {"boxes": [len(old), len(new)], "boxes_only_old": len(old.keys() - new.keys()),
            "boxes_only_new": len(new.keys() - old.keys()),
            "vehicles": [len({i for _, i in b}) for b in (old, new)],
            "crossings": [len(before), len(after)], "crossings_kept": kept["tp"],
            "crossings_removed": kept["fn"], "crossings_added": kept["fp"]}


# --- counting ---------------------------------------------------------------------------

def outside_development(events: list[dict]) -> list[dict]:
    return [e for e in events if not DEV[0] <= e["frame"] <= DEV[1]]


def count(reference: dict, rows: dict) -> dict:
    """Correct, false and missed crossings per camera and setting, and c002's own test."""
    out = {c: {"reference": len(reference[c]),
               "variants": {v: {k: n for k, n in match(reference[c], events).items()
                                if k in COUNTS} for v, events in rows[c].items()}}
           for c in CAMERAS}
    ref = outside_development(reference["c002"])
    out["c002 outside development"] = {"reference": len(ref), "variants": {
        v: {k: n for k, n in match(ref, outside_development(rows["c002"][v])).items()
            if k in COUNTS} for v in GATES}}
    return out


def published_counts() -> dict:
    part_a, width = saved(PART_A)["results"], saved("gate_width_v1_result.json")["units"]
    second = saved(BYTETRACK)["sets"]["roundabouthd"]["per_sequence"]
    out = {}
    for c in CAMERAS:
        row = part_a[f"roundabouthd/{c}"]
        found = {v: row[v] for v in (*GATES, FIX)}
        found |= {f"limit {k}": width["roundabouthd"][c]["limits"][k] for k in gate_width.NEW}
        found |= {f"bytetrack {v}": second[c][v] for v in GATES} if c in LINES else {}
        out[c] = {"reference": row["gate_on"]["reference"],
                  "variants": {v: {k: r[k] for k in COUNTS} for v, r in found.items()}}
    return out


def check_old(counts: dict) -> None:
    """The old labels must give every published count, or nothing new is counted."""
    if {c: counts[c] for c in CAMERAS} != published_counts():
        raise ValueError("the old labels do not reproduce the published counts")
    fourth = counts["c002 outside development"]
    if (fourth["reference"], *(fourth["variants"][v]["fn"] for v in GATES)) != (93, 53, 6):
        raise ValueError("the old labels do not reproduce c002's 53 to 6 of 93")


# --- the analyses that pool RoundaboutHD with other sets ----------------------------------

@contextmanager
def corrected_files(counts: dict) -> Iterator[None]:
    """Let the published analyses read their files with only RoundaboutHD's counts replaced."""
    part_a, second = copy.deepcopy(saved(PART_A)), copy.deepcopy(saved(BYTETRACK))
    for c in LINES:
        for v in GATES:
            part_a["results"][f"roundabouthd/{c}"][v] |= {
                **counts[c]["variants"][v], "reference": counts[c]["reference"]}
            second["sets"]["roundabouthd"]["per_sequence"][c][v] = \
                counts[c]["variants"][f"bytetrack {v}"]
    files, original = {PART_A: part_a, BYTETRACK: second}, camera_spread.load
    camera_spread.load = lambda name: files.get(name) or original(name)
    try:
        yield
    finally:
        camera_spread.load = original


def limits_rows(data: Path, reference: dict, rows: dict, folder: Path) -> tuple[dict, dict]:
    """Per-crossing flags and hits: fresh for RoundaboutHD, stored for the other sets."""
    others = [n for n in gate_limits.VENUES if n != "roundabouthd"]
    flags = gate_limits.predict_venue("roundabouthd", data)
    published, hits = gate_limits.published_digests(), {}
    for c in LINES:
        found = {}
        for v in GATES:
            pairs = match_pairs(reference[c], rows[c][v], MAX_PX, MAX_FRAMES)
            found[v] = [[i in pairs for i in range(len(reference[c]))]]
        hits[c] = {"camera": c, "found": found,
                   "output_sha256": {v: published[(c, v)] for v in GATES}}
    for name in others:
        flags |= json.loads((folder / f"predict-{name}.json").read_text())
        hits |= json.loads((folder / f"replay-{name}.json").read_text())
    return flags, hits


def pooled_analyses(data: Path, reference: dict, counts: dict, rows: dict, folder: Path) -> dict:
    with corrected_files(counts):
        spread = camera_spread.run()
        flags, hits = limits_rows(data, reference, rows, folder)
        prediction = gate_limits.summarise(flags)
        limits = gate_limits.compare(flags, hits, prediction)
        by_source = {}
        tables = gate_limits.tables_of(gate_limits.paired(flags, hits))["recovered"]
        for name, start in (("RoundaboutHD and SVMOT", ("c0", "SVMOT")),
                            ("GRAM-RTM", ("M-30", "Urban1"))):
            by_source[name] = gate_limits.within_camera(
                [t for c, t in tables.items() if c.startswith(start)])
    return {"camera_spread": spread, "gate_limits": limits | {"prediction": prediction,
                                                              "by_source": by_source}}


def second_tracker(counts: dict) -> dict:
    """ByteTrack's gap over all sets, against half of VisionTrack's."""
    def gap(prefix: str) -> int:
        return sum(counts[c]["variants"][f"{prefix}gate_on"]["fn"] -
                   counts[c]["variants"][f"{prefix}gate_off"]["fn"] for c in LINES)
    old = saved(BYTETRACK)
    before = old["reported_only"]["roundabouthd"]
    theirs = old["pooled_gap"] - before["gap"] + gap("bytetrack ")
    ours = old["visiontrack_pooled_gap"] - before["visiontrack_gap"] + gap("")
    return {"roundabouthd_gap": gap("bytetrack "), "roundabouthd_visiontrack_gap": gap(""),
            "pooled_gap": theirs, "visiontrack_pooled_gap": ours,
            "at_least_half": theirs >= ours / 2}


def wider_limits(counts: dict, folder: Path) -> dict:
    parts = [json.loads((folder / f"{name}.json").read_text()) for name in gate_width.SETS]
    names = {gate_width.TODAY: "gate_on", gate_width.NO_GATE: "gate_off"}
    for c, unit in parts[0]["units"].items():
        unit["reference"] = counts[c]["reference"]
        for limit, row in unit["limits"].items():
            row |= counts[c]["variants"][names.get(limit, f"limit {limit}")]
    return {k: v for k, v in gate_width.read(parts).items() if k != "units"}


def check_old_analyses(args: argparse.Namespace, reference: dict, counts: dict,
                       rows: dict) -> None:
    """The pooled analyses, too, must come out as published on the old labels."""
    got = pooled_analyses(args.old.parent, reference, counts, rows, args.limits_rows)
    limits = {k: v for k, v in got["gate_limits"].items() if k not in ("prediction", "by_source")}
    width = saved("gate_width_v1_result.json")
    del width["units"]
    for name, made, published in (
            ("camera spread", got["camera_spread"], saved("camera_spread_v1_result.json")),
            ("limits", limits, saved("gate_limits_v1_result.json")),
            ("wider limits", wider_limits(counts, args.width_rows), width)):
        if json.loads(json.dumps(made)) != published:
            raise ValueError(f"{name}: the old labels do not reproduce the published result")
    second = second_tracker(counts)
    if (second["pooled_gap"], second["visiontrack_pooled_gap"]) != (180, 192):
        raise ValueError("the old labels do not reproduce the ByteTrack gap")


def compare(args: argparse.Namespace) -> dict:
    rows = {c: json.loads((args.rows / f"{c}.json").read_text()) for c in CAMERAS}
    old = {c: load_rhd_boxes(label_path(args.old, c)) for c in CAMERAS}
    reference = {c: crossings(centres_of(b), ALL_LINES[c]) for c, b in old.items()}
    counts = count(reference, rows)
    check_old(counts)
    check_old_analyses(args, reference, counts, rows)
    if args.new is None:
        return {}  # the check alone
    new_root = args.new / "roundabouthd-intake-v1"
    new = {c: load_rhd_boxes(label_path(new_root, c)) for c in CAMERAS}
    for c in CAMERAS:
        if best_shift(new[c], load_detections(args.old / "detection" / c / "labels_xy")):
            raise ValueError(f"{c}: the corrected labels use another frame numbering")
    reference = {c: crossings(centres_of(b), ALL_LINES[c]) for c, b in new.items()}
    counts = count(reference, rows)
    fix = {v: sum(counts[c]["variants"][v]["fn"] for c in CAMERAS) for v in (*GATES, FIX)}
    return {
        "protocol": PROTOCOL, "status": "a correction of known results; not a new test",
        "label_sha256": {c: hashlib.sha256(label_path(new_root, c).read_bytes()).hexdigest()
                         for c in CAMERAS},
        "label_changes": {c: label_changes(old[c], new[c], c) for c in CAMERAS},
        "cameras": counts, "decision": decide({c: counts[c] for c in LINES}),
        "second_tracker": second_tracker(counts),
        "scaled_ratio_development": {
            "recovered": fix["gate_on"] - fix[FIX], "gate_off_gain": fix["gate_on"] -
            fix["gate_off"], "covers": "RoundaboutHD's four cameras only"},
        **pooled_analyses(args.new, reference, counts, rows, args.limits_rows),
        "wider_limits": wider_limits(counts, args.width_rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("replay", "compare"))
    parser.add_argument("--old", type=Path, required=True)
    parser.add_argument("--rows", type=Path, required=True)
    parser.add_argument("--cameras", nargs="+", choices=CAMERAS, default=CAMERAS)
    parser.add_argument("--new", type=Path)
    parser.add_argument("--limits-rows", type=Path)
    parser.add_argument("--width-rows", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.step == "replay":
        for camera in args.cameras:
            (args.rows / f"{camera}.json").write_text(
                json.dumps(replay_camera(args.old, camera)))
            print(camera, "matches the published runs", flush=True)  # no counts are shown here
        return
    if args.new and args.output.exists():
        raise SystemExit("output exists: the protocol allows one run")
    result = compare(args)
    print("the old labels reproduce every published count")
    if not args.new:
        return
    args.output.write_text(json.dumps(result, indent=1) + "\n")
    print("written:", args.output.name)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
