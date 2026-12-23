"""How much of the SVMOT gate result rests on frames looked at earlier.

On 2026-11-14, before docs/SVMOT_GATE_TEST_PROTOCOL.md was frozen, short clips of
eight of its nine test sequences, and of two of the 16 extra ones, were opened
for local diagnostics, some of which compared motion gates. None of those checks
scored a frame after frame 300. This splits the finished result at frame 300, so
the part nobody had looked at can be read on its own.

Post-hoc: it changes no rule, verdict or published number. It replays saved
detections only.

  python -m experiments.svmot_prior_use --test-root <root> --extra-root <root> \
      --output experiments/svmot_prior_use_v1_result.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import experiments.svmot_gate as base
from experiments.gram_rtm_gate import sha256
from experiments.svmot_extra_scenes import SEQUENCES as EXTRA_SEQUENCES
from visiontrack.core.assignment import linear_assignment

LAST_SEEN_FRAME = 300
# First and last frame whose images were opened on 2026-11-14.
OPENED = {
    "seq_22_morning": (1, 300), "seq_23_morning": (151, 270),
    "seq_24_morning": (151, 270), "seq_26_evening": (170, 265),
    "seq_27_evening": (155, 245), "seq_28_evening": (10, 100),
    "seq_29_evening": (151, 270), "seq_30_evening": (151, 270),
    "seq_14_evening": (151, 270), "seq_15_evening": (151, 270),
}
VARIANTS = ("gate_on", "gate_off")


def outcomes(reference: list[dict], predicted: list[dict], max_px: float) -> dict:
    """The matching rule of gram_rtm_gate.match, keeping the frame of every outcome."""
    pairs = []
    if reference and predicted:
        cost = np.zeros((len(reference), len(predicted)))
        for i, r in enumerate(reference):
            for j, p in enumerate(predicted):
                df = abs(r["frame"] - p["frame"])
                dist = ((r["x"] - p["x"]) ** 2 + (r["y"] - p["y"]) ** 2) ** 0.5
                if r["dir"] == p["dir"] and df <= base.MAX_FRAMES and dist <= max_px:
                    cost[i, j] = df - 1000.0
        rows, cols = linear_assignment(cost)
        pairs = [(int(i), int(j)) for i, j in zip(rows, cols, strict=True) if cost[i, j] < 0]
    hit_r, hit_p = {i for i, _ in pairs}, {j for _, j in pairs}
    return {"missed": [r["frame"] for i, r in enumerate(reference) if i not in hit_r],
            "false": [p["frame"] for j, p in enumerate(predicted) if j not in hit_p]}


def split(frames: list[int], last: int = LAST_SEEN_FRAME) -> dict:
    early = sum(f <= last for f in frames)
    return {"up_to_300": early, "after_300": len(frames) - early}


def measure(root: Path, seq: str) -> dict:
    cache = root / "gate-cache"
    frames, width, _ = base.seq_info(root, seq)
    receipt = json.loads((cache / f"{seq}-detections.json").read_text())
    path = cache / f"{seq}-detections.npy"
    if sha256(path) != receipt["detections_sha256"]:
        raise ValueError("detections changed since they were computed")
    array, mask = np.load(path), base.road_mask(root, seq)
    line = tuple(tuple(p) for p in base.line_from_mask(mask)["line"])
    reference = base.count(base.centres_of(base.gt_boxes(base.load_gt(root, seq))), line, mask)
    row = {"frames": frames, "opened_2026_11_14": OPENED.get(seq),
           "reference": split([r["frame"] for r in reference])}
    for variant in VARIANTS:
        boxes = base.replay(array, frames, variant)
        found = outcomes(reference, base.count(base.centres_of(boxes), line, mask),
                         base.PX_FRACTION * width)
        row[variant] = {k: split(v) for k, v in found.items()}
    return row


def pool(rows: dict, names) -> dict:
    parts = ("up_to_300", "after_300")
    return {"sequences": len(names), "frames": sum(rows[s]["frames"] for s in names),
            "reference": {p: sum(rows[s]["reference"][p] for s in names) for p in parts},
            **{v: {k: {p: sum(rows[s][v][k][p] for s in names) for p in parts}
                   for k in ("missed", "false")} for v in VARIANTS}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-root", type=Path, required=True)
    parser.add_argument("--extra-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = {}
    for root, names in ((args.test_root, base.TEST_SEQUENCES), (args.extra_root, EXTRA_SEQUENCES)):
        for seq in names:
            rows[seq] = measure(root, seq)
            print(seq, rows[seq], flush=True)
    unopened = [s for s in rows if s not in OPENED]
    result = {
        "record": "docs/SVMOT_GATE_TEST_PROTOCOL.md", "post_hoc": True,
        "last_seen_frame": LAST_SEEN_FRAME, "sequences": rows,
        "frozen_test": pool(rows, base.TEST_SEQUENCES),
        "extra_scenes": pool(rows, EXTRA_SEQUENCES),
        "extra_scenes_never_opened": pool(rows, [s for s in EXTRA_SEQUENCES if s in unopened]),
        "opened_frames_in_frozen_test": sum(b - a + 1 for s, (a, b) in OPENED.items()
                                            if s in base.TEST_SEQUENCES),
    }
    args.output.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "sequences"}, indent=1))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
