"""Find all roads between cameras together, instead of testing one pair at a time.

Method and rules: docs/MULTI_CAMERA_ROADS.md. The first matcher asked of every pair of
places alone whether arrivals follow departures. Here every arrival is shared out between
all departures that could explain it, and one departure explains at most one arrival. The
roads and the sharing are improved in turn until they agree (expectation-maximisation).
It uses no labels and never looks at the picture. ``looks`` lets a caller add what the
picture says: per recording, a track x track table of log(chance of this much likeness if
they are one vehicle / chance if they are two).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment

from experiments.multi_camera_match import Tracks


@dataclass(frozen=True)
class JointSettings:
    """Times are in seconds."""

    max_travel: float = 90.0
    blur: float = 1.0  # smoothing of the learned travel times
    evidence: float = 4.0  # vehicles a road must explain beyond what it costs to add it
    sure: float = 0.3  # join two tracks when the chance that they belong together is above this
    rounds: int = 150
    bin: float = 0.5


@dataclass(frozen=True)
class Roads:
    """What was learned from a town. Places are (camera, side)."""

    exits: list[tuple[int, int]]
    entries: list[tuple[int, int]]
    share: np.ndarray  # exit place x entry place: how many leaving here arrive there
    delay: np.ndarray  # exit place x entry place x time bin: chance per second
    alone: np.ndarray  # entries per second that no camera explains

    def found(self) -> set[tuple[tuple[int, int], tuple[int, int]]]:
        return {(self.exits[a], self.entries[b]) for a, b in np.argwhere(self.share > 0)}


class _Pairs:
    """Every departure and later arrival of one recording that could be one vehicle."""

    def __init__(self, tracks: Tracks, exits: dict, entries: dict, settings: JointSettings,
                 looks: np.ndarray | None = None):
        self.out = np.array([i for i in np.flatnonzero(tracks.has_end)
                             if (tracks.keys[i, 0], tracks.end_side[i]) in exits], dtype=int)
        self.into = np.array([i for i in np.flatnonzero(tracks.has_start)
                              if (tracks.keys[i, 0], tracks.start_side[i]) in entries], dtype=int)
        self.a = np.array([exits[tracks.keys[i, 0], tracks.end_side[i]] for i in self.out],
                          dtype=int)
        self.b = np.array([entries[tracks.keys[i, 0], tracks.start_side[i]] for i in self.into],
                          dtype=int)
        delay = tracks.start[self.into][None, :] - tracks.end[self.out][:, None]
        other = tracks.keys[self.out, 0][:, None] != tracks.keys[self.into, 0][None, :]
        self.i, self.j = np.nonzero((delay > 0) & (delay < settings.max_travel) & other)
        self.bin = (delay[self.i, self.j] / settings.bin).astype(int)
        self.like = 1.0
        if looks is not None:
            self.see(looks)
        # A vehicle leaving late may arrive after the recording has ended.
        left = np.clip((tracks.last - tracks.end[self.out]) / settings.bin, 0, None)
        self.left = np.minimum(left.astype(int), round(settings.max_travel / settings.bin))
        self.seconds = tracks.last - tracks.first

    def see(self, looks: np.ndarray) -> None:
        self.like = np.exp(np.clip(looks[self.out[self.i], self.into[self.j]], -50, 50))

    def in_time(self, delay, settings: JointSettings) -> np.ndarray:
        """Departure x entry place: chance of arriving there before the recording ends."""
        arrived = np.concatenate([np.zeros((*delay.shape[:2], 1)),
                                  np.cumsum(delay, axis=2) * settings.bin], axis=2)
        return arrived[self.a, :, self.left]

    def chances(self, share, delay, alone, settings: JointSettings) -> np.ndarray:
        """Chance that each pair is one vehicle, given the roads and all rival pairs."""
        seen = np.einsum("ij,ij->i", share[self.a], self.in_time(delay, settings))
        stays = np.clip(1 - seen, 0.02, None)
        a, b = self.a[self.i], self.b[self.j]
        weight = share[a, b] * delay[a, b, self.bin] / (stays[self.i] * alone[b]) * self.like
        free_out, free_in = np.ones(len(self.a)), np.ones(len(self.b))
        for _ in range(30):
            free_out = 1 / (1 + np.bincount(self.i, weight * free_in[self.j], len(self.a)))
            free_in = 1 / (1 + np.bincount(self.j, weight * free_out[self.i], len(self.b)))
        return weight * free_out[self.i] * free_in[self.j]


def _places(recordings: list[Tracks]) -> tuple[dict, dict]:
    exits, entries = set(), set()
    for tracks in recordings:
        exits |= {(int(c), int(s)) for c, s in zip(tracks.keys[tracks.has_end, 0],
                                                   tracks.end_side[tracks.has_end], strict=True)}
        entries |= {(int(c), int(s)) for c, s in
                    zip(tracks.keys[tracks.has_start, 0], tracks.start_side[tracks.has_start],
                        strict=True)}
    return ({place: n for n, place in enumerate(sorted(exits))},
            {place: n for n, place in enumerate(sorted(entries))})


def learn_roads(recordings: list[Tracks], settings: JointSettings,
                looks: list[np.ndarray] | None = None, relook=None) -> Roads:
    """Learn the roads from several recordings of the same cameras.

    ``relook`` may improve the looks as the roads become clearer. Every round it is given, per
    recording, (earlier tracks, later tracks, chances) and returns new tables of looks.
    """
    exits, entries = _places(recordings)
    bins = round(settings.max_travel / settings.bin)
    shape = (len(exits), len(entries))
    parts = [_Pairs(tracks, exits, entries, settings, looks[n] if looks else None)
             for n, tracks in enumerate(recordings)]
    seconds = sum(part.seconds for part in parts)
    arriving = sum(np.bincount(part.b, minlength=shape[1]) for part in parts)
    apart = np.array([[a[0] != b[0] for b in entries] for a in exits], dtype=bool).reshape(shape)
    share = apart * 0.5 / np.maximum(apart.sum(axis=1, keepdims=True), 1)
    delay = np.full((*shape, bins), 1 / settings.max_travel)
    alone = 0.5 * arriving / seconds
    for round_ in range(settings.rounds):
        counts, explained = np.zeros((*shape, bins)), np.zeros(shape[1])
        could = np.zeros(shape)  # departures that had time to arrive
        matches = []
        for part in parts:
            chance = part.chances(share, delay, alone, settings)
            a, b = part.a[part.i], part.b[part.j]
            np.add.at(could, part.a, part.in_time(delay, settings))
            np.add.at(counts, (a, b, part.bin), chance)
            explained += np.bincount(b, chance, shape[1])
            matches.append((part.out[part.i], part.into[part.j], chance))
        total = counts.sum(axis=2)
        # The price of a road rises slowly, so that rivals are compared before any is dropped.
        # The last rounds ask no price, so that the roads that are left get their full share.
        done = round_ / settings.rounds
        price = settings.evidence * min(1.0, 2 * done) if done < 0.85 else 0.0
        kept = np.maximum(total - price, 0.0)
        smooth = gaussian_filter1d(counts, settings.blur / settings.bin, axis=2, mode="constant")
        smooth += 1e-3 / bins  # a little of everything, so no travel time is impossible
        delay = smooth / (smooth.sum(axis=2, keepdims=True) * settings.bin)
        share = kept / np.maximum(could, 1)
        share *= np.minimum(1, 0.98 / np.maximum(share.sum(axis=1, keepdims=True), 1e-9))
        alone = np.maximum(arriving - explained, 0.5) / seconds
        if relook is not None:
            for part, table in zip(parts, relook(matches), strict=True):
                part.see(table)
    return Roads(list(exits), list(entries), share, delay, alone)


def pair_chances(tracks: Tracks, roads: Roads, settings: JointSettings,
                 looks: np.ndarray | None = None) -> np.ndarray:
    """Track x track: the chance that the second is the first one's next appearance."""
    part = _Pairs(tracks, {p: n for n, p in enumerate(roads.exits)},
                  {p: n for n, p in enumerate(roads.entries)}, settings, looks)
    chance = np.zeros((len(tracks.keys), len(tracks.keys)))
    if len(part.i):
        chance[part.out[part.i], part.into[part.j]] = part.chances(
            roads.share, roads.delay, roads.alone, settings)
    return chance


def joint_pairs(tracks: Tracks, roads: Roads, settings: JointSettings,
                looks: np.ndarray | None = None) -> list[tuple[int, int]]:
    """The best set of joins; each one must be more likely than ``settings.sure``."""
    gain = np.maximum(pair_chances(tracks, roads, settings, looks) - settings.sure, 0)
    rows, cols = linear_sum_assignment(gain, maximize=True)
    return [(int(r), int(c)) for r, c in zip(rows, cols, strict=True) if gain[r, c] > 0]
