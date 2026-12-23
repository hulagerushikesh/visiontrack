"""Split of the finished SVMOT results at the last frame opened before the protocol."""
import json
from pathlib import Path

import experiments.svmot_gate as base
import experiments.svmot_prior_use as prior
from experiments.gram_rtm_gate import match
from experiments.svmot_extra_scenes import SEQUENCES as EXTRA

RESULTS = Path(__file__).resolve().parent.parent / "experiments"


def _event(frame, x=0.0, direction="A->B"):
    return {"frame": frame, "id": frame, "x": x, "y": 0.0, "dir": direction}


def test_outcomes_agree_with_the_frozen_matching_rule():
    reference = [_event(10), _event(299), _event(400), _event(500)]
    predicted = [_event(12), _event(400, x=90.0), _event(501), _event(700)]
    found = prior.outcomes(reference, predicted, max_px=75)
    assert found == {"missed": [299, 400], "false": [400, 700]}
    counts = match(reference, predicted, 75)
    assert (counts["fn"], counts["fp"]) == (len(found["missed"]), len(found["false"]))
    assert prior.outcomes([], predicted, 75)["missed"] == []


def test_split_puts_frame_300_in_the_part_seen_before():
    assert prior.split([1, 300, 301]) == {"up_to_300": 2, "after_300": 1}
    assert max(last for _, last in prior.OPENED.values()) == prior.LAST_SEEN_FRAME


def test_recorded_split_adds_up_to_the_published_results():
    split = json.loads((RESULTS / "svmot_prior_use_v1_result.json").read_text())
    for name, record, names in (("frozen_test", "svmot_gate_v1_result.json", base.TEST_SEQUENCES),
                                ("extra_scenes", "svmot_extra_scenes_v1_result.json", EXTRA)):
        published = json.loads((RESULTS / record).read_text())["sequences"]
        assert set(published) == set(names)
        for seq in names:
            row, crossings = split["sequences"][seq], published[seq]["crossings"]
            assert sum(row["reference"].values()) == crossings["reference"]
            for variant in prior.VARIANTS:
                assert sum(row[variant]["missed"].values()) == crossings[variant]["fn"]
                assert sum(row[variant]["false"].values()) == crossings[variant]["fp"]
        assert split[name]["sequences"] == len(names)
    test = split["frozen_test"]
    missed = {v: test[v]["missed"]["after_300"] for v in prior.VARIANTS}
    assert test["reference"]["after_300"] == 74
    assert missed == {"gate_on": 16, "gate_off": 1}
    assert split["opened_frames_in_frozen_test"] == 1058
