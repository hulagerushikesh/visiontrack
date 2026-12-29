"""Match vehicles between cameras by travel time and image side only.

Method and made-up results: docs/MULTI_CAMERA_MATCHER.md. It never looks at the picture
or at any label. Rows are those of ``multi_camera_score``: camera, ID, frame, left, top,
width, height. IDs belong to one camera; the result carries IDs shared by all cameras.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import norm, poisson

from experiments.multi_camera_score import as_rows

SIDES = ("left", "right", "top", "bottom")


@dataclass(frozen=True)
class Settings:
    """Times are in seconds. Values are placeholders until chosen on Synthehicle."""

    max_travel: float = 90.0
    widths: tuple[float, ...] = (4.0, 8.0, 16.0)
    false_link_chance: float = 0.01  # for the whole recording, not for each window
    use_sides: bool = True


@dataclass(frozen=True)
class Link:
    """One road between two cameras, found from the timing of the tracks alone."""

    leaves: tuple[int, int]  # camera, side
    enters: tuple[int, int]
    centre: float  # travel time
    width: float
    share: float  # of the vehicles leaving here, how many take this road
    entry_rate: float  # all vehicles entering there, per second


@dataclass(frozen=True)
class Tracks:
    """One row per track. A track cut off by the recording has no real start or end."""

    keys: np.ndarray  # camera, ID
    start: np.ndarray
    end: np.ndarray
    start_side: np.ndarray
    end_side: np.ndarray
    has_start: np.ndarray
    has_end: np.ndarray
    first: float
    last: float


def _nearest_side(boxes: np.ndarray, size: tuple[float, float]) -> np.ndarray:
    left, top, width, height = boxes.T
    gaps = [left, size[0] - left - width, top, size[1] - top - height]
    return np.argmin(np.column_stack(gaps), axis=1)


def summarise(rows, sizes: dict[int, tuple[float, float]], fps: float,
              frames: tuple[int, int], use_sides: bool = True) -> Tracks:
    """``sizes`` is (width, height) per camera; ``frames`` the first and last frame."""
    rows = as_rows(rows)
    if not fps > 0 or frames[1] <= frames[0]:
        raise ValueError("fps must be positive and the recording longer than one frame")
    if len(rows) and (rows[:, 2].min() < frames[0] or rows[:, 2].max() > frames[1]):
        raise ValueError("a box lies outside the recording")
    rows = rows[np.lexsort((rows[:, 2], rows[:, 1], rows[:, 0]))]
    keys, begin, count = np.unique(rows[:, :2], axis=0, return_index=True, return_counts=True)
    head, tail = rows[begin], rows[begin + count - 1]
    sides = np.zeros((2, len(keys)), dtype=int)
    if use_sides:
        for camera in np.unique(keys[:, 0]):
            here = keys[:, 0] == camera
            for index, ends in enumerate((head, tail)):
                sides[index, here] = _nearest_side(ends[here, 3:7], sizes[int(camera)])
    return Tracks(keys.astype(int), head[:, 2] / fps, tail[:, 2] / fps, sides[0], sides[1],
                  head[:, 2] > frames[0], tail[:, 2] < frames[1],
                  frames[0] / fps, frames[1] / fps)


def _places(tracks: Tracks, sides: np.ndarray, usable: np.ndarray) -> dict:
    places: dict = {}
    for index in np.flatnonzero(usable):
        places.setdefault((int(tracks.keys[index, 0]), int(sides[index])), []).append(index)
    return places


def find_links(recordings: Tracks | list[Tracks], settings: Settings) -> list[Link]:
    """Keep a road when far more vehicles arrive after a fixed delay than chance allows.

    Several recordings of the same cameras may be given; their counts are added up.
    """
    recordings = [recordings] if isinstance(recordings, Tracks) else recordings
    places = [(tracks, _places(tracks, tracks.end_side, tracks.has_end),
               _places(tracks, tracks.start_side, tracks.has_start)) for tracks in recordings]
    pairs = sorted({(a, b) for _, leaving, entering in places
                    for a, b in product(leaving, entering) if a[0] != b[0]})
    windows = [(low, width) for width in settings.widths
               for low in np.arange(0, settings.max_travel - width + 1e-9, width / 4)]
    if not pairs or not windows:
        return []
    limit = settings.false_link_chance / (len(pairs) * len(windows))
    low, width = np.array(windows).T
    length = sum(tracks.last - tracks.first for tracks in recordings)
    links = []
    for a, b in pairs:
        seen, expected, open_time = np.zeros((3, len(windows)))
        arrivals = 0
        for tracks, leaving, entering in places:
            into = np.sort(tracks.start[entering.get(b, [])])
            arrivals += len(into)
            begin = tracks.end[leaving.get(a, [])][:, None] + low
            seen += (np.searchsorted(into, begin + width)
                     - np.searchsorted(into, begin)).sum(axis=0)
            # Part of a window can lie after the recording ends, where nothing can arrive.
            could = np.clip(np.minimum(begin + width, tracks.last) - begin, 0, None).sum(axis=0)
            open_time += could
            expected += could * len(into) / (tracks.last - tracks.first)
        chance = poisson.sf(seen - 1, expected)
        best = int(np.lexsort((width, chance))[0])
        if chance[best] < limit:
            share = (seen[best] - expected[best]) / (open_time[best] / width[best])
            links.append(Link(a, b, low[best] + width[best] / 2, width[best],
                              float(np.clip(share, 0.0, 0.95)), arrivals / length))
    return links


def link_gains(tracks: Tracks, links: list[Link], settings: Settings) -> np.ndarray:
    """Log evidence that a track's end (row) and another's start (column) are one vehicle."""
    gains = np.full((len(tracks.keys), len(tracks.keys)), -np.inf)
    taken: dict = {}
    for link in links:
        taken[link.leaves] = taken.get(link.leaves, 0.0) + link.share
    for link in links:
        scale = min(1.0, 0.95 / taken[link.leaves])
        stays = 1 - taken[link.leaves] * scale
        rows = np.flatnonzero(tracks.has_end & (tracks.keys[:, 0] == link.leaves[0])
                              & (tracks.end_side == link.leaves[1]))
        cols = np.flatnonzero(tracks.has_start & (tracks.keys[:, 0] == link.enters[0])
                              & (tracks.start_side == link.enters[1]))
        delay = tracks.start[cols][None, :] - tracks.end[rows][:, None]
        evidence = (np.log(link.share * scale / (stays * link.entry_rate))
                    + norm.logpdf(delay, link.centre, link.width / 4))
        allowed = (delay > 0) & (delay <= settings.max_travel)
        gains[np.ix_(rows, cols)] = np.where(allowed, evidence, -np.inf)
    return gains


def best_pairs(gains: np.ndarray) -> list[tuple[int, int]]:
    """Each end and each start is used at most once; no pair is made without evidence."""
    useful = np.maximum(gains, 0.0)
    rows, cols = linear_sum_assignment(useful, maximize=True)
    return [(int(r), int(c)) for r, c in zip(rows, cols, strict=True) if useful[r, c] > 0]


def random_pairs(tracks: Tracks, count: int, settings: Settings,
                 rng: np.random.Generator) -> list[tuple[int, int]]:
    """The chance floor: up to ``count`` possible pairs, picked blindly."""
    delay = tracks.start[None, :] - tracks.end[:, None]
    possible = np.argwhere((delay > 0) & (delay <= settings.max_travel)
                           & tracks.has_end[:, None] & tracks.has_start[None, :]
                           & (tracks.keys[:, 0][:, None] != tracks.keys[:, 0][None, :]))
    rows, cols, pairs = set(), set(), []
    for r, c in rng.permutation(possible):
        if len(pairs) == count:
            break
        if r not in rows and c not in cols:
            rows.add(r)
            cols.add(c)
            pairs.append((int(r), int(c)))
    return pairs


def shared_ids(rows, tracks: Tracks, pairs: list[tuple[int, int]]) -> np.ndarray:
    """Give every chain of paired tracks one ID, in the input's row order."""
    rows = as_rows(rows)
    after = dict(pairs)
    begins = sorted(set(range(len(tracks.keys))) - set(after.values()))
    chain = np.zeros(len(tracks.keys), dtype=int)
    for identity, index in enumerate(begins, start=1):
        while index is not None:
            chain[index] = identity
            index = after.get(index)
    position = {tuple(key): index for index, key in enumerate(tracks.keys.tolist())}
    result = rows.copy()
    result[:, 1] = [chain[position[int(c), int(i)]] for c, i in rows[:, :2]]
    return result


def match(rows, sizes: dict[int, tuple[float, float]], fps: float, frames: tuple[int, int],
          settings: Settings | None = None,
          ) -> tuple[np.ndarray, list[Link], list[tuple[int, int]]]:
    """Rows with shared IDs, the roads found, and the pairs of tracks that were joined."""
    settings = settings or Settings()
    tracks = summarise(rows, sizes, fps, frames, settings.use_sides)
    links = find_links(tracks, settings)
    pairs = best_pairs(link_gains(tracks, links, settings)) if links else []
    return shared_ids(rows, tracks, pairs), links, pairs
