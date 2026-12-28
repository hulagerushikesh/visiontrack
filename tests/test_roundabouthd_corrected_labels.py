"""The recheck on corrected RoundaboutHD labels, on made-up labels and saved counts."""
from __future__ import annotations

import pytest

from experiments import camera_spread
from experiments import roundabouthd_corrected_labels as rc


def track(ident, first, last, x=700.0, top=1200.0, step=100.0):
    """A vehicle driving straight down the picture."""
    return {(n, ident): [x, top + step * (n - first), x + 100, top + step * (n - first) + 100]
            for n in range(first, last)}


def published():
    counts = rc.published_counts()
    counts["c002 outside development"] = {
        "reference": 93, "variants": {"gate_on": {"tp": 40, "fp": 0, "fn": 53},
                                      "gate_off": {"tp": 87, "fp": 0, "fn": 6}}}
    return counts


def test_published_counts_pass_the_check_and_a_changed_one_does_not():
    counts = published()
    rc.check_old(counts)
    counts["c003"]["variants"]["gate_off"]["fp"] += 1
    with pytest.raises(ValueError):
        rc.check_old(counts)


def test_published_counts_give_the_published_verdict_and_gaps():
    counts = published()
    decision = rc.decide({c: counts[c] for c in rc.LINES})
    assert decision["pooled"]["fn"] == [69, 22] and decision["verdict"] == "not supported"
    second = rc.second_tracker(counts)
    assert (second["pooled_gap"], second["visiontrack_pooled_gap"]) == (180, 192)


def test_label_changes_count_kept_added_and_removed_crossings():
    old = track(1, 100, 110) | track(2, 300, 310)
    new = track(7, 101, 111) | track(3, 500, 510) | track(4, 700, 710)
    changes = rc.label_changes(old, new, "c001")
    assert changes["crossings"] == [2, 3]
    assert (changes["crossings_kept"], changes["crossings_removed"],
            changes["crossings_added"]) == (1, 1, 2)
    assert changes["vehicles"] == [2, 3]


@pytest.mark.parametrize("shift", (-1, 0, 1))
def test_best_shift_finds_the_frame_numbering(shift):
    boxes = track(1, 990, 1110, step=9.0)
    frames = [[] for _ in range(1200)]
    for (n, _), box in boxes.items():
        frames[n - 1 + shift] = [{"xyxy": box}]
    assert rc.best_shift(boxes, frames) == shift


def test_development_window_is_left_out():
    events = [{"frame": f} for f in (rc.DEV[0] - 1, rc.DEV[0], rc.DEV[1], rc.DEV[1] + 1)]
    assert rc.outside_development(events) == [events[0], events[3]]


def test_only_roundabouthd_counts_are_replaced_and_only_inside_the_block():
    before, counts = camera_spread.visiontrack_cameras(), published()
    counts["c001"]["reference"] += 1
    for name in ("gate_on", "gate_off", "bytetrack gate_on", "bytetrack gate_off"):
        counts["c001"]["variants"][name]["tp"] += 1
    with rc.corrected_files(counts):
        inside = camera_spread.visiontrack_cameras()
    assert inside["c001"]["reference"] == before["c001"]["reference"] + 1
    assert {k: v for k, v in inside.items() if k != "c001"} == \
        {k: v for k, v in before.items() if k != "c001"}
    assert camera_spread.visiontrack_cameras() == before
