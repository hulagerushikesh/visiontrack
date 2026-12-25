"""Slow-video gate study: the two widened gates, controls, frozen bars and reading."""
import json
from copy import deepcopy

import numpy as np
import pytest

import experiments.frame_rate as s6
import experiments.slow_video_gate as g
from visiontrack.core.kalman import KalmanBoxTracker
from visiontrack.detection.base import Detection
from visiontrack.tracking.config import TrackerConfig

KNOWN = json.loads(g.S6_RESULT.read_text())


def _box(x: float, height: float = 100.0, ratio: float = 1.5) -> list[float]:
    return [x, 0.0, x + ratio * height, height]


def _frames(step: float, n: int = 30) -> list[list[Detection]]:
    return [[Detection(np.array(_box(step * k)), 0.9, 2)] for k in range(n)]


# --- the widened gates ----------------------------------------------------------------------

@pytest.mark.parametrize("steps", [1, 2, 3])
def test_the_timed_filter_is_the_usual_filter_with_frames_missing(steps):
    usual, timed = KalmanBoxTracker(), g.TimedKalman(steps)
    state = other = usual.initiate(np.array([100.0, 50.0, 1.5, 80.0]))
    for k in range(1, 5):
        for _ in range(steps):
            state = usual.predict(*state)
        other = timed.predict(*other)
        assert all(np.array_equal(a, b) for a, b in zip(state, other, strict=True))
        seen = np.array([100.0 + 9 * k * steps, 50.0, 1.5, 80.0])
        state, other = usual.update(*state, seen), timed.update(*other, seen)


def test_only_the_clock_or_the_limit_changes():
    default = g.ByteTracker()
    for stride in (1, 2, 3):
        timed, off, free, wide = (g.make(run, stride) for run in g.NEW)
        assert [t._gate for t in (timed, free, wide)] == [9.4877, 7.8147, 9.4877 * stride ** 2]
        assert type(wide.kf) is KalmanBoxTracker
        assert type(timed.kf) is type(off.kf) is g.TimedKalman
        assert {t.kf.steps for t in (timed, off, free)} == {stride}
        assert timed.cfg == free.cfg == wide.cfg == default.cfg
        assert off.cfg == TrackerConfig(use_mahalanobis_gating=False)
        for t in (timed, off, free, wide):
            assert t.kf._std_weight_position == default.kf._std_weight_position
            assert t.kf._std_weight_velocity == default.kf._std_weight_velocity
    with pytest.raises(ValueError, match="unknown run"):
        g.make("gate_on", 2)


def test_aspect_free_timed_gate_ignores_shape():
    kf = g.TimedAspectFreeKalman(3)
    mean, cov = kf.predict(*kf.initiate(np.array([0.0, 0.0, 1.5, 100.0])))
    far = kf.gating_distance_batch(mean[None], cov[None], np.array([[0.0, 0.0, 9.0, 100.0]]))
    assert far[0, 0] == 0


@pytest.mark.parametrize("step", [5.0, 30.0, 60.0])
def test_at_full_rate_every_new_run_is_its_published_twin(step):
    for run, twin in g.SAME_AT_FULL_RATE.items():
        assert g.replay(run, _frames(step), 1)[0] == s6.replay(twin, _frames(step), 1)[0]


def test_widening_rescues_a_vehicle_the_usual_gate_loses():
    frames = _frames(60.0)  # 0.6 box heights between kept frames
    assert not g.replay(s6.ON, frames, 3)[0]
    for run in g.NEW:
        boxes, refusals = g.replay(run, frames, 3)
        assert boxes and not refusals.new.refused
    assert not g.replay(g.TIMED_ON, frames, 2)[0]  # 0.56 is the limit at 15 frames a second
    assert g.replay(g.WIDE, frames, 2)[0]


@pytest.mark.parametrize(("run", "speeds"), [
    (s6.ON, [69, 34, 23]), (g.TIMED_ON, [69, 45, 39]), (g.WIDE, [69, 69, 69])])
