"""The time-and-side camera matcher on made-up roads (docs/MULTI_CAMERA_MATCHER.md)."""
from itertools import permutations

import numpy as np
import pytest

from experiments.multi_camera_match import (
    SIDES,
    Settings,
    best_pairs,
    find_links,
    match,
    random_pairs,
    shared_ids,
    summarise,
)
from experiments.multi_camera_score import score

FPS = 10
SIZE = (1000, 600)
SIZES = {1: SIZE, 2: SIZE, 3: SIZE}
VISIT = 4.0  # seconds a vehicle stays in view


def drive(camera, vehicle, arrives, leftwards=False):
    """A vehicle crossing the whole picture, one box per frame."""
    first = round(arrives * FPS)
    steps = np.linspace(0, SIZE[0] - 60, round(VISIT * FPS))
    if leftwards:
        steps = steps[::-1]
    return [(camera, vehicle, first + i, x, 300, 60, 40) for i, x in enumerate(steps)]


def made_up_road(seed, gap, spread, seconds=600, travel=(25.0, 40.0), shared=True):
    """Vehicles pass cameras 1, 2 and 3. ``gap`` is the mean time between vehicles and
    ``spread`` how much their travel times differ. IDs in the rows are the true ones."""
    rng = np.random.default_rng(seed)
    rows = []
    for vehicle, begin in enumerate(np.cumsum(rng.exponential(gap, int(2 * seconds / gap))), 1):
        arrives = begin
        for camera in (1, 2, 3):
            if not shared:
                arrives = rng.uniform(1, seconds)
            if 1 < arrives < seconds - VISIT - 1:
                rows += drive(camera, vehicle, arrives)
            if camera < 3:
                arrives += VISIT + max(1.0, rng.normal(travel[camera - 1], spread))
    return np.array(rows), (0, seconds * FPS)


def own_ids(rows):
    """What single-camera trackers would give: IDs that say nothing about other cameras."""
    rows = rows.copy()
    rows[:, 1] = (rows[:, 1] * 7919 + rows[:, 0] * 104729) % 1_000_003
    return rows


def test_finds_the_roads_and_their_travel_times():
    rows, frames = made_up_road(seed=0, gap=12, spread=1.5)
    _, links, _ = match(own_ids(rows), SIZES, FPS, frames)
    found = {(link.leaves, link.enters): link for link in links}
    left, right = SIDES.index("left"), SIDES.index("right")
    for camera, travel in ((1, 25.0), (2, 40.0)):
        link = found[(camera, right), (camera + 1, left)]
        assert link.centre == pytest.approx(travel, abs=3)
        assert link.share > 0.7


def test_light_traffic_is_matched_almost_perfectly():
    rows, frames = made_up_road(seed=1, gap=20, spread=1.0)
    result, _, _ = match(own_ids(rows), SIZES, FPS, frames)
    assert score(rows, result)["across_cameras"]["idf1"] > 0.95
    assert score(rows, result)["inside_cameras"]["idf1"] == 1.0


@pytest.mark.parametrize("seed", range(5))
def test_beats_no_links_and_blind_links(seed):
    rows, frames = made_up_road(seed=seed, gap=10, spread=2.0)
    blind = own_ids(rows)
    tracks = summarise(blind, SIZES, FPS, frames)
    result, _, pairs = match(blind, SIZES, FPS, frames)
    guessed = shared_ids(blind, tracks, random_pairs(tracks, len(pairs), Settings(),
                                                     np.random.default_rng(seed)))
    ours, nothing, chance = (score(rows, r)["across_cameras"]["idf1"]
                             for r in (result, shared_ids(blind, tracks, []), guessed))
    assert ours > nothing + 0.2
    assert ours > chance + 0.2


