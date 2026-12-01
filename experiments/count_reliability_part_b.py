"""Count-reliability study, Part B: count ranges that hold on new cameras.

Frozen rules: docs/COUNT_RELIABILITY_PART_B_PROTOCOL.md. One fixed tracker
setting (gate off, the library's traffic preset) is replayed on the saved
detections of the finished venues. Each sequence is cut into fixed ten-second
windows; every window gets a reference count from the labels and a tracker
count, under the venue's own frozen counting rule. Two fixed methods turn the
calibration cameras' window errors into a 90% range, which is then checked on
cameras the fit has not seen.

Nothing is tuned and no detector runs. Datasets stay owner-local; only counts,
ranges and hashes are published.

  python -m experiments.count_reliability_part_b run --venue roundabouthd \
      --root <roundabouthd root> --out <dir> [--max-minutes 33]
  python -m experiments.count_reliability_part_b run --venue svmot --root <svmot test root> ...
  python -m experiments.count_reliability_part_b run --venue gram-rtm --root <gram-rtm root> ...
  python -m experiments.count_reliability_part_b run --venue urban1 --root <gram-rtm root> ...
  python -m experiments.count_reliability_part_b decide --out <dir>
  python -m experiments.count_reliability_part_b fit-b --out <dir>   (amendment 2026-12-01)

``run`` is resumable: finished sites are kept in ``<dir>/part_b.json``.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np

import experiments.gram_rtm_gate as gram
import experiments.urban1_gate as urban1
from experiments import svmot_gate as svmot
from experiments.count_reliability_part_a import (
    RHD_CAMERAS,
    SVMOT_SCENES,
    centres_of,
    load_rhd_boxes,
    replay_array,
    replay_rows,
    twice,
)
from experiments.roundabouthd_gate import LINES, crossings
from experiments.roundabouthd_threshold import LINE as C002_LINE
from experiments.roundabouthd_threshold import load_detections
from experiments.vehicle_motion_settings_dev import setting

# --- frozen choices ----------------------------------------------------------

SETTING = setting("gate_off")  # the library's traffic preset, fixed before this study
SETTING_LABEL = "gate_off"
WINDOW_SECONDS = 10
LEVEL = 0.90  # promised coverage of every range
BLOCK = 3  # windows per bootstrap block (30 seconds, within one sequence)
RESAMPLES = 2000
SEED = 20261201
LOW, HIGH = 0.85, 0.95  # pooled coverage must land in [LOW, HIGH]
SITE_FLOOR = 0.75  # and no site with enough windows may fall below this
MIN_SITE_WINDOWS = 10  # sites with fewer windows are reported, not held to the floor

RHD_FPS = 15
FPS_30 = 30  # SVMOT and GRAM-RTM state 30 fps; Urban1 states none and is treated as 30

CALIBRATION_SITES = (tuple(f"roundabouthd/{c}" for c in RHD_CAMERAS) +
                     tuple(f"svmot/{s}" for s in SVMOT_SCENES))
CHECK_SITES = tuple(f"gram-rtm/{s}" for s in gram.SEQUENCES) + ("urban1/Urban1",)
SITES = CALIBRATION_SITES + CHECK_SITES
METHODS = ("conformal", "bootstrap")
PART_A_RESULT = Path(__file__).parent / "count_reliability_part_a_v1_result.json"


# --- windows -------------------------------------------------------------------

def window_frames(fps: int) -> int:
    return fps * WINDOW_SECONDS


def window_counts(reference: list[int], predicted: list[int], frames: int, fps: int) -> list:
    """[reference, tracker] counts per whole window; a partial last window is dropped."""
    size = window_frames(fps)
    n = frames // size
    out = [[0, 0] for _ in range(n)]
    for col, events in enumerate((reference, predicted)):
        for f in events:
            w = (f - 1) // size
            if 0 <= w < n:
                out[w][col] += 1
    return out


def sequence_record(reference: list[dict], predicted: list[dict], frames: int, fps: int,
                    sha: str) -> dict:
    return {"frames": frames, "fps": fps, "reference_total": len(reference),
            "predicted_total": len(predicted), "output_sha256": sha,
            "windows": window_counts([e["frame"] for e in reference],
                                     [e["frame"] for e in predicted], frames, fps)}


# --- venues ------------------------------------------------------------------
# Each venue yields (site, compute); compute() returns {sequence: record}.

def roundabouthd_sites(root: Path):
    lines = dict(LINES, c002=C002_LINE)
    for cam in RHD_CAMERAS:
        def compute(cam=cam):
            frames = load_detections(root / "detection" / cam / "labels_xy")
            ref = crossings(centres_of(load_rhd_boxes(root / "labels" /
                                                      f"images{cam}_SCT_GT.txt")), lines[cam])
            boxes = twice(replay_rows, SETTING, frames)
            pred = crossings(centres_of(boxes), lines[cam])
            return {cam: sequence_record(ref, pred, len(frames), RHD_FPS, svmot.digest(boxes))}
        yield f"roundabouthd/{cam}", compute


def svmot_sites(root: Path):
    cache = root / "gate-cache"
    for scene, seqs in SVMOT_SCENES.items():
        def compute(seqs=seqs):
            out = {}
            for seq in seqs:
                frames, _, _ = svmot.seq_info(root, seq)
                receipt = json.loads((cache / f"{seq}-detections.json").read_text())
                path = cache / f"{seq}-detections.npy"
                if svmot.sha256(path) != receipt["detections_sha256"]:
                    raise ValueError("detections changed since they were computed")
                mask = svmot.road_mask(root, seq)
                line = tuple(tuple(p) for p in svmot.line_from_mask(mask)["line"])
                ref = svmot.count(centres_of(svmot.gt_boxes(svmot.load_gt(root, seq))), line, mask)
                boxes = twice(replay_array, SETTING, np.load(path), frames)
                pred = svmot.count(centres_of(boxes), line, mask)
                out[seq] = sequence_record(ref, pred, frames, FPS_30, svmot.digest(boxes))
            return out
        yield f"svmot/{scene}", compute


def gram_rtm_sites(root: Path):
    cache = root / "gate-cache"
    for seq, (frames, width, height) in gram.SEQUENCES.items():
        def compute(seq=seq, frames=frames, width=width, height=height):
            receipt = json.loads((cache / f"{seq}-detections.json").read_text())
            path = cache / f"{seq}-detections.npy"
            if gram.sha256(path) != receipt["detections_sha256"]:
                raise ValueError("detections changed since they were computed")
            ref_boxes = {(k + gram.EXPECTED_OFFSET, ident): b
                         for k, rows in gram.load_labels(root, seq).items() for ident, b in rows}
            excluded = gram.excluded_mask(root, seq)
            line = ((0.0, 0.5 * height), (float(width), 0.5 * height))
            ref = gram.count(centres_of(ref_boxes), line, excluded)["cancel"]
            centres = centres_of(twice(replay_array, SETTING, np.load(path), frames))
            pred = gram.count(centres, line, excluded)["cancel"]
            return {seq: sequence_record(ref, pred, frames, FPS_30, gram.digest(centres))}
        yield f"gram-rtm/{seq}", compute


def urban1_sites(root: Path):
    def compute():
        cache = root / "gate-cache"
        receipt = json.loads((cache / f"{urban1.SEQ}-detections.json").read_text())
        path = cache / f"{urban1.SEQ}-detections.npy"
        if gram.sha256(path) != receipt["detections_sha256"]:
            raise ValueError("detections changed since they were computed")
        excluded = urban1.excluded_mask(root)
        lines = [tuple(tuple(p) for p in v)
                 for v in urban1.two_lines(~excluded)["lines"].values()]
        ref_c = centres_of(urban1.reference_boxes(urban1.load_labels(root),
                                                  urban1.EXPECTED_OFFSET))
        boxes = twice(replay_array, SETTING, np.load(path), urban1.FRAMES)
        pred_c = centres_of(boxes)
        ref = [e for ln in lines for e in urban1.count(ref_c, ln, excluded)]  # both lines pooled
        pred = [e for ln in lines for e in urban1.count(pred_c, ln, excluded)]
        return {urban1.SEQ: sequence_record(ref, pred, urban1.FRAMES, FPS_30,
                                            svmot.digest(boxes))}
    yield "urban1/Urban1", compute


VENUES = {"roundabouthd": roundabouthd_sites, "svmot": svmot_sites,
          "gram-rtm": gram_rtm_sites, "urban1": urban1_sites}


# --- reproduction check ------------------------------------------------------------

def check_reproduced(results: dict, part_a: dict | None = None) -> dict:
    """Part A's gate-off output hashes and crossing totals must come out again."""
    if part_a is None:
        part_a = json.loads(PART_A_RESULT.read_text())["results"]
    problems = []
    for site, seqs in results.items():
        saved = part_a[site][SETTING_LABEL]
        for seq, r in seqs.items():
            if saved["output_sha256"].get(seq) != r["output_sha256"]:
                problems.append(f"{site} {seq}: output hash differs from Part A")
        ref = sum(r["reference_total"] for r in seqs.values())
        pred = sum(r["predicted_total"] for r in seqs.values())
        if (ref, pred) != (saved["tp"] + saved["fn"], saved["tp"] + saved["fp"]):
            problems.append(f"{site}: totals {ref}/{pred} differ from Part A "
                            f"{saved['tp'] + saved['fn']}/{saved['tp'] + saved['fp']}")
    return {"reproduced": not problems, "problems": problems}


