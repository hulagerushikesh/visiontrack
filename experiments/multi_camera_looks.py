"""How good must a vehicle's looks be, before they rescue the camera matcher?

A made-up signal stands in for appearance, on the real timing of Synthehicle towns 1 to 5.
It needs the labels to know which tracks are one vehicle, so it is a simulation and not a
method. Questions and reading, written before the run: docs/MULTI_CAMERA_RESEARCH.md.

  python -m experiments.multi_camera_looks LABELS_FOLDER RESULT.json
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

from experiments.multi_camera_joint import (
    JointSettings,
    Roads,
    _places,
    joint_pairs,
    learn_roads,
    pair_chances,
)
from experiments.multi_camera_known_roads import enters, leaves, real_trips
from experiments.multi_camera_match import Tracks
from experiments.multi_camera_synthehicle import (
    FPS,
    FRAMES,
    TOWNS,
    WEATHERS,
    Recording,
    load_recording,
)

SETTINGS = JointSettings(max_travel=60.0)  # chosen in multi_camera_joint_v1_result.json
SIZE = 16  # numbers that describe a vehicle's looks
CLEAR = 0.05
# (noise in each look, how many different-looking vehicles exist; None: every one differs)
CASES = [(None, None), (2.0, None), (1.5, None), (1.1, None), (0.8, None), (0.6, None),
         (CLEAR, None), (CLEAR, 300), (CLEAR, 100), (CLEAR, 30)]
SEEDS = (0, 1)
# Added after the first result: noise, noise the matcher believes, a fixed shift of every look
# in one camera (light, angle), different-looking vehicles.
SECOND_CASES = [(1.5, 1.5, 0.0, None), (1.1, 1.1, 0.0, None), (0.8, 0.8, 0.0, None),
                (1.1, 0.8, 0.0, None), (1.1, 1.5, 0.0, None),
                (1.1, 1.1, 0.5, None), (1.1, 1.1, 1.0, None), (1.1, 1.1, 0.0, 100)]
STEPS = (0.05, 0.3, 0.5, 0.7, 0.9, 1.0001)


def likeness(first: np.ndarray, second: np.ndarray, noise: float, kinds: int | None):
    """Log of how much better 'one vehicle' explains two looks than 'two vehicles'."""
    total = 1 + noise**2
    r = 1 / total
    x, y = first / np.sqrt(total), second / np.sqrt(total)
    squares = (x**2).sum(1)[:, None] + (y**2).sum(1)[None, :]
    ratio = (-SIZE / 2 * np.log(1 - r**2)
             - (r**2 * squares - 2 * r * x @ y.T) / (2 * (1 - r**2)))
    if kinds is None:
        return ratio
    # Another vehicle has the same look once in ``kinds`` times.
    return ratio - np.logaddexp(np.log(1 - 1 / kinds), ratio - np.log(kinds))


def make_looks(vehicle: np.ndarray, noise: float, kinds: int | None, rng) -> np.ndarray:
    """One noisy look per track; tracks of one vehicle share the vehicle's true look."""
    names, index = np.unique(vehicle, return_inverse=True)
    true = rng.normal(size=(len(names) if kinds is None else kinds, SIZE))
    if kinds is not None:
        true = true[rng.integers(kinds, size=len(names))]
    return true[index] + noise * rng.normal(size=(len(vehicle), SIZE))


