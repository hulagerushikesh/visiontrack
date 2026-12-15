"""SVMOT extra-scenes check (docs/SVMOT_EXTRA_SCENES_PROTOCOL.md).

Repeats the finished SVMOT motion-gate test on 16 sequences from the publisher's
four training scenes, which no tracker comparison has touched. Lines, detector,
counter, matching, variants and decision rule are reused unchanged from
experiments/svmot_gate.py. Extra evidence only: it cannot stand in for the
partner venue.

The dataset stays owner-local, in its own <root>, laid out as in svmot_gate.

Steps, each run on its own:
  python -m experiments.svmot_extra_scenes crossings --root <root>
    (labels and road masks only; refuses to run once any image is present)
  python -m experiments.svmot_extra_scenes detect --root <root> --max-minutes 28
    (resumable: repeat the same command until it reports status complete)
  python -m experiments.svmot_extra_scenes run    --root <root> --output <json>
"""
from __future__ import annotations

import argparse
import configparser
import json
from math import comb
from pathlib import Path

import numpy as np

import experiments.svmot_gate as base

SCENES = {
    "scene_01": ("seq_02_evening", "seq_03_evening"),
    "scene_02": ("seq_05_morning", "seq_06_morning", "seq_07_morning", "seq_08_morning",
                 "seq_09_morning", "seq_10_morning", "seq_11_morning", "seq_12_morning"),
    "scene_03": ("seq_14_evening", "seq_15_evening", "seq_16_evening"),
    "scene_04": ("seq_18_evening", "seq_19_evening", "seq_21_evening"),
}
# Looked at in earlier checks, so never used here.
EXCLUDED = ("seq_01_evening", "seq_04_morning", "seq_13_evening", "seq_17_evening",
            "seq_20_evening")
SEQUENCES = tuple(q for seqs in SCENES.values() for q in seqs)
MIN_SCENES = 3  # scenes that must hold at least MIN_SCENE_CROSSINGS crossings
MIN_SCENE_CROSSINGS = 5
COUNT_FILE = "crossing-count.json"
CANDIDATES = ("aspect_free_gate", "gate_off")


def enough(per_sequence: dict) -> dict:
    """The stop rule, from reference crossings per sequence alone."""
    scenes = {s: sum(per_sequence[q] for q in seqs) for s, seqs in SCENES.items()}
    total = sum(scenes.values())
    spread = sum(n >= MIN_SCENE_CROSSINGS for n in scenes.values())
    return {"per_scene": scenes, "total": total,
            "go": total >= base.MIN_CROSSINGS and spread >= MIN_SCENES}


def frame_rate(root: Path, seq: str) -> float:
    parser = configparser.ConfigParser()
    parser.read(base.seq_dir(root, seq) / "seqinfo.ini")
    return float(parser["Sequence"]["framerate"])


def count_crossings(root: Path) -> dict:
    """Reference crossings from labels and masks, before any image is fetched."""
    for seq in SEQUENCES:
        if (base.seq_dir(root, seq) / "img").exists():
            raise ValueError(f"{seq}: images are present; count crossings before fetching them")
    lines, per_sequence, labels = {}, {}, {}
    for seq in SEQUENCES:
        if frame_rate(root, seq) != base.FPS:
            raise ValueError(f"{seq}: not {base.FPS} frames per second")
        mask = base.road_mask(root, seq)
        lines[seq] = base.line_from_mask(mask)  # from the mask only, before labels are read
        line = tuple(tuple(p) for p in lines[seq]["line"])
        boxes = base.gt_boxes(base.load_gt(root, seq))
        per_sequence[seq] = len(base.count(base.centres_of(boxes), line, mask))
        labels[seq] = base.sha256(base.seq_dir(root, seq) / "gt" / "gt.txt")
    result = {"per_sequence": per_sequence, **enough(per_sequence), "lines": lines,
              "labels_sha256": labels}
    (root / COUNT_FILE).write_text(json.dumps(result, indent=1))
    return result


def require_go(root: Path) -> dict:
    path = root / COUNT_FILE
    if not path.exists():
        raise ValueError("run the crossings step first")
    saved = json.loads(path.read_text())
    if not saved["go"]:
        raise ValueError("too few reference crossings: the test stops here as inconclusive")
    return saved


def _errors(seq: dict, variant: str) -> int:
    c = seq["crossings"][variant]
    return c["fp"] + c["fn"]


def sign_test(seqs: dict, candidate: str) -> dict:
    """One-sided sign test over sequences whose total errors differ. Reported only."""
    diffs = [_errors(q, candidate) - _errors(q, "gate_on") for q in seqs.values()]
    better, worse = sum(d < 0 for d in diffs), sum(d > 0 for d in diffs)
    n = better + worse
    p = sum(comb(n, k) for k in range(better, n + 1)) / 2 ** n if n else 1.0
    return {"better": better, "worse": worse, "p": round(p, 6)}


def scene_changes(seqs: dict, candidate: str) -> dict:
    """Change in total errors per scene, candidate minus gate on."""
    return {s: sum(_errors(seqs[q], candidate) - _errors(seqs[q], "gate_on") for q in names)
            for s, names in SCENES.items()}


def reading(verdicts: dict, changes: dict) -> dict:
    """The frozen reading of gate off; see the protocol."""
    off = verdicts["gate_off"]
    return {"svmot_result_repeats": off == "supported",
            "scenes_worse_by_more_than_2": sorted(s for s, d in changes["gate_off"].items()
                                                  if d > 2),
            "blocks_gate_off_as_default": off == "harmful"}


def run(root: Path, cache: Path) -> dict:
    saved = require_go(root)
    result = base.run(root, cache, SEQUENCES)
    for seq, info in result["sequences"].items():
        if info["line"] != saved["lines"][seq] or \
                info["crossings"]["reference"] != saved["per_sequence"][seq]:
            raise ValueError(f"{seq}: line or reference differs from the recorded count")
    changes = {c: scene_changes(result["sequences"], c) for c in CANDIDATES}
    result.update(protocol="docs/SVMOT_EXTRA_SCENES_PROTOCOL.md",
                  status="extra evidence only, not the partner venue",
                  reading=reading(result["verdicts"], changes),
                  reported_only={"scene_error_changes": changes,
                                 "sign_test": {c: sign_test(result["sequences"], c)
                                               for c in CANDIDATES}})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("crossings", "detect", "run"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=Path("models/yolox_x.onnx"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-minutes", type=float)
    args = parser.parse_args()
    cache = args.root / "gate-cache"
    if args.step == "crossings":
        result = count_crossings(args.root)
    else:
        require_go(args.root)
        cache.mkdir(exist_ok=True)
        result = (base.detect_all(args.root, args.model, cache, args.max_minutes,
                                  sequences=SEQUENCES) if args.step == "detect"
                  else run(args.root, cache))
    text = json.dumps(result, indent=1)
    if args.output:
        args.output.write_text(text)
    print(text)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