# --- the two methods -------------------------------------------------------------

def errors_of(site_record: dict) -> list[int]:
    """Signed window errors (tracker minus reference), sequence by sequence."""
    return [p - r for seq in site_record.values() for r, p in seq["windows"]]


def blocks_of(site_record: dict) -> list[list[int]]:
    out = []
    for seq in site_record.values():
        e = [p - r for r, p in seq["windows"]]
        out += [e[i:i + BLOCK] for i in range(0, len(e), BLOCK)]
    return out


def conformal_fit(errors: list[int]) -> dict:
    """Split conformal on |error|: the ceil((n+1)*0.9)-th smallest is the half-width."""
    scores = sorted(abs(e) for e in errors)
    k = math.ceil((len(scores) + 1) * LEVEL)
    q = math.inf if k > len(scores) else float(scores[k - 1])
    return {"low": -q, "high": q}


def bootstrap_fit(blocks: list[list[int]]) -> dict:
    """Block bootstrap of signed errors: the average 5th and 95th percentiles."""
    rng = np.random.default_rng(SEED)
    n = sum(map(len, blocks))
    tail = (1 - LEVEL) / 2 * 100
    lows, highs = [], []
    for _ in range(RESAMPLES):
        drawn: list[int] = []
        while len(drawn) < n:
            drawn += blocks[int(rng.integers(len(blocks)))]
        lo, hi = np.percentile(np.asarray(drawn[:n], dtype=float), [tail, 100 - tail])
        lows.append(lo)
        highs.append(hi)
    return {"low": round(float(np.mean(lows)), 4), "high": round(float(np.mean(highs)), 4)}


