"""Vehicle motion-settings study, Phase 2 confirmation.

Frozen rules: docs/VEHICLE_MOTION_SETTINGS_CONFIRMATION_PROTOCOL.md. The
venue's own gate test runs first; this runner replays gate on, gate off and
the carried-forward candidate on the same saved detections, and stops unless
gate on and gate off reproduce the gate test's saved outputs byte for byte.

  python -m experiments.vehicle_motion_settings_confirm ua-detrac \
      --root <ua-detrac root> --gate-result <gate test json> --output <json>
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

import experiments.ua_detrac_gate as ua
from experiments import svmot_gate as svmot
from experiments.vehicle_motion_settings_dev import _replay_array, label, setting

CANDIDATE = setting("scaled_ratio", ratio_ref=0.3)
CANDIDATE_FILE = Path(__file__).with_name("vehicle_motion_settings.py")
CANDIDATE_FILE_SHA256 = "64ac4c00170cc4cbd234efc4f50c17617691dcb2338168bb6091b2bdcc681c81"
VARIANTS = ("gate_on", "gate_off", "candidate")
HALF = 0.5  # share of gate off's extra correct crossings the candidate must recover
FALSE_ALLOWANCE = 2  # or 10% of gate off's gain, whichever is larger
IDSW_LIMIT = 0.10
MIN_GAIN = 10  # gate off must gain at least this many correct crossings, or inconclusive
PREFER_MARGIN = 0.9  # gate off preferred only with <= 90% of the errors and no more false


def check_candidate_file(path: Path = CANDIDATE_FILE) -> None:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != CANDIDATE_FILE_SHA256:
        raise ValueError(f"candidate code changed since the freeze: {digest}")


def setting_for(variant: str) -> dict:
    return CANDIDATE if variant == "candidate" else setting(variant)


def _pooled(units: dict, variant: str) -> dict:
    out = {k: sum(u["crossings"][variant][k] for u in units.values()) for k in ("tp", "fp", "fn")}
    out["errors"] = out["fp"] + out["fn"]
    out["id_switches"] = sum(u["id_switches"][variant] for u in units.values())
    return out


def predict(units: dict) -> dict:
    """The three frozen prediction checks, against gate on.

    ``units``: {name: {"crossings": {variant: {tp, fp, fn}}, "id_switches": {variant: n}}}.
    """
    p = {v: _pooled(units, v) for v in VARIANTS}
    on, off, cand = p["gate_on"], p["gate_off"], p["candidate"]
    gain = off["tp"] - on["tp"]
    recovered = cand["tp"] - on["tp"]
    result = {"pooled": p, "gate_off_gain": gain, "recovered": recovered,
              "share_recovered": recovered / gain if gain > 0 else None}
    if gain < MIN_GAIN:
        reason = f"gate off gains {gain} correct crossings, fewer than {MIN_GAIN}"
        return result | {"outcome": "inconclusive", "reason": reason}
    checks = {
        "recovers_half": recovered >= HALF * gain,
        "false_within_allowance": cand["fp"] - on["fp"] <= max(FALSE_ALLOWANCE, 0.1 * gain),
        "id_switches_within_limit": cand["id_switches"] <= on["id_switches"] * (1 + IDSW_LIMIT),
    }
    return result | {"checks": checks,
                     "outcome": "confirmed" if all(checks.values()) else "not confirmed"}


def venue_rule(units: dict, variant: str) -> dict:
    """The venue's four conditions for ``variant`` against gate on."""
    on, v = _pooled(units, "gate_on"), _pooled(units, variant)
    gain = v["tp"] - on["tp"]
    diffs = [(u["crossings"][variant]["fp"] + u["crossings"][variant]["fn"])
             - (u["crossings"]["gate_on"]["fp"] + u["crossings"]["gate_on"]["fn"])
             for u in units.values()]
    wins, losses = sum(d < 0 for d in diffs), sum(d > 0 for d in diffs)
    p = ua.sign_test(wins, losses)
    conditions = {
        "missed_fall": v["fn"] < on["fn"],
        "false_within_allowance": v["fp"] - on["fp"] <= max(ua.FALSE_ALLOWANCE, 0.1 * gain),
        "sign_test": p < ua.SIGN_LEVEL,
        "id_switches_within_limit": v["id_switches"] <= on["id_switches"] * (1 + ua.IDSW_LIMIT),
    }
    return {"verdict": "supported" if all(conditions.values()) else "not supported",
            "conditions": conditions,
            "sign_test": {"fewer_errors": wins, "more_errors": losses, "p": p}}


