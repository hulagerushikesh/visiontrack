"""Check every number in the gate paper against the saved results.

Two questions, asked of the paper as it stands:

1. Is each recorded result in the paper, with the same digits and in the same
   order? Every expected value is worked out here from a committed result file
   or, where the runner saved none, read from a protocol page in docs/.
2. Is there a number in the paper that no record explains? Those are listed, so
   a mistyped or left-over figure cannot hide.

The check looks at digits and their order, not at the wording, so sentences can
be rewritten freely. It does not see numbers written as words ("six crossings"),
numbers inside the two figures, or whether a sentence reads its number rightly.

Run from the repository root:  python paper/check_gate_paper_numbers.py
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper" / "visiontrack-gate.tex"
NUMBER = re.compile(r"(?<![\w.,/:-])\d+(?:,\d{3})*(?:\.\d+)?(?![\w])")
GAP = 230  # characters allowed between two numbers of one claim


@dataclass(frozen=True)
class Claim:
    """Numbers that must appear in this order, close together."""

    name: str
    numbers: tuple[str, ...]
    source: str


def strip_comments(tex: str) -> str:
    """Remove LaTeX comments, keeping an escaped percent sign."""
    lines = []
    for line in tex.splitlines():
        cut = re.search(r"(?<!\\)%", line)
        if cut is None:
            lines.append(line)
        elif line[: cut.start()].strip():
            lines.append(line[: cut.start()].rstrip())
    return "\n".join(lines) + "\n"


def body_text(tex: str) -> str:
    """Return the paper's own text, without the bibliography or layout numbers."""
    text = strip_comments(tex)
    text = text.split(r"\begin{abstract}", 1)[-1]
    text = text.split(r"\bibliographystyle", 1)[0]
    text = re.sub(
        r"\\(?:cite|label|ref|url|cmidrule\([^)]*\)|includegraphics\[[^]]*\])\{[^}]*\}", "", text
    )
    text = re.sub(
        r"\\setlength\{[^}]*\}\{[^}]*\}|\\begin\{tabular\}\{.*\}|\\multicolumn\{\d\}\{c\}", "", text
    )
    text = text.replace(r"\%", "%").replace(r"$\rightarrow$", " to ").replace("--", " to ")
    text = re.sub(r"\$?\\rightarrow\$?", " to ", text)
    return re.sub(r"\s+", " ", text)


def _load(name: str) -> dict:
    return json.loads((ROOT / "experiments" / f"{name}_result.json").read_text())


def _n(value: float, digits: int = 0) -> str:
    return f"{value:,.{digits}f}"


def _pct(part: float, whole: float, digits: int = 0) -> str:
    return _n(100 * part / whole, digits)


def _sum(blocks: list[dict]) -> dict[str, dict[str, int]]:
    keys = ("gate_on", "gate_off", "aspect_free_gate")
    out = {v: {k: sum(b[v][k] for b in blocks) for k in ("tp", "fp", "fn")} for v in keys}
    out["reference"] = {"n": sum(b["reference"] for b in blocks)}
    return out