def right_of_100(noise: float, kinds: int | None, tries: int = 4000) -> float:
    """How often the right vehicle looks most alike among 100."""
    rng = np.random.default_rng(1)
    hits = 0
    for _ in range(tries // 100):
        first = make_looks(np.repeat(np.arange(100), 2), noise, kinds, rng)
        table = likeness(first[::2], first[1::2], noise, kinds)
        table = table + 1e-9 * rng.random(table.shape)  # equal looks: pick one at random
        hits += int((table.argmax(1) == np.arange(100)).sum())
    return hits / tries


def _count_roads(everyone: list[Tracks], counts, leaving, arriving, recordings: int) -> Roads:
    exits, entries = _places(everyone)
    bins = counts.shape[2]
    total = counts.sum(axis=2)
    smooth = gaussian_filter1d(counts, SETTINGS.blur / SETTINGS.bin, axis=2, mode="constant")
    smooth += 1e-3 / bins
    delay = smooth / (smooth.sum(axis=2, keepdims=True) * SETTINGS.bin)
    share = total / np.maximum(leaving, 1)[:, None]
    share *= np.minimum(1, 0.98 / np.maximum(share.sum(axis=1, keepdims=True), 1e-9))
    seconds = recordings * (FRAMES[1] - FRAMES[0]) / FPS
    alone = np.maximum(arriving - total.sum(axis=0), 0.5) / seconds
    return Roads(list(exits), list(entries), share, delay, alone)


def roads_from_labels(others: list[Recording], everyone: list[Tracks]) -> Roads:
    """Roads and travel times counted in the town's other recordings. Not a method."""
    exits, entries = _places(everyone)
    bins = round(SETTINGS.max_travel / SETTINGS.bin)
    counts = np.zeros((len(exits), len(entries), bins))
    leaving, arriving = np.zeros(len(exits)), np.zeros(len(entries))
    for other in others:
        tracks = other.tracks[True]
        for i in np.flatnonzero(tracks.has_end):
            leaving[exits[leaves(tracks, i)]] += 1
        for i in np.flatnonzero(tracks.has_start):
            arriving[entries[enters(tracks, i)]] += 1
        for a, b in real_trips(other, tracks):
            step = int((tracks.start[b] - tracks.end[a]) / SETTINGS.bin)
            if tracks.has_end[a] and tracks.has_start[b] and step < bins:
                counts[exits[leaves(tracks, a)], entries[enters(tracks, b)], step] += 1
    return _count_roads(everyone, counts, leaving, arriving, len(others))


def roads_from_sure_looks(everyone: list[Tracks], looks: list[np.ndarray], least: int) -> Roads:
    """Join the most alike first, then count roads from those joins, once.

    A simple stand-in for published camera link models that learn travel times from the
    matches they are surest of. Roads with fewer than ``least`` joins are dropped.
    """
    exits, entries = _places(everyone)
    blank = no_roads(everyone)
    bins = round(SETTINGS.max_travel / SETTINGS.bin)
    counts = np.zeros((len(exits), len(entries), bins))
    leaving, arriving = np.zeros(len(exits)), np.zeros(len(entries))
    for tracks, look in zip(everyone, looks, strict=True):
        for i in np.flatnonzero(tracks.has_end):
            leaving[exits[leaves(tracks, i)]] += 1
        for i in np.flatnonzero(tracks.has_start):
            arriving[entries[enters(tracks, i)]] += 1
        for a, b in joint_pairs(tracks, blank, SETTINGS, look):
            step = int((tracks.start[b] - tracks.end[a]) / SETTINGS.bin)
            counts[exits[leaves(tracks, a)], entries[enters(tracks, b)], step] += 1
    counts[counts.sum(axis=2) < least] = 0
    return _count_roads(everyone, counts, leaving, arriving, len(everyone))


def no_roads(everyone: list[Tracks]) -> Roads:
    """Nothing known: any other camera, any delay up to the longest."""
    return learn_roads(everyone, JointSettings(max_travel=SETTINGS.max_travel, rounds=0))


def flow(pairs, tracks: Tracks) -> Counter:
    return Counter((int(tracks.keys[a, 0]), int(tracks.keys[b, 0])) for a, b in pairs)


def soft_flow(chance: np.ndarray, tracks: Tracks) -> Counter:
    total: Counter = Counter()
    for a, b in np.argwhere(chance > 0):
        total[int(tracks.keys[a, 0]), int(tracks.keys[b, 0])] += chance[a, b]
    return total


def missed_flow(made: Counter, real: Counter) -> float:
    """Wrong vehicles per real trip, added up over all pairs of cameras."""
    return sum(abs(made[k] - real[k]) for k in made.keys() | real.keys()) / sum(real.values())


def run_town(folder: Path, town: int) -> dict:
    recordings = [Recording(load_recording(folder / f"Town{town:02d}-N-{weather}"), 100 * town + i)
                  for i, weather in enumerate(WEATHERS)]
    tracks = [recording.tracks[True] for recording in recordings]
    real = [real_trips(r, t) for r, t in zip(recordings, tracks, strict=True)]
    near = [[(a, b) for a, b in pairs if t.start[b] - t.end[a] < SETTINGS.max_travel]
            for pairs, t in zip(real, tracks, strict=True)]
    real_flow = sum((flow(p, t) for p, t in zip(real, tracks, strict=True)), Counter())
    known = [roads_from_labels([o for o in recordings if o is not r], tracks) for r in recordings]
    blank, timed = no_roads(tracks), learn_roads(tracks, SETTINGS)
    rows = []
    for (noise, kinds), seed in [(c, s) for c in CASES for s in SEEDS]:
        if noise is None and seed:
            continue
        looks = None
        if noise is not None:
            rng = np.random.default_rng((town, seed))
            made = [make_looks(r.vehicle, noise, kinds, rng) for r in recordings]
            looks = [likeness(m, m, noise, kinds) for m in made]
        together = learn_roads(tracks, SETTINGS, looks) if looks else timed
        ways = {"looks only": [blank] * 4, "added at the end": [timed] * 4,
                "learned together": [together] * 4, "roads from labels": known}
        for way, roads in ways.items():
            cells, soft, hard = [], Counter(), Counter()
            honest = np.zeros((len(STEPS) - 1, 3))
            for n, (r, t) in enumerate(zip(recordings, tracks, strict=True)):
                look = looks[n] if looks else None
                pairs = joint_pairs(t, roads[n], SETTINGS, look)
                chance = pair_chances(t, roads[n], SETTINGS, look)
                cells.append((r.idf1(pairs), len(pairs), r.right(pairs)))
                soft += soft_flow(chance, t)
                hard += flow(pairs, t)
                a, b = np.nonzero(chance)
                step = np.digitize(chance[a, b], STEPS) - 1
                same = r.vehicle[a] == r.vehicle[b]
                for k in range(len(honest)):
                    here = step == k
                    honest[k] += here.sum(), chance[a, b][here].sum(), same[here].sum()
            score, count, right = np.array(cells).T
            rows.append({"noise": noise, "kinds": kinds, "seed": seed, "way": way,
                         "score": float(score.mean()), "pairs": int(count.sum()),
                         "right_pairs": int(right.sum()),
                         "roads": len(roads[0].found()),
                         "flow_error_joined": missed_flow(hard, real_flow),
                         "flow_error_expected": missed_flow(soft, real_flow),
                         "pairs_expected_right_were_right": honest.round(2).tolist()})
    return {"town": town, "nothing": float(np.mean([r.idf1([]) for r in recordings])),
            "all_trips": sum(map(len, real)), "trips_in_time": sum(map(len, near)),
            "best_possible": float(np.mean([r.idf1(p) for r, p in
                                            zip(recordings, near, strict=True)])),
            "rows": rows}


def run_town_again(folder: Path, town: int) -> dict:
    """Made after the first result: a rival way, and looks that go wrong in patterns."""
    recordings = [Recording(load_recording(folder / f"Town{town:02d}-N-{weather}"), 100 * town + i)
                  for i, weather in enumerate(WEATHERS)]
    tracks = [recording.tracks[True] for recording in recordings]
    timed = learn_roads(tracks, SETTINGS)
    rows = []
    for (noise, believed, shift, kinds), seed in [(c, s) for c in SECOND_CASES for s in SEEDS]:
        rng = np.random.default_rng((town, seed))
        made = [make_looks(r.vehicle, noise, kinds, rng) for r in recordings]
        offset = shift * np.random.default_rng((town, seed, 9)).normal(size=(100, SIZE))
        looks = []
        for look, t in zip(made, tracks, strict=True):
            seen = look + offset[t.keys[:, 0]]
            looks.append(likeness(seen, seen, believed, kinds))
        ways = {"added at the end": timed, "learned together": learn_roads(tracks, SETTINGS, looks),
                "sure looks first, any join": roads_from_sure_looks(tracks, looks, 1),
                "sure looks first, 4 joins": roads_from_sure_looks(tracks, looks, 4)}
        for way, roads in ways.items():
            pairs = [joint_pairs(t, roads, SETTINGS, look)
                     for t, look in zip(tracks, looks, strict=True)]
            rows.append({"noise": noise, "believed": believed, "shift": shift, "kinds": kinds,
                         "seed": seed, "way": way,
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
    parser.add_argument("--again", action="store_true", help="the checks added afterwards")
    args = parser.parse_args()
    with ProcessPoolExecutor(3) as pool:
        towns = list(pool.map(run_town_again if args.again else run_town,
                              [args.labels] * len(TOWNS), TOWNS))
    if args.again:
        args.result.write_text(json.dumps({"towns": towns}, indent=1) + "\n", encoding="utf-8")
        return
    strength = [{"noise": noise, "kinds": kinds, "right_of_100": right_of_100(noise, kinds)}
                for noise, kinds in CASES if noise is not None]
    args.result.write_text(json.dumps({"strength": strength, "towns": towns}, indent=1) + "\n",
                           encoding="utf-8")


if __name__ == "__main__":
    main()
