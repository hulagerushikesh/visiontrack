"""Second-tracker check, on made-up data only: pinned code, changes, reading."""
import hashlib
import json

import numpy as np
import pytest

pytest.importorskip("lap", reason="lap not installed")

import experiments.second_tracker as s  # noqa: E402
from visiontrack.detection.base import Detection  # noqa: E402


def test_vendored_files_are_the_pinned_bytes():
    for name, digest in s.PINNED.items():
        assert hashlib.sha256((s.SOURCE / name).read_bytes()).hexdigest() == digest
    assert (s.SOURCE / "LICENSE").read_text().startswith("MIT License")


def test_only_the_listed_changes_are_made():
    off, on = s.patched_sources(False), s.patched_sources(True)
    for texts in (off, on):
        assert "import cv2" not in texts["matching.py"]
        assert "cython_bbox" not in texts["matching.py"]
        assert "import torch" not in texts["byte_tracker.py"]
    assert "gate_cost_matrix(self.kalman_filter" not in off["byte_tracker.py"]
    assert on["byte_tracker.py"].count("gate_cost_matrix(self.kalman_filter") == 2
    original = (s.SOURCE / "byte_tracker.py").read_text().splitlines()
    added = [line for line in on["byte_tracker.py"].splitlines() if line not in original]
    assert len(added) == 5  # three imports rewritten, two gate calls
    assert sum("gate_cost_matrix" in line for line in added) == 2


def test_box_overlap_matches_the_cython_bbox_formula():
    a = np.array([[0, 0, 9, 9], [5, 5, 14, 24]])
    b = np.array([[0, 0, 9, 9], [5, 0, 14, 9], [20, 20, 30, 30]])
    got = s.bbox_overlaps(a, b)
    assert got[0, 0] == pytest.approx(1.0)
    assert got[0, 1] == pytest.approx(50 / 150)  # 5x10 overlap, +1 pixel areas of 100
    assert got[0, 2] == 0.0
    assert got[1, 1] == pytest.approx(50 / (200 + 100 - 50))


@pytest.mark.parametrize(("gap", "expected"), [
    (96, "replicates"), (95, "partly replicates"), (20, "partly replicates"),
    (19, "does not replicate"), (-19, "does not replicate"), (-20, "reverses"),
])
def test_reading_matches_the_protocol_table(gap, expected):
    assert s.POOLED_VT_GAP == 192
    assert s.reading(gap) == expected


def test_visiontrack_gaps_match_the_published_results():
    gram = json.loads((s.HERE / "gram_rtm_gate_v1_result.json").read_text())["sequences"]
    fn = {v: sum(q["main"]["cancel"][v]["fn"] for q in gram.values())
          for v in ("gate_on", "gate_off")}
    assert fn["gate_on"] - fn["gate_off"] == s.VISIONTRACK_GAP["gram_rtm"]
    seqs = {}
    for name in ("svmot_gate_v1_result.json", "svmot_extra_scenes_v1_result.json"):
        seqs.update(json.loads((s.HERE / name).read_text())["sequences"])
    fn = {v: sum(q["crossings"][v]["fn"] for q in seqs.values()) for v in ("gate_on", "gate_off")}
    assert fn["gate_on"] - fn["gate_off"] == s.VISIONTRACK_GAP["svmot"]
    assert sum(s.REFERENCE.values()) == 1575


def _shape_change(tracker):
    ids, boxes = set(), []
    for n in range(30):
        w = 30 if n < 15 else 90
        for o in tracker.update([Detection(np.array([100 + 2 * n, 40, 130 + 2 * n + w - 30, 60.0]),
                                           0.9, 2)]):
            ids.add(o.track_id)
            boxes.append((n, o.track_id, *o.xyxy.tolist()))
    return ids, boxes


def test_gate_on_refuses_a_sudden_shape_change_and_gate_off_does_not():
    assert _shape_change(s.OfficialByteTrack(False, 30))[0] == {1}
    assert len(_shape_change(s.OfficialByteTrack(True, 30))[0]) == 2


def test_fresh_and_reset_trackers_repeat_exactly():
    tracker = s.OfficialByteTrack(True, 30)
    first = _shape_change(tracker)[1]
    tracker.reset()
    assert _shape_change(tracker)[1] == first
    assert _shape_change(s.OfficialByteTrack(True, 30))[1] == first


def test_changed_vendored_file_stops(tmp_path, monkeypatch):
    for name in s.PINNED:
        (tmp_path / name).write_bytes((s.SOURCE / name).read_bytes())
    (tmp_path / "matching.py").write_text((tmp_path / "matching.py").read_text() + "\n")
    monkeypatch.setattr(s, "SOURCE", tmp_path)
    with pytest.raises(ValueError, match="differs from ByteTrack"):
        s.patched_sources(False)


def test_reference_totals_are_checked_before_reading():
    sets = {n: {"reference": r, "per_sequence": {"x": {v: {"tp": 0, "fp": 0, "fn": 0}
                                                       for v in ("gate_on", "gate_off")}},
                "id_switches": None} for n, r in s.REFERENCE.items()}
    assert s.summarise(json.loads(json.dumps(sets)))["reading"] == "does not replicate"
    sets["svmot"]["reference"] = 555
    with pytest.raises(ValueError, match="555 reference crossings, not 556"):
        s.summarise(sets)


def test_aspect_free_placeholder_tracks_nothing():
    make = s.factory(25)
    assert make("aspect_free_gate").update([Detection(np.array([0, 0, 9, 9.0]), 0.9, 2)]) == []
    with pytest.raises(ValueError):
        make("other")


def test_plugs_into_the_existing_replay(monkeypatch):
    import experiments.svmot_gate as base

    monkeypatch.setattr(base, "make_tracker", s.factory(30))
    array = np.array([[n, 100 + 5 * n, 40, 130 + 5 * n, 54, 0.9, 2] for n in range(1, 21)],
                     dtype=np.float64)
    boxes = base.replay(array, 20, "gate_off")
    assert {k[1] for k in boxes} == {1} and len(boxes) == 20
    assert base.replay(array, 20, "aspect_free_gate") == {}
