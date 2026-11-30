"""B3 replay: recording the aspect-free gate must not change tracking, and its split must add up."""
import numpy as np

import experiments.urban1_aspect_lag as a
from experiments.svmot_gate import replay


def _detections():
    rows = []
    for n in range(1, 13):
        rows.append((n, 100.0 + 2 * n, 50.0, 130.0 + 2 * n, 80.0, 0.9, 0))
        rows.append((n, 400.0, 300.0, 430.0, 340.0, 0.8, 0))
    rows.append((13, 118.0, 50.0, 148.0, 80.0, 0.9, 0))  # sudden sideways jump: gate refuses
    rows.append((13, 400.0, 300.0, 430.0, 340.0, 0.8, 0))
    return np.array(rows)


def test_recording_does_not_change_the_aspect_free_tracker_output():
    array = _detections()
    recorded, _ = a.aspect_free_replay(array, 13)
    assert recorded == replay(array, 13, "aspect_free_gate")


def test_refusals_split_exactly_into_three_box_terms():
    _, kf = a.aspect_free_replay(_detections(), 13)
    assert kf.refusals, "the sideways jump should be refused by the gate"
    refusal = kf.refusals[-1]
    assert refusal["frame"] == 13
    assert set(refusal["terms"]) == {"centre_x", "centre_y", "height"}
    assert abs(sum(refusal["terms"].values()) - refusal["d2"]) < 1e-9 * refusal["d2"]
    assert max(refusal["terms"], key=refusal["terms"].get) == "centre_x"
    assert kf.diagonal_error == 0.0


def test_crossing_is_linked_to_the_refusal_on_that_vehicle():
    ref_boxes = {(12, 7): [124.0, 50.0, 154.0, 80.0], (13, 7): [118.0, 50.0, 148.0, 80.0]}
    event = {"frame": 13, "id": 7, "x": 133.0, "y": 65.0, "dir": "A->B", "line": "across"}
    refusal = {"frame": 13, "d2": 20.0, "iou": 0.6, "box": [118.0, 50.0, 148.0, 80.0],
               "terms": {"centre_x": 18.0, "centre_y": 1.0, "height": 1.0}}
    found = a.nearest_refusal(ref_boxes, event, {13: [refusal]})
    row = a.describe(ref_boxes, event, found)
    assert row["refusal"]["driver"] == "centre_x"
    assert row["refusal"]["frames_before_crossing"] == 0
    assert row["speed_px_per_frame"] == 6.0
    assert row["height_px"] == 30.0
