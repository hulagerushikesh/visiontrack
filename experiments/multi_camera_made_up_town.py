"""A made-up town with traffic lights, for building the joint road finder.

Cameras watch some junctions of a street grid; vehicles queue at red lights, leave in
groups, turn, and pass junctions that no camera sees. It stands in for real towns while
the method is built, so that nothing has to be decided on Synthehicle itself.
See docs/MULTI_CAMERA_ROADS.md.

  python -m experiments.multi_camera_made_up_town RESULT.json
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from experiments.multi_camera_joint import JointSettings, joint_pairs, learn_roads
from experiments.multi_camera_match import Settings, Tracks, best_pairs, find_links, link_gains

NORTH, EAST, SOUTH, WEST = range(4)
STEP = {NORTH: (-1, 0), EAST: (0, 1), SOUTH: (1, 0), WEST: (0, -1)}


class MadeUpRecording:
    """Tracks, the true vehicle of each track, and a score counted in boxes."""

    def __init__(self, tracks: Tracks, vehicle: np.ndarray):
        self.tracks, self.vehicle = tracks, vehicle
        boxes = np.maximum(np.round((tracks.end - tracks.start) * 10), 1).astype(int)
        self.boxes = int(boxes.sum())
        names = np.unique(vehicle, return_inverse=True)[1]
        self.shared = np.zeros((names.max() + 1, len(vehicle)), dtype=int)
        self.shared[names, np.arange(len(vehicle))] = boxes

    def idf1(self, pairs: list[tuple[int, int]]) -> float:
        chain = np.arange(len(self.vehicle))
        for a, b in sorted(pairs, key=lambda pair: self.tracks.start[pair[1]]):
            chain[b] = chain[a]
        joined = np.zeros((len(self.shared), len(chain)), dtype=int)
        np.add.at(joined.T, chain, self.shared.T)
        return float(joined[linear_sum_assignment(joined, maximize=True)].sum() / self.boxes)

    def right(self, pairs: list[tuple[int, int]]) -> int:
        return sum(self.vehicle[a] == self.vehicle[b] for a, b in pairs)

    def trips(self) -> list[tuple[int, int]]:
        """Each track paired with the same vehicle's next one, in another camera."""
        order = np.lexsort((self.tracks.start, self.vehicle))
        return [(int(a), int(b)) for a, b in zip(order, order[1:], strict=False)
                if self.vehicle[a] == self.vehicle[b]
                and self.tracks.keys[a, 0] != self.tracks.keys[b, 0]]