def fit(results: dict, sites) -> dict:
    return {"conformal": conformal_fit([e for s in sites for e in errors_of(results[s])]),
            "bootstrap": bootstrap_fit([b for s in sites for b in blocks_of(results[s])])}


def coverage(errors: list[int], band: dict) -> dict:
    """A window is covered when the true count lies in [count - high, count - low],
    i.e. when low <= error <= high."""
    hit = sum(band["low"] <= e <= band["high"] for e in errors)
    return {"windows": len(errors), "covered": hit,
            "share": round(hit / len(errors), 4) if errors else None}


def stage_verdict(per_site: dict) -> dict:
    windows = sum(c["windows"] for c in per_site.values())
    covered = sum(c["covered"] for c in per_site.values())
    pooled = covered / windows if windows else None
    floor_sites = {s: c for s, c in per_site.items() if c["windows"] >= MIN_SITE_WINDOWS}
    below = sorted(s for s, c in floor_sites.items() if c["share"] < SITE_FLOOR)
    if pooled is None:
        outcome = "no windows"
    elif below or pooled < LOW:
        outcome = "breaks"
    elif pooled > HIGH:
        outcome = "too wide"
    else:
        outcome = "holds"
    return {"pooled": None if pooled is None else round(pooled, 4), "windows": windows,
            "sites_below_floor": below, "outcome": outcome}


def leave_one_site_out(results: dict, sites=CALIBRATION_SITES) -> dict:
    out = {}
    for method in METHODS:
        per_site, bands = {}, {}
        for held in sites:
            band = fit(results, [s for s in sites if s != held])[method]
            bands[held] = band
            per_site[held] = coverage(errors_of(results[held]), band)
        out[method] = {"bands": bands, "per_site": per_site, "verdict": stage_verdict(per_site)}
    return out


