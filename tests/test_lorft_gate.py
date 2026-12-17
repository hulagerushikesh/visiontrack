"""LoRFT label stage on made-up maps and labels: line rule, gaps, sample and stop rules."""
import json

import numpy as np
import pytest

import experiments.lorft_gate as g


def _straight(x_edges=(800, 1000), centres=(900,)):
    """Vertical roads: centrelines at `centres`, boundaries at `x_edges`."""
    return {"centerlines": [np.array([[c, 0.0], [c, 1080.0]]) for c in centres],
            "boundaries": [np.array([[x, 0.0], [x, 1080.0]]) for x in x_edges]}


def test_line_is_across_the_road_at_half_its_length():
    info = g.line_from_map(_straight())
    assert info["middle"] == [900.0, 540.0]
    assert sorted(info["line"]) == [[800.0, 540.0], [1000.0, 540.0]]


def test_line_is_perpendicular_to_a_slanted_road():
    way = np.array([0.6, 0.8])
    side = np.array([-0.8, 0.6])
    start = np.array([600.0, 100.0])

    def edge(offset):
        return np.array([start + offset * side, start + 1000 * way + offset * side])

    info = g.line_from_map({"centerlines": [edge(0)], "boundaries": [edge(-60), edge(90)]})
    a, b = np.array(info["line"])
    assert abs((b - a) @ way) < 0.05
    assert np.hypot(*(b - a)) == pytest.approx(150, abs=0.05)


def test_longest_road_sets_the_place_and_every_road_is_spanned():
    road_map = _straight(x_edges=(800, 1000, 1100, 1300), centres=(900,))
    road_map["centerlines"].append(np.array([[1200.0, 0.0], [1200.0, 400.0]]))
    info = g.line_from_map(road_map)
    assert sorted(info["line"]) == [[800.0, 540.0], [1300.0, 540.0]]
    assert info["boundary_hits"] == 4


def test_only_the_part_inside_the_image_counts():
    road_map = _straight()
    road_map["centerlines"] = [np.array([[900.0, -2000.0], [900.0, 1080.0]])]
    assert g.line_from_map(road_map)["middle"] == [900.0, 540.0]


def test_a_boundary_that_leaves_the_image_makes_no_false_edge():
    road_map = _straight()
    # Leaves on the right above the line and comes back below it.
    road_map["boundaries"].append(np.array(
        [[1800.0, 300.0], [2500.0, 300.0], [2500.0, 800.0], [1800.0, 800.0]]))
    info = g.line_from_map(road_map)
    assert sorted(info["line"]) == [[800.0, 540.0], [1000.0, 540.0]]


def test_a_longer_ramp_never_sets_the_place(tmp_path):
    path = tmp_path / "map.json"
    path.write_text(json.dumps({
        "image_size": [1920, 1080],
        "centerlines": {"upstream": {"points": [[900, 200], [900, 1000]]},
                        "ramp_upstream": {"points": [[1200, 0], [1200, 1080]]}},
        "boundaries": {str(x): {"points": [[x, 0], [x, 1080]]} for x in (800, 1000, 1100, 1300)}}))
    info = g.line_from_map(g.load_map(path))
    assert info["middle"] == [900.0, 600.0]
    assert sorted(info["line"]) == [[800.0, 600.0], [1300.0, 600.0]]  # the ramp is still spanned


def test_missing_boundary_stops_instead_of_guessing():
    with pytest.raises(ValueError, match="dated decision"):
        g.line_from_map(_straight(x_edges=(1000,)))


def test_sample_is_the_middle_of_the_clip():
    assert g.sample_window(800) == (1, 800)
    assert g.sample_window(1250) == (1, 1250)
    first, last = g.sample_window(6000)
    assert (first, last) == (2376, 3625) and last - first + 1 == g.SAMPLE


LINE = ((0.0, 100.0), (200.0, 100.0))


def _drive(ident, frames, start=50.0, step=10.0):
    return {(f, ident): (100.0, start + step * f) for f in frames}


