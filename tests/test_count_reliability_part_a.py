"""Count-reliability Part A rules, checked on made-up numbers and tiny made-up tracks."""
import json

import numpy as np
import pytest

import experiments.count_reliability_part_a as a


def test_the_ten_settings_are_fixed_and_distinct():
    assert a.LABELS == (
        "gate_on", "gate_off", "aspect_free_gate", "wh_box",
        "scaled_ratio ratio_ref=0.3", "scaled_ratio ratio_ref=0.4", "scaled_ratio ratio_ref=0.5",
        "preset sort", "preset bytetrack_giou", "preset oc_sort")
    assert len(a.UNITS) == 9


def test_every_setting_replays_repeatably_on_a_tiny_track():
    rows = [(n, 100 + 5 * n, 100, 140 + 5 * n, 130, 0.9, 2) for n in range(1, 11)]
    array = np.array(rows, dtype=float)
    for s in a.SETTINGS:
        boxes = a.twice(a.replay_array, s, array, 10)
        assert boxes, a.label(s)


def test_ranks_and_rank_correlation():
    assert a.average_ranks([3, 1, 3, 2]).tolist() == [3.5, 1.0, 3.5, 2.0]
    assert a.spearman([1, 2, 3], [5, 5, 5]) is None
    assert a.spearman([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)


def _rows(scores, errors):
    return {n: {"HOTA": s, "IDF1": s, "MOTA": s, "fp": 0, "fn": e}
            for n, s, e in zip(a.LABELS, scores, errors, strict=True)}


def test_agreement_is_positive_when_higher_scores_count_better():
    rows = _rows(range(10), range(10, 0, -1))
    assert a.agreement(rows, "HOTA") == 1.0
    assert a.agreement(_rows(range(10), range(10)), "HOTA") == -1.0
    assert a.agreement(_rows(range(10), [4] * 10), "HOTA") is None


def test_verdicts():
    assert a.verdict([0.9] * 5 + [0.1] * 4)["outcome"] == "usable stand-in"
    assert a.verdict([0.2] * 5 + [0.9] * 4)["outcome"] == "not a stand-in"
    assert a.verdict([0.5] * 9)["outcome"] == "mixed"
    assert a.verdict([0.9] * 4 + [None] * 5)["outcome"] == "inconclusive"
    exactly_half = a.verdict([0.9] * 3 + [0.1] * 3)
    assert exactly_half["outcome"] == "mixed" and exactly_half["defined"] == 6


def test_pick_check_breaks_ties_by_setting_order():
    rows = _rows([5, 9, 9, 1, 1, 1, 1, 1, 1, 1], [7, 4, 2, 9, 9, 9, 9, 9, 9, 9])
    p = a.pick_check(rows, "HOTA")
    assert p["picked"] == "gate_off" and p["extra_errors"] == 2


def test_labels_load_clipped_and_averaged(tmp_path):
    path = tmp_path / "gt.txt"
    path.write_text("1 7 -5 10 20 30\n1 7 5 10 30 30\n2 7 3800 2100 3900 2200\n")
    boxes = a.load_rhd_boxes(path)
    assert boxes[(1, 7)] == [2.5, 10.0, 25.0, 30.0]
    assert boxes[(2, 7)] == [3800.0, 2100.0, 3840.0, 2160.0]


def test_scores_are_perfect_for_a_perfect_track_and_respect_the_mask():
    ref = {(n, 1): [10.0 * n, 10.0, 10.0 * n + 20, 30.0] for n in range(1, 6)}
    perfect = a.tracking_scores([a.frame_pairs(ref, ref, 5)])
    assert perfect == {"HOTA": 1.0, "IDF1": 1.0, "MOTA": 1.0}
    stray = dict(ref) | {(n, 9): [200.0, 200.0, 220.0, 220.0] for n in range(1, 6)}
    assert a.tracking_scores([a.frame_pairs(ref, stray, 5)])["MOTA"] < 1.0
    mask = np.ones((300, 300), dtype=bool)
    mask[150:, 150:] = False  # the stray boxes sit where the venue does not count
    assert a.tracking_scores([a.frame_pairs(ref, stray, 5, a.mask_keep(mask))])["MOTA"] == 1.0


def _reproducing_results():
    svmot_saved = json.loads((a.SAVED_RESULTS / "svmot_gate_v1_result.json").read_text())
    gram_saved = json.loads((a.SAVED_RESULTS / "gram_rtm_gate_v1_result.json").read_text())
    results = {u: {} for u in a.UNITS}
    for i, name in enumerate(a.LABELS):
        for u in a.UNITS:
            dev_unit = u.startswith(("roundabouthd/", "svmot/"))  # must pool to DEV_POOLED
            results[u][name] = {"tp": 0, "fp": 0, "fn": 0 if dev_unit else i, "reference": 0,
                                "output_sha256": {},
                                "HOTA": 1 - i / 20, "IDF1": 1 - i / 20, "MOTA": 1 - i / 20}
        tp, fp, fn = a.DEV_POOLED.get(name, (0, 0, 0))
        results["roundabouthd/c001"][name] |= {"tp": tp, "fp": fp, "fn": fn}
        for scene, seqs in a.SVMOT_SCENES.items():
            if name in a.REFERENCE_VARIANTS:
                results[f"svmot/{scene}"][name]["output_sha256"] = {
                    s: svmot_saved["sequences"][s]["output_sha256"][name] for s in seqs}
        for seq, saved in gram_saved["sequences"].items():
            if name in a.REFERENCE_VARIANTS:
                results[f"gram-rtm/{seq}"][name] |= saved["main"]["cancel"][name] | {
                    "output_sha256": {seq: saved["output_sha256"][name]}}
        if name in a.URBAN1_RECORD:
            results["urban1/Urban1"][name] |= dict(zip(("tp", "fp", "fn"),
                                                        a.URBAN1_RECORD[name], strict=True))
    return results


def test_decision_needs_every_pair_and_the_earlier_records():
    results = _reproducing_results()
    decision = a.decide(results)
    assert decision["reproduction"]["reproduced"]
    assert set(decision["verdicts"]) == set(a.SCORES)

    broken = _reproducing_results()
    broken["svmot/scene_05"]["gate_off"]["output_sha256"]["seq_22_morning"] = "0" * 64
    stopped = a.decide(broken)
    assert stopped["stopped"] == "earlier records not reproduced"
    assert any("seq_22_morning" in p for p in stopped["problems"])

    del results["urban1/Urban1"]["preset oc_sort"]
    with pytest.raises(ValueError, match="not run yet"):
        a.decide(results)
