"""Gate width study: fixed limits, frozen bars, controls and reading."""
import json

import numpy as np
import pytest
from PIL import Image

import experiments.gate_width as g
import experiments.svmot_gate as svmot
from visiontrack.core.kalman import chi2_gating_threshold
from visiontrack.detection.base import Detection
from visiontrack.tracking.tracker import ByteTracker

W, H, N, SEQ = 200, 100, 60, "seq_02_evening"


def _published() -> dict:
    """{set: {unit: {limit: counts}}} from the finished results."""
    part_a = json.loads((g.HERE / "count_reliability_part_a_v1_result.json").read_text())
    out = {"roundabouthd": {c: part_a["results"][f"roundabouthd/{c}"] for c in g.RHD_CAMERAS}}
    for name, file in (("svmot_test", "svmot_gate_v1_result.json"),
                       ("svmot_extra", "svmot_extra_scenes_v1_result.json")):
        rows = json.loads((g.HERE / file).read_text())["sequences"]
        out[name] = {s: {v: r["crossings"][v] | {"id_switches": r["id_switches"][v]}
                         for v in g.PUBLISHED_AS.values()} for s, r in rows.items()}
    return out


def _parts(recovered: dict, false: dict | None = None) -> list[dict]:
    """Published rows at both ends, and made-up new limits recovering ``recovered`` in all."""
    left, extra_false, parts = dict(recovered), dict(false or {}), []
    for name, rows in _published().items():
        units = {}
        for unit, row in rows.items():
            on, off = row["gate_on"], row["gate_off"]
            limits = {}
            for limit in g.LIMITS:
                if limit in g.PUBLISHED_AS:
                    counts = row[g.PUBLISHED_AS[limit]]
                    counts = {k: counts[k] for k in g.COUNTS}
                else:
                    room = 0 if unit == g.DEVELOPMENT else max(off["tp"] - on["tp"], 0)
                    take = min(left[limit], room)
                    left[limit] -= take
                    fp = 0 if unit == g.DEVELOPMENT else extra_false.pop(limit, 0)
                    counts = {"tp": on["tp"] + take, "fp": fp, "fn": on["fn"] - take}
                limits[limit] = counts | {"judged": 100, "refused": 1, "output_sha256": "0" * 64,
                                          "id_switches": None if name == "roundabouthd" else 5}
            units[unit] = {"reference": on["tp"] + on["fn"], "limits": limits}
        parts.append({"set": name, "units": units})
    assert not any(left.values())
    return parts


def _read(at_13=0, at_18=0, at_50=0, **false):
    return g.read(_parts({"13.28": at_13, "18.47": at_18, "50": at_50}, false.get("false")))


def test_only_the_planned_limits_exist():
    assert g.LIMITS == ("9.4877", "13.28", "18.47", "50", "no gate")
    assert float(g.TODAY) == chi2_gating_threshold(dof=4) == g.make(g.TODAY)._gate
    assert [g.make(limit)._gate for limit in g.NEW] == [13.28, 18.47, 50.0]
    with pytest.raises(KeyError):
        g.make("30")


def test_only_the_limit_changes():
    default = ByteTracker()
    for limit in (g.TODAY, *g.NEW):
        tracker = g.make(limit)
        assert tracker.cfg == default.cfg and type(tracker.kf) is type(default.kf)
    assert g.make(g.NO_GATE).cfg.use_mahalanobis_gating is False


def test_published_ends_are_the_ones_in_the_protocol():
    pooled = _read()["pooled"]

    def row(name, limit):
        return tuple(pooled[name]["limits"][limit][k] for k in g.COUNTS)

    assert (pooled["all"]["reference"], pooled["all"]["gain"]) == (801, 129)
    assert row("all", g.TODAY) == (627, 10, 174) and row("all", g.NO_GATE) == (756, 10, 45)
    assert {n: (pooled[n]["reference"], pooled[n]["gain"]) for n in g.SETS} == {
        "roundabouthd": (245, 47), "svmot_test": (99, 19), "svmot_extra": (457, 63)}
    apart = _read()["development_only"][g.DEVELOPMENT]
    assert (apart["reference"], apart["gain"]) == (116, 60)


@pytest.mark.parametrize(("recovered", "reading"), [
    (117, "only the limit"), (116, "both"), (65, "both"), (64, "the gate itself")])
