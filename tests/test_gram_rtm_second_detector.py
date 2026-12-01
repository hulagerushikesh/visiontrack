"""GRAM-RTM second-detector check: pinned choices, reading and receipt."""
import json
from types import SimpleNamespace

import numpy as np

import experiments.gram_rtm_gate as base
import experiments.gram_rtm_second_detector as s


def test_frozen_choices_differ_only_in_the_detector():
    assert s.MODEL_SHA256 != base.MODEL_SHA256 and s.INPUT_SIZE == 416
    assert s.CACHE != "gate-cache"
    first = json.loads(s.FIRST_RESULT.read_text())
    assert first["verdicts"] == {"aspect_free_gate": "no harm", "gate_off": "supported"}


def test_reading_needs_gate_off_supported_again():
    assert s.replicates({"gate_off": "supported", "aspect_free_gate": "no harm"}) == {
        "gate_off_replicates": True, "aspect_free_gate_still_safe": True}
    assert not s.replicates({"gate_off": "no harm",
                             "aspect_free_gate": "harmful"})["gate_off_replicates"]
    assert not s.replicates({"gate_off": "no harm",
                             "aspect_free_gate": "harmful"})["aspect_free_gate_still_safe"]


class _Fake:
    def detect(self, img):
        n = int(img)
        return [SimpleNamespace(xyxy=np.array([n, 0.0, n + 1, 1.0]), score=0.5, class_id=2)]


def test_receipt_records_the_nano_model(tmp_path, monkeypatch):
    monkeypatch.setitem(base.SEQUENCES, "M-30", (12, 800, 480))
    monkeypatch.setattr(base, "frames_from_zip", lambda root, seq, idx: ((n, n) for n in idx))
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "M-30.zip").write_bytes(b"zip")
    receipt = s.detect(tmp_path, tmp_path / "unused.onnx", "M-30", None, det=_Fake())
    assert receipt["status"] == "complete" and receipt["detections"] == 12
    saved = json.loads((tmp_path / s.CACHE / "M-30-detections.json").read_text())
    assert saved["model_sha256"] == s.MODEL_SHA256 and saved["input_size"] == 416
    assert not (tmp_path / "gate-cache").exists()
