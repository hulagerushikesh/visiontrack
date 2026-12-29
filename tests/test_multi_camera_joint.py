"""Finding all roads together, on made-up traffic (docs/MULTI_CAMERA_ROADS.md)."""
import numpy as np
import pytest

from experiments.multi_camera_joint import JointSettings, joint_pairs, learn_roads
from experiments.multi_camera_joint_synthehicle import GRID, held_out, verdict
from experiments.multi_camera_made_up_town import KINDS, Town, compare
from experiments.multi_camera_match import SIDES, Settings, find_links, summarise
from tests.test_multi_camera_match import FPS, SIZES, made_up_road, own_ids

LEFT, RIGHT = SIDES.index("left"), SIDES.index("right")


def road(gap=12, spread=1.5, first=0):
    recordings = []
    for seed in range(first, first + 4):
        rows, frames = made_up_road(seed=seed, gap=gap, spread=spread, seconds=300)
        recordings.append(summarise(own_ids(rows), SIZES, FPS, frames))
    return recordings


def test_a_shortcut_that_does_not_exist_is_not_a_road():
    """Vehicles pass 1, 2, 3. The first finder also joins 1 directly to 3; this one must not."""
    recordings = road()
    first = {(k.leaves, k.enters) for k in find_links(recordings, Settings())}
    true = {((1, RIGHT), (2, LEFT)), ((2, RIGHT), (3, LEFT))}
    assert ((1, RIGHT), (3, LEFT)) in first
    assert learn_roads(recordings, JointSettings()).found() == true


def test_travel_times_and_shares_are_learned():
    settings = JointSettings()
    roads = learn_roads(road(), settings)
    a, b = roads.exits.index((2, RIGHT)), roads.entries.index((3, LEFT))
    assert roads.delay[a, b].argmax() * settings.bin == pytest.approx(40, abs=3)
    assert roads.share[a, b] > 0.9  # every vehicle takes it, if the recording lasts
    assert np.allclose(roads.delay.sum(axis=2) * settings.bin, 1)
    assert (roads.share.sum(axis=1) < 1).all()


def test_unrelated_cameras_get_no_road():
    alarms = 0
    for seed in range(10):
        town = Town(seed)
        tracks = [town.record(100 * seed + part, 15, shared=False).tracks for part in range(4)]
        alarms += bool(learn_roads(tracks, JointSettings()).found())
    assert alarms <= 1


@pytest.mark.parametrize("kind", KINDS)
def test_beats_nothing_and_the_first_matcher(kind):
    towns = [compare(kind, seed) for seed in (200, 201)]
    score = {name: np.mean([town[name]["score"] for town in towns]) for name in towns[0]}
    assert score["joint"] > score["nothing"] + 0.01
    assert score["joint"] > score["first"]


def test_pairs_are_possible_and_used_once():
    settings = JointSettings()
    recordings = [Town(7).record(part, 40) for part in range(4)]
    roads = learn_roads([r.tracks for r in recordings], settings)
    for recording in recordings:
        t = recording.tracks
        pairs = joint_pairs(t, roads, settings)
        assert pairs
        assert len({a for a, _ in pairs}) == len({b for _, b in pairs}) == len(pairs)
        for a, b in pairs:
            assert t.has_end[a] and t.has_start[b] and t.keys[a, 0] != t.keys[b, 0]
            assert 0 < t.start[b] - t.end[a] < settings.max_travel


def test_names_of_tracks_change_nothing():
    recordings = [Town(8).record(part, 30).tracks for part in range(4)]
    before = learn_roads(recordings, JointSettings())
    for t in recordings:
        t.keys[:, 1] = t.keys[::-1, 1].copy()
    after = learn_roads(recordings, JointSettings())
    assert np.array_equal(before.share, after.share)


def test_empty_recording():
    empty = summarise([], SIZES, FPS, (0, 100))
    roads = learn_roads([empty], JointSettings())
    assert roads.found() == set()
    assert joint_pairs(empty, roads, JointSettings()) == []


def test_made_up_score_counts_true_joins():
    recording = Town(3).record(0, 30)
    trips = recording.trips()
    assert trips and recording.right(trips) == len(trips)
    assert recording.idf1([]) < recording.idf1(trips) <= 1


def rows(matcher, nothing=0.6, blind=0.5):
    return [{"matcher": value, "nothing": nothing, "blind": blind,
             "distance_closed": (value - nothing) / (1 - nothing)} for value in matcher]


def test_the_three_outcomes():
    assert verdict(rows([0.75] * 5)) == "ready for the test towns"
    assert verdict(rows([0.9] * 4 + [0.59])) == "helps, but not enough"
    assert verdict(rows([0.65] * 5)) == "helps, but not enough"
    assert verdict(rows([0.6] * 5)) == "failed"


def test_a_town_does_not_choose_its_own_setting():
    towns = [{"town": n, "nothing": 0.4, "settings": [{"matcher": v, "blind": 0.5} for v in s]}
             for n, s in enumerate([(0.6, 0.9), (0.8, 0.7), (0.8, 0.7)], 1)]
    assert [row["chosen"] for row in held_out(towns)] == [0, 1, 1]


def test_the_grid_is_the_one_in_the_rules():
    assert len(GRID) == 8
    assert GRID[0] == JointSettings(max_travel=30.0, blur=1.0)
    assert {(s.evidence, s.sure, s.rounds, s.bin) for s in GRID} == {(4.0, 0.3, 150, 0.5)}
