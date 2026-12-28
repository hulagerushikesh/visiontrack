"""The multi-camera score on made-up vehicles (docs/MULTI_CAMERA_SCORE.md)."""
import json
import os
import runpy
import sys
import types
import warnings
from itertools import permutations
from pathlib import Path

import numpy as np
import pytest

from experiments.multi_camera_score import (
    agreement,
    as_rows,
    load_rows,
    main,
    only_multi_camera,
    score,
)
from visiontrack.core.assignment import linear_assignment

TEN_FRAMES = range(1, 11)


def track(camera, identity, lane, frames=TEN_FRAMES):
    """One box per frame; lanes are far enough apart never to overlap."""
    return [(camera, identity, frame, 100 * lane + frame, 50, 40, 30) for frame in frames]


A, B = 1, 2
LABELS = track(1, A, 0) + track(2, A, 0) + track(1, B, 1) + track(2, B, 1)
B_RIGHT = track(1, 20, 1) + track(2, 20, 1)
MISSED_LINK = track(1, 10, 0) + track(2, 30, 0) + B_RIGHT


@pytest.mark.parametrize("predictions, across, inside", [
    (track(1, 10, 0) + track(2, 10, 0) + B_RIGHT, 1.0, 1.0),
    (MISSED_LINK, 0.75, 1.0),
    (track(1, 10, 0) + track(2, 20, 0) + track(1, 20, 1) + track(2, 10, 1), 0.5, 1.0),
    (track(1, 40, 0, range(1, 6)) + track(1, 10, 0, range(6, 11)) + track(2, 10, 0) + B_RIGHT,
     0.875, 0.875),
    (track(1, 10, 0) + track(2, 10, 0) + B_RIGHT + track(1, 50, 5), 80 / 90, 80 / 90),
], ids=["right", "missed link", "swapped", "broken track", "unlabelled thing"])
def test_worked_example_in_the_document(predictions, across, inside):
    result = score(LABELS, predictions)
    assert result["across_cameras"]["idf1"] == pytest.approx(across)
    assert result["inside_cameras"]["idf1"] == pytest.approx(inside)


def test_counts_of_the_missed_link():
    result = score(LABELS, MISSED_LINK)["across_cameras"]
    assert (result["idtp"], result["idfp"], result["idfn"]) == (30, 10, 10)
    assert result["idp"] == result["idr"] == 0.75


def test_dropping_single_camera_ids_is_not_neutral():
    kept = only_multi_camera(MISSED_LINK)
    assert set(kept[:, 1]) == {20}
    assert score(LABELS, kept)["across_cameras"]["idf1"] == pytest.approx(2 / 3)
    extra = track(1, 10, 0) + track(2, 10, 0) + B_RIGHT + track(1, 50, 5)
    assert score(LABELS, only_multi_camera(extra))["across_cameras"]["idf1"] == 1
    assert only_multi_camera([]).shape == (0, 7)


def test_same_frame_number_in_another_camera_is_not_a_match():
    result = score(track(1, A, 0) + track(2, B, 1), track(2, 10, 0) + track(1, 20, 1))
    assert result["across_cameras"]["idtp"] == 0


def test_frame_zero_does_not_run_into_the_previous_camera():
    labels = track(1, A, 0, range(0, 3)) + track(2, A, 0, range(0, 3))
    assert score(labels, labels)["across_cameras"]["idf1"] == 1


def test_overlap_limit_includes_its_own_value():
    label, half = [(1, 1, 1, 0, 0, 10, 10)], [(1, 1, 1, 0, 0, 10, 5)]
    assert score(label, half, 0.5)["across_cameras"]["idf1"] == 1
    assert score(label, half, 0.51)["across_cameras"]["idf1"] == 0


def test_no_predictions_scores_zero():
    result = score(LABELS, [])["across_cameras"]
    assert (result["idf1"], result["idfn"], result["idfp"]) == (0, 40, 0)


@pytest.mark.parametrize("rows, message", [
    ([(1, 1, 1, 0, 0, 5, 5)] * 2, "only once"),
    ([(1, 1, 1, 0, 0, 0, 5)], "positive"),
    ([(1, 1, 1, 0, float("nan"), 5, 5)], "finite"),
    ([(1, 1.5, 1, 0, 0, 5, 5)], "whole"),
    ([(1, 1, 1, 0, 0, 5)], "7 values"),
])
def test_odd_rows_are_refused(rows, message):
    with pytest.raises(ValueError, match=message):
        as_rows(rows)


def test_odd_requests_are_refused():
    with pytest.raises(ValueError, match="no labels"):
        score([], LABELS)
    with pytest.raises(ValueError, match="camera that has no labels"):
        score(LABELS, track(3, 1, 0))
    for limit in (0, 1.1, float("nan")):
        with pytest.raises(ValueError, match="min_overlap"):
            score(LABELS, LABELS, limit)


