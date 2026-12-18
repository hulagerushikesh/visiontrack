"""SVMOT label boxes with their original scores (docs/SVMOT_SCORES_PROTOCOL.md).

Repeats the label-boxes check (experiments/svmot_label_boxes.py) with one
change: each box carries the score from the publisher's det/det.txt in place of
1.0. Every other input, check and metric is reused unchanged. It explains
existing results; it is not a traffic test, and its numbers are never tracking
accuracy.

The dataset stays owner-local. Needs no image, detector or further download.
Run once, with the owner's approval:
  python -m experiments.svmot_scores --first-root <svmot-test folder> \
    --extra-root <svmot-extra folder> --scores-root <svmot-scores folder> --output <json>
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from unittest import mock

import numpy as np

import experiments.svmot_gate as base
import experiments.svmot_label_boxes as boxes_check
from visiontrack.tracking.tracker import ByteTracker

HERE = Path(__file__).parent
DET_HASHES = HERE / "svmot_scores_det_sha256.json"
LABEL_BOXES_GAP = {"gate_off": 71, "aspect_free_gate": 64}  # every box scored 1.0
HIGH, START = 0.5, 0.6  # first-stage and new-track limits, reported only


def _key(r) -> tuple:
    return (int(r[0]), float(r[2]), float(r[3]), float(r[4]), float(r[5]))


def scored_detections(gt: np.ndarray, det: np.ndarray) -> np.ndarray:
    """The label boxes, each with its detection-file score; stops if the boxes differ."""
    if Counter(map(_key, gt)) != Counter(map(_key, det)):
        raise ValueError("detection boxes differ from the label boxes")
    if not np.all((det[:, 6] > 0) & (det[:, 6] <= 1)):
        raise ValueError("a score lies outside (0, 1]")
    rows = sorted((*_key(r), float(r[6])) for r in det)
    return np.array([[n, x, y, x + w, y + h, sc, boxes_check.SHARED_CLASS]
                     for n, x, y, w, h, sc in rows], dtype=np.float64).reshape(-1, 7)


def score_effect(gap: int, label_gap: int, earlier: int) -> str:
    """The frozen table: within about a tenth of the detector gap of the 1.0 result."""
    close = abs(gap - label_gap) <= round(earlier / 10)
    return "scores change little" if close else "scores matter"


def second_stage_uses(array: np.ndarray, frames: int, variant: str) -> int:
    """Matches made with a box below the first-stage limit, in one extra replay."""
    used = 0
    original = ByteTracker._apply_match

    def counting(self, track, det):
        nonlocal used
        if det.score < self.cfg.high_score_thresh:
            used += 1
        return original(self, track, det)

    with mock.patch.object(ByteTracker, "_apply_match", counting):
        base.replay(array, frames, variant)
    return used


def load_checked(first_root: Path, extra_root: Path, scores_root: Path) -> dict:
    """The label-boxes checks, then the score checks, all before any tracking."""
    loaded = boxes_check.load_checked(first_root, extra_root)
    hashes = json.loads(DET_HASHES.read_text())["det_sha256"]
    if set(hashes) != set(loaded):
        raise ValueError("score hashes do not cover the 25 sequences")
    for seq, item in loaded.items():
        path = base.seq_dir(scores_root, seq) / "det" / "det.txt"
        if base.sha256(path) != hashes[seq]:
            raise ValueError(f"{seq}: detection file differs from its recorded hash")
        gt = base.load_gt(first_root if item["set"] == "first" else extra_root, seq)
        array = scored_detections(gt, np.loadtxt(path, delimiter=",", ndmin=2))
        boxes_check.check_same_boxes(array, item["boxes"], len(gt))
        item.update(array=array, det_sha256=hashes[seq])
    return loaded


def score(item: dict) -> dict:
    result = boxes_check.score(item)
    result["det_sha256"] = item["det_sha256"]
    s = item["array"][:, 5]
    result["low_score_boxes"] = {"below_0.5": int(np.sum(s < HIGH)),
                                 "below_0.6": int(np.sum(s < START))}
    result["second_stage_matches"] = {v: second_stage_uses(item["array"], item["frames"], v)
                                      for v in base.VARIANTS}
    return result


def summarise(seqs: dict) -> dict:
    out = boxes_check.summarise(seqs)
    out["protocol"] = "docs/SVMOT_SCORES_PROTOCOL.md"
    out["label_boxes_gap"] = LABEL_BOXES_GAP
    out["score_effect"] = {c: score_effect(out["gap"][c], LABEL_BOXES_GAP[c],
                                           boxes_check.EARLIER_GAP[c])
                           for c in boxes_check.CANDIDATES}
    out["reported_only"]["low_score_boxes"] = {
        k: sum(seqs[q]["low_score_boxes"][k] for q in seqs) for k in ("below_0.5", "below_0.6")}
    out["reported_only"]["second_stage_matches"] = {
        v: sum(seqs[q]["second_stage_matches"][v] for q in seqs) for v in base.VARIANTS}
    return out


def run(first_root: Path, extra_root: Path, scores_root: Path) -> dict:
    loaded = load_checked(first_root, extra_root, scores_root)  # before any tracking
    return summarise({seq: score(item) for seq, item in loaded.items()})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first-root", type=Path, required=True)
    parser.add_argument("--extra-root", type=Path, required=True)
    parser.add_argument("--scores-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("output exists: the protocol allows one run")
    result = run(args.first_root, args.extra_root, args.scores_root)
    args.output.write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k != "sequences"}, indent=1))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