def test_speeds_in_the_protocol(run, speeds):
    found = []
    for rate in (30, 15, 10):
        n = s6.STRIDE[rate]
        kf = KalmanBoxTracker() if run in (s6.ON, g.WIDE) else g.TimedKalman(n)
        cov = kf.project(*kf.predict(*kf.initiate(np.array([75.0, 50.0, 1.5, 100.0]))))[1]
        limit = 9.4877 * (n ** 2 if run == g.WIDE else 1)
        found.append(round(np.sqrt(limit * cov[0, 0]) / 100 * 1.5 * rate * 3.6))
    assert found == speeds


@pytest.mark.parametrize(("run", "stride", "last"), [
    (s6.ON, 3, 0.42), (g.TIMED_ON, 2, 0.56), (g.TIMED_ON, 3, 0.72)])
def test_what_a_new_track_accepts(run, stride, last):
    assert g.new_track(_box(0), _box(100 * last), stride, run) == "accepted"
    assert g.new_track(_box(0), _box(100 * last + 1), stride, run) == "only the gate refuses"
    assert g.new_track(_box(0), _box(82), stride, run) == "overlap refuses"


def test_recorded_label_counts():
    rows = json.loads((g.S6_RESULT.parent / "slow_video_gate_v1_labels.json").read_text())[
        "new_track_at_the_line"]
    s6_rows = json.loads((g.S6_RESULT.parent / "frame_rate_v1_labels.json").read_text())[
        "new_track_at_the_line"]
    assert [[rows[str(r)][run]["only the gate refuses"] for r in g.RATES]
            for run in (s6.ON, g.TIMED_ON, g.WIDE)] == [[74, 276], [40, 72], [3, 2]]
    for rate in g.RATES:
        assert rows[str(rate)][s6.ON] == s6_rows[str(rate)]
        assert all(sum(row.values()) == 556 for row in rows[str(rate)].values())


# --- controls -------------------------------------------------------------------------------

@pytest.fixture
def unit():
    """A made-up road: one car, 20 pixels a frame, over the line at frame 20."""
    n = 40
    truth = {(k, 1): _box(20.0 * k) for k in range(1, n + 1)}
    return {"name": "made_up", "count": n, "max_px": 50.0, "mask": np.ones((100, 1100), bool),
            "line": ((475.0, 0.0), (475.0, 100.0)), "truth": truth,
            "frames": [[Detection(np.array(truth[(k, 1)]), 0.9, 2)] for k in range(1, n + 1)]}


@pytest.fixture
def known(unit):
    pytest.importorskip("trackeval", reason="trackeval not installed")
    return {str(rate): s6.at_rate(unit, rate, s6.CONTROL) for rate in (30, 15, 10)}


def test_controls_pass_and_never_run_a_widened_gate_at_a_lower_rate(unit, known, monkeypatch):
    seen, real = set(), g.replay
    monkeypatch.setattr(g, "replay", lambda run, frames, stride:
                        seen.add((run, stride)) or real(run, frames, stride))
    g.controls(unit, known)
    assert seen == {(run, 1) for run in g.NEW} | {(r, n) for r in (s6.ON, s6.OFF) for n in (2, 3)}


@pytest.mark.parametrize(("rate", "run", "field"), [
    ("30", s6.ASPECT_FREE, "output_sha256"), ("30", s6.OFF, "fn"),
    ("15", s6.ON, "id_switches"), ("10", s6.OFF, "output_sha256"), ("10", s6.ON, "tp")])
def test_any_difference_from_a_known_result_stops_the_study(unit, known, rate, run, field):
    row = known[rate][-1]["runs"][run]
    row[field] = "0" * 64 if field == "output_sha256" else row[field] + 1
    with pytest.raises(ValueError, match="differs"):
        g.controls(unit, known)


