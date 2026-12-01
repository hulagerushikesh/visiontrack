"""Count-reliability Part B rules, checked on made-up window counts."""
import math

import pytest

import experiments.count_reliability_part_b as b


def test_frozen_choices():
    assert b.SETTING_LABEL == "gate_off" and b.SETTING["variant"] == "gate_off"
    assert b.window_frames(15) == 150 and b.window_frames(30) == 300
    assert len(b.CALIBRATION_SITES) == 6 and len(b.CHECK_SITES) == 3
    assert (b.LEVEL, b.LOW, b.HIGH, b.SITE_FLOOR) == (0.90, 0.85, 0.95, 0.75)


def test_windows_drop_the_partial_last_window():
    # 870 frames at 30 fps: two whole windows, the last 270 frames dropped
    counts = b.window_counts([1, 300, 301, 600, 601, 870], [2, 650], 870, 30)
    assert counts == [[2, 1], [2, 0]]


def test_conformal_half_width():
    errors = list(range(-4, 5)) + [10]  # |e| sorted: 0 1 1 2 2 3 3 4 4 10, n = 10
    assert b.conformal_fit(errors) == {"low": -10.0, "high": 10.0}  # ceil(11*0.9) = 10th
    assert b.conformal_fit([1, 2])["high"] == math.inf  # too few windows: no finite range
    assert b.conformal_fit(list(range(19)))["high"] == 17.0  # ceil(20*0.9) = 18th


def test_bootstrap_is_repeatable_and_brackets_the_errors():
    blocks = [[0, 1, -1], [2, 0, 0], [-2, 1, 0], [0, 0, 3]]
    first, second = b.bootstrap_fit(blocks), b.bootstrap_fit(blocks)
    assert first == second
    assert -2 <= first["low"] <= 0 <= first["high"] <= 3


def test_coverage_and_verdicts():
    band = {"low": -1.0, "high": 2.0}
    assert b.coverage([-2, -1, 0, 2, 3], band) == {"windows": 5, "covered": 3, "share": 0.6}
    site = {"windows": 20, "covered": 18, "share": 0.9}
    assert b.stage_verdict({"a": site, "b": site})["outcome"] == "holds"
    full = {"windows": 20, "covered": 20, "share": 1.0}
    assert b.stage_verdict({"a": full, "b": full})["outcome"] == "too wide"
    low = {"windows": 20, "covered": 14, "share": 0.7}
    broken = b.stage_verdict({"a": full, "b": low})
    assert broken["outcome"] == "breaks" and broken["sites_below_floor"] == ["b"]
    small = {"windows": 5, "covered": 2, "share": 0.4}  # too few windows for the floor
    assert b.stage_verdict({"a": full, "b": site, "c": small})["sites_below_floor"] == []


def _results():
    out = {}
    for i, site in enumerate(b.SITES):
        windows = [[5, 5 + (k % 3) - 1 + (i % 2)] for k in range(12)]
        out[site] = {"s": {"frames": 3600, "fps": 30, "output_sha256": f"h{i}",
                           "reference_total": 60, "predicted_total": 60 + i,
                           "windows": windows}}
    return out


def _part_a(results):
    return {site: {"gate_off": {"output_sha256": {q: r["output_sha256"]
                                                  for q, r in seqs.items()},
                                "tp": 50, "fn": 10, "fp": seqs["s"]["predicted_total"] - 50}}
            for site, seqs in results.items()}


def test_decision_runs_every_stage_and_needs_part_a_reproduced():
    results = _results()
    decision = b.decide(results, _part_a(results))
    assert decision["reproduction"]["reproduced"]
    assert set(decision["leave_one_site_out"]) == set(b.METHODS)
    held = decision["leave_one_site_out"]["conformal"]["per_site"]
    assert set(held) == set(b.CALIBRATION_SITES)
    assert set(decision["check_sites"]["bootstrap"]["per_site"]) == set(b.CHECK_SITES)

    part_a = _part_a(results)
    part_a["svmot/scene_05"]["gate_off"]["output_sha256"]["s"] = "0" * 64
    stopped = b.decide(results, part_a)
    assert stopped["stopped"] == "Part A not reproduced"

    del results["urban1/Urban1"]
    with pytest.raises(ValueError, match="not run yet"):
        b.decide(results, part_a)


def test_part_a_record_has_every_site_gate_off():
    import json
    saved = json.loads(b.PART_A_RESULT.read_text())["results"]
    assert all("gate_off" in saved[s] for s in b.SITES)


def _made_up_results(big_error_site):
    out = {}
    for i, site in enumerate(b.FIT_B_SITES):
        e = 4 if site == big_error_site else (i % 2)
        out[site] = {"s": {"windows": [[2, 2 - e]] * 3 + [[1, 1]] * 9}}
    return out


def test_fit_b_uses_nine_sites_and_checks_fit_a():
    results = _made_up_results("urban1/Urban1")
    first = b.fit_b(results)
    assert first == b.fit_b(results)  # repeatable
    assert len(b.FIT_B_SITES) == 9 and first["fit_b_windows"] == 9 * 12
    assert first["fit_a"] == b.fit(results, b.CALIBRATION_SITES)
    assert first["fit_b"]["conformal"]["high"] >= first["fit_a"]["conformal"]["high"]
    loso = first["nine_site_leave_one_out_development_only"]
    assert set(loso["conformal"]["per_site"]) == set(b.FIT_B_SITES)
    published = {m: {"band": first["fit_a"][m]} for m in b.METHODS}
    b.fit_b(results, published)  # matches: no error
    published["conformal"] = {"band": {"low": -9.0, "high": 9.0}}
    with pytest.raises(ValueError):
        b.fit_b(results, published)
    del results["urban1/Urban1"]
    with pytest.raises(ValueError):
        b.fit_b(results)
