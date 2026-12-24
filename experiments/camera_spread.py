"""Is the gate's cost spread over cameras, or driven by a few?

Method: docs/CAMERA_SPREAD_ANALYSIS.md. Post-hoc: it reads counts from published
result files only, runs no tracker, and changes no rule, verdict or default.

  python -m experiments.camera_spread --output experiments/camera_spread_v1_result.json
"""
from __future__ import annotations

import argparse
import json
from itertools import combinations
from math import comb, sqrt
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCES = {
    "visiontrack": ("count_reliability_part_a_v1_result.json", "svmot_gate_v1_result.json",
                    "svmot_extra_scenes_v1_result.json"),
    "bytetrack": ("second_tracker_v1_result.json",),
    "yolox_nano": ("gram_rtm_second_detector_v1_result.json",
                   "hard_scenes_second_detector_v1_result.json"),
}
# First and last sequence number of each SVMOT scene, from the publisher's by_scene.json.
SVMOT_SCENES = {1: (1, 3), 2: (4, 12), 3: (13, 16), 4: (17, 21), 5: (22, 25), 6: (26, 30)}
SITES = {"c001": "RoundaboutHD", "c003": "RoundaboutHD", "c004": "RoundaboutHD",
         "M-30": "M-30", "M-30-HD": "M-30"}  # every other camera is its own site
MEASURES = ("missed", "total_errors")
DRAWS, SEED = 100_000, 20261224
# 97.5th percentile of Student's t, by degrees of freedom (standard table).
T_975 = {2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262,
         10: 2.228, 11: 2.201, 12: 2.179}


def scene_of(sequence: str) -> str:
    """``seq_07_morning`` -> ``SVMOT scene 2``."""
    number = int(sequence.split("_")[1])
    for scene, (first, last) in SVMOT_SCENES.items():
        if first <= number <= last:
            return f"SVMOT scene {scene}"
    raise ValueError(f"unknown SVMOT sequence: {sequence}")


def counts(reference: int, row: dict) -> dict:
    """Reference, missed and false counts of one camera with the gate on and off."""
    for variant in ("gate_on", "gate_off"):
        if row[variant]["tp"] + row[variant]["fn"] != reference:
            raise ValueError("correct plus missed must equal the reference crossings")
    return {"reference": reference,
            "missed_on": row["gate_on"]["fn"], "missed_off": row["gate_off"]["fn"],
            "false_on": row["gate_on"]["fp"], "false_off": row["gate_off"]["fp"]}


def add(cameras: dict, name: str, row: dict) -> None:
    old = cameras.get(name)
    cameras[name] = {k: v + (old[k] if old else 0) for k, v in row.items()}


def load(name: str) -> dict:
    return json.loads((HERE / name).read_text())


def visiontrack_cameras() -> dict:
    part_a, test, extra = (load(f) for f in SOURCES["visiontrack"])
    cameras: dict = {}
    for key in ("roundabouthd/c001", "roundabouthd/c003", "roundabouthd/c004",
                "gram-rtm/M-30", "gram-rtm/M-30-HD", "urban1/Urban1"):
        row = part_a["results"][key]
        add(cameras, key.split("/")[1], counts(row["gate_on"]["reference"], row))
    for sequence, row in {**extra["sequences"], **test["sequences"]}.items():
        add(cameras, scene_of(sequence), counts(row["crossings"]["reference"], row["crossings"]))
    return cameras


def bytetrack_cameras(like: dict) -> dict:
    """ByteTrack's counts. Its file omits per-camera references, so tp + fn gives them."""
    cameras: dict = {}
    for name, venue in load(SOURCES["bytetrack"][0])["sets"].items():
        for unit, row in venue["per_sequence"].items():
            reference = row["gate_on"]["tp"] + row["gate_on"]["fn"]
            add(cameras, scene_of(unit) if name == "svmot" else unit, counts(reference, row))
    ours = {c: v["reference"] for c, v in like.items()}
    if {c: v["reference"] for c, v in cameras.items()} != ours:
        raise ValueError("ByteTrack and VisionTrack must share cameras and reference crossings")
    return cameras


def nano_cameras() -> dict:
    motorway, hard = (load(f) for f in SOURCES["yolox_nano"])
    cameras: dict = {}
    for unit, row in motorway["sequences"].items():
        add(cameras, unit, counts(row["main"]["cancel"]["reference"], row["main"]["cancel"]))
    for name, venue in hard["sets"].items():
        for unit, row in venue["per_sequence"]["nano"].items():
            camera = unit if name == "urban1" else scene_of(unit)
            add(cameras, camera, counts(row["reference"], row))
    return cameras