def record_claims() -> list[Claim]:
    """Work out every result number from the committed result files."""
    out: list[Claim] = []

    def add(name: str, source: str, *numbers: str) -> None:
        out.append(Claim(name, numbers, source))

    on, off, free = "gate_on", "gate_off", "aspect_free_gate"
    fix = "scaled_ratio ratio_ref=0.3"

    # The four frozen tests.
    gram = _load("gram_rtm_gate_v1")["sequences"]
    svmot = _load("svmot_gate_v1")["sequences"]
    replay = _load("count_reliability_part_a_v1")["results"]
    way = _sum([s["main"]["cancel"] for s in gram.values()])
    first = _sum([s["crossings"] for s in svmot.values()])
    urban = _sum(
        [replay["urban1/Urban1"] | {"reference": replay["urban1/Urban1"][on]["reference"]}]
    )
    cams = {c: replay[f"roundabouthd/{c}"] for c in ("c001", "c003", "c004")}
    rhd = _sum([c | {"reference": c[on]["reference"]} for c in cams.values()])
    tests = {"motorway": way, "SVMOT": first, "Urban1": urban, "RoundaboutHD": rhd}
    for name, t in tests.items():
        add(
            f"Table II, {name}",
            "gate test results",
            _n(t["reference"]["n"]),
            _n(t[on]["fn"]),
            _n(t[off]["fn"]),
            _n(t[on]["fp"]),
            _n(t[off]["fp"]),
        )
        add(f"misses, {name}", "gate test results", _n(t[on]["fn"]), _n(t[off]["fn"]))
    add(
        "abstract, three tests",
        "gate test results",
        *(_n(t[v]["fn"]) for t in (way, first, urban) for v in (on, off)),
    )
    sizes = [t["reference"]["n"] for t in tests.values()]
    add("primary pooled reference and reduction", "gate test results",
        _n(sum(sizes)), _n(sum(t[on]["fn"]-t[off]["fn"] for t in tests.values())))
    add("smallest and largest test", "gate test results", _n(min(sizes)), _n(max(sizes)))
    switches = {v: sum(s["id_switches"][v] for s in svmot.values()) for v in (on, off)}
    add("SVMOT ID switches", "svmot_gate_v1", _n(switches[on]), _n(switches[off]))
    add(
        "SVMOT recovered",
        "svmot_gate_v1",
        _n(first[on]["fn"] - first[off]["fn"]),
        _n(first[on]["fn"]),
    )
    add("Urban1 recovered", "count_reliability_part_a_v1", _n(urban[on]["fn"] - urban[off]["fn"]))

    # Table III: total errors per unit.
    def errors(block: dict) -> list[str]:
        return [_n(block[v]["fp"] + block[v]["fn"]) for v in (on, off)]

    add(
        "Table III, motorway",
        "gram_rtm_gate_v1",
        *(e for s in gram.values() for e in errors(s["main"]["cancel"])),
    )
    units = [errors(s["crossings"]) for s in svmot.values()]
    for label, part in (("scene 5", units[:4]), ("scene 6", units[4:])):
        add(f"Table III, SVMOT {label}", "svmot_gate_v1", *(e for pair in part for e in pair))
    for c, block in cams.items():
        add(f"Table III, {c}", "count_reliability_part_a_v1", *errors(block))
    scene_six = _sum([s["crossings"] for s in list(svmot.values())[4:]])
    add(
        "scene 6 share",
        "svmot_gate_v1",
        _n(scene_six[on]["fn"] - scene_six[off]["fn"]),
        _n(first[on]["fn"] - first[off]["fn"]),
    )
    for at in ("at_40", "at_60"):
        line = _sum([s[at]["cancel"] for s in gram.values()])
        add(f"line {at}", "gram_rtm_gate_v1", _n(line[off]["fn"]), _n(line[on]["fn"]))

    # Extra SVMOT scenes, and what had been seen before.
    extra = _load("svmot_extra_scenes_v1")["sequences"]
    more = _sum([s["crossings"] for s in extra.values()])
    add(
        "extra scenes",
        "svmot_extra_scenes_v1",
        _n(len(extra)),
        _n(more["reference"]["n"]),
        _n(more[on]["fn"]),
        _n(more[off]["fn"]),
        _n(more[on]["fp"]),
        _n(more[off]["fp"]),
    )
    prior = _load("svmot_prior_use_v1")
    late = prior["frozen_test"]
    add(
        "frames after the last one seen",
        "svmot_prior_use_v1",
        _n(prior["last_seen_frame"]),
        _n(late[on]["missed"]["after_300"]),
        _n(late[off]["missed"]["after_300"]),
        _n(late["reference"]["after_300"]),
    )
    add("the 16 and the opened ones", "svmot_extra_scenes_v1", _n(len(extra)))

    # Spread over cameras and sites.
    spread = _load("camera_spread_v1")
    seen = spread["visiontrack"]
    cost = seen["sites"]["missed"]
    add(
        "abstract, pooled cost",
        "camera_spread_v1",
        _n(cost["saved"]),
        _n(cost["reference"]),
        _n(cost["drop_per_100"], 1),
    )
    add("range over sites", "camera_spread_v1", *(_n(x, 1) for x in cost["range"]))
    rows = {
        "cameras": [seen["cameras"][m] for m in ("missed", "total_errors")],
        "sites": [seen["sites"][m] for m in ("missed", "total_errors")],
        "equal": [seen["sites"][m]["equal_weight"] for m in ("missed", "total_errors")],
        "without two": [
            seen["sites"][m]["dependence"]["without_two"] for m in ("missed", "total_errors")
        ],
    }
    for name, pair in rows.items():
        add(
            f"Table IV, {name}",
            "camera_spread_v1",
            *(_n(x, 1) for row in pair for x in (row["drop_per_100"], *row["range"])),
        )
    add("resampling draws", "camera_spread_v1", _n(spread["draws"]))
    add(
        "cameras better",
        "camera_spread_v1",
        _n(seen["cameras"]["missed"]["direction"]["better"]),
        _n(seen["cameras"]["missed"]["units"]),
    )
    two = cost["dependence"]["without_two"]
    add(
        "two largest sites",
        "camera_spread_v1",
        _n(cost["saved"] - two["saved"]),
        _n(cost["saved"]),
        _n(two["drop_per_100"], 1),
    )
    add("crossings in the spread", "camera_spread_v1", _n(cost["reference"]))

    # Aspect-free gate.
    nano = _load("hard_scenes_second_detector_v1")
    small, large = nano["pooled"]["nano"], nano["pooled"]["yolox_x"]
    small_way = _sum(
        [s["main"]["cancel"] for s in _load("gram_rtm_second_detector_v1")["sequences"].values()]
    )
    add(
        "aspect-free, small detector",
        "second detector results",
        _n(small_way[free]["fn"]),
        _n(small_way[off]["fn"]),
        _n(small[free]["fn"]),
        _n(small[off]["fn"]),
    )
    add(
        "aspect-free on Urban1",
        "count_reliability_part_a_v1",
        _n(urban[on]["fn"] - urban[free]["fn"]),
        _n(urban[on]["fn"] - urban[off]["fn"]),
    )
    add(
        "aspect-free on the extra scenes",
        "svmot_extra_scenes_v1",
        _n(more[free]["fn"]),
        _n(more[off]["fn"]),
    )
    add("aspect-free on SVMOT", "svmot_gate_v1", _n(first[free]["fn"]))

    # Smaller detector.
    add(
        "abstract, small detector",
        "hard_scenes_second_detector_v1",
        _n(nano["gain_gate_off"]["nano"]["pooled"]),
        _n(small["reference"]),
        _n(nano["gain_gate_off"]["yolox_x"]["pooled"]),
    )
    add(
        "earlier gain",
        "hard_scenes_second_detector_v1",
        _n(nano["gain_gate_off"]["yolox_x"]["pooled"]),
    )
    for name in ("svmot_test", "svmot_extra", "urban1"):
        p = nano["sets"][name]["pooled"]
        add(
            f"Table V, {name}",
            "hard_scenes_second_detector_v1",
            _n(p["nano"]["reference"]),
            *(_n(p[d][v]["fn"]) for d in ("yolox_x", "nano") for v in (on, off)),
        )
    add(
        "Table V, pooled",
        "hard_scenes_second_detector_v1",
        _n(small["reference"]),
        *(_n(d[v]["fn"]) for d in (large, small) for v in (on, off)),
    )
    nano_ids = {
        v: sum(s[v] for t in nano["sets"].values() for s in _switch_blocks(t)) for v in (on, off)
    }
    add(
        "small detector, false and switches",
        "hard_scenes_second_detector_v1",
        _n(nano["gain_gate_off"]["nano"]["pooled"]),
        _n(small[on]["fp"]),
        _n(small[off]["fp"]),
        _n(nano_ids[on]),
        _n(nano_ids[off]),
    )
    g = nano["gain_gate_off"]
    add(
        "small detector, split",
        "hard_scenes_second_detector_v1",
        _n(g["nano"]["urban1"]),
        _n(g["yolox_x"]["urban1"]),
        _n(g["nano"]["svmot_test"] + g["nano"]["svmot_extra"]),
        _n(g["yolox_x"]["svmot_test"] + g["yolox_x"]["svmot_extra"]),
    )
    add(
        "small detector, share",
        "hard_scenes_second_detector_v1",
        _n(small[off]["fn"]),
        _pct(g["nano"]["pooled"], small[on]["fn"]),
        _pct(g["yolox_x"]["pooled"], large[on]["fn"]),
    )
    add(
        "covered vehicles",
        "hard_scenes_second_detector_v1",
        _n(small["covered"]),
        _n(small["reference"]),
        _n(large["covered"]),
    )
    add(
        "covered misses",
        "hard_scenes_second_detector_v1",
        *(_n(d[v]["fn_covered"]) for d in (small, large) for v in (on, off)),
        *(_n(d[v]["fn"] - d[v]["fn_covered"]) for d in (small, large) for v in (on, off)),
    )

    # Official ByteTrack.
    other = _load("second_tracker_v1")
    for name, block in other["reported_only"].items():
        add(
            f"Table VI, {name}",
            "second_tracker_v1",
            _n(other["sets"][name]["reference"]),
            _n(block["pooled"][on]["fn"]),
            _n(block["pooled"][off]["fn"]),
            _n(block["gap"]),
            _n(block["visiontrack_gap"]),
        )
    total = {
        v: sum(b["pooled"][v]["fn"] for b in other["reported_only"].values()) for v in (on, off)
    }
    add(
        "Table VI, pooled",
        "second_tracker_v1",
        _n(cost["reference"]),
        _n(total[on]),
        _n(total[off]),
        _n(other["pooled_gap"]),
        _n(other["visiontrack_pooled_gap"]),
    )
    add(
        "ByteTrack against ours",
        "second_tracker_v1",
        _n(other["pooled_gap"]),
        _n(other["visiontrack_pooled_gap"]),
        _n(other["visiontrack_pooled_gap"] / 2),
    )
    add("abstract, ByteTrack", "second_tracker_v1", _n(other["pooled_gap"]))
    add(
        "ByteTrack ID switches",
        "second_tracker_v1",
        *(
            _n(other["reported_only"][s]["id_switches"][v])
            for s in ("urban1", "svmot")
            for v in (on, off)
        ),
    )

    # Labelled boxes.
    boxes, scores = _load("svmot_label_boxes_v1"), _load("svmot_scores_v1")
    add(
        "abstract, labelled boxes",
        "svmot_label_boxes_v1",
        _n(boxes["gap"][off]),
        _n(boxes["pooled"]["reference"]),
    )
    add(
        "labelled boxes against ours",
        "svmot_label_boxes_v1",
        _n(boxes["gap"][off]),
        _n(boxes["earlier_gap"][off]),
    )
    add(
        "labelled sequences",
        "svmot_label_boxes_v1",
        _n(len(boxes["sequences"])),
        _n(boxes["pooled"]["reference"]),
    )
    add(
        "Table VII, our detector",
        "SVMOT gate results",
        *(_n(first[v]["fn"] + more[v]["fn"]) for v in (on, off, free)),
    )
    for name, block in (("score 1.0", boxes), ("original scores", scores)):
        add(
            f"Table VII, {name}",
            "labelled-box results",
            *(_n(block["pooled"][v]["fn"]) for v in (on, off, free)),
        )
    low = scores["reported_only"]["low_score_boxes"]["below_0.5"]
    add(
        "low scores",
        "svmot_scores_v1",
        _pct(low, sum(s["label_boxes"] for s in scores["sequences"].values()), 2),
    )
    stage = scores["reported_only"]["second_stage_matches"]
    if {round(v, -2) for v in stage.values()} != {1100}:
        raise SystemExit("'about 1,100 matches' no longer describes the record")
    add("second-stage matches", "svmot_scores_v1", "1,100")

    # Why the gate refuses.
    why = _load("gate_miss_explanation_v1")
    saved = [
        r["refusal"]
        for s in why["venues"]["SVMOT"].values()
        for r in s["rows"]
        if r["rescued_by_gate_off"]
    ]
    if any(r["frames_before_crossing"] != 0 or r["driver"] != "aspect" for r in saved):
        raise SystemExit(
            "a recovered SVMOT crossing was not refused on its own frame for its shape"
        )
    add(
        "shape share of the refusals",
        "gate_miss_explanation_v1",
        _n(len(saved)),
        _n(100 * statistics.median(r["share"]["aspect"] for r in saved)),
    )
    add(
        "all refusals",
        "gate_miss_explanation_v1",
        *(
            _pct(
                why["pooled"][s]["driver_of_all_refusals"]["aspect"],
                why["pooled"][s]["all_refusals"],
            )
            for s in ("SVMOT", "GRAM-RTM")
        ),
    )
    side = _load("urban1_aspect_lag_v1")["summary"]["caught_by_gate_off_only"]
    add(
        "Urban1, sideways",
        "urban1_aspect_lag_v1",
        _n(side["crossings"]),
        _n(side["driver"]["centre_x"]),
        _n(side["median_height_px"]),
    )

    # The check from labels alone.
    limits = _load("gate_limits_v1")
    between, within = limits["between_cameras"], limits["within_cameras"]
    add(
        "between cameras",
        "gate_limits_v1",
        _n(len(limits["cameras"])),
        f"{between['rank_correlation'] - 1e-4:.2f}",
        _n(between["p"], 2),
        _n(limits["cameras"]["M-30-HD"]["flagged_per_100"]),
    )
    add(
        "within cameras",
        "gate_limits_v1",
        _n(within["group"]),
        _n(limits["reported_only"]["found_only_with_gate"]["group"]),
        _n(within["group"]),
        _n(within["flagged"]),
        _n(within["expected_if_unrelated"]),
        _n(within["odds_ratio"], 1),
    )
    if within["p"] >= 1e-6:
        raise SystemExit("the within-camera p value is no longer below 10^-6")
    add("missed by both", "gate_limits_v1", _n(limits["reported_only"]["missed_by_both"]["p"], 2))
    add(
        "flagged for shape",
        "gate_limits_v1",
        _n(limits["pooled"]["largest_part"]["aspect"]),
        _n(limits["pooled"]["flagged"]),
    )
    gram_cams = [limits["cameras"][c] for c in ("M-30", "M-30-HD", "Urban1")]
    got = sum(c["recovered"] for c in gram_cams), sum(c["recovered_and_flagged"] for c in gram_cams)
    add(
        "where the link comes from",
        "gate_limits_v1",
        _n(within["flagged"] - got[1]),
        _n(within["group"] - got[0]),
        _n(got[1]),
        _n(got[0]),
    )

    # A gate that allows for shape.
    dev = [replay[k] for k in replay if k.startswith(("roundabouthd/", "svmot/"))]
    add(
        "development",
        "count_reliability_part_a_v1",
        _n(sum(b[on]["fn"] - b[fix]["fn"] for b in dev)),
        _n(sum(b[on]["fn"] - b[off]["fn"] for b in dev)),
    )
    test = _load("scaled_ratio_extra_scenes_v1")["results"]
    seen_x, seen_n = test["yolox_x"]["prediction"], test["yolox_nano"]["prediction"]
    pool = seen_x["pooled"]
    add(
        "fix, frozen rule",
        "scaled_ratio_extra_scenes_v1",
        _n(len(extra)),
        _n(seen_x["gate_off_gain"]),
        _n(seen_x["recovered"]),
        _n(pool["candidate"]["fp"]),
        _n(pool[on]["fp"]),
        _n(pool[off]["fp"]),
        *(_n(pool[v]["id_switches"]) for v in ("candidate", on, off)),
    )
    add("aspect-free there", "svmot_extra_scenes_v1", _n(more[on]["fn"] - more[free]["fn"]))
    add(
        "fix, small detector",
        "scaled_ratio_extra_scenes_v1",
        _n(seen_n["recovered"]),
        _n(seen_n["gate_off_gain"]),
        _n(seen_n["pooled"]["candidate"]["fp"]),
        _n(seen_n["pooled"][on]["fp"]),
    )
    back = {
        k: (replay[k][on]["fn"] - replay[k][fix]["fn"], replay[k][on]["fn"] - replay[k][off]["fn"])
        for k in ("urban1/Urban1", "gram-rtm/M-30", "gram-rtm/M-30-HD")
    }
    road = [sum(back[k][i] for k in back if k.startswith("gram")) for i in (0, 1)]
    street = back["urban1/Urban1"]
    add("fix on GRAM-RTM", "count_reliability_part_a_v1", *map(_n, street), *map(_n, road))
    both = [street[i] + road[i] for i in (0, 1)]
    add(
        "abstract, fix",
        "fix results",
        _n(seen_x["recovered"]),
        _n(seen_x["gate_off_gain"]),
        *map(_n, both),
    )
    add(
        "fix as shares",
        "fix results",
        _pct(seen_x["recovered"], seen_x["gate_off_gain"]),
        _pct(*both),
    )
    wrong = {v: sum(replay[k][v]["fp"] + replay[k][v]["fn"] for k in back) for v in (off, fix)}
    add(
        "fix, total errors",
        "fix results",
        _n(wrong[off]),
        _n(wrong[fix]),
        _n(len(extra)),
        _n(pool[off]["errors"]),
        _n(pool["candidate"]["errors"]),
    )

    # Wider limits.
    width = _load("gate_width_v1")
    curve = {s: width["pooled"][s] for s in ("all", "roundabouthd", "svmot_test", "svmot_extra")}
    fewest = curve["all"]["limits"]["no gate"]["errors"]
    if min(v["errors"] for v in curve["all"]["limits"].values()) != fewest:
        raise SystemExit("a wider limit now beats gate off")

    def regained(limit: str) -> list[str]:
        r = {s: c["limits"][limit]["recovered"] for s, c in curve.items()}
        svmot_both = r["svmot_test"] + r["svmot_extra"]
        return [_n(x) for x in (r["roundabouthd"], svmot_both, r["all"])]

    add("wider limits, crossings", "gate_width_v1", _n(curve["all"]["reference"]))
    for limit, row in curve["all"]["limits"].items():
        judged = [] if limit == "no gate" else [_n(row["refused_per_1000"], 1)]
        label = [] if limit == "no gate" else [limit]
        add(
            f"Table VIII, {limit}",
            "gate_width_v1",
            *label,
            _n(row["fn"]),
            _n(row["fp"]),
            *regained(limit),
            *judged,
        )
    widest = curve["all"]["limits"]["50"]
    add(
        "widest limit",
        "gate_width_v1",
        "50",
        _pct(widest["recovered"], curve["all"]["gain"]),
        _n(widest["fn"] - curve["all"]["limits"]["no gate"]["fn"]),
    )
    middle, whole = regained("18.47"), regained("no gate")
    add("the two sets", "gate_width_v1", "18.47", middle[0], whole[0], middle[1], whole[1])
    own = width["development_only"]["c002"]
    add(
        "development camera",
        "gate_width_v1",
        "50",
        _n(own["limits"]["50"]["recovered"]),
        _n(own["gain"]),
    )

    # Lower frame rates.
    slow, wide = _load("frame_rate_v1"), _load("slow_video_gate_v1")
    full = slow["cost_at_full_rate"]

    def right(rate: str) -> list[str]:
        p = slow["pooled"][rate]
        return [_pct(p["runs"][v]["tp"], p["reference"], 1) for v in (on, free, off)]

    def widened(view: str, rate: str) -> str:
        return _n(wide["views"][view]["by_rate"][rate]["cost_per_100"], 1)

    usual = {r: _n(b["cost_per_100"], 1) for r, b in slow["by_rate"].items()}
    add(
        "abstract, slow video",
        "frame-rate results",
        "30",
        "10",
        _n(full),
        _n(slow["by_rate"]["10"]["cost_per_100"]),
        _n(wide["views"]["wide"]["by_rate"]["10"]["cost_per_100"]),
    )
    add("Table IX, 30", "frame_rate_v1", "30", *right("30"), *[_n(full, 1)] * 3)
    for r in ("15", "10"):
        add(
            f"Table IX, {r}",
            "frame-rate results",
            r,
            *right(r),
            usual[r],
            widened("timed", r),
            widened("wide", r),
        )
    add("Table IX, 5", "frame_rate_v1", "5", *right("5"), usual["5"])
    add(
        "limits in seconds",
        "frame_rate_v1",
        *(_n(slow["settings_in_seconds"]["by_rate"][r]["cost_per_100"], 1) for r in ("15", "10")),
    )
    share = [
        _n(100 * (p["runs"][on]["fn"] - p["runs"][free]["fn"]) / p["gate_off_gain"])
        for p in (slow["pooled"][r] for r in ("30", "15", "10"))
    ]
    add("aspect-free when slower", "frame_rate_v1", share[0], "30", share[1], "15", share[2], "10")
    runs = [slow["pooled"][r]["runs"][on] for r in ("30", "15", "10")]
    add(
        "refusals, new and confirmed",
        "frame_rate_v1",
        _n(runs[0]["new_refused_per_1000"]),
        "1,000",
        "30",
        _n(runs[1]["new_refused_per_1000"]),
        "15",
        _n(runs[2]["new_refused_per_1000"]),
        "10",
        *(_n(x["confirmed_refused_per_1000"] + 1e-9) for x in runs),
    )
    add(
        "timed and wide",
        "slow_video_gate_v1",
        widened("timed", "15"),
        "15",
        widened("timed", "10"),
        "10",
        widened("wide", "15"),
        widened("wide", "10"),
        _n(full, 1),
        "30",
    )
    add(
        "timed, aspect-free",
        "slow_video_gate_v1",
        widened("timed_aspect_free", "15"),
        widened("timed_aspect_free", "10"),
    )
    add(
        "the wide gate refuses little",
        "slow_video_gate_v1",
        "10",
        _n(wide["pooled"]["10"]["runs"]["wide_gate_on"]["new_refused_per_1000"]),
        "1,000",
        _n(runs[0]["new_refused_per_1000"]),
        "30",
    )
    return out


