"""The scaled-ratio fix on the extra SVMOT sequences: frozen bars, controls and reading."""
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

import experiments.scaled_ratio_extra_scenes as f
import experiments.svmot_extra_scenes as extra
import experiments.svmot_gate as svmot

W, H, N, SEQ = 200, 100, 60, "seq_02_evening"


def _pooled(detector, variant):
    rows = f.published(detector).values()
    return (*(sum(r["crossings"][variant][k] for r in rows) for k in ("tp", "fp", "fn")),
            sum(r["id_switches"][variant] for r in rows))


def _with_fix(detector, recovered, false=None, switches=None):
    """The published rows plus a made-up fix that recovers crossings where gate off did."""
    seqs = json.loads(json.dumps(f.published(detector)))
    left = recovered
    for row in seqs.values():
        on, off = row["crossings"]["gate_on"], row["crossings"]["gate_off"]
        take = min(left, max(off["tp"] - on["tp"], 0))
        left -= take
        row["crossings"][f.FIX] = {"tp": on["tp"] + take, "fp": 0, "fn": on["fn"] - take}
        row["id_switches"][f.FIX] = 0
    assert left == 0
    on = _pooled(detector, "gate_on")
    first = next(iter(seqs.values()))
    first["crossings"][f.FIX]["fp"] = on[1] if false is None else false
    first["id_switches"][f.FIX] = on[3] if switches is None else switches
    return seqs


def test_only_the_frozen_fix_can_run():
    f.confirm.check_candidate_file()
    assert f.label(f.confirm.setting_for(f.FIX)) == "scaled_ratio ratio_ref=0.3"
    assert f.DECIDES == "yolox_x" and len(extra.SEQUENCES) == 16


def test_published_baselines_are_the_ones_in_the_protocol():
    assert _pooled("yolox_x", "gate_on") == (375, 5, 82, 2220)
    assert _pooled("yolox_x", "gate_off") == (438, 2, 19, 570)
    assert _pooled("yolox_x", "aspect_free_gate") == (424, 3, 33, 781)
    assert _pooled("yolox_nano", "gate_on") == (187, 10, 270, 744)
    assert _pooled("yolox_nano", "gate_off") == (218, 7, 239, 272)
    assert _pooled("yolox_nano", "aspect_free_gate") == (205, 13, 252, 380)


@pytest.mark.parametrize(("detector", "recovered", "false", "switches"),
                         [("yolox_x", 32, 11, 2442), ("yolox_nano", 16, 13, 818)])
def test_the_bars_are_the_ones_in_the_protocol(detector, recovered, false, switches):
    def outcome(*args):
        return f.confirm.predict(_with_fix(detector, *args))["outcome"]

    assert outcome(recovered, false, switches) == "confirmed"
    assert outcome(recovered - 1, false, switches) == "not confirmed"
    assert outcome(recovered, false + 1, switches) == "not confirmed"
    assert outcome(recovered, false, switches + 1) == "not confirmed"


def test_fix_is_preferred_only_near_gate_off():
    supported = {f.FIX: "supported", "gate_off": "supported"}

    def preferred(recovered, false):
        return f.confirm.prefer(_with_fix("yolox_x", recovered, false), supported)

    assert preferred(61, 2) == f.FIX  # 21 missed and 2 false: 23 errors
    assert preferred(60, 2) == "gate_off"  # 24 errors
    assert preferred(40, 1) == f.FIX  # fewer false crossings than gate off


@pytest.mark.parametrize(("recovered", "expected"), [
    (48, "below what was expected"), (49, "as expected"), (55, "as expected"),
    (56, "above what was expected")])
def test_expectation_is_reported_against_the_written_range(recovered, expected):
    assert f.expectation(recovered) == expected


def test_reading_follows_yolox_x_and_flags_disagreement():
    parts = [{"detector": "yolox_x", "sequences": _with_fix("yolox_x", 50, 3, 900)},
             {"detector": "yolox_nano", "sequences": _with_fix("yolox_nano", 10, 9, 400)}]
    result = f.read(parts)
    assert result["outcome"] == "confirmed" and result["detectors_agree"] is False
    assert result["against_expectation"] == "as expected"
    only = result["results"]["yolox_x"]["reported_only"]
    assert only["pooled"][f.FIX] == {"tp": 425, "fp": 3, "fn": 32, "id_switches": 900}
    # the two sequences opened before had nothing to recover
    assert only["without_opened_sequences"]["gate_off_gain"] == 63
    with pytest.raises(ValueError, match="one part from each"):
        f.read(parts[:1])
    with pytest.raises(ValueError, match="one part from each"):
        f.read([parts[0], parts[0]])
    del parts[1]["sequences"][SEQ]
    with pytest.raises(ValueError, match="sequences are missing"):
        f.read(parts)


