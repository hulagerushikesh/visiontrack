"""Try the joint road finder once on Synthehicle towns 1 to 5.

Rules, fixed before this was run on any of them: docs/MULTI_CAMERA_ROADS.md. The labels
stay on the owner's laptop; only scores are written.

  python -m experiments.multi_camera_joint_synthehicle LABELS_FOLDER RESULT.json
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from itertools import product
from pathlib import Path

import numpy as np

from experiments.multi_camera_joint import JointSettings, joint_pairs, learn_roads
from experiments.multi_camera_known_roads import MANY, enters, leaves, real_trips
from experiments.multi_camera_match import random_pairs
from experiments.multi_camera_synthehicle import (
    DRAWS,
    TOWNS,
    WEATHERS,
    Recording,
    choose,
    distance_closed,
    load_recording,
)

# In the order that settles a tie: shorter time, then less smoothing.
GRID = [JointSettings(max_travel=travel, blur=blur)
        for travel, blur in product((30.0, 60.0, 90.0, 120.0), (1.0, 2.0))]


def run_town(folder: Path, town: int) -> dict:
    recordings = [Recording(load_recording(folder / f"Town{town:02d}-N-{weather}"), 100 * town + i)
                  for i, weather in enumerate(WEATHERS)]
    tracks = [recording.tracks[True] for recording in recordings]
    trips: dict = {}
    for recording, t in zip(recordings, tracks, strict=True):
        for a, b in real_trips(recording, t):
            road = leaves(t, a), enters(t, b)
            trips[road] = trips.get(road, 0) + 1
    busy = {road for road, count in trips.items() if count >= MANY}
    rng = np.random.default_rng(town)
    rows = []
    for settings in GRID:
        roads = learn_roads(tracks, settings)
        cells = []
        for recording, t in zip(recordings, tracks, strict=True):
            pairs = joint_pairs(t, roads, settings)
            blind = [recording.idf1(random_pairs(t, len(pairs), settings, rng))
                     for _ in range(DRAWS)]
            cells.append((recording.idf1(pairs), np.mean(blind), len(pairs),
                          recording.right(pairs)))
        scores, blind, made, right = np.array(cells).T
        found = roads.found()
        rows.append({"matcher": float(scores.mean()), "blind": float(blind.mean()),
                     "pairs": int(made.sum()), "right_pairs": int(right.sum()),
                     "roads": len(found), "busy_real_roads_found": len(found & busy)})
    return {"town": town, "nothing": float(np.mean([r.idf1([]) for r in recordings])),
            "real_trips": sum(trips.values()), "busy_real_roads": len(busy), "settings": rows}


def held_out(towns: list[dict]) -> list[dict]:
    """Each town scored with the setting that was best on the other four."""
    rows = []
    for town in towns:
        index = choose([other for other in towns if other is not town])
        rows.append({"town": town["town"], "chosen": index, "nothing": town["nothing"],
                     **town["settings"][index], "distance_closed": distance_closed(town, index)})
    return rows


def verdict(rows: list[dict]) -> str:
    """The three outcomes in the rules, judged on the held-out scores."""
    floor = [max(row["nothing"], row["blind"]) for row in rows]
    average = np.mean([row["matcher"] for row in rows])
    if (all(row["matcher"] > low for row, low in zip(rows, floor, strict=True))
            and np.mean([row["distance_closed"] for row in rows]) >= 0.25):
        return "ready for the test towns"
    if average > max(np.mean([row["nothing"] for row in rows]),
                     np.mean([row["blind"] for row in rows])):
        return "helps, but not enough"
    return "failed"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("labels", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    with ProcessPoolExecutor(3) as pool:
        towns = list(pool.map(run_town, [args.labels] * len(TOWNS), TOWNS))
    rows = held_out(towns)
    result = {"grid": [asdict(settings) for settings in GRID], "chosen": choose(towns),
              "verdict": verdict(rows), "held_out": rows, "towns": towns}
    args.result.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