def _switch_blocks(block: dict) -> list[dict]:
    """Return the ID-switch counts of one set, by sequence where there are several."""
    runner = block["frozen_runner"]
    if "sequences" in runner:
        return [s["id_switches"] for s in runner["sequences"].values()]
    return [runner["result"]["id_switches"]]


# Numbers whose record is a page, not a result file: (name, page, text that must
# be on the page, numbers in the paper).
PAGES: list[tuple[str, str, tuple[str, ...], tuple[str, ...]]] = [
    (
        "Urban1 ID switches",
        "docs/GRAM_RTM_URBAN1_TEST_PROTOCOL.md",
        ("2,694", "2,212"),
        ("2,694", "2,212"),
    ),
    ("Urban1 allowance", "docs/GRAM_RTM_URBAN1_TEST_PROTOCOL.md", ("allowance of 5.7",), ("5.7",)),
    (
        "Table III, Urban1",
        "docs/GRAM_RTM_URBAN1_TEST_PROTOCOL.md",
        ("37 → 32", "33 → 24, 35 → 24, 33 → 21, 39 → 24"),
        ("37", "32", "33", "24", "35", "24", "33", "21", "39", "24"),
    ),
    (
        "SVMOT frames seen",
        "docs/SVMOT_GATE_TEST_PROTOCOL.md",
        ("1,058 of the 8,250",),
        ("1,058", "8,250"),
    ),
    (
        "fourth camera",
        "docs/REAL_TRAFFIC_EVIDENCE_GATE.md",
        ("93 reference crossings",),
        ("53", "6", "93"),
    ),
    (
        "MOT17",
        "docs/ASPECT_GATE_DEVELOPMENT.md",
        ("| 47.78 |", "| 47.97 |", "| 190 |", "| 185 |"),
        ("47.78", "47.97", "190", "185"),
    ),
    (
        "limits by hand",
        "docs/GATE_LIMITS_PREDICTION.md",
        ("0.324", "0.031", "| 0.41 | 79% |", "| 1.5 | 22% |"),
        ("0.32", "0.03", "79", "0.41", "22", "1.5"),
    ),
    (
        "forecast",
        "docs/FRAME_RATE_PROTOCOL.md",
        ("| 15 | 18 to 35 |", "| 10 | 30 to 55 |"),
        ("18", "35", "15", "30", "55", "10"),
    ),
    (
        "supplied boxes",
        "docs/REAL_TRAFFIC_EVIDENCE_GATE.md",
        ("about 21 per frame", "scores 0.30 and above"),
        ("0.30", "21"),
    ),
    (
        "FairMOT, Table 7",
        "docs/GATE_PAPER_FACT_SHEET.md",
        ("IDF1 70.3, 435 ID switches", "71.8 and 342"),
        ("435", "342", "70.3", "71.8"),
    ),
    (
        "corrected labels",
        "docs/ROUNDABOUTHD_CORRECTED_LABELS_PROTOCOL.md",
        ("removes 26 duplicate rows", "Every count is the same"),
        ("26",),
    ),
    ("Table I, motorway", "docs/GATE_PAPER_FACT_SHEET.md", ("16,910",), ("2", "16,910")),
    ("Table I, Urban1", "docs/GATE_PAPER_FACT_SHEET.md", ("23,435",), ("23,435",)),
    ("Table I, SVMOT", "docs/GATE_PAPER_FACT_SHEET.md", ("8,250",), ("2", "9", "8,250")),
    ("Table I, RoundaboutHD", "docs/GATE_PAPER_FACT_SHEET.md", ("27,000",), ("3", "27,000")),
]

