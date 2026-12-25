"""Frame-rate study: thinning, time limits, frozen bars, controls and reading."""
import json

import numpy as np
import pytest
from PIL import Image

import experiments.frame_rate as f
import experiments.svmot_gate as svmot
from experiments.gate_width import Refusals
from visiontrack.detection.base import Detection
from visiontrack.tracking.config import TrackerConfig

W, H, N, SEQ = 400, 100, 60, "seq_02_evening"
MASK = np.ones((H, W), bool)
LINE = ((100.0, 0.0), (100.0, 100.0))


# --- fewer frames ---------------------------------------------------------------------------

def test_rates_are_the_planned_ones():
    assert f.STRIDE == {30: 1, 15: 2, 10: 3, 5: 6} and f.LOW == (15, 10, 5)
    assert all(rate * stride == svmot.FPS for rate, stride in f.STRIDE.items())
    assert {rate: len(left) for rate, left in f.REFERENCE.items()} == f.STRIDE


@pytest.mark.parametrize("stride", [1, 2, 3, 6])
def test_every_frame_is_used_once_over_the_starting_frames(stride):
    boxes = {(n, 1): [float(n)] * 4 for n in range(1, 21)}
    seen = []
    for start in range(stride):
        kept = f.thin_boxes(boxes, stride, start)
        assert [k[0] for k in sorted(kept)] == list(range(1, len(kept) + 1))
        # the labels and the detector frames are thinned to the same original frames
        assert [int(kept[k][0]) for k in sorted(kept)] == list(range(1, 21))[start::stride]
        seen += [int(b[0]) for b in kept.values()]
    assert sorted(seen) == list(range(1, 21))


def test_full_rate_counts_like_the_finished_tests():
    centres = {(n, 1): (70.0 + 2 * n, 50.0) for n in range(1, 40)}
    centres |= {(n, 2): (100.0 + 3 * (-1) ** n, 20.0) for n in range(1, 40)}
    assert f.count(centres, LINE, MASK, 1, 0) == svmot.count(centres, LINE, MASK)


@pytest.mark.parametrize("stride", [2, 3, 6])
def test_crossings_keep_their_original_frame_numbers(stride):
    centres = {(n, 1): (70.5 + 2 * n, 50.0) for n in range(1, 40)}  # over the line at frame 15
    for start in range(stride):
        (event,) = f.count(f.thin_boxes(centres, stride, start), LINE, MASK, stride, start)
        assert 15 <= event["frame"] < 15 + stride and (event["frame"] - 1 - start) % stride == 0
        assert event["x"] == 100.0


@pytest.mark.parametrize(("back_after", "crossings"), [(30, 0), (36, 2)])
def test_a_reversal_within_one_second_cancels_at_five_frames_a_second(back_after, crossings):
    centres = {(n, 1): (105.0 if 13 <= n < 13 + back_after else 95.0, 50.0)
               for n in range(1, 80)}
    assert len(f.count(f.thin_boxes(centres, 6, 0), LINE, MASK, 6, 0)) == crossings


@pytest.mark.parametrize(("late", "found"), [(1, 1), (2, 0)])
def test_matching_allows_a_fifth_of_a_second_at_five_frames_a_second(late, found):
    def crossing(n):
        centres = {(k, 1): (90.0 if k < n else 110.0, 50.0) for k in range(1, 20)}
        return f.count(centres, LINE, MASK, 6, 0)

    assert svmot.match(crossing(8), crossing(8 + late), 20.0)["tp"] == found


def test_settings_in_seconds():
    default = TrackerConfig()
    for run in f.CONTROL:
        assert all(f.settings(run, s) == default for s in f.STRIDE.values())
    assert f.settings(f.ON + f.SECONDS, 1) == default
    assert [(c.n_init, c.max_age) for c in
            (f.settings(f.OFF + f.SECONDS, f.STRIDE[rate]) for rate in f.LOW)] == [
        (2, 15), (2, 10), (2, 5)]


# --- what a new track accepts ---------------------------------------------------------------

def _box(x: float, height: float = 100.0, ratio: float = 1.5) -> list[float]:
    return [x, 0.0, x + ratio * height, height]


@pytest.mark.parametrize(("heights", "answer"), [
    (0.42, "accepted"), (0.43, "only the gate refuses"), (0.80, "only the gate refuses"),
    (0.82, "overlap refuses")])
def test_a_new_track_allows_the_move_the_protocol_states(heights, answer):
    assert f.new_track(_box(0.0), _box(100 * heights)) == answer


def test_speeds_in_the_protocol():
    # 0.4235 box heights between frames, for a car 1.5 m tall
    assert [round(0.4235 * 1.5 * rate * 3.6) for rate in f.STRIDE] == [69, 34, 23, 11]


