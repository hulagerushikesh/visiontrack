"""Choosing the matcher's settings, on made-up roads (docs/MULTI_CAMERA_MATCHER.md)."""
import numpy as np
import pytest

from experiments.multi_camera_known_roads import match_with_known_roads, real_trips
from experiments.multi_camera_match import Settings, match, random_pairs, shared_ids
from experiments.multi_camera_score import score
from experiments.multi_camera_synthehicle import (
    FPS,
    FRAMES,
    GRID,
    SIZE,
    Recording,
    choose,
    hide_ids,
    load_recording,
    summary,
)
from tests.test_multi_camera_match import made_up_road


@pytest.fixture(scope="module")
def road():
    rows, _ = made_up_road(seed=3, gap=8, spread=2.0, seconds=179)
    rows[:, 2] += 1
    return rows


def test_quick_score_equals_the_full_score(road):
    recording = Recording(road, seed=1)
    sizes = dict.fromkeys((1, 2, 3), SIZE)
    result, links, pairs = match(recording.rows, sizes, FPS, FRAMES, Settings())
    assert links and pairs
    blind = random_pairs(recording.tracks[True], 15, Settings(), np.random.default_rng(0))
    for used in ([], pairs, blind):
        full = score(road, shared_ids(recording.rows, recording.tracks[True], used))
        assert recording.idf1(used) == pytest.approx(full["across_cameras"]["idf1"])


def test_right_pairs_are_counted_with_the_true_vehicles(road):
    recording = Recording(road, seed=1)
    vehicle = recording.vehicle
    same = [(a, b) for a in range(len(vehicle)) for b in range(len(vehicle))
            if a < b and vehicle[a] == vehicle[b]]
    other = [(a, b) for a in range(len(vehicle)) for b in range(len(vehicle))
             if vehicle[a] != vehicle[b]]
    assert same and recording.right(same) == len(same)
    assert recording.right(other) == 0


def test_hidden_ids_do_not_carry_over_between_cameras(road):
    hidden = hide_ids(road, seed=0)
    cameras = [set(hidden[hidden[:, 0] == camera, 1]) for camera in (1, 2, 3)]
    assert not (cameras[0] & cameras[1] or cameras[1] & cameras[2] or cameras[0] & cameras[2])
    assert (hidden[:, [0, 2, 3, 4, 5, 6]] == road[:, [0, 2, 3, 4, 5, 6]]).all()


def test_only_vehicles_are_loaded(tmp_path):
    (tmp_path / "C02.txt").write_text("1,7,10,20,30,40,1,3,-1,-1\n1,8,10,20,30,40,1,1,-1,-1\n",
                                      encoding="utf-8")
    assert load_recording(tmp_path).tolist() == [[2, 7, 1, 10, 20, 30, 40]]


def fake_town(town, scores):
    return {"town": town, "nothing": 0.4,
            "settings": [{"matcher": value, "blind": 0.5} for value in scores]}


def test_ties_go_to_the_earlier_setting():
    assert choose([fake_town(1, [0.5, 0.7, 0.7])]) == 1


def test_held_out_town_does_not_choose_its_own_setting():
    towns = [fake_town(1, [0.6, 0.9]), fake_town(2, [0.8, 0.7]), fake_town(3, [0.8, 0.7])]
    result = summary(towns)
    assert result["chosen"] == 1
    assert [row["chosen"] for row in result["held_out"]] == [0, 1, 1]
    assert result["held_out"][0]["distance_closed"] == pytest.approx(0.2)


def test_the_grid_is_the_one_in_the_rules():
    assert len(GRID) == 24
    assert GRID[0] == Settings(max_travel=30.0, widths=(2.0, 4.0, 8.0), use_sides=False)
    assert {s.false_link_chance for s in GRID} == {0.01}


def test_known_roads_match_a_simple_road_well():
    recordings = []
    for seed in range(8):
        rows, _ = made_up_road(seed=seed, gap=20, spread=1.0, seconds=179)
        rows[:, 2] += 1
        recordings.append(Recording(rows, seed))
    made = right = 0
    for recording in recordings:
        others = [other for other in recordings if other is not recording]
        pairs = match_with_known_roads(recording, others, sides=True, blur=1.0)
        trips = real_trips(recording, recording.tracks[True])
        assert recording.right(trips) == len(trips)
        assert recording.idf1(pairs) > recording.idf1([])
        made += len(pairs)
        right += recording.right(pairs)
    assert made > 40
    assert right > 0.8 * made  # the matcher itself reached 90% on ten-minute roads like these
