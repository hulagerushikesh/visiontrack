"""Can the matcher learn how each camera changes the colours, without being told?

Made-up looks on the real timing of Synthehicle towns 1 to 5, as in multi_camera_looks.
Rules, written before the run: docs/MULTI_CAMERA_COLOURS.md.

  python -m experiments.multi_camera_colours LABELS_FOLDER RESULT.json
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from experiments.multi_camera_joint import joint_pairs, learn_roads
from experiments.multi_camera_looks import SETTINGS, SIZE, likeness
from experiments.multi_camera_match import Tracks
from experiments.multi_camera_synthehicle import TOWNS, WEATHERS, Recording, load_recording

SEEDS = (0, 1)
PULL = 5.0  # the learned shift is held to its first guess as if by this many vehicles


@dataclass(frozen=True)
class Case:
    """What the made-up cameras do to the looks."""

    name: str
    shift: float = 0.0  # a fixed change per camera, against 1 for how much vehicles differ
    noise: float = 1.1  # 27 in 100 when nothing is shifted; 1.5 is 11 in 100
    each_time: bool = False  # another shift in each of the town's four recordings
    mix: float = 0.0  # share of the looks that vehicles from one camera have in common
    stretch: float = 0.0  # cameras also strengthen or weaken colours


CASES = (Case("no shift"), Case("small shift", 0.5), Case("large shift", 1.0),
         Case("very large shift", 2.0), Case("large shift, new in each recording", 1.0,
                                             each_time=True),
         Case("large shift, weak looks", 1.0, noise=1.5),
         Case("large shift, stretched colours", 1.0, stretch=0.3),
         Case("no shift, different traffic", 0.0, mix=0.5),
         Case("large shift, different traffic", 1.0, mix=0.5))


def first_camera(vehicle: np.ndarray, tracks: Tracks) -> np.ndarray:
    """Per track: the camera that saw its vehicle first."""
    first = {}
    for i in np.argsort(tracks.start, kind="stable"):
        first.setdefault(vehicle[i], tracks.keys[i, 0])
    return np.array([first[v] for v in vehicle], dtype=int)


def make_seen(case: Case, town: int, seed: int, vehicles: list[np.ndarray],
              everyone: list[Tracks]) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Per recording: what the cameras report, and the same with every camera change undone."""
    rng = np.random.default_rng((town, seed))  # the draws of multi_camera_looks
    camera = np.random.default_rng((town, seed, 9))
    offset = case.shift * camera.normal(size=(100, SIZE))
    extra = np.random.default_rng((town, seed, 10))
    gain = np.exp(case.stretch * extra.normal(size=(100, SIZE)))
    common = extra.normal(size=(100, SIZE))
    seen, clean = [], []
    for vehicle, tracks in zip(vehicles, everyone, strict=True):
        names, index = np.unique(vehicle, return_inverse=True)
        look = rng.normal(size=(len(names), SIZE))[index]
        if case.mix:
            home = common[first_camera(vehicle, tracks)]
            look = np.sqrt(1 - case.mix) * look + np.sqrt(case.mix) * home
        look = look + case.noise * rng.normal(size=(len(vehicle), SIZE))
        if case.each_time:
            offset = case.shift * camera.normal(size=(100, SIZE))
        cam = tracks.keys[:, 0]
        clean.append(look)
        seen.append(gain[cam] * look + offset[cam])
    return seen, clean


class Shifts:
    """One colour shift per camera and recording, improved from the matches so far.

    Two looks of one vehicle differ by the two cameras' shifts and by noise. So the best
    shifts, given the chances of all matches, are a weighted least-squares fit.
    """

    def __init__(self, seen: list[np.ndarray], everyone: list[Tracks], noise: float):
        self.seen, self.noise = seen, noise
        self.where, places = [], 0
        for tracks in everyone:
            names, index = np.unique(tracks.keys[:, 0], return_inverse=True)
            self.where.append(index + places)
            places += len(names)
        self.first = np.zeros((places, SIZE))  # the average look in each camera
        for look, where in zip(seen, self.where, strict=True):
            np.add.at(self.first, where, look)
        self.first /= np.bincount(np.concatenate(self.where), minlength=places)[:, None]
        self.now = self.first.copy()

    def undone(self) -> list[np.ndarray]:
        return [look - self.now[where] for look, where in zip(self.seen, self.where, strict=True)]

    def tables(self) -> list[np.ndarray]:
        return [likeness(look, look, self.noise, None) for look in self.undone()]

    def __call__(self, matches) -> list[np.ndarray]:
        size = len(self.now)
        links, right = np.zeros((size, size)), np.zeros((size, SIZE))
        for look, where, (a, b, chance) in zip(self.seen, self.where, matches, strict=True):
            np.add.at(links, (where[a], where[b]), chance)
            change = chance[:, None] * (look[a] - look[b])
            np.add.at(right, where[a], change)
            np.add.at(right, where[b], -change)
        links = links + links.T
        left = np.diag(links.sum(axis=1) + PULL) - links
        self.now = np.linalg.solve(left, right + PULL * self.first)
        return self.tables()


def run_town(folder: Path, town: int) -> dict:
    recordings = [Recording(load_recording(folder / f"Town{town:02d}-N-{weather}"), 100 * town + i)
                  for i, weather in enumerate(WEATHERS)]
    tracks = [recording.tracks[True] for recording in recordings]
    vehicles = [recording.vehicle for recording in recordings]
    timed = learn_roads(tracks, SETTINGS)
    rows = []
    for case, seed in [(c, s) for c in CASES for s in SEEDS]:
        seen, clean = make_seen(case, town, seed, vehicles, tracks)
        as_seen = [likeness(look, look, case.noise, None) for look in seen]
        undone = [likeness(look, look, case.noise, None) for look in clean]
        average, learned = (Shifts(seen, tracks, case.noise) for _ in range(2))
        averaged = average.tables()
        in_loop = learn_roads(tracks, SETTINGS, learned.tables(), learned)
        ways = {
            "added at the end": (timed, as_seen),
            "added at the end, average removed": (timed, averaged),
            "learned together": (learn_roads(tracks, SETTINGS, as_seen), as_seen),
            "learned together, average removed": (learn_roads(tracks, SETTINGS, averaged),
                                                  averaged),
            "learned together, shift learned too": (in_loop, learned.tables()),
            "learned together, shift known": (learn_roads(tracks, SETTINGS, undone), undone),
        }
        for way, (roads, looks) in ways.items():
            pairs = [joint_pairs(t, roads, SETTINGS, look)
                     for t, look in zip(tracks, looks, strict=True)]
            rows.append({"case": case.name, "seed": seed, "way": way,
                         "score": float(np.mean([r.idf1(p) for r, p in
                                                 zip(recordings, pairs, strict=True)])),
                         "pairs": sum(map(len, pairs)),
                         "right_pairs": int(sum(r.right(p) for r, p in
                                                zip(recordings, pairs, strict=True)))})
    return {"town": town, "nothing": float(np.mean([r.idf1([]) for r in recordings])),
            "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("labels", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    with ProcessPoolExecutor(3) as pool:
        towns = list(pool.map(run_town, [args.labels] * len(TOWNS), TOWNS))
    result = {"cases": [asdict(case) for case in CASES], "pull": PULL, "towns": towns}
    args.result.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
