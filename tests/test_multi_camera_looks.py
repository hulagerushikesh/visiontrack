"""The made-up appearance signal (docs/MULTI_CAMERA_RESEARCH.md), on made-up traffic."""
from collections import Counter

import numpy as np
import pytest

from experiments.multi_camera_joint import JointSettings, joint_pairs, learn_roads, pair_chances
from experiments.multi_camera_looks import (
    CLEAR,
    likeness,
    make_looks,
    missed_flow,
    no_roads,
    right_of_100,
    roads_from_sure_looks,
)
from experiments.multi_camera_made_up_town import Town


def test_likeness_means_what_it_says():
    """Averaged over different vehicles, a likelihood ratio is 1."""
    rng = np.random.default_rng(0)
    first, second = (make_looks(np.arange(1500), 3.0, None, rng) for _ in range(2))
    assert np.exp(likeness(first, second, 3.0, None)).mean() == pytest.approx(1, abs=0.05)


def test_twins_cap_how_sure_anyone_can_be():
    rng = np.random.default_rng(0)
    looks = make_looks(np.arange(200), CLEAR, 30, rng)
    assert likeness(looks, looks, CLEAR, 30).max() == pytest.approx(np.log(30), abs=0.01)


def test_clearer_looks_find_the_right_car_more_often():
    found = [right_of_100(noise, None, 1000) for noise in (3.0, 1.5, 0.8, CLEAR)]
    assert found == sorted(found)
    assert found[-1] == 1
    assert right_of_100(CLEAR, 30, 1000) < 0.5


def test_no_looks_and_empty_looks_agree():
    settings = JointSettings(rounds=20)
    recordings = [Town(7).record(part, 20).tracks for part in range(2)]
    empty = [np.zeros((len(t.keys),) * 2) for t in recordings]
    plain, same = learn_roads(recordings, settings), learn_roads(recordings, settings, empty)
    assert np.allclose(plain.share, same.share)
    assert joint_pairs(recordings[0], plain, settings) == joint_pairs(
        recordings[0], same, settings, empty[0])


def test_nothing_known_means_every_road_is_equal():
    recordings = [Town(7).record(part, 20).tracks for part in range(2)]
    roads = no_roads(recordings)
    assert len(set(np.round(roads.delay.ravel(), 12))) == 1
    chance = pair_chances(recordings[0], roads, JointSettings(max_travel=60.0))
    assert chance.max() <= 1 and chance.sum(axis=1).max() <= 1.001


def test_missed_flow():
    assert missed_flow(Counter({(1, 2): 8, (2, 3): 1}), Counter({(1, 2): 10})) == 0.3


def test_sure_looks_find_a_road():
    recordings = [Town(7).record(part, 20) for part in range(4)]
    tracks = [r.tracks for r in recordings]
    looks = [np.zeros((len(t.keys),) * 2) for t in tracks]
    assert not roads_from_sure_looks(tracks, looks, 1).found()
    for look, t in zip(looks, tracks, strict=True):
        look[:] = -20
        a = int(np.flatnonzero(t.has_end)[0])
        later = (t.start > t.end[a]) & (t.start < t.end[a] + 50) & t.has_start
        b = int(np.flatnonzero(later & (t.keys[:, 0] != t.keys[a, 0]))[0])
        look[a, b] = 20
    assert 1 <= len(roads_from_sure_looks(tracks, looks, 1).found()) <= 4
