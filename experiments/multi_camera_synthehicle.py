"""Choose the camera matcher's settings on Synthehicle towns 1 to 5.

Rules, fixed before the labels were downloaded: docs/MULTI_CAMERA_MATCHER.md. The labels
stay on the owner's laptop; only scores are written.

  python -m experiments.multi_camera_synthehicle LABELS_FOLDER RESULT.json
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from experiments.multi_camera_match import (
    Settings,
    best_pairs,
    find_links,
    link_gains,
    random_pairs,
    shared_ids,
    summarise,
)
from experiments.multi_camera_score import agreement, as_rows

TOWNS = (1, 2, 3, 4, 5)
WEATHERS = ("dawn", "day", "night", "rain")
SIZE, FPS, FRAMES = (1920, 1080), 10, (1, 1800)
VEHICLE = 3  # the only class in these files
DRAWS = 20
# In the order that settles a tie: shorter time, narrower window, no sides.
GRID = [Settings(max_travel=travel, widths=widths, use_sides=sides)
        for travel, widths, sides in product(
            (30.0, 60.0, 90.0, 120.0),
            ((2.0, 4.0, 8.0), (4.0, 8.0, 16.0), (8.0, 16.0, 32.0)),
            (False, True))]


def load_recording(folder: Path) -> np.ndarray:
    """Rows of camera, vehicle, frame, left, top, width, height; vehicles only."""
    parts = []
    for path in sorted(folder.glob("C*.txt")):
        data = np.loadtxt(path, delimiter=",", ndmin=2)
        data = data[data[:, 7] == VEHICLE]
        parts.append(np.column_stack([np.full(len(data), int(path.stem[1:])),
                                      data[:, 1], data[:, 0], data[:, 2:6]]))
    return as_rows(np.vstack(parts))


def hide_ids(rows: np.ndarray, seed: int) -> np.ndarray:
    """Give each camera its own shuffled IDs, so they say nothing about other cameras."""
    tracks, position = np.unique(rows[:, :2], axis=0, return_inverse=True)
    names = np.random.default_rng(seed).permutation(len(tracks)) + 1
    hidden = rows.copy()
    hidden[:, 1] = names[position.ravel()]
    return hidden


class Recording:
    """One recording, with the overlap between vehicles and tracks counted once."""

    def __init__(self, rows: np.ndarray, seed: int):
        self.rows = hide_ids(rows, seed)
        self.boxes = len(rows)
        self.tracks = {sides: summarise(self.rows, dict.fromkeys(np.unique(rows[:, 0]).astype(int),
                                                                 SIZE), FPS, FRAMES, sides)
                       for sides in (False, True)}
        names = self.tracks[True].keys[:, 1]
        self.shared = agreement(rows, self.rows, 0.5)[:, np.argsort(np.argsort(names))]
        owner = {(c, n): v for c, n, v in zip(self.rows[:, 0], self.rows[:, 1], rows[:, 1],
                                              strict=True)}
        self.vehicle = np.array([owner[tuple(key)] for key in self.tracks[True].keys])

    def idf1(self, pairs: list[tuple[int, int]]) -> float:
        """The same score as ``multi_camera_score``, without comparing the boxes again."""
        keys = self.tracks[True].keys
        dots = np.column_stack([keys, np.arange(len(keys)), np.tile([0, 0, 1, 1], (len(keys), 1))])
        chain = shared_ids(dots, self.tracks[True], pairs)[:, 1].astype(int) - 1
        joined = np.zeros((len(self.shared), chain.max() + 1), dtype=np.int64)
        np.add.at(joined.T, chain, self.shared.T)
        return float(joined[linear_sum_assignment(joined, maximize=True)].sum() / self.boxes)

    def right(self, pairs: list[tuple[int, int]]) -> int:
        return sum(self.vehicle[a] == self.vehicle[b] for a, b in pairs)


def run_town(folder: Path, town: int) -> dict:
    recordings = [Recording(load_recording(folder / f"Town{town:02d}-N-{weather}"), 100 * town + i)
                  for i, weather in enumerate(WEATHERS)]
    rng = np.random.default_rng(town)
    rows = []
    for settings in GRID:
        links = find_links([r.tracks[settings.use_sides] for r in recordings], settings)
        cells = []
        for recording in recordings:
            tracks = recording.tracks[settings.use_sides]
            pairs = best_pairs(link_gains(tracks, links, settings)) if links else []
            blind = [recording.idf1(random_pairs(tracks, len(pairs), settings, rng))
                     for _ in range(DRAWS)]
            cells.append((recording.idf1(pairs), np.mean(blind), len(pairs),
                          recording.right(pairs)))
        scores, blind, made, right = np.array(cells).T
        rows.append({"roads": len(links), "matcher": float(scores.mean()),
                     "blind": float(blind.mean()), "pairs": int(made.sum()),
                     "right_pairs": int(right.sum())})
    return {"town": town, "tracks": sum(len(r.vehicle) for r in recordings),
            "nothing": float(np.mean([r.idf1([]) for r in recordings])), "settings": rows}


def choose(towns: list[dict]) -> int:
    """Highest average over towns; the grid's order settles a tie."""
    average = np.mean([[row["matcher"] for row in town["settings"]] for town in towns], axis=0)
    return int(np.argmax(np.round(average, 9)))


def distance_closed(town: dict, index: int) -> float:
    row = town["settings"][index]
    floor = max(town["nothing"], row["blind"])
    return (row["matcher"] - floor) / (1 - floor)


def summary(towns: list[dict]) -> dict:
    best = choose(towns)
    held_out = []
    for town in towns:
        index = choose([other for other in towns if other is not town])
        row = town["settings"][index]
        held_out.append({"town": town["town"], "chosen": index, "matcher": row["matcher"],
                         "blind": row["blind"], "nothing": town["nothing"],
                         "distance_closed": distance_closed(town, index)})
    return {"grid": [{"max_travel": s.max_travel, "widths": s.widths, "use_sides": s.use_sides}
                     for s in GRID],
            "chosen": best, "towns": towns,
            "distance_closed": [distance_closed(town, best) for town in towns],
            "held_out": held_out}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("labels", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    with ProcessPoolExecutor(3) as pool:
        towns = list(pool.map(run_town, [args.labels] * len(TOWNS), TOWNS))
    args.result.write_text(json.dumps(summary(towns), indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
