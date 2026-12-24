"""The gate-limits study: the limits, the flags and both comparisons, on made-up tracks."""
from __future__ import annotations

from itertools import permutations, product
from math import comb

import numpy as np
import pytest

from experiments import gate_limits as g


def car(ratio, height=100.0, x=500.0, y=300.0):
    width = ratio * height
    return [x - width / 2, y - height / 2, x + width / 2, y + height / 2]


def test_hand_and_code_limits_agree():
    hand, code = g.hand_limits(), g.code_limits()
    assert hand["sudden"] == pytest.approx(0.3237, abs=5e-4)
    assert code["sudden"] == pytest.approx(hand["sudden"], rel=0.01)
    assert code["steady_per_frame"] == pytest.approx(hand["steady_per_frame"], rel=0.03)
    assert code["position_heights"] == pytest.approx(0.26, abs=0.01)


def test_ratio_limit_is_the_same_for_every_object():
    person, truck = g.code_limits(80, 0.41), g.code_limits(400, 2.0)
    assert person["sudden"] == pytest.approx(truck["sudden"])
    assert person["position_heights"] == pytest.approx(truck["position_heights"])


def test_a_still_vehicle_is_never_refused():
    found, tested = g.refusals({n: car(1.5) for n in range(1, 61)})
    assert found == {} and tested == 59


@pytest.mark.parametrize("jump, refused", [(0.25, False), (0.40, True)])
def test_a_sudden_ratio_change_is_refused_only_past_the_limit(jump, refused):
    track = {n: car(1.5 if n < 60 else 1.5 + jump) for n in range(1, 62)}
    found, _ = g.refusals(track)
    assert (found.get(60) == "aspect") is refused


@pytest.mark.parametrize("step, refused", [(0.025, False), (0.040, True)])
def test_a_steady_ratio_change_is_refused_only_past_the_limit(step, refused):
    found, _ = g.refusals({n: car(1.0 + step * n) for n in range(1, 41)})
    assert bool(found) is refused
    assert set(found.values()) <= {"aspect"}


def test_steady_movement_passes_and_a_jump_is_refused_on_position():
    moving = {n: car(1.5, x=100.0 + 4 * n) for n in range(1, 61)}
    assert g.refusals(moving)[0] == {}
    moving[60] = car(1.5, x=100.0 + 4 * 60 + 35)
    assert g.refusals(moving)[0] == {60: "centre_x"}


def test_no_refusal_is_counted_when_the_boxes_no_longer_overlap():
    track = {n: car(1.5) for n in range(1, 60)} | {60: car(1.5, x=900.0)}
    assert g.refusals(track)[0] == {}


def test_filter_restarts_after_a_long_gap_and_skips_empty_boxes():
    track = {n: car(1.0) for n in range(1, 20)} | {n: car(2.0) for n in range(60, 80)}
    assert g.refusals(track) == ({}, 18 + 19)
    assert g.refusals({1: car(1.0), 2: [5.0, 5.0, 5.0, 9.0], 3: car(1.0)}) == ({}, 1)


def test_flag_looks_back_one_second_only():
    found = {7: {100: "aspect", 104: "centre_x"}}
    assert g.flag({"frame": 104, "id": 7}, found, 30) == "centre_x"
    assert g.flag({"frame": 103, "id": 7}, found, 30) == "aspect"
    assert g.flag({"frame": 130, "id": 7}, {7: {100: "aspect"}}, 30) == "aspect"
    assert g.flag({"frame": 131, "id": 7}, {7: {100: "aspect"}}, 30) is None
    assert g.flag({"frame": 99, "id": 7}, found, 30) is None
    assert g.flag({"frame": 104, "id": 8}, found, 30) is None


def test_shuffle_p_matches_every_order_counted_by_hand():
    x, y = [1, 2, 3, 4, 5], [2, 1, 3, 5, 4]
    observed = abs(g.spearman(x, y))
    exact = np.mean([abs(g.spearman(x, p)) >= observed - 1e-12 for p in permutations(y)])
    assert g.shuffle_p(x, y) == pytest.approx(exact, abs=0.005)


def test_order_check_needs_the_right_direction():
    up = list(range(12))
    assert g.order_check(up, up)["holds"]
    assert not g.order_check(up, up[::-1])["holds"]
    assert g.order_check([1] * 12, up) == {"rank_correlation": None, "p": None, "holds": False}


def test_within_camera_matches_a_full_count():
    tables = [(6, 3, 2, 2), (5, 2, 2, 1)]
    got = g.within_camera(tables)

    def chances(n, flagged, group):
        return {k: comb(flagged, k) * comb(n - flagged, group - k) / comb(n, group)
                for k in range(group + 1)}
    joint = [(a + b, p * q) for (a, p), (b, q) in
             product(chances(6, 3, 2).items(), chances(5, 2, 2).items())]
    upper = sum(p for total, p in joint if total >= 3)
    assert got["flagged"] == 3 and got["expected_if_unrelated"] == pytest.approx(1.8)
    assert got["p"] == pytest.approx(min(1, 2 * upper), rel=0.05)


def test_within_camera_ignores_differences_between_cameras():
    """One camera flags everything and loses a lot; the other does neither."""
    same = g.within_camera([(100, 100, 50, 50), (100, 0, 1, 0)])
    assert same["p"] == 1.0 and not same["holds"]
    linked = g.within_camera([(100, 20, 20, 15), (100, 20, 20, 15)])
    assert linked["holds"] and linked["odds_ratio"] > 10


def test_every_published_camera_has_a_venue_and_a_digest():
    digests = g.published_digests()
    units = [*g.LINES, *g.gram.SEQUENCES, "Urban1", *g.SVMOT_EXTRA, *g.svmot.TEST_SEQUENCES]
    assert len(units) == 31
    assert all((u, v) in digests for u in units for v in g.VARIANTS)
    assert g.camera_order()[:6] == ["c001", "c003", "c004", "M-30", "M-30-HD", "Urban1"]