def test_recorded_label_counts():
    saved = json.loads((f.HERE / "frame_rate_v1_labels.json").read_text())
    assert {int(k): tuple(v) for k, v in saved["crossings_left"].items()} == f.REFERENCE
    rows = saved["new_track_at_the_line"]
    assert all(sum(row.values()) == 556 for row in rows.values())
    assert [rows[str(r)]["only the gate refuses"] for r in f.STRIDE] == [8, 74, 276, 212]
    assert [rows[str(r)]["overlap refuses"] for r in f.STRIDE] == [0, 1, 6, 246]


# --- the reading ----------------------------------------------------------------------------

def _row(ref: int, on: int, off: int, runs=f.RUNS) -> dict:
    """``on`` and ``off`` are missed crossings; the aspect-free gate sits at gate on."""
    def run(missed):
        return {"tp": ref - missed, "fp": 0, "fn": missed, "id_switches": 0, "new_judged": 0,
                "new_refused": 0, "confirmed_judged": 10, "confirmed_refused": 1,
                "output_sha256": "0" * 64}
    return {"reference": ref, "runs": {r: run(off if r.startswith(f.OFF) else on) for r in runs}}


def _judge(costs: list[int], off: int = 10, full: float = 15.3) -> dict:
    return f.judge([[_row(100, off + c, off)] for c in costs], full)


@pytest.mark.parametrize(("costs", "reading"), [
    ([21, 21], "costs more"), ([20, 20], "about the same"), ([40, 15], "about the same"),
    ([10, 10], "costs less"), ([11, 11], "about the same"), ([0, 16], "about the same")])
def test_change_needs_five_per_100_and_every_starting_frame(costs, reading):
    assert _judge(costs)["against_full_rate"] == reading


@pytest.mark.parametrize(("costs", "reading"), [
    ([2, 2], "costs"), ([1, 1], "no clear difference"), ([9, 0], "no clear difference"),
    ([-2, -2], "helps"), ([-9, 0], "no clear difference")])
def test_cost_or_help_needs_two_per_100_and_every_starting_frame(costs, reading):
    assert _judge(costs)["gate"] == reading


def test_a_rate_is_readable_only_if_half_is_counted_with_the_gate_off():
    assert _judge([30, 30], off=50)["readable"] is True
    assert _judge([30, 30], off=51)["readable"] is False


@pytest.mark.parametrize(("found", "reading"), [
    ({15: "costs more", 10: "costs more", 5: "costs more"}, "costs more"),
    ({15: "costs more", 10: "costs more", 5: None}, "costs more"),
    ({15: "about the same", 10: "costs more", 5: None}, "it depends on the rate"),
    ({15: "costs more", 10: None, 5: None}, "no overall reading")])
def test_overall_reading_uses_the_readable_rates(found, reading):
    rows = {rate: {"against_full_rate": answer or "costs less", "readable": answer is not None}
            for rate, answer in found.items()}
    assert f.overall(rows) == reading


def _parts(extra: dict | None = None) -> list[dict]:
    """Published rows at the full rate; lower rates cost ``extra[rate]`` missed per start."""
    extra = extra or {15: 150, 10: 200, 5: 250}
    parts = []
    for name, (file, sequences) in f.SETS.items():
        saved = json.loads((f.HERE / file).read_text())["sequences"]
        units = {}
        for seq in sequences:
            row, filler = saved[seq], _row(1, 0, 0)["runs"][f.ON]
            units[seq] = {"30": [{"reference": row["crossings"]["reference"], "runs": {
                r: {**filler, **{k: row["crossings"][r][k] for k in f.COUNTS}}
                for r in f.CONTROL}}]}
            for rate in f.LOW:  # one crossing in each sequence, and all the rest in seq_19
                units[seq][str(rate)] = [
                    _row(ref - 24, extra[rate], 0) if seq == "seq_19_evening" else _row(1, 0, 0)
                    for ref in f.REFERENCE[rate]]
        parts.append({"set": name, "units": units})
    return parts


def test_the_full_rate_cost_is_the_published_one():
    result = f.read(_parts())
    row = {r: [result["pooled"]["30"]["runs"][r][k] for k in (*f.COUNTS, "errors")]
           for r in f.CONTROL}
    assert row == {f.ON: [451, 7, 105, 112], f.OFF: [533, 4, 23, 27],
                   f.ASPECT_FREE: [519, 7, 37, 44]}
    assert result["cost_at_full_rate"] == 15.3 and result["pooled"]["30"]["reference"] == 556
    assert result["pooled"]["30"]["gate_off_gain"] == 82