def test_main_reading_uses_the_widest_limit(recovered, reading):
    assert _read(at_50=recovered)["reading"]["main"] == reading


def test_textbook_limit_needs_half():
    assert _read(at_18=65)["reading"]["textbook_limit_recovers_half"] is True
    assert _read(at_18=64)["reading"]["textbook_limit_recovers_half"] is False


def test_beating_no_gate_needs_ten_percent_fewer_errors_and_no_more_false():
    # no gate makes 55 errors, 10 of them false, so the bar is 49 errors
    def beats(recovered, false):
        parts = _parts({"13.28": 0, "18.47": 0, "50": recovered}, {"50": false})
        return g.judge(g.pool([r for p in parts for u, r in p["units"].items()
                               if u != g.DEVELOPMENT]))["beats_no_gate"]

    assert beats(129, 4) == ["50"]  # 45 missed and 4 false
    assert beats(129, 5) == []
    assert beats(125, 0) == ["50"] and beats(124, 0) == []


def test_reading_reports_expectation_agreement_and_order():
    result = _read(at_13=40, at_18=60, at_50=100)
    assert result["against_expectation"] == dict.fromkeys(g.EXPECTED, "as expected")
    assert _read(at_13=20, at_18=60, at_50=120)["against_expectation"] == {
        "13.28": "below", "18.47": "as expected", "50": "above"}
    assert result["reading"]["missed_never_rises"] is True
    assert _read(at_13=60, at_18=40, at_50=100)["reading"]["missed_never_rises"] is False
    # the made-up crossings fill RoundaboutHD first, so the three sets differ
    assert result["sets_agree"] is False
    assert _read(at_50=129)["sets_agree"] is True


def test_reading_needs_every_set_unit_and_limit():
    parts = _parts(dict.fromkeys(g.NEW, 0))
    with pytest.raises(ValueError, match="one part from each"):
        g.read(parts[:2])
    with pytest.raises(ValueError, match="one part from each"):
        g.read([parts[0], parts[0], parts[1]])
    del parts[1]["units"]["seq_22_morning"]["limits"]["50"]
    with pytest.raises(ValueError, match="a limit is missing"):
        g.read(parts)
    del parts[1]["units"]["seq_22_morning"]
    with pytest.raises(ValueError, match="sequences are missing"):
        g.read(parts)


# --- the limit on made-up frames ------------------------------------------------------------

def _frames(ratio_jump: float) -> list[list[Detection]]:
    """One settled box whose width-to-height ratio jumps once and stays there."""
    out = []
    for n in range(40):
        half = 50.0 * (1.5 + (ratio_jump if n >= 30 else 0.0))
        out.append([Detection(np.array([500 - half, 400.0, 500 + half, 500.0]), 0.9, 2)])
    return out


@pytest.mark.parametrize(("jump", "refusing"), [
    (0.25, []), (0.35, ["9.4877"]), (0.42, ["9.4877", "13.28"]),
    (0.60, ["9.4877", "13.28", "18.47"]), (0.85, ["9.4877", "13.28", "18.47", "50"])])
def test_each_limit_allows_the_shape_change_the_protocol_states(jump, refusing):
    frames = _frames(jump)
    got = {limit: g.replay(limit, frames)[1] for limit in g.LIMITS}
    assert [limit for limit in g.LIMITS if got[limit].refused] == refusing
    assert got[g.NO_GATE].judged == 0 and got[g.TODAY].judged > 0


def test_counting_refusals_does_not_change_the_output():
    frames = _frames(0.5)
    tracker, plain = g.make(g.TODAY), {}
    for n, detections in enumerate(frames, 1):
        for o in tracker.update(detections):
            plain[(n, int(o.track_id))] = [float(v) for v in o.xyxy.tolist()]
    assert g.replay(g.TODAY, frames)[0] == plain


# --- one made-up sequence on disk -----------------------------------------------------------

