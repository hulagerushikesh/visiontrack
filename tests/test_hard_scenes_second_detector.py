"""Second detector on the hard scenes: pinned choices, control, coverage and reading."""
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

import experiments.gram_rtm_gate as gram
import experiments.hard_scenes_second_detector as h
import experiments.svmot_gate as svmot

W, H, N, SEQ = 200, 100, 60, "seq_a"


def test_only_the_detector_changes():
    assert h.MODEL_SHA256 != gram.MODEL_SHA256 and h.INPUT_SIZE == 416
    assert h.CACHE != h.FIRST_CACHE
    assert len(h.SEQUENCES["svmot_test"]) == 9 and len(h.SEQUENCES["svmot_extra"]) == 16
    assert not set(h.SEQUENCES["svmot_test"]) & set(h.SEQUENCES["svmot_extra"])


def test_published_gains_are_the_ones_named_in_the_protocol():
    gains = {}
    for name, path in h.PUBLISHED.items():
        rows = json.loads(path.read_text())["sequences"].values()
        gains[name] = sum(r["crossings"]["gate_on"]["fn"] - r["crossings"]["gate_off"]["fn"]
                          for r in rows)
    gains["urban1"] = h.URBAN1_PUBLISHED["gate_on"]["fn"] - h.URBAN1_PUBLISHED["gate_off"]["fn"]
    assert gains == {"svmot_test": 19, "svmot_extra": 63, "urban1": 57}
    assert sum(gains.values()) == 139  # so "at least half" means 70 or more


@pytest.mark.parametrize(("verdicts", "gain", "expected"), [
    (("supported", "supported", "supported"), 70, "holds"),
    (("supported", "supported", "supported"), 69, "holds, but smaller or uneven"),
    (("supported", "no harm", "supported"), 139, "holds, but smaller or uneven"),
    (("no harm", "no harm", "no harm"), 139, "does not hold"),
    (("supported", "supported", "harmful"), 139, "does not hold"),
])
def test_reading_covers_every_outcome(verdicts, gain, expected):
    assert h.reading(dict(zip(h.FOLDERS, verdicts, strict=True)), gain, 139) == expected


def test_covered_needs_half_of_the_frames_near_the_crossing():
    box = [0.0, 0.0, 10.0, 10.0]
    labels = {(n, 1): box for n in range(1, 101)}
    event = {"frame": 50, "id": 1}  # 31 labelled frames, 35 to 65
    hit, miss = np.array([box]), np.array([[50.0, 50.0, 60.0, 60.0]])
    assert h.covered(event, labels, {n: hit for n in range(35, 51)})  # 16 of 31
    assert not h.covered(event, labels, {n: hit for n in range(35, 50)})  # 15 of 31
    assert not h.covered(event, labels, {n: miss for n in range(1, 101)})
    assert not h.covered(event, labels, {n: hit for n in range(1, 35)})  # too early to help


# --- a made-up sequence on disk -----------------------------------------------------------

def _boxes(n):
    """Vehicle 1 crosses the middle of the road at the top; vehicle 2 at the bottom."""
    return [(1, [3.0 * n, 20.0, 3.0 * n + 20, 32.0]), (2, [3.0 * n, 60.0, 3.0 * n + 20, 72.0])]


def _save(root, cache, ids, model):
    folder = root / cache
    folder.mkdir(exist_ok=True)
    rows = [[n, *b, 0.9, 2] for n in range(1, N + 1) for i, b in _boxes(n) if i in ids]
    path = folder / f"{SEQ}-detections.npy"
    np.save(path, np.asarray(rows, dtype=np.float64))
    (folder / f"{SEQ}-detections.json").write_text(json.dumps(
        {"status": "complete", "model_sha256": model, "detections_sha256": h.sha256(path)}))


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / h.FOLDERS["svmot_test"]
    seq = root / "data" / SEQ
    (seq / "gt").mkdir(parents=True)
    (seq / "seqinfo.ini").write_text(
        f"[Sequence]\nseqLength={N}\nimWidth={W}\nimHeight={H}\nframeRate=30\n")
    Image.new("L", (W, H), 255).save(seq / "roi_mask.png")
    (seq / "gt" / "gt.txt").write_text("".join(
        f"{n},{i},{b[0]},{b[1]},{b[2] - b[0]},{b[3] - b[1]},1,1,1\n"
        for n in range(1, N + 1) for i, b in _boxes(n)))
    _save(root, h.FIRST_CACHE, {1, 2}, gram.MODEL_SHA256)
    _save(root, h.CACHE, {1}, h.MODEL_SHA256)  # the small detector never sees vehicle 2
    monkeypatch.setitem(h.SEQUENCES, "svmot_test", (SEQ,))
    return tmp_path