def test_read_end_to_end():
    result = f.read(_parts())
    assert result["reading"] == "costs more" == result["settings_in_seconds"]["reading"]
    assert result["against_expectation"] == {"15": "as expected", "10": "as expected",
                                             "5": "above"}
    assert result["pooled"]["10"]["aspect_free_share_recovered"] == 0
    assert result["pooled"]["10"]["runs"][f.ON]["confirmed_refused_per_1000"] == 100.0
    assert result["pooled"]["10"]["runs"][f.ON]["new_refused_per_1000"] is None


def test_reading_needs_every_set_sequence_start_run_and_label():
    parts = _parts()
    with pytest.raises(ValueError, match="one part from each"):
        f.read([parts[0], parts[0]])
    rates = parts[1]["units"]["seq_19_evening"]
    rates["5"][0]["reference"] += 1
    with pytest.raises(ValueError, match="labelled crossings differ"):
        f.read(parts)
    del rates["5"][0]
    with pytest.raises(ValueError, match="starting frame or a run is missing"):
        f.read(parts)
    del parts[1]["units"]["seq_19_evening"]
    with pytest.raises(ValueError, match="sequences are missing"):
        f.read(parts)


# --- the recorded result --------------------------------------------------------------------

def _recorded() -> dict:
    return json.loads((f.HERE / "frame_rate_v1_result.json").read_text())


def test_recorded_result_follows_from_its_own_counts():
    result = _recorded()
    again = f.read([{"set": name, "units": {seq: result["units"][seq] for seq in sequences}}
                    for name, (_, sequences) in f.SETS.items()])
    assert json.loads(json.dumps(again)) == result
    assert result["reading"] == "costs more" == result["settings_in_seconds"]["reading"]
    by_rate = result["by_rate"]
    assert [by_rate[str(r)]["cost_per_100"] for r in f.LOW] == [45.7, 67.5, 30.5]
    assert [by_rate[str(r)]["readable"] for r in f.LOW] == [True, True, False]
    assert result["against_expectation"] == {"15": "above", "10": "above", "5": "as expected"}
    counts = {rate: [[pooled["runs"][run][k] for k in f.COUNTS] for run in (f.ON, f.OFF)]
              for rate, pooled in result["pooled"].items()}
    assert counts == {"30": [[451, 7, 105], [533, 4, 23]],
                      "15": [[547, 14, 560], [1045, 6, 62]],
                      "10": [[375, 14, 1273], [1483, 10, 165]],
                      "5": [[188, 6, 3048], [1190, 22, 2046]]}
    for scene in result["cost_by_scene"].values():
        assert min(scene["15"], scene["10"]) > scene["30"]


def test_recorded_full_rate_is_the_published_run():
    units = _recorded()["units"]
    for file, sequences in f.SETS.values():
        saved = json.loads((f.HERE / file).read_text())["sequences"]
        for seq in sequences:
            for run, row in units[seq]["30"][0]["runs"].items():
                assert {k: row[k] for k in f.COUNTS} == {
                    k: saved[seq]["crossings"][run][k] for k in f.COUNTS}
                assert row["output_sha256"] == saved[seq]["output_sha256"][run]


# --- the tracker on made-up frames ----------------------------------------------------------

def _frames(step: float, n: int = 20) -> list[list[Detection]]:
    return [[Detection(np.array(_box(step * k)), 0.9, 2)] for k in range(n)]


def test_refusals_are_split_by_new_and_confirmed_tracks():
    _, slow = f.replay(f.ON, _frames(10.0), 1)
    assert slow.new.judged and slow.confirmed.judged
    assert not slow.new.refused and not slow.confirmed.refused
    boxes, fast = f.replay(f.ON, _frames(60.0), 1)  # 0.6 box heights a frame
    assert fast.new.refused and not fast.confirmed.judged and not boxes
    assert f.replay(f.OFF, _frames(60.0), 1)[0]
    assert not f.replay(f.ASPECT_FREE, _frames(60.0), 1)[0]  # it still limits speed


def test_counting_refusals_does_not_change_the_output():
    frames = _frames(30.0)
    array = np.asarray([[n, *d.xyxy, d.score, d.class_id]
                        for n, (d,) in enumerate(frames, 1)])
    for run in f.CONTROL:
        assert f.replay(run, frames, 1)[0] == svmot.replay(array, len(frames), run)
    assert Refusals is not f.SplitRefusals


# --- one made-up sequence on disk -----------------------------------------------------------