def check_stage(results: dict, sites=CHECK_SITES) -> dict:
    bands = fit(results, CALIBRATION_SITES)
    out = {}
    for method in METHODS:
        per_site = {s: coverage(errors_of(results[s]), bands[method]) for s in sites}
        out[method] = {"band": bands[method], "per_site": per_site,
                       "verdict": stage_verdict(per_site)}
    return out


def describe(results: dict) -> dict:
    out = {}
    for site in SITES:
        e = errors_of(results[site])
        ref = [r for seq in results[site].values() for r, _ in seq["windows"]]
        out[site] = {"windows": len(e), "reference_in_windows": sum(ref),
                     "mean_error": round(float(np.mean(e)), 4) if e else None,
                     "mean_abs_error": round(float(np.mean(np.abs(e))), 4) if e else None,
                     "largest_abs_error": int(max(map(abs, e))) if e else None}
    return out


def decide(results: dict, part_a: dict | None = None) -> dict:
    missing = [s for s in SITES if s not in results]
    if missing:
        raise ValueError(f"{len(missing)} sites not run yet, e.g. {missing[0]}")
    check = check_reproduced(results, part_a)
    if not check["reproduced"]:
        return {"stopped": "Part A not reproduced", **check}
    return {"reproduction": check, "describe": describe(results),
            "leave_one_site_out": leave_one_site_out(results),
            "check_sites": check_stage(results)}


# --- amendment 2026-12-01: Fit B, "with GRAM-RTM" -------------------------------

FIT_B_SITES = CALIBRATION_SITES + CHECK_SITES  # nine sites, windows pooled unweighted
PART_B_RESULT = Path(__file__).parent / "count_reliability_part_b_v1_result.json"


def fit_b(results: dict, published_check: dict | None = None) -> dict:
    """Fit B's ranges from the saved window errors, and a nine-site leave-one-out
    check that decides nothing. Fit A is refitted first and must equal the
    published band, so both fits come from the same windows."""
    missing = [s for s in FIT_B_SITES if s not in results]
    if missing:
        raise ValueError(f"{len(missing)} sites missing, e.g. {missing[0]}")
    fit_a = fit(results, CALIBRATION_SITES)
    if published_check is not None:
        for method in METHODS:
            if published_check[method]["band"] != fit_a[method]:
                raise ValueError(f"Fit A {method} band differs from the published one")
    return {"fit_a": fit_a, "fit_b": fit(results, FIT_B_SITES),
            "fit_b_windows": sum(len(errors_of(results[s])) for s in FIT_B_SITES),
            "nine_site_leave_one_out_development_only": leave_one_site_out(results, FIT_B_SITES)}


# --- driver --------------------------------------------------------------------------

def run(venue: str, root: Path, out: Path, max_minutes: float | None = None) -> dict:
    path = out / "part_b.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    start = time.monotonic()
    for site, compute in VENUES[venue](root):
        if site in results:
            continue
        if max_minutes and (time.monotonic() - start) / 60 > max_minutes:
            print("stopping: time limit reached", flush=True)
            return results
        results[site] = compute()
        path.write_text(json.dumps(results, indent=1))
        print(site, {q: (r["reference_total"], r["predicted_total"], len(r["windows"]))
                     for q, r in results[site].items()}, flush=True)
    print(venue, "complete", flush=True)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("run", "decide", "fit-b"))
    parser.add_argument("--venue", choices=tuple(VENUES))
    parser.add_argument("--root", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-minutes", type=float)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.step == "fit-b":
        saved = json.loads(PART_B_RESULT.read_text())
        result = {"amendment": "docs/COUNT_RELIABILITY_PART_B_PROTOCOL.md"
                               "#amendment-2026-12-01-a-second-labelled-fit-that-includes-gram-rtm",
                  "sites": list(FIT_B_SITES),
                  **fit_b(saved["results"], saved["check_sites"])}
        (args.out / "fit_b.json").write_text(json.dumps(result, indent=1))
        print(json.dumps(result, indent=1))
        return
    if args.step == "run":
        if args.venue is None or args.root is None:
            parser.error("run needs --venue and --root")
        run(args.venue, args.root, args.out, args.max_minutes)
    else:
        result = decide(json.loads((args.out / "part_b.json").read_text()))
        (args.out / "decision.json").write_text(json.dumps(result, indent=1))
        print(json.dumps({k: result[k] for k in ("leave_one_site_out", "check_sites")
                          if k in result} or result, indent=1)[:4000])


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
