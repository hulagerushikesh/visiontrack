"""The scaled-ratio fix on the 16 extra SVMOT sequences.

Frozen rules: docs/SCALED_RATIO_EXTRA_SCENES_PROTOCOL.md. The fix, its number and
its three checks are those of experiments/vehicle_motion_settings_confirm.py; the
lines, counter, matching and SVMOT rule are those of experiments/svmot_gate.py.
Saved detections only: no detector runs and nothing is downloaded.

<root> is the owner-local folder of the extra-scenes check.

Steps, each run on its own:
  python -m experiments.scaled_ratio_extra_scenes check --root <root> --detector yolox_x
    (published variants only; the fix is never built)
  python -m experiments.scaled_ratio_extra_scenes run   --root <root> --detector yolox_x \
      --output <part json>
  python -m experiments.scaled_ratio_extra_scenes read  --parts <json> <json> --output <json>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import experiments.svmot_extra_scenes as extra
import experiments.svmot_gate as svmot
import experiments.vehicle_motion_settings_confirm as confirm
from experiments.vehicle_motion_settings_dev import _replay_array, label, setting

PROTOCOL = "docs/SCALED_RATIO_EXTRA_SCENES_PROTOCOL.md"
HERE = Path(__file__).parent
CACHES = {"yolox_x": "gate-cache", "yolox_nano": "nano-cache"}
DECIDES = "yolox_x"
REFERENCES = svmot.VARIANTS  # gate on, gate off and the aspect-free gate
FIX = "candidate"  # the name the reused rules give the scaled ratio
EXPECTED = (49, 55)  # crossings recovered with YOLOX-X; reported, decides nothing
OPENED_BEFORE = ("seq_14_evening", "seq_15_evening")


def published(detector: str) -> dict:
    """The finished results for these sequences, one row per sequence."""
    if detector == "yolox_x":
        rows = json.loads((HERE / "svmot_extra_scenes_v1_result.json").read_text())
    else:
        rows = json.loads((HERE / "hard_scenes_second_detector_v1_result.json").read_text())
        rows = rows["sets"]["svmot_extra"]["frozen_runner"]
    return rows["sequences"]


def label_hashes() -> dict:
    return json.loads(
        (HERE / "svmot_extra_scenes_crossing_count_v1.json").read_text())["labels_sha256"]


def twice(variant: str, array: np.ndarray, frames: int) -> tuple[dict, str]:
    """The variant's output, replayed twice and byte-identical."""
    chosen = confirm.setting_for(FIX) if variant == FIX else setting(variant)
    boxes = _replay_array(chosen, array, frames)
    digest = svmot.digest(boxes)
    if digest != svmot.digest(_replay_array(chosen, array, frames)):
        raise ValueError(f"{variant}: repeatability mismatch")
    return boxes, digest


def sequence(root: Path, detector: str, seq: str, saved: dict, labels_sha256: str,
             with_fix: bool) -> dict:
    """One sequence. The fix runs only after all three published variants match."""
    path = root / CACHES[detector] / f"{seq}-detections.npy"
    if svmot.sha256(path) != saved["detections"]["detections_sha256"]:
        raise ValueError(f"{seq}: detections differ from the published run")
    if svmot.sha256(svmot.seq_dir(root, seq) / "gt" / "gt.txt") != labels_sha256:
        raise ValueError(f"{seq}: labels differ from the published count")
    array = np.load(path)
    frames, width, _ = svmot.seq_info(root, seq)
    mask = svmot.road_mask(root, seq)
    line_info = svmot.line_from_mask(mask)
    line = tuple(tuple(p) for p in line_info["line"])
    truth = svmot.gt_boxes(svmot.load_gt(root, seq))
    reference = svmot.count(svmot.centres_of(truth), line, mask)
    if line_info != saved["line"] or len(reference) != saved["crossings"]["reference"]:
        raise ValueError(f"{seq}: line or reference differs from the published run")
    out = {"crossings": {"reference": len(reference)}, "id_switches": {}, "output_sha256": {}}
    for variant in REFERENCES + ((FIX,) if with_fix else ()):
        boxes, digest = twice(variant, array, frames)
        crossings = svmot.match(reference, svmot.count(svmot.centres_of(boxes), line, mask),
                                svmot.PX_FRACTION * width)
        switches = svmot.id_switches(truth, boxes, frames)
        if variant != FIX and (digest, crossings, switches) != (
                saved["output_sha256"][variant], saved["crossings"][variant],
                saved["id_switches"][variant]):
            raise ValueError(f"{seq} {variant}: differs from the published run")
        out["crossings"][variant] = crossings
        out["id_switches"][variant] = switches
        out["output_sha256"][variant] = digest
    return out