# Settings, definitions and units: numbers that are not results. Each phrase was
# read by hand on 2026-12-27, and needs its words, so that a wrong result cannot
# pass as a setting. A reworded sentence has to be updated here on purpose.
SETTINGS = (
    r"95% (?:range|chi-square|bootstrap confidence interval|confidence intervals)",
    r"exceeds 9\.4877, the 95% chi-square|same 9\.4877 limit|from 9\.4877 to 50 ",
    r"limit 7\.8147",
    # Method constants from src/visiontrack/core/kalman.py and the named protocols.
    r"d\^2=",
    r"\$10\^\{-2\}\$ and \$10\^\{-5\}\$",
    r"3\.9% of frame width",
    r"three frames and 150 pixels",
    r"the 5 FPS condition",
    r"13\.28 and 18\.47, the 99% and 99\.9% chi-square",
    r"and 50, the number used by",
    r"a 2020 AI City|A 2021 system",
    r"In December 2026, after",
    r"about 30 web queries",
    r"at least 0\.5 are matched|from 0\.1 to 0\.5 can|score of 0\.6\.",
    r"fixed 0\.1 in absolute",
    r"640-pixel|416-pixel|floor of 0\.1",
    r"no more than 2 or 10%|more than 2 on|a 10% rise",
    r"at 40% and 60% of the frame height",
    r"(?:all|of the|SVMOT's|SVMOT,) 25 (?:SVMOT )?seq(?:uences|\.)",
    r"\(25 sequences\)|refused per 1,000 judged",
    r"16 (?:further|supporting)|two of the 16 |the 16 SVMOT",
    r"Of 19 units, 14 improved",
    r"\$\\le\$2\)|RoundaboutHD \(0\)",
    r"SVMOT, [24] (?:test|further) scenes",
    r"scenes? [2-6]\b|SVMOT, 2 scenes, 9 seq|(?:12|3) cameras|[79] sites",
    r"IoU at least 0\.5|within 15 frames|below 0\.5|a score of 1\.0|score 1\.0",
    r"\$a/0\.3\$|value 0\.3 was",
    r"per 100\b|of 1,000 pairings",
    r"to 15, 10 and 5, ran|thinned to 15 and 10 frames",
    r"frame 300, had been|\$p<10\^\{-6\}\$|\$n\^2\$",
    r"at (?:least )?(?:30|15|10|5)(?: and 10)? (?:frames a second|higher than|under the)",
    r"at 5 (?:was not readable|\(Table)",
    r"at 15 and 10\b|; 5 was not readable|at 30 frames|at 30\.|at 30 to|at 15\b|at 10\b",
    r"from 30 to 10 frames a second|At 30 frames|5 \(not readable\)",
)