# --- one made-up sequence on disk ---------------------------------------------------------

@pytest.fixture
def root(tmp_path, monkeypatch):
    seq = tmp_path / "data" / SEQ
    (seq / "gt").mkdir(parents=True)
    (seq / "seqinfo.ini").write_text(
        f"[Sequence]\nseqLength={N}\nimWidth={W}\nimHeight={H}\nframeRate=30\n")
    Image.new("L", (W, H), 255).save(seq / "roi_mask.png")
    boxes = [[n, 3.0 * n, 40.0, 3.0 * n + 20, 52.0] for n in range(1, N + 1)]
    (seq / "gt" / "gt.txt").write_text("".join(
        f"{n},1,{x1},{y1},{x2 - x1},{y2 - y1},1,1,1\n" for n, x1, y1, x2, y2 in boxes))
    cache = tmp_path / f.CACHES["yolox_x"]
    cache.mkdir()
    path = cache / f"{SEQ}-detections.npy"
    np.save(path, np.asarray([[*b, 0.9, 2] for b in boxes]))
    (cache / f"{SEQ}-detections.json").write_text(json.dumps(
        {"detections_sha256": svmot.sha256(path)}))
    pytest.importorskip("trackeval", reason="trackeval not installed")
    saved = svmot.run(tmp_path, cache, (SEQ,))["sequences"]
    monkeypatch.setattr(extra, "SEQUENCES", (SEQ,))
    monkeypatch.setattr(f, "published", lambda detector: saved)
    labels = {SEQ: svmot.sha256(seq / "gt" / "gt.txt")}
    monkeypatch.setattr(f, "label_hashes", lambda: labels)
    return tmp_path


def test_check_never_builds_the_fix(root, monkeypatch):
    built = []
    real = f._replay_array
    monkeypatch.setattr(f, "_replay_array", lambda s, *a: built.append(s["variant"]) or real(s, *a))
    rows = f.replay_all(root, "yolox_x", with_fix=False)
    assert set(built) == set(f.REFERENCES) and f.FIX not in rows[SEQ]["crossings"]


def test_run_adds_the_fix_and_prints_no_counts(root, capsys):
    row = f.replay_all(root, "yolox_x", with_fix=True)[SEQ]
    assert row["crossings"][f.FIX] == {"tp": 1, "fp": 0, "fn": 0}
    assert row["id_switches"][f.FIX] == 0 and len(row["output_sha256"][f.FIX]) == 64
    assert capsys.readouterr().out.strip() == f"{SEQ} matches the published run"


@pytest.mark.parametrize("change", ["output", "count", "detections", "labels"])
def test_any_difference_from_the_published_run_stops_before_the_fix(root, monkeypatch, change):
    saved = f.published("yolox_x")
    if change == "output":
        saved[SEQ]["output_sha256"]["gate_off"] = "0" * 64
    elif change == "count":
        saved[SEQ]["crossings"]["gate_on"]["fn"] += 1
    elif change == "detections":
        path = root / f.CACHES["yolox_x"] / f"{SEQ}-detections.npy"
        np.save(path, np.load(path)[:-1])
    else:
        with (root / "data" / SEQ / "gt" / "gt.txt").open("a") as handle:
            handle.write("60,2,0,0,5,5,1,1,1\n")
    real = f.twice

    def guarded(variant, *args):
        assert variant != f.FIX, "the fix ran although a control had failed"
        return real(variant, *args)

    monkeypatch.setattr(f, "twice", guarded)
    with pytest.raises(ValueError, match="differ"):
        f.replay_all(root, "yolox_x", with_fix=True)


def test_recorded_result_follows_from_its_own_counts():
    result = json.loads(Path("experiments/scaled_ratio_extra_scenes_v1_result.json").read_text())
    again = f.read([{"detector": d, "sequences": s} for d, s in result["sequences"].items()])
    again = json.loads(json.dumps(again))
    for key in ("outcome", "against_expectation", "detectors_agree", "results"):
        assert again[key] == result[key]
    assert result["outcome"] == "confirmed"
    assert result["against_expectation"] == "above what was expected"
    recovered = {d: (r["prediction"]["recovered"], r["prediction"]["gate_off_gain"])
                 for d, r in result["results"].items()}
    assert recovered == {"yolox_x": (56, 63), "yolox_nano": (20, 31)}
    assert {r["preferred"] for r in result["results"].values()} == {"gate_off"}