def test_unrelated_cameras_are_left_alone():
    """No vehicle is shared, so a road found here is a false alarm (1 in 100 allowed)."""
    alarms = 0
    for seed in range(40):
        rows, frames = made_up_road(seed=seed, gap=8, spread=1, shared=False)
        alarms += bool(match(own_ids(rows), SIZES, FPS, frames)[1])
    assert alarms <= 3


def test_tracks_cut_by_the_recording_are_not_arrivals_or_departures():
    rows = np.array(drive(1, 1, 0) + drive(1, 2, 10) + drive(2, 3, 26))
    tracks = summarise(rows, SIZES, FPS, (0, 26 * FPS + 39))
    assert tracks.has_start.tolist() == [False, True, True]
    assert tracks.has_end.tolist() == [True, True, False]


def test_nearest_side_is_used_at_both_ends():
    rows = np.array(drive(1, 1, 1) + drive(1, 2, 1, leftwards=True))
    tracks = summarise(rows, SIZES, FPS, (0, 100))
    assert [SIDES[i] for i in tracks.start_side] == ["left", "right"]
    assert [SIDES[i] for i in tracks.end_side] == ["right", "left"]


def test_pairs_match_a_slow_search():
    rng = np.random.default_rng(5)
    for _ in range(30):
        gains = rng.normal(0, 2, (4, 4))
        gains[rng.random((4, 4)) < 0.3] = -np.inf
        slow = max(sum(max(gains[r, c], 0) for r, c in enumerate(order))
                   for order in permutations(range(4)))
        pairs = best_pairs(gains)
        assert sum(gains[p] for p in pairs) == pytest.approx(slow)
        assert all(gains[p] > 0 for p in pairs)


def test_names_and_row_order_change_nothing():
    rows, frames = made_up_road(seed=3, gap=10, spread=2.0)
    blind = own_ids(rows)
    order = np.random.default_rng(0).permutation(len(blind))
    first = match(blind, SIZES, FPS, frames)[0]
    second = match(blind[order], SIZES, FPS, frames)[0]
    assert score(first[order], second)["across_cameras"]["idf1"] == 1.0


def test_a_track_never_joins_one_that_started_before_it_ended():
    rows, frames = made_up_road(seed=4, gap=5, spread=3.0)
    blind = own_ids(rows)
    tracks = summarise(blind, SIZES, FPS, frames)
    _, _, pairs = match(blind, SIZES, FPS, frames)
    assert pairs
    for a, b in pairs:
        assert tracks.start[b] > tracks.end[a]
        assert tracks.keys[a, 0] != tracks.keys[b, 0]


def test_empty_and_odd_input():
    result, links, pairs = match([], SIZES, FPS, (0, 100))
    assert (len(result), links, pairs) == (0, [], [])
    with pytest.raises(ValueError, match="outside the recording"):
        summarise(drive(1, 1, 50), SIZES, FPS, (0, 100))
    with pytest.raises(ValueError, match="fps"):
        summarise(drive(1, 1, 1), SIZES, 0, (0, 100))


def test_no_road_without_enough_vehicles():
    rows = np.array(drive(1, 1, 5) + drive(2, 2, 34))
    tracks = summarise(rows, SIZES, FPS, (0, 1000))
    assert find_links(tracks, Settings()) == []


def test_four_short_recordings_find_roads_that_one_misses():
    single = pooled = 0
    for group in range(6):
        recordings = []
        for part in range(4):
            rows, frames = made_up_road(seed=50 + 10 * group + part, gap=15, spread=1.0,
                                        seconds=180)
            recordings.append(summarise(own_ids(rows), SIZES, FPS, frames))
        single += len(find_links(recordings[0], Settings()))
        pooled += len(find_links(recordings, Settings()))
    assert pooled >= 12  # both roads, all six times
    assert single < pooled


def test_one_recording_in_a_list_changes_nothing():
    rows, frames = made_up_road(seed=2, gap=10, spread=2.0)
    tracks = summarise(own_ids(rows), SIZES, FPS, frames)
    assert find_links([tracks], Settings()) == find_links(tracks, Settings())
