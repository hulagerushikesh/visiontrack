"""Phase 2 confirmation rules, checked on made-up counts and a made-up UA-DETRAC file."""
import json

import pytest

import experiments.ua_detrac_gate as ua
import experiments.vehicle_motion_settings_confirm as c

XML = """<?xml version="1.0" encoding="utf-8"?>
<sequence name="MVI_1">
  <ignored_region>
    <box left="0" top="0" width="100" height="540"/>
  </ignored_region>
  <frame density="1" num="1"><target_list>
    <target id="7"><box left="400" top="250" width="40" height="10"/></target>
  </target_list></frame>
  <frame density="1" num="2"><target_list>
    <target id="7"><box left="400" top="270" width="40" height="10"/></target>
  </target_list></frame>
</sequence>
"""


def _unit(on, off, cand, idsw=(10, 5, 6)):
    """Each of on/off/cand is (tp, fp, fn)."""
    return {"crossings": {v: dict(zip(("tp", "fp", "fn"), t, strict=True))
                          for v, t in zip(c.VARIANTS, (on, off, cand), strict=True)},
            "id_switches": dict(zip(c.VARIANTS, idsw, strict=True))}


def _units(n=10, cand=(8, 1, 2), off=(10, 1, 0)):
    return {f"s{i}": _unit((5, 1, 5), off, cand) for i in range(n)}


def test_candidate_is_the_frozen_setting_and_file():
    assert c.label(c.CANDIDATE) == "scaled_ratio ratio_ref=0.3"
    c.check_candidate_file()


def test_changed_candidate_file_stops_the_run(tmp_path):
    changed = tmp_path / "vehicle_motion_settings.py"
    changed.write_bytes(c.CANDIDATE_FILE.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="changed since the freeze"):
        c.check_candidate_file(changed)


def test_prediction_confirmed_when_half_recovered():
    p = c.predict(_units())  # gate off gains 50, candidate recovers 30
    assert p["gate_off_gain"] == 50 and p["recovered"] == 30
    assert p["outcome"] == "confirmed"


def test_prediction_fails_below_half_or_on_false_crossings():
    below = c.predict(_units(cand=(7, 1, 3)))  # recovers 20 of 50
    assert below["recovered"] == 20 and below["checks"]["recovers_half"] is False
    assert below["outcome"] == "not confirmed"
    exactly_half = c.predict(_units(n=2, cand=(8, 1, 2), off=(11, 1, 0)))  # 6 of 12
    assert exactly_half["checks"]["recovers_half"] is True
    noisy = c.predict(_units(cand=(8, 2, 2)))  # +10 false against an allowance of 5
    assert noisy["checks"]["false_within_allowance"] is False
    assert noisy["outcome"] == "not confirmed"


def test_prediction_id_switch_limit():
    units = {f"s{i}": _unit((5, 1, 5), (10, 1, 0), (8, 1, 2), idsw=(10, 5, 12))
             for i in range(10)}
    p = c.predict(units)
    assert p["checks"]["id_switches_within_limit"] is False
    assert p["outcome"] == "not confirmed"


def test_too_little_gain_is_inconclusive():
    p = c.predict(_units(n=2, off=(9, 1, 1)))  # gate off gains 8 < 10
    assert p["outcome"] == "inconclusive"


def test_preference_follows_the_existing_rule():
    units = _units()  # candidate 30 errors, gate off 10 errors, same false crossings
    d = c.decide(units)
    assert d["venue_rule"]["candidate"]["verdict"] == "supported"
    assert d["venue_rule"]["gate_off"]["verdict"] == "supported"
    assert d["preferred"] == "gate_off"
    more_false = _units(off=(10, 2, 0))  # gate off fewer errors but more false crossings
    assert c.decide(more_false)["preferred"] == "candidate"


def _dataset(tmp_path):
    (tmp_path / "annotations").mkdir()
    (tmp_path / "annotations" / "MVI_1.xml").write_text(XML)
    folder = tmp_path / "detections" / "R-CNN"
    folder.mkdir(parents=True)
    (folder / "MVI_1_Det_R-CNN.txt").write_text("1,1,400,250,40,10,0.9\n2,1,400,270,40,10,0.9\n")
    return tmp_path


def test_ua_detrac_adapter_checks_the_gate_test_outputs(tmp_path):
    pytest.importorskip("trackeval", reason="trackeval not installed")
    root = _dataset(tmp_path)
    saved = ua.run_sequence(root, "MVI_1", "R-CNN")
    gate = {"protocol": "docs/UA_DETRAC_TEST_PROTOCOL.md",
            "detection_set": {"chosen": "R-CNN"}, "sequences": {"MVI_1": saved}}
    path = tmp_path / "gate.json"
    path.write_text(json.dumps(gate))
    result = c.run_ua_detrac(root, path)
    seq = result["sequences"]["MVI_1"]
    for v in ("gate_on", "gate_off"):
        assert seq["output_sha256"][v] == saved["output_sha256"][v]
    assert set(seq["lines"]) == set(ua.LINE_FRACTIONS)
    assert result["decision"]["prediction"]["outcome"] == "inconclusive"

    gate["sequences"]["MVI_1"]["output_sha256"]["gate_off"] = "0" * 64
    path.write_text(json.dumps(gate))
    with pytest.raises(ValueError, match="differs from the gate test"):
        c.run_ua_detrac(root, path)