def test_short_gap_is_filled_and_long_gap_is_unclear():
    whole = _drive(1, range(0, 12))
    short = _drive(2, [f for f in range(0, 12) if not 3 <= f <= 7])  # 5 frames missing
    long = _drive(3, [f for f in range(0, 12) if not 3 <= f <= 8])  # 6 frames missing
    assert [len(g.reference_crossings(c, LINE)[0]) for c in (whole, short, long)] == [1, 1, 0]
    assert [g.reference_crossings(c, LINE)[1] for c in (whole, short, long)] == [0, 0, 1]
    same = [g.reference_crossings(c, LINE)[0][0]["frame"] for c in (whole, short)]
    assert same[0] == same[1]


def test_long_gap_away_from_the_line_is_not_unclear():
    before = _drive(1, [0, 1, 2, 20, 21], start=0.0, step=1.0)
    assert g.reference_crossings(before, LINE) == ([], 0)


def test_both_stop_rules():
    def scenes(clear, unclear):
        return {"a": {"clear": clear, "unclear": 0}, "b": {"clear": 0, "unclear": unclear}}

    assert g.decide(scenes(200, 10))["go"]
    assert not g.decide(scenes(199, 0))["go"]
    assert not g.decide(scenes(200, 11))["gaps_acceptable"]  # 5.2%
    assert not g.decide(scenes(0, 0))["go"]


def _make_dataset(root, fps=25, vehicles=10):
    (root / "map_files").mkdir()
    for scene in g.SCENES:
        road = _straight()
        (root / "map_files" / f"{scene}.json").write_text(json.dumps({
            "image_size": [1920, 1080], "zone_meta": {},
            "centerlines": {"upstream": {"points": road["centerlines"][0].tolist()}},
            "boundaries": {str(i): {"points": p.tolist()}
                           for i, p in enumerate(road["boundaries"])}}))
        clip = g.clip_dir(root, scene)
        (clip / "gt").mkdir(parents=True)
        (clip / "seqinfo.ini").write_text(
            f"[Sequence]\nname=x\nframeRate={fps}\nseqLength=20\nimWidth=1920\nimHeight=1080\n")
        rows = [f"{n},{v},890,{430 + 10 * n},20,20,1,1,1,{int(n > 10)}"
                for n in range(1, 21) for v in range(vehicles)]
        (clip / "gt" / "gt.txt").write_text("\n".join(rows))


def test_steps_run_in_order_and_before_any_video(tmp_path):
    assert len(set(g.SCENES)) == 22
    _make_dataset(tmp_path)
    with pytest.raises(ValueError, match="lines step first"):
        g.count_crossings(tmp_path)
    g.set_lines(tmp_path)
    (tmp_path / "videos").mkdir()
    with pytest.raises(ValueError, match="videos are present"):
        g.count_crossings(tmp_path)
    (tmp_path / "videos").rmdir()
    result = g.count_crossings(tmp_path)
    assert result["clear"] == 220 and result["unclear"] == 0 and result["go"]
    with pytest.raises(ValueError, match="already counted"):
        g.set_lines(tmp_path)


def test_lines_step_never_reads_labels(tmp_path):
    _make_dataset(tmp_path)
    for scene in g.SCENES:
        (g.clip_dir(tmp_path, scene) / "gt" / "gt.txt").unlink()
    assert set(g.set_lines(tmp_path)) == set(g.SCENES)


def test_a_clip_file_without_a_frame_rate_is_accepted(tmp_path):
    _make_dataset(tmp_path)
    path = g.clip_dir(tmp_path, g.SCENES[0]) / "seqinfo.ini"
    path.write_text(path.read_text().replace("frameRate=25\n", ""))
    assert g.clip_frames(tmp_path, g.SCENES[0]) == 20


def test_wrong_frame_rate_map_size_and_double_labels_stop(tmp_path):
    _make_dataset(tmp_path, fps=30)
    g.set_lines(tmp_path)
    with pytest.raises(ValueError, match="frames per second"):
        g.count_crossings(tmp_path)

    small = tmp_path / "small.json"
    small.write_text(json.dumps({"image_size": [352, 288], "centerlines": {}, "boundaries": {}}))
    with pytest.raises(ValueError, match="coordinates"):
        g.load_map(small)

    other = tmp_path / "other"
    other.mkdir()
    _make_dataset(other)
    path = g.clip_dir(other, g.SCENES[0]) / "gt" / "gt.txt"
    path.write_text(path.read_text() + "\n1,0,890,440,20,20,1,1,1,0")
    g.set_lines(other)
    with pytest.raises(ValueError, match="two labels"):
        g.count_crossings(other)
