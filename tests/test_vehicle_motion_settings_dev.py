"""Selection rules of the Phase 1 development run, checked on made-up counts."""
import pytest

from experiments.vehicle_motion_settings import PIXEL_FLOOR_CHOICES, RATIO_REF_CHOICES
from experiments.vehicle_motion_settings_dev import (
    build,
    carry_forward,
    choose,
    combined_setting,
    grid,
    label,
    setting,
)


def _result(s, tp, fp, idsw=100, reference=100):
    return {"setting": s, "pooled": {"tp": tp, "fp": fp, "fn": reference - tp,
                                     "errors": fp + reference - tp, "reference": reference,
                                     "svmot_id_switches": idsw}}


def _results():
    return [
        _result(setting("gate_on"), 60, 2),
        _result(setting("gate_off"), 90, 3),
        _result(setting("aspect_free_gate"), 85, 3),
        _result(setting("wh_box"), 70, 2),
        _result(setting("scaled_ratio", ratio_ref=0.3), 80, 3),
        _result(setting("scaled_ratio", ratio_ref=0.4), 80, 3),  # tie: closer to default
        _result(setting("scaled_ratio", ratio_ref=0.5), 70, 2),
        _result(setting("pixel_floor", pixel_floor=1.5), 61, 2),
        _result(setting("pixel_floor", pixel_floor=2.0), 62, 2),
        _result(setting("pixel_floor", pixel_floor=3.0), 62, 2),
        _result(setting("pixel_floor", pixel_floor=4.0), 62, 9),
        _result(setting("scaled_ratio_pixel_floor", pixel_floor=2.0, ratio_ref=0.4), 82, 3),
    ]


def test_grid_is_the_frozen_list():
    labels = [label(s) for s in grid()]
    assert labels[:4] == ["gate_on", "gate_off", "aspect_free_gate", "wh_box"]
    assert len(labels) == 4 + len(RATIO_REF_CHOICES) + len(PIXEL_FLOOR_CHOICES)
    for s in grid():
        assert build(s) is not None


def test_choose_breaks_ties_towards_the_default():
    assert choose(_results(), "scaled_ratio")["setting"]["ratio_ref"] == 0.4
    assert choose(_results(), "pixel_floor")["setting"]["pixel_floor"] == 2.0
    assert combined_setting(_results()) == setting(
        "scaled_ratio_pixel_floor", pixel_floor=2.0, ratio_ref=0.4)


def test_carry_forward_needs_half_the_gate_off_gain_and_the_pedestrian_guard():
    hota = {"gate_on": 48.0, "wh_box": 48.0, "scaled_ratio ratio_ref=0.4": 48.0,
            "pixel_floor pixel_floor=2.0": 48.0,
            "scaled_ratio_pixel_floor ratio_ref=0.4 pixel_floor=2.0": 47.0}
    decision = carry_forward(_results(), hota)
    rows = {r["setting"]["variant"]: r for r in decision["candidates"]}
    assert decision["gate_off_gain"] == 30
    assert rows["pixel_floor"]["checks"]["recovers_half"] is False
    assert rows["wh_box"]["share_of_gate_off_gain"] == pytest.approx(10 / 30, abs=1e-4)
    assert rows["scaled_ratio_pixel_floor"]["checks"]["pedestrian_guard"] is False
    assert decision["carried_forward"] == "scaled_ratio ratio_ref=0.4"


def test_nothing_is_carried_forward_when_no_candidate_passes():
    results = [r for r in _results() if r["setting"]["variant"] != "scaled_ratio"]
    results.append(_result(setting("scaled_ratio", ratio_ref=0.4), 70, 2))
    hota = {"gate_on": 48.0, "wh_box": 48.0, "scaled_ratio ratio_ref=0.4": 48.0,
            "scaled_ratio ratio_ref=0.5": 48.0,
            "pixel_floor pixel_floor=2.0": 48.0,
            "scaled_ratio_pixel_floor ratio_ref=0.4 pixel_floor=2.0": 47.0}
    assert carry_forward(results, hota)["carried_forward"] is None


def test_id_switch_limit_blocks_a_candidate():
    results = _results()
    results[5] = _result(setting("scaled_ratio", ratio_ref=0.4), 80, 3, idsw=111)
    results[4] = _result(setting("scaled_ratio", ratio_ref=0.3), 79, 3, idsw=111)
    results[6] = _result(setting("scaled_ratio", ratio_ref=0.5), 78, 3, idsw=111)
    hota = {"gate_on": 48.0, "wh_box": 48.0, "scaled_ratio ratio_ref=0.4": 48.0,
            "pixel_floor pixel_floor=2.0": 48.0,
            "scaled_ratio_pixel_floor ratio_ref=0.4 pixel_floor=2.0": 48.0}
    decision = carry_forward(results, hota)
    rows = {r["setting"]["variant"]: r for r in decision["candidates"]}
    assert rows["scaled_ratio"]["checks"]["id_switches_within_10pct"] is False
    assert decision["carried_forward"] == "scaled_ratio_pixel_floor ratio_ref=0.4 pixel_floor=2.0"


def test_hota_guard_is_in_points_not_fractions():
    from experiments.vehicle_motion_settings_dev import hota_points

    assert hota_points(0.4778) == pytest.approx(47.78)
    with pytest.raises(ValueError):
        hota_points(47.78)
    # A one-point drop (0.4778 -> 0.4676) must fail the 0.5-point guard.
    hota = {k: hota_points(0.4778) for k in (
        "gate_on", "scaled_ratio ratio_ref=0.4", "pixel_floor pixel_floor=2.0",
        "scaled_ratio_pixel_floor ratio_ref=0.4 pixel_floor=2.0")}
    hota["wh_box"] = hota_points(0.4676)
    rows = {r["setting"]["variant"]: r for r in carry_forward(_results(), hota)["candidates"]}
    assert rows["wh_box"]["checks"]["pedestrian_guard"] is False
