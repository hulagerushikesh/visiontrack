"""SVMOT label boxes with original scores, on made-up data only."""
import json

import numpy as np
import pytest

import experiments.svmot_gate as base
import experiments.svmot_label_boxes as boxes_check
import experiments.svmot_scores as s
from tests.test_svmot_label_boxes import _dataset


def test_label_boxes_gap_matches_the_published_result():
    result = json.loads((s.HERE / "svmot_label_boxes_v1_result.json").read_text())
    assert result["gap"] == s.LABEL_BOXES_GAP


def test_recorded_hashes_cover_the_25_sequences():
    hashes = json.loads(s.DET_HASHES.read_text())["det_sha256"]
    assert set(hashes) == set(base.TEST_SEQUENCES) | set(boxes_check.EXTRA_SEQUENCES)
    assert all(len(h) == 64 for h in hashes.values())


@pytest.mark.parametrize(("gap", "label_gap", "earlier", "expected"), [
    (63, 71, 82, "scores change little"), (79, 71, 82, "scores change little"),
    (62, 71, 82, "scores matter"), (80, 71, 82, "scores matter"),
    (57, 64, 68, "scores change little"), (71, 64, 68, "scores change little"),
    (56, 64, 68, "scores matter"), (72, 64, 68, "scores matter"),
])
def test_score_effect_matches_the_protocol_table(gap, label_gap, earlier, expected):
    assert s.score_effect(gap, label_gap, earlier) == expected


def test_scores_follow_their_boxes_and_order_is_by_position():
    gt = np.array([[1, 9, 80, 5, 10, 10, 1, 1, 1.0], [1, 1, 20, 5, 10, 10, 1, 4, 1.0]])
    det = np.array([[1, -1, 80, 5, 10, 10, 0.4, -1, -1, -1],
                    [1, -1, 20, 5, 10, 10, 0.9, -1, -1, -1]])
    array = s.scored_detections(gt, det)
    assert array.tolist() == [[1, 20, 5, 30, 15, 0.9, 2], [1, 80, 5, 90, 15, 0.4, 2]]
    assert np.array_equal(s.scored_detections(gt, det[::-1]), array)


def test_different_boxes_or_bad_scores_stop():
    gt = np.array([[1, 1, 20, 5, 10, 10, 1, 1, 1.0], [1, 2, 80, 5, 10, 10, 1, 1, 1.0]])
    det = np.array([[1, -1, 20, 5, 10, 10, 0.9, -1, -1, -1],
                    [1, -1, 80, 5, 10, 10, 0.4, -1, -1, -1]])
    moved = det.copy()
    moved[0, 2] += 1
    for bad in (moved, det[:1], np.vstack([det, det[:1]])):
        with pytest.raises(ValueError, match="differ from the label boxes"):
            s.scored_detections(gt, bad)
    zero = det.copy()
    zero[0, 6] = 0
    with pytest.raises(ValueError, match="outside"):
        s.scored_detections(gt, zero)


def _with_scores(tmp_path, monkeypatch, low_vehicle_two=True):
    roots = _dataset(tmp_path, monkeypatch)
    scores_root = tmp_path / "scores"
    hashes = {}
    for name, sequences in (("first", base.TEST_SEQUENCES), ("extra", boxes_check.EXTRA_SEQUENCES)):
        for seq in sequences:
            gt = base.load_gt(roots[name], seq)
            rows = []
            for r in gt:
                # vehicle 2 drops to 0.3 for frames 20-22: only the second stage can use it
                low = low_vehicle_two and int(r[1]) == 2 and 20 <= int(r[0]) <= 22
                rows.append(f"{int(r[0])},-1,{r[2]:g},{r[3]:g},{r[4]:g},{r[5]:g},"
                            f"{0.3 if low else 0.9},-1,-1,-1")
            path = scores_root / "data" / seq / "det" / "det.txt"
            path.parent.mkdir(parents=True)
            path.write_text("\n".join(rows))
            hashes[seq] = base.sha256(path)
    det_hashes = tmp_path / "det.json"
    det_hashes.write_text(json.dumps({"det_sha256": hashes}))
    monkeypatch.setattr(s, "DET_HASHES", det_hashes)
    return roots, scores_root


def test_full_run_on_made_up_data(tmp_path, monkeypatch):
    pytest.importorskip("trackeval", reason="trackeval not installed")
    roots, scores_root = _with_scores(tmp_path, monkeypatch)
    result = s.run(roots["first"], roots["extra"], scores_root)
    assert result["protocol"] == "docs/SVMOT_SCORES_PROTOCOL.md"
    assert result["pooled"]["reference"] == 50
    assert result["pooled"]["gate_off"]["fn"] == 0
    assert result["reported_only"]["low_score_boxes"] == {"below_0.5": 75, "below_0.6": 75}
    assert result["reported_only"]["second_stage_matches"]["gate_off"] == 75  # 25 x 3 frames
    assert set(result["score_effect"]) == set(boxes_check.CANDIDATES)
    json.dumps(result)


def test_score_checks_stop_before_any_tracking(tmp_path, monkeypatch):
    roots, scores_root = _with_scores(tmp_path, monkeypatch)
    monkeypatch.setattr(s, "score", lambda item: pytest.fail("tracked before the checks passed"))
    last = scores_root / "data" / boxes_check.EXTRA_SEQUENCES[-1] / "det" / "det.txt"
    last.write_text(last.read_text() + "\n")
    with pytest.raises(ValueError, match="recorded hash"):
        s.run(roots["first"], roots["extra"], scores_root)