def _publish(data, monkeypatch, missed=0):
    rows = h.tally(data / h.FOLDERS["svmot_test"],
                   data / h.FOLDERS["svmot_test"] / h.FIRST_CACHE, "svmot_test")
    counts = {v: {**{k: rows[SEQ][v][k] for k in ("tp", "fp")}, "fn": missed}
              for v in h.VARIANTS}
    path = data / "published.json"
    path.write_text(json.dumps({"sequences": {SEQ: {
        "crossings": counts, "output_sha256": rows[SEQ]["output_sha256"]}}}))
    monkeypatch.setitem(h.PUBLISHED, "svmot_test", path)
    return rows


def test_misses_are_split_by_what_the_detector_covered(data):
    root = data / h.FOLDERS["svmot_test"]
    row = h.tally(root, root / h.CACHE, "svmot_test", h.MODEL_SHA256)[SEQ]
    assert row["reference"] == 2 and row["covered"] == 1
    for variant in h.VARIANTS:  # the missed vehicle is the one that was never detected
        assert row[variant] == {"tp": 1, "fp": 0, "fn": 1, "fn_covered": 0}


def test_control_must_match_the_published_result(data, monkeypatch):
    rows = _publish(data, monkeypatch)
    h.control(rows, "svmot_test")
    _publish(data, monkeypatch, missed=1)
    with pytest.raises(ValueError, match="control failed"):
        h.control(rows, "svmot_test")


def test_yolox_x_detections_are_refused_as_nano(data):
    root = data / h.FOLDERS["svmot_test"]
    with pytest.raises(ValueError, match="not from the nano model"):
        h.tally(root, root / h.FIRST_CACHE, "svmot_test", h.MODEL_SHA256)


def test_full_run_and_reading_on_made_up_data(data, monkeypatch):
    pytest.importorskip("trackeval", reason="trackeval not installed")
    _publish(data, monkeypatch)
    result = h.run(data, "svmot_test")
    assert result["pooled"]["nano"]["gate_on"]["fn"] == 1
    assert result["pooled"]["yolox_x"]["gate_on"]["fn"] == 0
    assert result["verdicts"]["gate_off"] == "inconclusive"  # two crossings only
    parts = [{**result, "set": n} for n in h.FOLDERS]
    whole = h.read(parts)
    assert whole["pooled"]["nano"]["reference"] == 6
    assert whole["gain_gate_off"]["nano"]["pooled"] == 0
    assert whole["reading"] == "does not hold"
    with pytest.raises(ValueError, match="all three"):
        h.read(parts[:2])
    json.dumps(whole)


class _Fake:
    def detect(self, img):
        n = int(img)
        return [SimpleNamespace(xyxy=np.array([n, 0.0, n + 1, 1.0]), score=0.5, class_id=2)]


def test_detection_writes_nano_receipts_to_its_own_folder(data, monkeypatch):
    root = data / h.FOLDERS["svmot_test"]
    before = (root / h.FIRST_CACHE / f"{SEQ}-detections.npy").read_bytes()
    for path in (root / h.CACHE).iterdir():
        path.unlink()
    (root / "download-receipt.json").write_text(json.dumps(
        {"sequences": {SEQ: {"sha256": {"img/0001.jpg": "x"}}}}))
    monkeypatch.setattr(svmot, "frames_from_folder", lambda root, seq, idx: ((n, n) for n in idx))
    out = h.detect(data, None, "svmot_test", det=_Fake())
    assert out["status"] == "complete"
    receipt = json.loads((root / h.CACHE / f"{SEQ}-detections.json").read_text())
    assert receipt["model_sha256"] == h.MODEL_SHA256 and receipt["input_size"] == 416
    assert (root / h.FIRST_CACHE / f"{SEQ}-detections.npy").read_bytes() == before


def test_check_finds_a_changed_image(data):
    root = data / h.FOLDERS["svmot_test"]
    folder = root / "data" / SEQ / "img"
    folder.mkdir()
    digests = {}
    for n in range(1, N + 1):
        (folder / f"{n:04d}.jpg").write_bytes(bytes([n]))
        digests[f"img/{n:04d}.jpg"] = h.sha256(folder / f"{n:04d}.jpg")
    (root / "download-receipt.json").write_text(json.dumps(
        {"sequences": {SEQ: {"sha256": digests}}}))
    assert h.check(data, "svmot_test") == {"set": "svmot_test", "images": N, "wrong": [],
                                           "passed": True}
    (folder / "0007.jpg").write_bytes(b"changed")
    assert h.check(data, "svmot_test")["wrong"] == [f"{SEQ}/img/0007.jpg"]


def test_recorded_result_follows_from_its_own_counts():
    path = Path("experiments/hard_scenes_second_detector_v1_result.json")
    result = json.loads(path.read_text())
    again = h.read(list(result["sets"].values()))
    assert again == result
    assert result["reading"] == "holds"
    assert set(result["verdicts"]["gate_off"].values()) == {"supported"}
    assert result["gain_gate_off"]["nano"] == {
        "svmot_test": 14, "svmot_extra": 31, "urban1": 63, "pooled": 108}
    assert result["gain_gate_off"]["yolox_x"]["pooled"] == 139
