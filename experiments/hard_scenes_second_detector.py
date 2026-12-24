"""Second detector on the hard scenes (docs/HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md).

Repeats three finished gate tests (SVMOT test sequences, SVMOT extra scenes and
GRAM-RTM Urban1) with one change: detections come from the local YOLOX nano file
instead of YOLOX-X. Lines, counter, matching, variants and decision rules are
reused unchanged from each test's own runner. Nano detections go to their own
folder, so the YOLOX-X detections are never touched.

<data> is the owner-local folder that holds the three dataset folders.

Steps, each run on its own:
  python -m experiments.hard_scenes_second_detector check  --data <data> --set svmot_test
    (every image still matches its download receipt)
  python -m experiments.hard_scenes_second_detector time   --data <data>
  python -m experiments.hard_scenes_second_detector detect --data <data> --set svmot_test \
      --max-minutes 30
    (resumable: repeat the same command until it reports status complete)
  python -m experiments.hard_scenes_second_detector run    --data <data> --set svmot_test \
      --output <json>
  python -m experiments.hard_scenes_second_detector read   --parts <json> <json> <json> \
      --output <json>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np

import experiments.svmot_extra_scenes as extra
import experiments.svmot_gate as svmot
import experiments.urban1_gate as urban
from experiments.gram_rtm_gate import detect_sequence, sha256
from experiments.gram_rtm_second_detector import INPUT_SIZE, MODEL_SHA256, detector

PROTOCOL = "docs/HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md"
CACHE = "nano-cache"
FIRST_CACHE = "gate-cache"  # the finished YOLOX-X detections, read only
FOLDERS = {"svmot_test": "svmot-test-v1", "svmot_extra": "svmot-extra-v1",
           "urban1": "gram-rtm-intake-v1"}
SEQUENCES = {"svmot_test": svmot.TEST_SEQUENCES, "svmot_extra": extra.SEQUENCES}
VARIANTS = svmot.VARIANTS
HERE = Path(__file__).parent
PUBLISHED = {"svmot_test": HERE / "svmot_gate_v1_result.json",
             "svmot_extra": HERE / "svmot_extra_scenes_v1_result.json"}
# Urban1's result was published in its protocol, not as a file.
URBAN1_IMAGES_SHA256 = "dd82f2f564c36cca37523a26ab643c779612c9e25a05cb89fbfdc8470ba83b50"
URBAN1_PUBLISHED = {"gate_on": {"tp": 103, "fp": 8, "fn": 169},
                    "gate_off": {"tp": 160, "fp": 13, "fn": 112},
                    "aspect_free_gate": {"tp": 129, "fp": 13, "fn": 143}}
REACH = 15  # frames either side of a crossing used for the coverage report
COVER_IOU = 0.5


# --- images and detections -------------------------------------------------------------

def check(data: Path, name: str) -> dict:
    """Every image still matches the SHA-256 recorded when it was downloaded."""
    root = data / FOLDERS[name]
    if name == "urban1":
        ok = sha256(root / "images" / "Urban1.zip") == URBAN1_IMAGES_SHA256
        return {"set": name, "archives": 1, "passed": ok}
    receipt = json.loads((root / "download-receipt.json").read_text())["sequences"]
    images, wrong = 0, []
    for seq in SEQUENCES[name]:
        expected = {k: v for k, v in receipt[seq]["sha256"].items() if k.startswith("img/")}
        if len(expected) != svmot.seq_info(root, seq)[0]:
            raise ValueError(f"{seq}: the receipt does not cover every frame")
        for member, digest in expected.items():
            data_bytes = (svmot.seq_dir(root, seq) / member).read_bytes()
            images += 1
            if hashlib.sha256(data_bytes).hexdigest() != digest:
                wrong.append(f"{seq}/{member}")
    return {"set": name, "images": images, "wrong": wrong, "passed": not wrong}


def time_detector(data: Path, model: Path, n: int = 20) -> dict:
    """Seconds per frame on n evenly spaced frames of each set (no labels used)."""
    det, out = detector(model), {}
    for name, folder in FOLDERS.items():
        root = data / folder
        if name == "urban1":
            seq, frames, total, reader = urban.SEQ, urban.FRAMES, urban.FRAMES, \
                urban.frames_from_zip
        else:
            seq, reader = SEQUENCES[name][0], svmot.frames_from_folder
            frames = svmot.seq_info(root, seq)[0]
            total = sum(svmot.seq_info(root, q)[0] for q in SEQUENCES[name])
        indices = [int(round(i)) for i in np.linspace(5, frames - 2, n)]
        start = time.perf_counter()
        boxes = sum(len(det.detect(img)) for _, img in reader(root, seq, indices))
        seconds = (time.perf_counter() - start) / n
        out[name] = {"sequence": seq, "timed_frames": n, "boxes": boxes,
                     "seconds_per_frame": round(seconds, 3), "all_frames": total,
                     "full_run_minutes": round(seconds * total / 60, 1)}
    return out


def detect(data: Path, model: Path, name: str, max_minutes: float | None = None,
           det=None) -> dict:
    root = data / FOLDERS[name]
    cache = root / CACHE
    cache.mkdir(exist_ok=True)
    det = det if det is not None else detector(model)
    if name == "urban1":
        result = detect_sequence(root, model, urban.SEQ, cache, max_minutes, det=det,
                                 count=urban.FRAMES, frames=urban.frames_from_zip)
        names = (urban.SEQ,)
    else:
        names = SEQUENCES[name]
        result = svmot.detect_all(root, model, cache, max_minutes, det=det, sequences=names)
    for seq in names:  # the shared writers record the YOLOX-X settings; correct them to nano
        path = cache / f"{seq}-detections.json"
        if path.exists():
            receipt = json.loads(path.read_text())
            receipt.update(model_sha256=MODEL_SHA256, input_size=INPUT_SIZE)
            path.write_text(json.dumps(receipt, indent=1))
    return result


def load_detections(cache: Path, seq: str, model_sha256: str | None = None) -> np.ndarray:
    receipt = json.loads((cache / f"{seq}-detections.json").read_text())
    path = cache / f"{seq}-detections.npy"
    if receipt["status"] != "complete" or sha256(path) != receipt["detections_sha256"]:
        raise ValueError(f"{seq}: detections are incomplete or changed")
    if model_sha256 is not None and receipt["model_sha256"] != model_sha256:
        raise ValueError(f"{seq}: these detections are not from the nano model")
    return np.load(path)


# --- coverage: could the detector see the vehicle at all? --------------------------------

def _ious(box, others: np.ndarray) -> np.ndarray:
    x1, y1 = np.maximum(box[0], others[:, 0]), np.maximum(box[1], others[:, 1])
    x2, y2 = np.minimum(box[2], others[:, 2]), np.minimum(box[3], others[:, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = (box[2] - box[0]) * (box[3] - box[1])
    areas = (others[:, 2] - others[:, 0]) * (others[:, 3] - others[:, 1])
    return inter / np.maximum(area + areas - inter, 1e-12)


def by_frame(array: np.ndarray) -> dict[int, np.ndarray]:
    out: dict[int, list] = {}
    for row in array:
        out.setdefault(int(row[0]), []).append(row[1:5])
    return {k: np.asarray(v) for k, v in out.items()}


def covered(event: dict, labels: dict, detections: dict[int, np.ndarray]) -> bool:
    """True if, in at least half of the vehicle's labelled frames within REACH frames of
    its crossing, some detection overlaps its labelled box by at least COVER_IOU."""
    frames = [f for f in range(event["frame"] - REACH, event["frame"] + REACH + 1)
              if (f, event["id"]) in labels]
    hits = sum(f in detections and
               float(_ious(labels[(f, event["id"])], detections[f]).max()) >= COVER_IOU
               for f in frames)
    return bool(frames) and 2 * hits >= len(frames)


def units(root: Path, name: str):
    """Per sequence: (name, frames, labels, {line: reference}, {line: counter}, pixel limit)."""
    if name == "urban1":
        excluded = urban.excluded_mask(root)
        lines = {k: tuple(tuple(p) for p in v)
                 for k, v in urban.two_lines(~excluded)["lines"].items()}
        labels = urban.reference_boxes(urban.load_labels(root), urban.EXPECTED_OFFSET)
        counters = {k: (lambda c, line=line: urban.count(c, line, excluded))
                    for k, line in lines.items()}
        yield (urban.SEQ, urban.FRAMES, labels,
               {k: f(urban.centres_of(labels)) for k, f in counters.items()}, counters,
               urban.PX_FRACTION * urban.WIDTH)
        return
    for seq in SEQUENCES[name]:
        frames, width, _ = svmot.seq_info(root, seq)
        mask = svmot.road_mask(root, seq)
        line = tuple(tuple(p) for p in svmot.line_from_mask(mask)["line"])
        labels = svmot.gt_boxes(svmot.load_gt(root, seq))
        counters = {"line": lambda c, line=line, mask=mask: svmot.count(c, line, mask)}
        yield (seq, frames, labels, {"line": counters["line"](svmot.centres_of(labels))},
               counters, svmot.PX_FRACTION * width)


def tally(root: Path, cache: Path, name: str, model_sha256: str | None = None) -> dict:
    """Counts per variant, with the misses split by whether the detector covered the
    vehicle, plus the hash of every tracker output."""
    rows = {}
    for seq, frames, labels, reference, counters, max_px in units(root, name):
        array = load_detections(cache, seq, model_sha256)
        found = by_frame(array)
        seen = {k: [covered(e, labels, found) for e in events]
                for k, events in reference.items()}
        row = {"reference": sum(map(len, reference.values())),
               "covered": sum(sum(v) for v in seen.values()), "output_sha256": {}}
        for variant in VARIANTS:
            boxes = svmot.replay(array, frames, variant)
            centres = svmot.centres_of(boxes)
            counts = {"tp": 0, "fp": 0, "fn": 0, "fn_covered": 0}
            for k, events in reference.items():
                predicted = counters[k](centres)
                pairs = urban.match_pairs(events, predicted, max_px)
                hit = {i for i, _ in pairs}
                counts["tp"] += len(pairs)
                counts["fp"] += len(predicted) - len(pairs)
                counts["fn"] += len(events) - len(pairs)
                counts["fn_covered"] += sum(s and i not in hit for i, s in enumerate(seen[k]))
            row[variant] = counts
            row["output_sha256"][variant] = svmot.digest(boxes)
        rows[seq] = row
    return rows


# --- control, comparison and reading -----------------------------------------------------

def same_counts(rows: dict, crossings: dict) -> bool:
    return set(rows) == set(crossings) and all(
        rows[s][v][k] == crossings[s][v][k]
        for s in rows for v in VARIANTS for k in ("tp", "fp", "fn"))


def control(rows: dict, name: str) -> None:
    """The saved YOLOX-X detections, through this code, must give the published result."""
    if name == "urban1":
        published = {urban.SEQ: URBAN1_PUBLISHED}
    else:
        record = json.loads(PUBLISHED[name].read_text())["sequences"]
        published = {s: r["crossings"] for s, r in record.items()}
        if any(rows[s]["output_sha256"] != r["output_sha256"] for s, r in record.items()):
            raise ValueError("control failed: a YOLOX-X tracker output changed")
    if not same_counts(rows, published):
        raise ValueError("control failed: YOLOX-X counts differ from the published result")


def pool(rows: dict) -> dict:
    return {"reference": sum(r["reference"] for r in rows.values()),
            "covered": sum(r["covered"] for r in rows.values()),
            **{v: {k: sum(r[v][k] for r in rows.values())
                   for k in ("tp", "fp", "fn", "fn_covered")} for v in VARIANTS}}


def gain(pooled: dict, candidate: str = "gate_off") -> int:
    """Crossings recovered by the candidate: missed with the gate on, minus missed with it."""
    return pooled["gate_on"]["fn"] - pooled[candidate]["fn"]


def run(data: Path, name: str) -> dict:
    root = data / FOLDERS[name]
    first = tally(root, root / FIRST_CACHE, name)
    control(first, name)  # before any nano number is computed
    second = tally(root, root / CACHE, name, MODEL_SHA256)
    if name == "urban1":
        result = urban.run(root, root / CACHE)
        crossings = {urban.SEQ: result["result"]["crossings"]}
    else:
        result = (svmot.run(root, root / CACHE, SEQUENCES[name]) if name == "svmot_test"
                  else extra.run(root, root / CACHE))
        crossings = {s: r["crossings"] for s, r in result["sequences"].items()}
    if not same_counts(second, crossings):
        raise ValueError("the coverage report and the frozen runner disagree")
    result["rules_from"] = result.pop("protocol")
    result.pop("reading", None)  # the old tests' readings do not apply here
    return {"set": name, "protocol": PROTOCOL,
            "detector": {"model_sha256": MODEL_SHA256, "input_size": INPUT_SIZE},
            "verdicts": result["verdicts"], "frozen_runner": result,
            "pooled": {"nano": pool(second), "yolox_x": pool(first)},
            "per_sequence": {"nano": second, "yolox_x": first}}


def reading(verdicts: dict[str, str], nano_gain: int, first_gain: int) -> str:
    """The frozen reading of gate off over the three sets; see the protocol."""
    values = list(verdicts.values())
    if "harmful" in values or "supported" not in values:
        return "does not hold"
    if all(v == "supported" for v in values) and 2 * nano_gain >= first_gain:
        return "holds"
    return "holds, but smaller or uneven"


def read(parts: list[dict]) -> dict:
    sets = {p["set"]: p for p in parts}
    if set(sets) != set(FOLDERS):
        raise ValueError("the reading needs all three sets")
    order = tuple(FOLDERS)
    pooled = {d: pool({n: sets[n]["pooled"][d] for n in order}) for d in ("nano", "yolox_x")}
    verdicts = {v: {n: sets[n]["verdicts"][v] for n in order}
                for v in ("gate_off", "aspect_free_gate")}
    gains = {d: {**{n: gain(sets[n]["pooled"][d]) for n in order}, "pooled": gain(pooled[d])}
             for d in pooled}
    return {"protocol": PROTOCOL, "verdicts": verdicts, "gain_gate_off": gains,
            "reading": reading(verdicts["gate_off"], gains["nano"]["pooled"],
                               gains["yolox_x"]["pooled"]),
            "pooled": pooled, "sets": {n: sets[n] for n in order}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("check", "time", "detect", "run", "read"))
    parser.add_argument("--data", type=Path)
    parser.add_argument("--set", choices=tuple(FOLDERS), dest="name")
    parser.add_argument("--model", type=Path, default=Path("models/yolox_nano.onnx"))
    parser.add_argument("--max-minutes", type=float,
                        help="detect: start no new part after this many minutes")
    parser.add_argument("--parts", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.step == "check":
        result = check(args.data, args.name)
    elif args.step == "time":
        result = time_detector(args.data, args.model)
    elif args.step == "detect":
        result = detect(args.data, args.model, args.name, args.max_minutes)
    elif args.step == "run":
        result = run(args.data, args.name)
    else:
        result = read([json.loads(p.read_text()) for p in args.parts])
    text = json.dumps(result, indent=1)
    if args.output:
        args.output.write_text(text + "\n")
    print(text if args.step in ("check", "time", "detect") else
          json.dumps({k: result[k] for k in ("verdicts", "pooled", "reading") if k in result},
                     indent=1))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