def replay_all(root: Path, detector: str, with_fix: bool) -> dict:
    confirm.check_candidate_file()
    saved, labels = published(detector), label_hashes()
    if set(saved) != set(extra.SEQUENCES):
        raise ValueError("the published result covers other sequences")
    rows = {}
    for seq in extra.SEQUENCES:
        rows[seq] = sequence(root, detector, seq, saved[seq], labels[seq], with_fix)
        print(seq, "matches the published run", flush=True)  # no counts are shown here
    return rows


def expectation(recovered: int) -> str:
    low, high = EXPECTED
    return ("below what was expected" if recovered < low else
            "above what was expected" if recovered > high else "as expected")


def pooled(seqs: dict) -> dict:
    return {v: {**{k: sum(s["crossings"][v][k] for s in seqs.values())
                   for k in ("tp", "fp", "fn")},
                "id_switches": sum(s["id_switches"][v] for s in seqs.values())}
            for v in REFERENCES + (FIX,)}


def judge(seqs: dict) -> dict:
    """Every frozen judgement for one detector."""
    verdicts = {v: svmot.judge(seqs, v) for v in (FIX, "gate_off")}
    changes = extra.scene_changes(seqs, FIX)
    unopened = {s: r for s, r in seqs.items() if s not in OPENED_BEFORE}
    return {"prediction": confirm.predict(seqs), "svmot_rule": verdicts,
            "preferred": confirm.prefer(seqs, verdicts),
            "reported_only": {
                "pooled": pooled(seqs),
                "scene_error_changes": {FIX: changes,
                                        "gate_off": extra.scene_changes(seqs, "gate_off")},
                "scenes_worse_by_more_than_2": sorted(s for s, d in changes.items() if d > 2),
                "sign_test": extra.sign_test(seqs, FIX),
                "without_opened_sequences": confirm.predict(unopened)}}


def read(parts: list[dict]) -> dict:
    by_name = {p["detector"]: p["sequences"] for p in parts}
    if len(parts) != len(CACHES) or set(by_name) != set(CACHES):
        raise ValueError("the reading needs one part from each detector")
    for name, seqs in by_name.items():
        if set(seqs) != set(extra.SEQUENCES):
            raise ValueError(f"{name}: sequences are missing")
    results = {name: judge(by_name[name]) for name in CACHES}
    main_result = results[DECIDES]["prediction"]
    outcomes = {name: r["prediction"]["outcome"] for name, r in results.items()}
    return {"protocol": PROTOCOL, "fix": label(confirm.CANDIDATE),
            "fix_file_sha256": confirm.CANDIDATE_FILE_SHA256,
            "outcome": main_result["outcome"],
            "against_expectation": expectation(main_result["recovered"]),
            "detectors_agree": len(set(outcomes.values())) == 1,
            "results": results,
            "sequences": {name: by_name[name] for name in CACHES}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("check", "run", "read"))
    parser.add_argument("--root", type=Path)
    parser.add_argument("--detector", choices=tuple(CACHES))
    parser.add_argument("--parts", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.step == "read":
        result = read([json.loads(p.read_text()) for p in args.parts])
        print(result["outcome"], "|", result["against_expectation"])
    else:
        rows = replay_all(args.root, args.detector, with_fix=args.step == "run")
        result = {"protocol": PROTOCOL, "step": args.step, "detector": args.detector,
                  "sequences": rows}
        print(args.step, args.detector, "finished:", len(rows), "sequences")
    if args.output:
        args.output.write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
