"""SVMOT label-boxes check, on made-up data only: inputs, checks and the frozen reading."""
import json

import numpy as np
import pytest

import experiments.svmot_gate as base
import experiments.svmot_label_boxes as s


def test_sequences_and_earlier_gaps_match_the_published_results():
    names = [q for seqs in s.SCENES.values() for q in seqs]
    assert len(names) == len(set(names)) == 25
    assert set(names) == set(base.TEST_SEQUENCES) | set(s.EXTRA_SEQUENCES)
    seqs = {}
    for path in (s.FIRST_RESULT, s.EXTRA_RESULT):
        seqs.update(json.loads(path.read_text())["sequences"])
    total = s.pooled(seqs, names)
    assert total["reference"] == 556
    for c in s.CANDIDATES:
        assert total["gate_on"]["fn"] - total[c]["fn"] == s.EARLIER_GAP[c]


@pytest.mark.parametrize(("gap", "earlier", "expected"), [
    (41, 82, "the loss stays"), (40, 82, "the loss shrinks"), (9, 82, "the loss shrinks"),
    (8, 82, "the loss goes away"), (-8, 82, "the loss goes away"), (-9, 82, "the loss reverses"),
    (34, 68, "the loss stays"), (33, 68, "the loss shrinks"), (8, 68, "the loss shrinks"),
    (7, 68, "the loss goes away"), (-7, 68, "the loss goes away"), (-8, 68, "the loss reverses"),
])
def test_reading_matches_the_protocol_table(gap, earlier, expected):
    assert s.gap_reading(gap, earlier) == expected


def test_input_hides_ids_classes_and_file_order():
    gt = np.array([[2, 1, 50, 5, 10, 10, 1, 6, 0.0], [1, 9, 80, 5, 10, 10, 1, 1, 1.0],
                   [1, 1, 20, 5, 10, 10, 1, 4, 1.0]])
    array = s.label_detections(gt)
    assert array.tolist() == [[1, 20, 5, 30, 15, 1.0, 2], [1, 80, 5, 90, 15, 1.0, 2],
                              [2, 50, 5, 60, 15, 1.0, 2]]
    renamed = gt[::-1].copy()
    renamed[:, 1] = [7, 3, 5]
    assert np.array_equal(s.label_detections(renamed), array)
    s.check_same_boxes(array, base.gt_boxes(gt), len(gt))


def test_changed_dropped_or_duplicate_boxes_stop():
    gt = np.array([[1, 1, 20, 5, 10, 10, 1, 1, 1.0], [1, 2, 80, 5, 10, 10, 1, 1, 1.0]])
    array = s.label_detections(gt)
    moved = array.copy()
    moved[0, 1] += 1
    for bad in (moved, array[:1]):
        with pytest.raises(ValueError, match="differs from the label boxes"):
            s.check_same_boxes(bad, base.gt_boxes(gt), 2)
    twice = np.vstack([gt, gt[:1]])  # one ID twice in a frame
    with pytest.raises(ValueError, match="differs from the label boxes"):
        s.check_same_boxes(s.label_detections(twice), base.gt_boxes(twice), 3)


def _dataset(tmp_path, monkeypatch):
    """25 tiny sequences, each with two vehicles crossing x = 199.5, plus receipts."""
    from PIL import Image

    roots = {"first": tmp_path / "first", "extra": tmp_path / "extra"}
    hashes = {}
    for name, sequences in (("first", base.TEST_SEQUENCES), ("extra", s.EXTRA_SEQUENCES)):
        published = {}
        for seq in sequences:
            folder = roots[name] / "data" / seq
            (folder / "gt").mkdir(parents=True)
            (folder / "seqinfo.ini").write_text(
                "[Sequence]\nname=x\nframeRate=30\nseqLength=40\nimWidth=400\nimHeight=100\n")
            mask = np.zeros((100, 400), dtype=np.uint8)
            mask[40:60, 20:380] = 255
            Image.fromarray(mask).save(folder / "roi_mask.png")
            rows = [f"{n},{v},{100 + 5 * n - 60 * (v - 1)},42,30,14,1,{v},1.0"
                    for n in range(1, 41) for v in (1, 2)]
            (folder / "gt" / "gt.txt").write_text("\n".join(rows))
            hashes[seq] = base.sha256(folder / "gt" / "gt.txt")
            published[seq] = {"line": base.line_from_mask(mask >= 128),
                              "crossings": {"reference": 2}}
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps({"sequences": published}))
        monkeypatch.setattr(s, f"{name.upper()}_RESULT", path)
    (roots["first"] / "download-receipt.json").write_text(json.dumps(
        {"sequences": {q: {"sha256": {"gt/gt.txt": hashes[q]}} for q in base.TEST_SEQUENCES}}))
    labels = tmp_path / "labels.json"
    labels.write_text(json.dumps({"labels_sha256": hashes}))
    monkeypatch.setattr(s, "EXTRA_LABELS", labels)
    monkeypatch.setattr(s, "REFERENCE_TOTALS", {"first": 18, "extra": 32})
    return roots


def test_full_run_on_made_up_data(tmp_path, monkeypatch):
    pytest.importorskip("trackeval", reason="trackeval not installed")
    roots = _dataset(tmp_path, monkeypatch)
    result = s.run(roots["first"], roots["extra"])
    assert result["pooled"]["reference"] == 50
    assert result["pooled"]["gate_off"] == {"tp": 50, "fp": 0, "fn": 0, "id_switches": 0}
    assert result["gap"]["gate_off"] == result["pooled"]["gate_on"]["fn"]
    assert set(result["reported_only"]["per_scene"]) == {f"scene_0{i}" for i in range(1, 7)}
    json.dumps(result)


def test_checks_stop_before_any_tracking(tmp_path, monkeypatch):
    roots = _dataset(tmp_path, monkeypatch)
    monkeypatch.setattr(s, "score", lambda item: pytest.fail("tracked before the checks passed"))
    monkeypatch.setattr(s, "REFERENCE_TOTALS", {"first": 18, "extra": 33})
    with pytest.raises(ValueError, match="32 reference crossings, not 33"):
        s.run(roots["first"], roots["extra"])
    last = roots["extra"] / "data" / s.EXTRA_SEQUENCES[-1] / "gt" / "gt.txt"
    last.write_text(last.read_text() + "\n")
    with pytest.raises(ValueError, match="recorded hash"):
        s.run(roots["first"], roots["extra"])