def by_site(cameras: dict) -> dict:
    sites: dict = {}
    for camera, row in cameras.items():
        add(sites, SITES.get(camera, camera), row)
    return sites


def drops(units: dict, measure: str) -> tuple[np.ndarray, np.ndarray]:
    """Errors saved by switching the gate off, and reference crossings, per unit."""
    saved = np.array([u["missed_on"] - u["missed_off"] for u in units.values()])
    if measure == "total_errors":
        saved = saved + np.array([u["false_on"] - u["false_off"] for u in units.values()])
    return saved, np.array([u["reference"] for u in units.values()])


def per_100(saved: np.ndarray, reference: np.ndarray) -> float:
    return float(100 * saved.sum() / reference.sum())


def resampled_range(saved: np.ndarray, reference: np.ndarray, draws: int = DRAWS) -> list[float]:
    """95% range of the pooled drop when whole units are drawn with repeats."""
    pick = np.random.default_rng(SEED).integers(0, len(saved), (draws, len(saved)))
    pooled = 100 * saved[pick].sum(1) / reference[pick].sum(1)
    return [round(float(x), 1) for x in np.percentile(pooled, [2.5, 97.5])]


def equal_weight(saved: np.ndarray, reference: np.ndarray) -> dict:
    """Average of the units' own drops, with a Student-t range."""
    own = 100 * saved / reference
    half = T_975[len(own) - 1] * own.std(ddof=1) / sqrt(len(own))
    return {"drop_per_100": round(float(own.mean()), 1),
            "range": [round(float(own.mean() - half), 1), round(float(own.mean() + half), 1)]}


def direction(saved: np.ndarray) -> dict:
    better, worse = int((saved > 0).sum()), int((saved < 0).sum())
    n, k = better + worse, max(better, worse)
    p = min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2**n) if n else 1.0
    return {"better": better, "worse": worse, "tied": int((saved == 0).sum()),
            "sign_test_p": round(p, 5)}


def without(units: dict, names: tuple[str, ...]) -> dict:
    return {k: v for k, v in units.items() if k not in names}


def dependence(units: dict, measure: str) -> dict:
    """The pooled drop after removing one unit, and after removing the two that help most."""
    one = {name: per_100(*drops(without(units, (name,)), measure)) for name in units}
    lowest = min(one, key=one.get)
    pair = min(combinations(units, 2), key=lambda p: per_100(*drops(without(units, p), measure)))
    rest = drops(without(units, pair), measure)
    return {"without_one": {"lowest": round(one[lowest], 1), "highest": round(max(one.values()), 1),
                            "lowest_without": lowest},
            "without_two": {"removed": list(pair), "drop_per_100": round(per_100(*rest), 1),
                            "range": resampled_range(*rest),
                            "saved": int(rest[0].sum()), "reference": int(rest[1].sum())}}


def summary(units: dict, measure: str) -> dict:
    saved, reference = drops(units, measure)
    return {"units": len(units), "saved": int(saved.sum()), "reference": int(reference.sum()),
            "drop_per_100": round(per_100(saved, reference), 1),
            "range": resampled_range(saved, reference),
            "equal_weight": equal_weight(saved, reference),
            "direction": direction(saved), "dependence": dependence(units, measure)}


def spread(row: dict) -> bool:
    """The three conditions of the reading, for one measure at site level."""
    return (row["range"][0] > 0 and row["equal_weight"]["range"][0] > 0
            and row["direction"]["better"] > row["units"] / 2
            and row["dependence"]["without_two"]["drop_per_100"] > 0
            and row["dependence"]["without_two"]["range"][0] > 0)


def analyse(cameras: dict) -> dict:
    sites = by_site(cameras)
    return {"per_camera": cameras,
            "cameras": {m: summary(cameras, m) for m in MEASURES},
            "sites": {m: summary(sites, m) for m in MEASURES}}


def run() -> dict:
    main = visiontrack_cameras()
    result = {"method": "docs/CAMERA_SPREAD_ANALYSIS.md", "post_hoc": True,
              "draws": DRAWS, "seed": SEED, "sources": SOURCES,
              "visiontrack": analyse(main),
              "reported_only": {"bytetrack": analyse(bytetrack_cameras(main)),
                                "yolox_nano": analyse(nano_cameras())}}
    checks = {m: spread(result["visiontrack"]["sites"][m]) for m in MEASURES}
    result["reading"] = {"conditions_met": checks,
                         "effect": "spread" if all(checks.values()) else "concentrated"}
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(), indent=1) + "\n")
    print(f"written: {args.output.name}")


if __name__ == "__main__":
    main()
