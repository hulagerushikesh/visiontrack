"""SVMOT extra-scenes check: pinned sequences, stop rule, reading and step order."""
import json

import numpy as np
import pytest

import experiments.svmot_extra_scenes as s
import experiments.svmot_gate as base


def test_sequences_are_the_untouched_training_ones():
    assert len(s.SEQUENCES) == len(set(s.SEQUENCES)) == 16
    assert not set(s.SEQUENCES) & (set(s.EXCLUDED) | set(base.TEST_SEQUENCES))
    numbers = sorted(int(q.split("_")[1]) for q in s.SEQUENCES + s.EXCLUDED)
    assert numbers == list(range(1, 22))


def test_stop_rule_needs_enough_crossings_in_enough_scenes():
    none = dict.fromkeys(s.SEQUENCES, 0)
    assert not s.enough(none)["go"]
    one_scene = none | {"seq_05_morning": 60}
    assert s.enough(one_scene)["total"] == 60 and not s.enough(one_scene)["go"]
    spread = none | {"seq_02_evening": 5, "seq_05_morning": 20, "seq_14_evening": 5}
    assert s.enough(spread)["go"]
    assert not s.enough(spread | {"seq_05_morning": 19})["go"]  # 29 in total


def _seqs(off_errors):
    out = {}
    for q in s.SEQUENCES:
        fn = off_errors.get(q, 2)
        out[q] = {"crossings": {"gate_on": {"tp": 8, "fp": 0, "fn": 2},
                                "gate_off": {"tp": 10 - fn, "fp": 0, "fn": fn}}}
    return out


def test_sign_test_ignores_ties_and_scene_changes_add_up():
    seqs = _seqs({"seq_02_evening": 0, "seq_05_morning": 0, "seq_06_morning": 1,
                  "seq_14_evening": 4, "seq_15_evening": 3})
    assert s.sign_test(seqs, "gate_off") == {"better": 3, "worse": 2, "p": 0.5}
    assert s.sign_test(_seqs({}), "gate_off")["p"] == 1.0
    changes = s.scene_changes(seqs, "gate_off")
    assert changes == {"scene_01": -2, "scene_02": -3, "scene_03": 3, "scene_04": 0}
    read = s.reading({"gate_off": "supported"}, {"gate_off": changes})
    assert read == {"svmot_result_repeats": True, "scenes_worse_by_more_than_2": ["scene_03"],
                    "blocks_gate_off_as_default": False}
    assert s.reading({"gate_off": "harmful"}, {"gate_off": changes})["blocks_gate_off_as_default"]


def _make_dataset(root, fps=30):
    from PIL import Image

    for seq in s.SEQUENCES:
        folder = root / "data" / seq
        (folder / "gt").mkdir(parents=True)
        (folder / "seqinfo.ini").write_text(
            f"[Sequence]\nname=x\nframeRate={fps}\nseqLength=10\nimWidth=400\nimHeight=100\n")
        mask = np.zeros((100, 400), dtype=np.uint8)
        mask[40:60, 20:380] = 255
        Image.fromarray(mask).save(folder / "roi_mask.png")
        rows = [f"{n},{v},{150 + 10 * n},45,10,10,1,1,1.0" for n in range(1, 11)
                for v in (1, 2)]  # two vehicles driving left to right over x = 199.5
        (folder / "gt" / "gt.txt").write_text("\n".join(rows))


def test_crossings_come_before_images_and_gate_the_later_steps(tmp_path):
    with pytest.raises(ValueError, match="crossings step first"):
        s.require_go(tmp_path)
    _make_dataset(tmp_path)
    result = s.count_crossings(tmp_path)
    assert result["total"] == 32 and result["go"]
    assert json.loads((tmp_path / s.COUNT_FILE).read_text())["go"]
    assert s.require_go(tmp_path)["total"] == 32

    (tmp_path / "data" / s.SEQUENCES[3] / "img").mkdir()
    with pytest.raises(ValueError, match="images are present"):
        s.count_crossings(tmp_path)

    (tmp_path / s.COUNT_FILE).write_text(json.dumps({"go": False}))
    with pytest.raises(ValueError, match="too few"):
        s.require_go(tmp_path)


def test_wrong_frame_rate_stops(tmp_path):
    _make_dataset(tmp_path, fps=25)
    with pytest.raises(ValueError, match="frames per second"):
        s.count_crossings(tmp_path)