@pytest.fixture
def disk(tmp_path, monkeypatch):
    seq = tmp_path / "data" / SEQ
    (seq / "gt").mkdir(parents=True)
    (seq / "seqinfo.ini").write_text(
        f"[Sequence]\nseqLength={N}\nimWidth={W}\nimHeight={H}\nframeRate=30\n")
    Image.new("L", (W, H), 255).save(seq / "roi_mask.png")
    boxes = [[n, 6.0 * n, 20.0, 6.0 * n + 90, 80.0] for n in range(1, N + 1)]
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
    (tmp_path / "result.json").write_text(json.dumps(saved))
    monkeypatch.setattr(f, "HERE", tmp_path)
    monkeypatch.setattr(f, "SETS", {"svmot_extra": ("result.json", (SEQ,))})
    return tmp_path


def _unit(root):
    (unit,) = f.labelled("svmot_extra", root)
    return unit


def test_check_never_drops_a_frame(disk, monkeypatch):
    seen, real = [], f.replay
    monkeypatch.setattr(f, "replay", lambda run, frames, stride:
                        seen.append((run, len(frames), stride)) or real(run, frames, stride))
    rates = f.one_unit(f.with_detections(_unit(disk), disk), lower_rates=False)
    assert set(rates) == {"30"} and set(seen) == {(run, N, 1) for run in f.CONTROL}


def test_the_tracker_sees_the_frames_the_labels_are_counted_on(disk, monkeypatch):
    seen, real = set(), f.replay

    def watched(run, frames, stride):
        original = [int(d.xyxy[0] // 6) for (d,) in frames]  # the box moves 6 pixels a frame
        seen.add((stride, *original))
        return real(run, frames, stride)

    monkeypatch.setattr(f, "replay", watched)
    switched, count_switches = set(), svmot.id_switches

    def watched_switches(truth, boxes, frames):
        switched.add(tuple(int(truth[k][0] // 6) for k in sorted(truth)))
        return count_switches(truth, boxes, frames)

    monkeypatch.setattr(svmot, "id_switches", watched_switches)
    f.one_unit(f.with_detections(_unit(disk), disk), lower_rates=True)
    expected = {(stride, *range(start + 1, N + 1, stride))
                for stride in f.STRIDE.values() for start in range(stride)}
    assert seen == expected and switched == {frames[1:] for frames in expected}


def test_run_covers_every_rate_start_and_run(disk):
    rates = f.one_unit(f.with_detections(_unit(disk), disk), lower_rates=True)
    assert {rate: len(rows) for rate, rows in rates.items()} == {
        str(rate): stride for rate, stride in f.STRIDE.items()}
    for rate in f.LOW:
        for row in rates[str(rate)]:
            assert tuple(row["runs"]) == f.RUNS and row["reference"] == 1
            off = row["runs"][f.OFF]
            assert [off[k] for k in f.COUNTS] == [1, 0, 0] and off["id_switches"] == 0
    # 0.6 box heights between frames: the new track never starts with the gate on
    assert all(row["runs"][f.ON]["fn"] == 1 for row in rates["5"])
    assert all(row["runs"][f.ON]["fn"] == 0 for row in rates["15"] + rates["10"])


def test_labels_reads_no_detections(disk):
    (disk / "gate-cache" / f"{SEQ}-detections.npy").unlink()
    out = f.labels(_unit(disk))
    assert out["crossings_left"] == {str(r): [1] * s for r, s in f.STRIDE.items()}
    assert out["new_track_at_the_line"]["5"] == {"only the gate refuses": 1}
    assert out["new_track_at_the_line"]["10"] == {"accepted": 1}


@pytest.mark.parametrize("change", ["output", "count", "switches", "detections", "line"])
def test_any_difference_from_the_published_run_stops_before_a_lower_rate(disk, monkeypatch, change):
    saved = json.loads((disk / "result.json").read_text())
    row = saved["sequences"][SEQ]
    if change == "output":
        row["output_sha256"]["aspect_free_gate"] = "0" * 64
    elif change == "count":
        row["crossings"]["gate_on"]["fn"] += 1
    elif change == "switches":
        row["id_switches"]["gate_off"] += 1
    elif change == "line":
        row["line"]["axis_ratio"] += 1
    else:
        path = disk / "gate-cache" / f"{SEQ}-detections.npy"
        np.save(path, np.load(path)[:-1])
    (disk / "result.json").write_text(json.dumps(saved))
    real = f.replay

    def guarded(run, frames, stride):
        assert stride == 1, "a lower rate ran although a control had failed"
        return real(run, frames, stride)

    monkeypatch.setattr(f, "replay", guarded)
    with pytest.raises(ValueError, match="differ"):
        f.one_unit(f.with_detections(_unit(disk), disk), lower_rates=True)