def made_up_scene(rng, vehicles, cameras, frames):
    """Labels and flawed predictions: misses, moved boxes, changed IDs and false boxes."""
    labels, predictions, used = [], [], set()

    def predict(camera, identity, frame, left, top, width, height):
        if (camera, identity, frame) not in used:
            used.add((camera, identity, frame))
            predictions.append((camera, identity, frame, left, top, width, height))

    for camera in range(1, cameras + 1):
        for vehicle in range(1, vehicles + 1):
            if rng.random() < 0.2:
                continue
            identity = int(rng.integers(1, vehicles + 1))
            left, top, start = rng.uniform(0, 60), rng.uniform(0, 30), int(rng.integers(0, frames))
            for frame in range(start, frames):
                box = left + 3 * frame, top, 30.0, 20.0
                labels.append((camera, vehicle, frame, *box))
                if rng.random() < 0.15:
                    identity = int(rng.integers(1, vehicles + 1))
                if rng.random() < 0.85:
                    predict(camera, identity, frame, box[0] + rng.normal(0, 5),
                            box[1] + rng.normal(0, 3), 30.0, 20.0)
        predict(camera, vehicles + 1, 0, 500, 500, 10, 10)
    present = {row[0] for row in labels}
    return labels, [row for row in predictions if row[0] in present]


def scenes(count, **size):
    for seed in range(count):
        labels, predictions = made_up_scene(np.random.default_rng(seed), **size)
        if labels:
            yield labels, predictions


def test_against_every_possible_pairing():
    checked = 0
    for labels, predictions in scenes(40, vehicles=4, cameras=3, frames=6):
        shared = agreement(as_rows(labels), as_rows(predictions), 0.5)
        padded = np.zeros((max(shared.shape),) * 2, dtype=int)
        padded[:shared.shape[0], :shared.shape[1]] = shared
        rows = range(len(padded))
        best = max(sum(padded[row, col] for row, col in zip(rows, order, strict=True))
                   for order in permutations(rows))
        assert score(labels, predictions)["across_cameras"]["idtp"] == best
        checked += 1
    assert checked == 40


def test_against_our_own_solver_and_basic_rules():
    for labels, predictions in scenes(40, vehicles=12, cameras=4, frames=15):
        result = score(labels, predictions)
        across, inside = result["across_cameras"], result["inside_cameras"]
        shared = agreement(as_rows(labels), as_rows(predictions), 0.5)
        assert across["idtp"] == shared[linear_assignment(-shared.astype(float))].sum()
        assert across["idtp"] <= inside["idtp"]
        assert across["idtp"] <= score(labels, predictions, 0.3)["across_cameras"]["idtp"]

        rng = np.random.default_rng(7)
        renamed = as_rows(predictions).copy()
        names = rng.permutation(1000)
        renamed[:, 1] = names[renamed[:, 1].astype(int)]
        assert score(rng.permutation(as_rows(labels)), rng.permutation(renamed)) == result


def test_against_trackeval(monkeypatch):
    for name, builtin in (("float", float), ("int", int), ("bool", bool)):
        if name not in vars(np):  # names that TrackEval uses and NumPy 2 removed
            monkeypatch.setattr(np, name, builtin, raising=False)
    pytest.importorskip("trackeval", reason="trackeval not installed")
    from trackeval.datasets._base_dataset import _BaseDataset
    from trackeval.metrics import Identity

    scored = []
    for labels, predictions in scenes(40, vehicles=12, cameras=4, frames=15):
        left, right = as_rows(labels), as_rows(predictions)
        vehicle_of = np.unique(left[:, 1], return_inverse=True)[1]
        identity_of = np.unique(right[:, 1], return_inverse=True)[1]
        data = {"num_gt_dets": len(left), "num_tracker_dets": len(right),
                "num_gt_ids": vehicle_of.max() + 1, "num_tracker_ids": identity_of.max() + 1,
                "gt_ids": [], "tracker_ids": [], "similarity_scores": []}
        for camera in range(1, 5):  # one camera after the other, as one long video
            for frame in range(15):
                a = (left[:, 0] == camera) & (left[:, 2] == frame)
                b = (right[:, 0] == camera) & (right[:, 2] == frame)
                data["gt_ids"].append(vehicle_of[a])
                data["tracker_ids"].append(identity_of[b])
                data["similarity_scores"].append(
                    _BaseDataset._calculate_box_ious(left[a, 3:], right[b, 3:], box_format="xywh"))
        theirs = Identity({"PRINT_CONFIG": False}).eval_sequence(data)
        ours = score(labels, predictions)["across_cameras"]
        assert [ours[k] for k in ("idtp", "idfp", "idfn")] == [
            theirs[k] for k in ("IDTP", "IDFP", "IDFN")]
        assert ours["idf1"] == pytest.approx(theirs["IDF1"], abs=1e-12)
        scored.append(ours["idf1"])
    assert len(scored) == 40 and 0 < min(scored) < max(scored) < 1