def prefer(units: dict, verdicts: dict) -> str:
    passing = [v for v in ("candidate", "gate_off") if verdicts[v] == "supported"]
    if len(passing) < 2:
        return passing[0] if passing else "gate_on"
    off, cand = _pooled(units, "gate_off"), _pooled(units, "candidate")
    if off["errors"] <= PREFER_MARGIN * cand["errors"] and off["fp"] <= cand["fp"]:
        return "gate_off"
    return "candidate"


def decide(units: dict) -> dict:
    verdicts = {v: venue_rule(units, v) for v in ("candidate", "gate_off")}
    return {"prediction": predict(units), "venue_rule": verdicts,
            "preferred": prefer(units, {v: j["verdict"] for v, j in verdicts.items()})}


# --- UA-DETRAC adapter ------------------------------------------------------

def ua_detrac_sequence(root: Path, seq: str, det_set: str, saved: dict) -> dict:
    """One sequence, every line and counter, with the gate-test hash check."""
    ann = ua.load_annotation(root, seq)
    dets = ua.load_detections(root, det_set, seq)
    frames, width, height = ua.frame_info(root, seq, ann, dets)
    max_px = ua.MAX_PX * width / ua.WIDTH
    lines = {name: ua.line_at(f, width, height) for name, f in ua.LINE_FRACTIONS.items()}
    reference = {name: ua.count(svmot.centres_of(ann["boxes"]), ln, ann["ignored"])
                 for name, ln in lines.items()}
    out = {"lines": {name: {rule: {} for rule in ("cancel", "plain")} for name in lines},
           "id_switches": {}, "output_sha256": {}}
    for variant in VARIANTS:
        boxes = _replay_array(setting_for(variant), dets, frames)
        digest = svmot.digest(boxes)
        if digest != svmot.digest(_replay_array(setting_for(variant), dets, frames)):
            raise ValueError(f"{seq} {variant}: repeatability mismatch")
        if variant != "candidate" and digest != saved["output_sha256"][variant]:
            raise ValueError(f"{seq} {variant}: output differs from the gate test's")
        tracked = {name: ua.count(svmot.centres_of(boxes), ln, ann["ignored"])
                   for name, ln in lines.items()}
        for name in lines:
            for rule in ("cancel", "plain"):
                out["lines"][name][rule][variant] = ua.match(
                    reference[name][rule], tracked[name][rule], max_px)
        out["id_switches"][variant] = svmot.id_switches(ann["boxes"], boxes, frames)
        out["output_sha256"][variant] = digest
    return out


def units_for(seqs: dict, line: str = "main", rule: str = "cancel") -> dict:
    return {s: {"crossings": r["lines"][line][rule], "id_switches": r["id_switches"]}
            for s, r in seqs.items()}


def run_ua_detrac(root: Path, gate_result: Path) -> dict:
    check_candidate_file()
    gate = json.loads(gate_result.read_text())
    if gate.get("protocol") != "docs/UA_DETRAC_TEST_PROTOCOL.md":
        raise ValueError("not a UA-DETRAC gate test result")
    det_set = gate["detection_set"]["chosen"]
    seqs = {}
    for seq in ua.sequences(root):  # one sequence at a time
        if seq not in gate["sequences"]:
            raise ValueError(f"{seq} missing from the gate test result")
        seqs[seq] = ua_detrac_sequence(root, seq, det_set, gate["sequences"][seq])
        print(seq, seqs[seq]["lines"]["main"]["cancel"], seqs[seq]["id_switches"], flush=True)
    if set(seqs) != set(gate["sequences"]):
        raise ValueError("sequence list differs from the gate test result")
    sensitivity = {f"{name}/{rule}": decide(units_for(seqs, name, rule))
                   for name in ua.LINE_FRACTIONS for rule in ("cancel", "plain")
                   if (name, rule) != ("main", "cancel")}
    return {"protocol": "docs/VEHICLE_MOTION_SETTINGS_CONFIRMATION_PROTOCOL.md",
            "venue": "UA-DETRAC", "candidate": label(CANDIDATE),
            "candidate_file_sha256": CANDIDATE_FILE_SHA256, "detection_set": det_set,
            "sequences": seqs, "decision": decide(units_for(seqs)),
            "sensitivity": {k: {"prediction": v["prediction"]["outcome"],
                                "preferred": v["preferred"]} for k, v in sensitivity.items()}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("venue", choices=("ua-detrac",))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--gate-result", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_ua_detrac(args.root, args.gate_result)
    args.output.write_text(json.dumps(result, indent=1))
    print(json.dumps(result["decision"]["prediction"]["outcome"]), result["decision"]["preferred"])


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
