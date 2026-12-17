"""SVMOT label-boxes check (docs/SVMOT_LABEL_BOXES_PROTOCOL.md).

Replays the SVMOT gate comparison on the labelled boxes instead of our
detector's boxes, over the 25 sequences both SVMOT tests used. Lines, counter,
matching, variants and ID-switch metric are reused unchanged from
experiments/svmot_gate.py. It explains existing results; it is not a traffic
test, and its numbers are never tracking accuracy.

The dataset stays owner-local, in the two folders of the earlier tests. Needs no
image, detector or download. Run once, with the owner's approval:
  python -m experiments.svmot_label_boxes --first-root <svmot-test folder> \
    --extra-root <svmot-extra folder> --output <json>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import experiments.svmot_gate as base
from experiments.svmot_extra_scenes import SCENES as EXTRA_SCENES
from experiments.svmot_extra_scenes import SEQUENCES as EXTRA_SEQUENCES

HERE = Path(__file__).parent
FIRST_RESULT = HERE / "svmot_gate_v1_result.json"
EXTRA_RESULT = HERE / "svmot_extra_scenes_v1_result.json"
EXTRA_LABELS = HERE / "svmot_extra_scenes_crossing_count_v1.json"
REFERENCE_TOTALS = {"first": 99, "extra": 457}
SCENES = {**EXTRA_SCENES, "scene_05": base.TEST_SEQUENCES[:4],
          "scene_06": base.TEST_SEQUENCES[4:]}
CANDIDATES = ("gate_off", "aspect_free_gate")
EARLIER_GAP = {"gate_off": 82, "aspect_free_gate": 68}  # with our detector's boxes
SCORE = 1.0
SHARED_CLASS = 2


def label_detections(gt: np.ndarray) -> np.ndarray:
    """Label rows as detector rows: one score, one class, no IDs, sorted by position."""
    rows = sorted((int(r[0]), r[2], r[3], r[4], r[5]) for r in gt)
    return np.array([[n, x, y, x + w, y + h, SCORE, SHARED_CLASS] for n, x, y, w, h in rows],
                    dtype=np.float64).reshape(-1, 7)


def check_same_boxes(array: np.ndarray, reference_boxes: dict, rows: int) -> None:
    """The tracker's input is exactly the label boxes, frame by frame."""
    given = sorted((int(r[0]), *map(float, r[1:5])) for r in array)
    labelled = sorted((n, *map(float, b)) for (n, _), b in reference_boxes.items())
    if len(reference_boxes) != rows or given != labelled:
        raise ValueError("tracker input differs from the label boxes")


def gap_reading(gap: int, earlier: int) -> str:
    """The frozen table: half of the earlier gap, and about a tenth of it."""
    tenth = round(earlier / 10)
    if gap >= earlier / 2:
        return "the loss stays"
    if gap > tenth:
        return "the loss shrinks"
    if gap >= -tenth:
        return "the loss goes away"
    return "the loss reverses"


def pooled(seqs: dict, names) -> dict:
    out = {"reference": sum(seqs[q]["crossings"]["reference"] for q in names)}
    for v in base.VARIANTS:
        out[v] = {k: sum(seqs[q]["crossings"][v][k] for q in names) for k in ("tp", "fp", "fn")}
        out[v]["id_switches"] = sum(seqs[q]["id_switches"][v] for q in names)
    return out


def load_checked(first_root: Path, extra_root: Path) -> dict:
    """Every check that must pass before anything is tracked or scored."""
    receipt = json.loads((first_root / "download-receipt.json").read_text())["sequences"]
    sets = {
        "first": (first_root, base.TEST_SEQUENCES, json.loads(FIRST_RESULT.read_text()),
                  {q: receipt[q]["sha256"]["gt/gt.txt"] for q in base.TEST_SEQUENCES}),
        "extra": (extra_root, EXTRA_SEQUENCES, json.loads(EXTRA_RESULT.read_text()),
                  json.loads(EXTRA_LABELS.read_text())["labels_sha256"]),
    }
    loaded = {}
    for name, (root, sequences, published, hashes) in sets.items():
        total = 0
        for seq in sequences:
            if base.sha256(base.seq_dir(root, seq) / "gt" / "gt.txt") != hashes[seq]:
                raise ValueError(f"{seq}: label file differs from its recorded hash")
            frames, width, _ = base.seq_info(root, seq)
            mask = base.road_mask(root, seq)
            line_info = base.line_from_mask(mask)
            line = tuple(tuple(p) for p in line_info["line"])
            gt = base.load_gt(root, seq)
            boxes = base.gt_boxes(gt)
            reference = base.count(base.centres_of(boxes), line, mask)
            before = published["sequences"][seq]
            if line_info != before["line"] or len(reference) != before["crossings"]["reference"]:
                raise ValueError(f"{seq}: line or reference differs from the published result")
            array = label_detections(gt)
            check_same_boxes(array, boxes, len(gt))
            total += len(reference)
            loaded[seq] = {"set": name, "frames": frames, "max_px": base.PX_FRACTION * width,
                           "mask": mask, "line": line, "boxes": boxes, "reference": reference,
                           "array": array, "labels_sha256": hashes[seq]}
        if total != REFERENCE_TOTALS[name]:
            raise ValueError(f"{name} set: {total} reference crossings, "
                             f"not {REFERENCE_TOTALS[name]}")
    return loaded


def score(item: dict) -> dict:
    result = {"set": item["set"], "labels_sha256": item["labels_sha256"],
              "label_boxes": len(item["array"]),
              "crossings": {"reference": len(item["reference"])}, "id_switches": {},
              "output_sha256": {}}
    for variant in base.VARIANTS:
        boxes = base.replay(item["array"], item["frames"], variant)
        if base.digest(boxes) != base.digest(base.replay(item["array"], item["frames"], variant)):
            raise ValueError("repeatability mismatch")
        found = base.count(base.centres_of(boxes), item["line"], item["mask"])
        result["crossings"][variant] = base.match(item["reference"], found, item["max_px"])
        result["id_switches"][variant] = base.id_switches(item["boxes"], boxes, item["frames"])
        result["output_sha256"][variant] = base.digest(boxes)
    return result


def summarise(seqs: dict) -> dict:
    total = pooled(seqs, seqs)
    gaps = {c: total["gate_on"]["fn"] - total[c]["fn"] for c in CANDIDATES}
    return {"protocol": "docs/SVMOT_LABEL_BOXES_PROTOCOL.md",
            "status": "explains existing results; not a traffic test or an accuracy figure",
            "pooled": total, "gap": gaps, "earlier_gap": EARLIER_GAP,
            "reading": {c: gap_reading(gaps[c], EARLIER_GAP[c]) for c in CANDIDATES},
            "reported_only": {
                "decision_rule": {c: base.judge(seqs, c) for c in CANDIDATES},
                "per_set": {s: pooled(seqs, [q for q in seqs if seqs[q]["set"] == s])
                            for s in REFERENCE_TOTALS},
                "per_scene": {s: pooled(seqs, names) for s, names in SCENES.items()}},
            "sequences": seqs}


def run(first_root: Path, extra_root: Path) -> dict:
    loaded = load_checked(first_root, extra_root)  # all sequences, before any tracking
    return summarise({seq: score(item) for seq, item in loaded.items()})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first-root", type=Path, required=True)
    parser.add_argument("--extra-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("output exists: the protocol allows one run")
    result = run(args.first_root, args.extra_root)
    args.output.write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k != "sequences"}, indent=1))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