@pytest.fixture
def authors_score(tmp_path, monkeypatch, capsys):
    """Run the RoundaboutHD authors' own script, unchanged, on two lists of boxes.

    Needs a folder with script/eval_label.py and packages/ (motmetrics, xmltodict):
    see "Compared with the authors' script" in the document.
    """
    if "VISIONTRACK_AUTHORS_SCORER" not in os.environ:
        pytest.skip("VISIONTRACK_AUTHORS_SCORER is not set")
    folder = Path(os.environ["VISIONTRACK_AUTHORS_SCORER"])
    monkeypatch.syspath_prepend(str(folder / "packages"))
    # The script imports pytrec_eval without using it; NumPy 2 removed asfarray.
    monkeypatch.setitem(sys.modules, "pytrec_eval", types.ModuleType("pytrec_eval"))
    monkeypatch.setattr(np, "asfarray", lambda a: np.asarray(a, dtype=float), raising=False)

    def run(labels, predictions):
        files = tmp_path / "their_labels.txt", tmp_path / "their_predictions.txt"
        for path, rows in zip(files, (labels, predictions), strict=True):
            path.write_text("".join(
                " ".join(map(str, (*map(int, row[:3]), *map(float, row[3:]), -1, -1, -1))) + "\n"
                for row in rows))
        monkeypatch.setattr(sys, "argv", ["eval_label.py", *map(str, files), "--mread"])
        with warnings.catch_warnings():
            runpy.run_path(str(folder / "script" / "eval_label.py"), run_name="__main__")
        return json.loads(capsys.readouterr().out.splitlines()[-1])["results"]

    return run


def test_against_the_authors_script(authors_score):
    def counts(result):
        return [result[key] for key in ("idtp", "idfp", "idfn")]

    scored, limit_matters = [], 0
    small = scenes(40, vehicles=12, cameras=4, frames=15)
    large = scenes(20, vehicles=25, cameras=4, frames=40)
    for labels, predictions in [(LABELS, MISSED_LINK), *small, *large]:
        # Frames numbered from 1: the next test shows why.
        labels, predictions = ([(*row[:2], row[2] + 1, *row[3:]) for row in rows]
                               for rows in (labels, predictions))
        theirs = authors_score(labels, predictions)
        ours = score(labels, predictions, 0.3)["across_cameras"]
        assert counts(ours) == counts(theirs)
        assert ours["idf1"] == pytest.approx(theirs["idf1"], abs=1e-9)
        limit_matters += counts(score(labels, predictions)["across_cameras"]) != counts(theirs)
        scored.append(ours["idf1"])
    assert len(scored) == 61 and 0 < min(scored) < max(scored) < 1
    assert limit_matters > 30  # the overlap limit of 0.3 is really being compared


def test_authors_script_needs_frames_numbered_from_one(authors_score):
    for first, theirs in ((1, 1.0), (0, 1.15)):
        frames = range(first, first + 10)
        rows = [row for lane, identity in enumerate((A, B)) for camera in (1, 2)
                for row in track(camera, identity, lane, frames)]
        assert score(rows, rows, 0.3)["across_cameras"]["idf1"] == 1
        assert authors_score(rows, rows)["idf1"] == pytest.approx(theirs)


def test_command_reads_both_file_styles(tmp_path, monkeypatch, capsys):
    labels, predictions = tmp_path / "labels.txt", tmp_path / "predictions.txt"
    labels.write_text("\n".join(" ".join(map(str, (*row, -1, -1))) for row in LABELS) + "\n")
    predictions.write_text("\n".join(",".join(map(str, row)) for row in MISSED_LINK) + "\n\n")
    assert np.array_equal(load_rows(labels), as_rows(LABELS))
    command = ["multi_camera_score", str(labels), str(predictions)]
    monkeypatch.setattr(sys, "argv", command)
    main()
    assert json.loads(capsys.readouterr().out)["across_cameras"]["idf1"] == 0.75
    monkeypatch.setattr(sys, "argv", [*command, "--only-multi-camera"])
    main()
    assert json.loads(capsys.readouterr().out)["across_cameras"]["idf1"] == pytest.approx(2 / 3)
    labels.write_text("1 2 3\n")
    with pytest.raises(ValueError, match="columns"):
        load_rows(labels)