@pytest.fixture
def disk(tmp_path, monkeypatch):
    seq = tmp_path / "data" / SEQ
    (seq / "gt").mkdir(parents=True)
    (seq / "seqinfo.ini").write_text(
        f"[Sequence]\nseqLength={N}\nimWidth={W}\nimHeight={H}\nframeRate=30\n")
    Image.new("L", (W, H), 255).save(seq / "roi_mask.png")
    boxes = [[n, 3.0 * n, 40.0, 3.0 * n + 20, 52.0] for n in range(1, N + 1)]
    (seq / "gt" / "gt.txt").write_text("".join(
        f"{n},1,{x1},{y1},{x2 - x1},{y2 - y1},1,1,1\n" for n, x1, y1, x2, y2 in boxes))
    cache = tmp_path / "gate-cache"
    cache.mkdir()
    path = cache / f"{SEQ}-detections.npy"
    np.save(path, np.asarray([[*b, 0.9, 2] for b in boxes]))
    (cache / f"{SEQ}-detections.json").write_text(json.dumps(
        {"detections_sha256": svmot.sha256(path)}))
    pytest.importorskip("trackeval", reason="trackeval not installed")
    saved = {"sequences": svmot.run(tmp_path, cache, (SEQ,))["sequences"]}
    (tmp_path / "svmot_extra_scenes_v1_result.json").write_text(json.dumps(saved))
    monkeypatch.setattr(g, "HERE", tmp_path)
    monkeypatch.setattr(g.extra, "SEQUENCES", (SEQ,))
    return tmp_path


def test_check_never_builds_a_new_limit(disk, monkeypatch):
    built, real = [], g.make
    monkeypatch.setattr(g, "make", lambda limit: built.append(limit) or real(limit))
    rows = g.replay_set("svmot_extra", disk, new_limits=False)
    assert set(built) == {g.TODAY, g.NO_GATE} == set(rows[SEQ]["limits"])


def test_run_adds_the_new_limits_and_prints_no_counts(disk, capsys):
    row = g.replay_set("svmot_extra", disk, new_limits=True)[SEQ]
    assert tuple(row["limits"]) == g.LIMITS
    for limit in g.LIMITS:
        assert [row["limits"][limit][k] for k in g.COUNTS] == [1, 0, 0]
        assert row["limits"][limit]["id_switches"] == 0
    assert capsys.readouterr().out.strip() == f"{SEQ} matches the published run"


@pytest.mark.parametrize("change", ["output", "count", "switches", "detections"])
def test_any_difference_from_the_published_run_stops_before_a_new_limit(disk, monkeypatch, change):
    result = disk / "svmot_extra_scenes_v1_result.json"
    saved = json.loads(result.read_text())
    row = saved["sequences"][SEQ]
    if change == "output":
        row["output_sha256"]["gate_off"] = "0" * 64
    elif change == "count":
        row["crossings"]["gate_on"]["fn"] += 1
    elif change == "switches":
        row["id_switches"]["gate_off"] += 1
    else:
        path = disk / "gate-cache" / f"{SEQ}-detections.npy"
        np.save(path, np.load(path)[:-1])
    result.write_text(json.dumps(saved))
    real = g.make

    def guarded(limit):
        assert limit not in g.NEW, "a new limit ran although a control had failed"
        return real(limit)

    monkeypatch.setattr(g, "make", guarded)
    with pytest.raises(ValueError, match="differ"):
        g.replay_set("svmot_extra", disk, new_limits=True)


def test_recorded_result_follows_from_its_own_counts():
    result = json.loads((g.HERE / "gate_width_v1_result.json").read_text())
    again = g.read([{"set": name, "units": rows} for name, rows in result["units"].items()])
    assert json.loads(json.dumps(again)) == result
    assert result["reading"] == {"main": "both", "textbook_limit_recovers_half": True,
                                 "beats_no_gate": [], "missed_never_rises": True}
    limits = result["pooled"]["all"]["limits"]
    assert [limits[limit]["recovered"] for limit in g.LIMITS] == [0, 32, 71, 114, 129]
    assert [limits[limit]["errors"] for limit in g.LIMITS] == [184, 154, 114, 70, 55]
    assert {name: r["main"] for name, r in result["readings_by_set"].items()} == {
        "roundabouthd": "only the limit", "svmot_test": "both", "svmot_extra": "both"}


def test_recorded_ends_are_the_published_runs():
    units = json.loads((g.HERE / "gate_width_v1_result.json").read_text())["units"]
    for name, rows in _published().items():
        for unit, saved in rows.items():
            for limit, variant in g.PUBLISHED_AS.items():
                row = units[name][unit]["limits"][limit]
                assert {k: row[k] for k in g.COUNTS} == {k: saved[variant][k] for k in g.COUNTS}