class Town:
    """Streets, lights, cameras and turning habits. They stay the same in every recording."""

    def __init__(self, seed: int, rows: int = 3, columns: int = 4, cameras: int = 6,
                 cycle: float = 60.0):
        rng = np.random.default_rng(seed)
        self.size, self.cycle = (rows, columns), cycle
        spots = [(r, c) for r in range(rows) for c in range(columns)]
        chosen = rng.choice(len(spots), cameras, replace=False)
        self.camera = {spots[spot]: number for number, spot in enumerate(chosen, 1)}
        self.offset = {spot: rng.uniform(0, cycle) for spot in spots}
        self.drive = {frozenset((spot, (spot[0] + dr, spot[1] + dc))): rng.uniform(6, 20)
                      for spot in spots for dr, dc in STEP.values()}
        # Cameras look at a junction from different angles; two arms may share one image side.
        self.side = {spot: rng.integers(0, 4, 4) if rng.random() < 0.4 else rng.permutation(4)
                     for spot in spots}
        self.turns = {spot: rng.dirichlet((2, 6, 2)) for spot in spots}

    def record(self, seed: int, per_minute: float = 30.0, seconds: float = 180.0,
               shared: bool = True) -> MadeUpRecording:
        rng = np.random.default_rng(seed)
        rows, columns = self.size
        gates = ([((0, c), SOUTH) for c in range(columns)]
                 + [((rows - 1, c), NORTH) for c in range(columns)]
                 + [((r, 0), EAST) for r in range(rows)]
                 + [((r, columns - 1), WEST) for r in range(rows)])
        begins, warm = [], 180.0
        time = -warm
        while (time := time + rng.exponential(60 / per_minute)) < seconds:
            begins.append(time)
        # Handled in time order, so that queues at a light empty one vehicle at a time.
        waiting = [(t, n, *gates[rng.integers(len(gates))]) for n, t in enumerate(begins)]
        last_leave: dict = {}
        found = []
        while waiting:
            waiting.sort(reverse=True)
            arrive, vehicle, spot, heading = waiting.pop()
            if arrive > seconds:
                continue
            go = arrive + rng.uniform(2, 4)
            phase = (go - self.offset[spot]) % self.cycle
            green = phase < self.cycle / 2 if heading in (NORTH, SOUTH) else \
                phase >= self.cycle / 2
            if not green:
                until = self.cycle / 2 if heading in (EAST, WEST) else self.cycle
                go += until - phase
            go = max(go, last_leave.get((spot, heading), -np.inf) + rng.uniform(1.5, 2.5))
            last_leave[spot, heading] = go
            turn = (heading + rng.choice([-1, 0, 1], p=self.turns[spot])) % 4
            leave = go + rng.uniform(1.5, 3)
            if spot in self.camera:
                name = vehicle if shared else len(found) + 10**6
                found.append((self.camera[spot], name, arrive, leave,
                              self.side[spot][(heading + 2) % 4], self.side[spot][turn]))
            ahead = (spot[0] + STEP[turn][0], spot[1] + STEP[turn][1])
            if 0 <= ahead[0] < rows and 0 <= ahead[1] < columns:
                drive = self.drive[frozenset((spot, ahead))] * max(0.6, rng.normal(1, 0.12))
                waiting.append((leave + drive, vehicle, ahead, turn))
        data = np.array([row for row in found if row[3] > 0])
        if not shared:  # each camera gets its own unrelated stretch of time
            for camera in np.unique(data[:, 0]):
                here = data[:, 0] == camera
                stay = data[here, 3] - data[here, 2]
                data[here, 2] = rng.uniform(0, seconds, here.sum())
                data[here, 3] = data[here, 2] + stay
        start, end = np.clip(data[:, 2], 0, None), np.clip(data[:, 3], None, seconds)
        keys = np.column_stack([data[:, 0].astype(int), np.arange(1, len(data) + 1)])
        tracks = Tracks(keys, np.round(start, 1), np.round(end, 1), data[:, 4].astype(int),
                        data[:, 5].astype(int), data[:, 2] > 0, data[:, 3] < seconds, 0.0, seconds)
        return MadeUpRecording(tracks, data[:, 1].astype(int))


KINDS = {  # rows, columns, cameras, vehicles a minute
    "half the junctions watched, light traffic": (3, 4, 6, 20),
    "half the junctions watched, busier": (3, 4, 6, 40),
    "a quarter of the junctions watched, busy": (4, 5, 5, 60),
}
FIRST = Settings(max_travel=90.0, widths=(2.0, 4.0, 8.0))  # chosen in the first try


def compare(kind: str, seed: int) -> dict:
    """The first matcher and the joint one on four recordings of one made-up town."""
    *shape, flow = KINDS[kind]
    town = Town(seed, *shape)
    recordings = [town.record(1000 * seed + part, flow) for part in range(4)]
    tracks = [recording.tracks for recording in recordings]
    links = find_links(tracks, FIRST)
    settings = JointSettings()
    roads = learn_roads(tracks, settings)
    made = {
        "nothing": [[] for _ in tracks],
        "first": [best_pairs(link_gains(t, links, FIRST)) if links else [] for t in tracks],
        "joint": [joint_pairs(t, roads, settings) for t in tracks],
    }
    trips: Counter = Counter()
    for recording in recordings:
        keys, t = recording.tracks.keys[:, 0], recording.tracks
        trips.update(((int(keys[a]), int(t.end_side[a])), (int(keys[b]), int(t.start_side[b])))
                     for a, b in recording.trips())
    busy = {road for road, count in trips.items() if count >= 5}
    found = {"nothing": set(), "first": {(link.leaves, link.enters) for link in links},
             "joint": roads.found()}
    return {name: {"score": float(np.mean([r.idf1(p) for r, p in
                                           zip(recordings, pairs, strict=True)])),
                   "pairs": sum(map(len, pairs)),
                   "right": int(sum(r.right(p) for r, p in zip(recordings, pairs, strict=True))),
                   "roads": len(found[name]), "busy_found": len(found[name] & busy),
                   "busy": len(busy)} for name, pairs in made.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    seeds = range(100, 112)  # not used while the method was built
    result = {}
    with ProcessPoolExecutor(3) as pool:
        for kind in KINDS:
            towns = list(pool.map(compare, [kind] * len(seeds), seeds))
            result[kind] = {name: {key: float(np.mean([t[name][key] for t in towns]))
                                   if key == "score" else sum(t[name][key] for t in towns)
                                   for key in towns[0][name]} for name in towns[0]}
    args.result.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