def test_a_new_run_is_counted_as_in_s6(unit, known):
    for start, row in enumerate(g.at_rate(unit, 10, g.NEW)):
        assert tuple(row["runs"]) == g.NEW and row["reference"] == 1
        assert row["reference"] == known["10"][start]["reference"]
        # 0.6 box heights between kept frames: the usual gate never starts the track
        assert known["10"][start]["runs"][s6.ON]["fn"] == 1
        assert all([r[k] for k in s6.COUNTS] == [1, 0, 0] for r in row["runs"].values())


# --- the reading ----------------------------------------------------------------------------

@pytest.mark.parametrize(("rate", "cost", "answer"), [
    (15, -9, "loss gone"), (15, 1.99, "loss gone"), (15, 2, "growth gone"),
    (15, 20.2, "growth gone"), (15, 20.31, "at most half"), (15, 22.85, "at most half"),
    (15, 22.9, "still there"), (10, 33.75, "at most half"), (10, 33.8, "still there")])
def test_the_frozen_table(rate, cost, answer):
    assert g.reading(cost, rate) == answer


def _run(ref: int, missed: int) -> dict:
    return {"tp": ref - missed, "fp": 0, "fn": missed, "id_switches": 0, "new_judged": 0,
            "new_refused": 0, "confirmed_judged": 0, "confirmed_refused": 0,
            "output_sha256": "0" * 64}


def _parts(extra: dict[str, dict[int, int]], off: int = 0) -> list[dict]:
    """Every new run misses ``extra[run][rate]`` more than S6's gate off, all in seq_19."""
    parts = []
    for name, (_, sequences) in s6.SETS.items():
        units = {}
        for seq in sequences:
            units[seq] = {}
            for rate in g.RATES:
                rows = []
                for past in KNOWN["units"][seq][str(rate)]:
                    ref, usual = past["reference"], past["runs"][s6.OFF]
                    row = {}
                    for run in g.NEW:
                        row[run] = deepcopy(usual)
                        more = extra.get(run, {}).get(rate, 0) if seq == "seq_19_evening" else 0
                        row[run]["fn"] += more
                        row[run]["tp"] -= more
                    if off and seq == "seq_19_evening":
                        row[g.TIMED_OFF] = _run(ref, off)
                    rows.append({"reference": ref, "runs": row})
                units[seq][str(rate)] = rows
        parts.append({"set": name, "units": units})
    return parts


def test_read_takes_the_better_gate_and_keeps_both():
    result = g.read(_parts({g.TIMED_ON: {15: 250, 10: 250}, g.WIDE: {15: 50, 10: 5}}), KNOWN)
    views = result["views"]
    assert [views["timed"]["by_rate"][r]["cost_per_100"] for r in ("15", "10")] == [45.2, 45.5]
    assert views["timed"]["reading"] == "still there"
    assert [views["wide"]["by_rate"][r]["reading"] for r in ("15", "10")] == [
        "growth gone", "loss gone"]
    assert result["reading"] == "it depends on the rate" == views["wide"]["reading"]
    assert {row["gate"] for row in result["best_by_rate"].values()} == {"wide"}
    assert result["against_expectation"] == {
        "timed": {"15": "above", "10": "as expected"},
        "wide": {"15": "as expected", "10": "below"}}
    assert result["pooled"]["10"]["runs"][s6.ON]["errors"] == 1287


def test_the_headline_follows_the_timed_gate_when_it_does_better():
    result = g.read(_parts({g.WIDE: {15: 250, 10: 250}}), KNOWN)
    assert result["reading"] == "loss gone" and result["views"]["wide"]["reading"] == "still there"
    assert {row["gate"] for row in result["best_by_rate"].values()} == {"timed"}


def test_a_starting_frame_that_disagrees_is_shown():
    parts = _parts({g.WIDE: {15: 100, 10: 100}})
    row = next(p for p in parts if "seq_19_evening" in p["units"])["units"]["seq_19_evening"]
    row["15"][0]["runs"][g.WIDE]["fn"] += 40
    found = g.read(parts, KNOWN)["views"]["wide"]["by_rate"]["15"]
    assert found["reading_by_start"][0] == "still there" != found["reading_by_start"][1]


