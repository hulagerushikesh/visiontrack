"""The camera-spread analysis: grouping, ranges and the reading, on made-up counts."""
from __future__ import annotations

import json

import numpy as np
import pytest

from experiments import camera_spread as cs


def unit(reference, missed_on, missed_off, false_on=0, false_off=0):
    return {"reference": reference, "missed_on": missed_on, "missed_off": missed_off,
            "false_on": false_on, "false_off": false_off}


def test_sequences_map_to_the_publishers_scenes():
    assert cs.scene_of("seq_03_evening") == "SVMOT scene 1"
    assert cs.scene_of("seq_04_morning") == "SVMOT scene 2"
    assert cs.scene_of("seq_21_evening") == "SVMOT scene 4"
    assert cs.scene_of("seq_30_evening") == "SVMOT scene 6"
    with pytest.raises(ValueError):
        cs.scene_of("seq_31_evening")


def test_counts_must_add_up_to_the_reference():
    row = {"gate_on": {"tp": 8, "fp": 1, "fn": 2}, "gate_off": {"tp": 9, "fp": 0, "fn": 1}}
    assert cs.counts(10, row) == unit(10, 2, 1, 1, 0)
    with pytest.raises(ValueError):
        cs.counts(11, row)


def test_sites_merge_only_the_shared_roads():
    cameras = {c: unit(10, 2, 1) for c in ("c001", "c003", "c004", "M-30", "M-30-HD", "Urban1")}
    sites = cs.by_site(cameras)
    crossings = {k: v["reference"] for k, v in sites.items()}
    assert crossings == {"RoundaboutHD": 30, "M-30": 20, "Urban1": 10}


def test_total_errors_count_false_crossings_too():
    units = {"a": unit(100, 10, 4, 1, 3)}
    assert cs.drops(units, "missed")[0].tolist() == [6]
    assert cs.drops(units, "total_errors")[0].tolist() == [4]


def test_range_is_a_point_when_every_unit_agrees():
    saved, reference = np.array([5, 10, 20]), np.array([50, 100, 200])
    assert cs.resampled_range(saved, reference, draws=2_000) == [10.0, 10.0]
    assert cs.equal_weight(saved, reference) == {"drop_per_100": 10.0, "range": [10.0, 10.0]}


def test_range_reaches_zero_when_one_unit_carries_everything():
    saved, reference = np.array([50, 0, 0, 0, 0]), np.full(5, 100)
    assert cs.resampled_range(saved, reference)[0] == 0.0


def test_equal_weight_uses_the_t_table():
    own = cs.equal_weight(np.array([1, 2, 3]), np.array([100, 100, 100]))
    assert own == {"drop_per_100": 2.0, "range": [-0.5, 4.5]}  # 2 +- 4.303 / sqrt(3)


def test_sign_test_leaves_out_ties():
    assert cs.direction(np.array([3, 1, 2, 0, 4])) == {"better": 4, "worse": 0, "tied": 1,
                                                       "sign_test_p": 0.125}
    assert cs.direction(np.array([0, 0]))["sign_test_p"] == 1.0


def test_dependence_removes_the_two_most_helpful_units():
    units = {"big": unit(100, 60, 0), "next": unit(100, 40, 0), "c": unit(100, 10, 5),
             "d": unit(100, 10, 5), "e": unit(100, 10, 5)}
    d = cs.dependence(units, "missed")
    assert d["without_one"]["lowest_without"] == "big"
    assert sorted(d["without_two"]["removed"]) == ["big", "next"]
    assert d["without_two"]["drop_per_100"] == 5.0


def test_reading_needs_every_condition():
    even = {str(i): unit(100, 20, 10 + i % 3) for i in range(9)}
    assert cs.spread(cs.summary(even, "missed"))
    one_site = {str(i): unit(100, 50 if i == 0 else 5, 5) for i in range(9)}
    assert not cs.spread(cs.summary(one_site, "missed"))


def test_published_counts_give_the_papers_totals():
    main = cs.visiontrack_cameras()
    assert len(main) == 12 and len(cs.by_site(main)) == 9
    assert sum(c["reference"] for c in main.values()) == 1575
    assert sum(c["missed_on"] - c["missed_off"] for c in main.values()) == 192
    other = cs.bytetrack_cameras(main)
    assert sum(c["missed_on"] - c["missed_off"] for c in other.values()) == 180
    nano = cs.nano_cameras()
    assert len(nano) == 9 and len(cs.by_site(nano)) == 8
    assert sum(c["missed_on"] - c["missed_off"] for c in nano.values()) == 109


def test_recorded_result_repeats_from_the_published_counts():
    recorded = json.loads((cs.HERE / "camera_spread_v1_result.json").read_text())
    assert json.loads(json.dumps(cs.run())) == recorded
    assert recorded["post_hoc"] and recorded["reading"]["effect"] == "spread"
