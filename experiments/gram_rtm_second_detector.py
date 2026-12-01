"""GRAM-RTM second-detector check (docs/GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md).

Repeats the finished GRAM-RTM motion-gate test with one change: detections
come from the local YOLOX nano file instead of YOLOX-X. Lines, counter,
matching, exclusion regions, variants and the decision rule are reused
unchanged from experiments/gram_rtm_gate.py. Detections go to their own cache
folder, so the YOLOX-X detections are never touched.

Steps, each run on its own:
  python -m experiments.gram_rtm_second_detector time   --root <root>
  python -m experiments.gram_rtm_second_detector detect --root <root> --seq M-30 \
      --max-minutes 33
    (resumable: repeat the same command until it reports status complete)
  python -m experiments.gram_rtm_second_detector run    --root <root> --output <json>
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

import experiments.gram_rtm_gate as base

MODEL_SHA256 = "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d"
INPUT_SIZE = 416  # the nano file's exported size
CACHE = "nano-cache"
FIRST_RESULT = Path(__file__).with_name("gram_rtm_gate_v1_result.json")


def detector(model: Path):
    from visiontrack.detection.yolox_onnx import YoloxDetector

    if base.sha256(model) != MODEL_SHA256:
        raise ValueError("detector model fingerprint mismatch")
    return YoloxDetector(str(model), input_size=INPUT_SIZE, conf_threshold=base.CONF,
                         iou_threshold=base.NMS, class_filter=base.CLASSES)


def time_detector(root: Path, model: Path, n: int = 20) -> dict:
    """Seconds per frame on n evenly spaced frames of each sequence (no labels used)."""
    det = detector(model)
    out = {}
    for seq, (count, _, _) in base.SEQUENCES.items():
        indices = [int(round(i)) for i in np.linspace(5, count - 2, n)]
        start = time.perf_counter()
        boxes = sum(len(det.detect(img)) for _, img in base.frames_from_zip(root, seq, indices))
        seconds = time.perf_counter() - start
        out[seq] = {"frames": n, "seconds_per_frame": round(seconds / n, 3), "boxes": boxes,
                    "full_run_minutes": round(seconds / n * count / 60, 1)}
    out["total_full_run_minutes"] = round(sum(v["full_run_minutes"] for v in out.values()), 1)
    return out


def detect(root: Path, model: Path, seq: str, max_minutes: float | None, det=None) -> dict:
    cache = root / CACHE
    receipt = base.detect_sequence(root, model, seq, cache, max_minutes,
                                   det=det if det is not None else detector(model))
    if receipt["status"] == "complete":
        # The shared writer records the YOLOX-X settings; correct them to nano.
        receipt.update(model_sha256=MODEL_SHA256, input_size=INPUT_SIZE)
        (cache / f"{seq}-detections.json").write_text(json.dumps(receipt, indent=1))
    return receipt


def replicates(verdicts: dict) -> dict:
    """The frozen reading: gate off replicates only if it is again 'supported'."""
    return {"gate_off_replicates": verdicts["gate_off"] == "supported",
            "aspect_free_gate_still_safe": verdicts["aspect_free_gate"] in ("supported",
                                                                            "no harm")}


def run(root: Path) -> dict:
    cache = root / CACHE
    for seq in base.SEQUENCES:
        if json.loads((cache / f"{seq}-detections.json").read_text())["model_sha256"] \
                != MODEL_SHA256:
            raise ValueError("cache does not hold nano detections")
    result = base.run(root, cache)
    result["protocol"] = "docs/GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md"
    result["detector"] = {"model_sha256": MODEL_SHA256, "input_size": INPUT_SIZE}
    result["reading"] = replicates(result["verdicts"])
    first = json.loads(FIRST_RESULT.read_text())
    result["yolox_x_verdicts"] = first["verdicts"]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("time", "detect", "run"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=Path("models/yolox_nano.onnx"))
    parser.add_argument("--seq", choices=tuple(base.SEQUENCES))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-minutes", type=float)
    args = parser.parse_args()
    (args.root / CACHE).mkdir(exist_ok=True)
    if args.step == "time":
        result = time_detector(args.root, args.model)
    elif args.step == "detect":
        result = detect(args.root, args.model, args.seq, args.max_minutes)
    else:
        result = run(args.root)
    text = json.dumps(result, indent=1)
    if args.output:
        args.output.write_text(text)
    print(text)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