def page_claims() -> list[Claim]:
    out = []
    for name, page, needed, numbers in PAGES:
        text = (ROOT / page).read_text()
        gone = [n for n in needed if n not in text]
        if gone:
            raise SystemExit(f"{page} no longer contains {gone} ({name})")
        out.append(Claim(name, numbers, page))
    return out


def find(text: str, claim: Claim) -> list[list[tuple[int, int]]]:
    """Return the places of a claim's numbers, for every time it is stated."""
    tokens = [(m.start(), m.end(), m.group()) for m in NUMBER.finditer(text)]
    found = []
    for i, (_, end, value) in enumerate(tokens):
        if value != claim.numbers[0]:
            continue
        spans, last, k = [(tokens[i][0], end)], end, i + 1
        for wanted in claim.numbers[1:]:
            while k < len(tokens) and tokens[k][2] != wanted and tokens[k][0] - last <= GAP:
                k += 1
            if k >= len(tokens) or tokens[k][2] != wanted or tokens[k][0] - last > GAP:
                break
            spans.append(tokens[k][:2])
            last, k = tokens[k][1], k + 1
        else:
            found.append(spans)
    return found


def check(tex: str) -> tuple[list[Claim], list[str], int]:
    """Return missing claims, unexplained numbers in context, and the number count."""
    text = body_text(tex)
    explained: set[tuple[int, int]] = set()
    missing = []
    for claim in [*record_claims(), *page_claims()]:
        places = find(text, claim)
        if not places:
            missing.append(claim)
        explained.update(span for spans in places for span in spans)
    every = [m.span() for m in NUMBER.finditer(text)]
    phrases = [m.span() for p in SETTINGS for m in re.finditer(p, text)]
    explained.update(n for n in every if any(a <= n[0] and n[1] <= b for a, b in phrases))
    loose = [text[max(0, a - 45) : b + 30] for a, b in every if (a, b) not in explained]
    return missing, loose, len(every)


def main() -> int:
    missing, loose, total = check(PAPER.read_text())
    for claim in missing:
        print(f"NOT IN THE PAPER  {claim.name}: {' / '.join(claim.numbers)}  [{claim.source}]")
    for context in loose:
        print(f"NO RECORD         ...{context}...")
    print(
        f"{total} numbers read; {len(missing)} results missing, "
        f"{len(loose)} numbers without a record"
    )
    return 1 if missing or loose else 0


if __name__ == "__main__":
    sys.exit(main())
