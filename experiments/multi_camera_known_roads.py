"""Why did the matcher fail on Synthehicle towns 1 to 5? Made after seeing that it did.

Each recording is matched again with roads and travel times taken from the labels of the
town's other three recordings. That is not a method, because it uses labels. It shows
whether time and image side hold enough information once the roads are known.
See docs/MULTI_CAMERA_MATCHER.md.

  python -m experiments.multi_camera_known_roads LABELS_FOLDER RESULT.json
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import norm

from experiments.multi_camera_match import Tracks, best_pairs, find_links
from experiments.multi_camera_synthehicle import (
    FPS,
    FRAMES,
    GRID,
    TOWNS,
    WEATHERS,
    Recording,
    load_recording,
)

CHOSEN = 13  # the setting chosen in multi_camera_synthehicle_v1_result.json
LONGEST = 120.0  # seconds
VARIANTS = [(sides, blur) for sides in (False, True) for blur in (1.0, 2.0)]
MANY = 5  # real trips that make a road worth finding


def real_trips(recording: Recording, tracks: Tracks) -> list[tuple[int, int]]:
    """Each vehicle's track paired with its next one, when that is in another camera."""
    order = np.lexsort((tracks.start, recording.vehicle))
    return [(int(a), int(b)) for a, b in zip(order, order[1:], strict=False)
            if recording.vehicle[a] == recording.vehicle[b]
            and tracks.keys[a, 0] != tracks.keys[b, 0] and tracks.start[b] > tracks.end[a]]


def leaves(tracks: Tracks, index: int) -> tuple[int, int]:
    return int(tracks.keys[index, 0]), int(tracks.end_side[index])


def enters(tracks: Tracks, index: int) -> tuple[int, int]:
    return int(tracks.keys[index, 0]), int(tracks.start_side[index])


def match_with_known_roads(recording: Recording, others: list[Recording], sides: bool,
                           blur: float) -> list[tuple[int, int]]:
    delays, exits, entries = defaultdict(list), Counter(), Counter()
    for other in others:
        tracks = other.tracks[sides]
        exits.update(leaves(tracks, i) for i in np.flatnonzero(tracks.has_end))
        entries.update(enters(tracks, i) for i in np.flatnonzero(tracks.has_start))
        for a, b in real_trips(other, tracks):
            if tracks.has_end[a] and tracks.has_start[b]:
                delays[leaves(tracks, a), enters(tracks, b)].append(tracks.start[b] - tracks.end[a])
    taken = Counter()
    for (a, _), found in delays.items():
        taken[a] += len(found)
    seconds = len(others) * (FRAMES[1] - FRAMES[0]) / FPS
    tracks = recording.tracks[sides]
    gains = np.full((len(tracks.keys), len(tracks.keys)), -np.inf)
    for (a, b), found in delays.items():
        rows = [i for i in np.flatnonzero(tracks.has_end) if leaves(tracks, i) == a]
        cols = [i for i in np.flatnonzero(tracks.has_start) if enters(tracks, i) == b]
        if not rows or not cols:
            continue
        delay = tracks.start[cols][None, :] - tracks.end[rows][:, None]
        density = norm.pdf(delay[..., None], np.array(found), blur).mean(axis=-1)
        stays = max(1 - taken[a] / exits[a], 0.03)
        with np.errstate(divide="ignore"):
            gain = np.log(len(found) / exits[a] * density / (stays * entries[b] / seconds))
        gains[np.ix_(rows, cols)] = np.where((delay > 0) & (delay <= LONGEST), gain, -np.inf)
    return best_pairs(gains)


def run_town(folder: Path, town: int) -> dict:
    recordings = [Recording(load_recording(folder / f"Town{town:02d}-N-{weather}"), 100 * town + i)
                  for i, weather in enumerate(WEATHERS)]
    variants = []
    for sides, blur in VARIANTS:
        pairs = [match_with_known_roads(r, [o for o in recordings if o is not r], sides, blur)
                 for r in recordings]
        variants.append({"use_sides": sides, "blur_seconds": blur,
                         "score": float(np.mean([r.idf1(p) for r, p in
                                                 zip(recordings, pairs, strict=True)])),
                         "pairs": sum(map(len, pairs)),
                         "right_pairs": int(sum(r.right(p) for r, p in
                                                zip(recordings, pairs, strict=True)))})
    settings = GRID[CHOSEN]
    found = {(link.leaves, link.enters)
             for link in find_links([r.tracks[settings.use_sides] for r in recordings], settings)}
    real = Counter()
    for recording in recordings:
        tracks = recording.tracks[settings.use_sides]
        real.update((leaves(tracks, a), enters(tracks, b)) for a, b in
                    real_trips(recording, tracks))
    busy = {road for road, trips in real.items() if trips >= MANY}
    return {"town": town, "nothing": float(np.mean([r.idf1([]) for r in recordings])),
            "real_trips": sum(real.values()), "known_roads": variants,
            "roads_found_by_matcher": len(found), "busy_real_roads": len(busy),
            "busy_real_roads_found": len(found & busy)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("labels", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    with ProcessPoolExecutor(3) as pool:
        towns = list(pool.map(run_town, [args.labels] * len(TOWNS), TOWNS))
    args.result.write_text(json.dumps(towns, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