@pytest.mark.parametrize(("missed", "readable"), [(50, True), (51, False)])
def test_readable_needs_half_the_crossings_with_the_same_filter_and_no_gate(missed, readable):
    rows = [{"reference": 100, "runs": {g.TIMED_ON: _run(100, 0), s6.OFF: _run(100, 0),
                                        g.TIMED_OFF: _run(100, missed)}}]
    assert g.judge([rows], 10, *g.DECIDE["timed"])["readable"] is readable


def test_an_unreadable_filter_cannot_give_the_headline():
    found = {name: {rate: {"readable": name == "wide", "cost_per_100": 9.0 if name == "wide" else 0,
                           "reading": name} for rate in g.RATES} for name in g.DECIDE}
    assert {row["gate"] for row in g.headline(found).values()} == {"wide"}
    for rate in g.RATES:
        found["wide"][rate]["readable"] = False
    assert g.overall(g.headline(found)) == "no overall reading"


def test_reading_needs_every_sequence_start_run_and_label():
    parts = _parts({})
    with pytest.raises(ValueError, match="every sequence"):
        g.read([parts[0], parts[0]], KNOWN)
    other = deepcopy(KNOWN)
    other["units"]["seq_19_evening"]["15"][0]["runs"][s6.ON]["fn"] += 9
    with pytest.raises(ValueError, match="S6 cost differs"):
        g.read(parts, other)
    rows = parts[1]["units"]["seq_19_evening"]["10"]
    rows[0]["reference"] += 1
    with pytest.raises(ValueError, match="labelled crossings differ"):
        g.read(parts, KNOWN)
    del rows[0]["runs"][g.WIDE]
    with pytest.raises(ValueError, match="a starting frame or a run is missing"):
        g.read(parts, KNOWN)


def test_the_bars_come_from_the_recorded_s6_result():
    assert KNOWN["cost_at_full_rate"] == g.FULL_COST
    assert {rate: KNOWN["by_rate"][str(rate)]["cost_per_100"] for rate in g.RATES} == g.S6_COST


def test_recorded_result_follows_from_its_own_counts():
    result = json.loads((g.S6_RESULT.parent / "slow_video_gate_v1_result.json").read_text())
    again = g.read([{"set": name, "units": {seq: result["units"][seq] for seq in sequences}}
                    for name, (_, sequences) in s6.SETS.items()], KNOWN)
    assert json.loads(json.dumps(again)) == result
    assert result["reading"] == "growth gone" == result["views"]["wide"]["reading"]
    assert result["views"]["timed"]["reading"] == "at most half"
    assert {row["gate"] for row in result["best_by_rate"].values()} == {"wide"}
    costs = {view: [result["views"][view]["by_rate"][str(r)]["cost_per_100"] for r in g.RATES]
             for view in g.DECIDE | g.BESIDE}
    assert costs == {"timed": [21.0, 25.1], "wide": [10.3, 5.6],
                     "timed_against_usual_gate_off": [20.6, 22.3],
                     "timed_aspect_free": [6.5, 10.7]}
    assert result["against_expectation"] == {
        "timed": {"15": "as expected", "10": "as expected"},
        "wide": {"15": "above", "10": "as expected"}}
    counts = {rate: [[pooled["runs"][run][k] for k in s6.COUNTS] for run in g.NEW]
              for rate, pooled in result["pooled"].items()}
    assert counts == {
        "15": [[822, 11, 285], [1050, 6, 57], [978, 6, 129], [937, 12, 170]],
        "10": [[1117, 12, 531], [1533, 15, 115], [1358, 17, 290], [1391, 11, 257]]}
    for scene, wide in result["cost_by_scene"]["wide"].items():
        assert max(wide.values()) < KNOWN["cost_by_scene"][scene]["30"]
