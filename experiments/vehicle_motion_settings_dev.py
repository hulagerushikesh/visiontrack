"""Phase 1 development runs for the vehicle motion-settings study.

Rules: docs/VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md, frozen before the first
run. Everything here uses data the project has already used (RoundaboutHD,
SVMOT test scenes after their frozen test, MOT17 val-half, DanceTrack), so
the output is development evidence only. Results stay owner-local with the
datasets; only counts and hashes are published.

Four steps, each resumable (finished settings are kept in ``--out``):

    python -m experiments.vehicle_motion_settings_dev grid \
        --roundabout <roundabouthd root> --svmot <svmot test root> --out <dir>
    python -m experiments.vehicle_motion_settings_dev combined  (same arguments)
    python -m experiments.vehicle_motion_settings_dev guard --out <dir>
    python -m experiments.vehicle_motion_settings_dev decide --out <dir>

``--max-minutes`` stops starting new settings after that many minutes, so a
step can be split into laptop-sized sessions.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from experiments import svmot_gate as svmot
from experiments.roundabouthd_gate import LINES, crossings
from experiments.roundabouthd_threshold import LINE as C002_LINE
from experiments.roundabouthd_threshold import digest, load_detections, load_reference, match
from experiments.vehicle_motion_settings import (
    CANDIDATES,
    PIXEL_FLOOR_CHOICES,
    RATIO_REF_CHOICES,
    REFERENCES,
    make_tracker,
)
from visiontrack.detection.base import Detection

CAMERAS = ("c001", "c002", "c003", "c004")
MOT17_VIDEOS = ("MOT17-02", "MOT17-04", "MOT17-05", "MOT17-09", "MOT17-10", "MOT17-11", "MOT17-13")
HOTA_GUARD = 0.5  # MOT17 mean HOTA may fall by at most this much against gate on
HALF = 0.5  # share of gate off's extra correct crossings a candidate must recover
IDSW_LIMIT = 0.10  # SVMOT pooled ID switches may rise by at most 10% against gate on
# Simplest first, used only to break exact ties between candidates.
SIMPLICITY = ("pixel_floor", "scaled_ratio", "scaled_ratio_pixel_floor", "wh_box")


def setting(variant: str, pixel_floor: float | None = None,
            ratio_ref: float | None = None) -> dict:
    return {"variant": variant, "pixel_floor": pixel_floor, "ratio_ref": ratio_ref}


def label(s: dict) -> str:
    parts = [s["variant"]]
    if s["ratio_ref"] is not None:
        parts.append(f"ratio_ref={s['ratio_ref']}")
    if s["pixel_floor"] is not None:
        parts.append(f"pixel_floor={s['pixel_floor']}")
    return " ".join(parts)


def grid() -> list[dict]:
    """References, the W/H box, and each single-number candidate over its list."""
    return ([setting(v) for v in REFERENCES] + [setting("wh_box")] +
            [setting("scaled_ratio", ratio_ref=r) for r in RATIO_REF_CHOICES] +
            [setting("pixel_floor", pixel_floor=f) for f in PIXEL_FLOOR_CHOICES])


def build(s: dict, config=None):
    kwargs = {k: s[k] for k in ("pixel_floor", "ratio_ref") if s[k] is not None}
    return make_tracker(s["variant"], config, **kwargs)


# --- venues -----------------------------------------------------------------

def _replay_rows(s: dict, frames: list[list[dict]]) -> dict:
    tracker = build(s)
    centres = {}
    for index, rows in enumerate(frames):
        for o in tracker.update([Detection(np.array(r["xyxy"]), r["score"], r["class_id"])
                                 for r in rows]):
            x1, y1, x2, y2 = o.xyxy.tolist()
            centres[(index + 1, int(o.track_id))] = ((x1 + x2) / 2, (y1 + y2) / 2)
    return centres


def _replay_array(s: dict, array: np.ndarray, count: int) -> dict:
    tracker = build(s)
    by_frame: dict[int, list[Detection]] = {}
    for n, x1, y1, x2, y2, score, c in array:
        by_frame.setdefault(int(n), []).append(
            Detection(np.array([x1, y1, x2, y2]), float(score), int(c)))
    boxes = {}
    for n in range(1, count + 1):
        for o in tracker.update(by_frame.get(n, [])):
            boxes[(n, int(o.track_id))] = [float(v) for v in o.xyxy.tolist()]
    return boxes


def load_venues(roundabout: Path, svmot_root: Path) -> dict:
    lines = dict(LINES, c002=C002_LINE)
    rhd = {}
    for cam in CAMERAS:
        centres, _ = load_reference(roundabout / "labels" / f"images{cam}_SCT_GT.txt")
        rhd[cam] = {"frames": load_detections(roundabout / "detection" / cam / "labels_xy"),
                    "line": lines[cam], "reference": crossings(centres, lines[cam])}
    sv = {}
    cache = svmot_root / "gate-cache"
    for seq in svmot.TEST_SEQUENCES:
        frames, width, _ = svmot.seq_info(svmot_root, seq)
        receipt = json.loads((cache / f"{seq}-detections.json").read_text())
        path = cache / f"{seq}-detections.npy"
        if svmot.sha256(path) != receipt["detections_sha256"]:
            raise ValueError("detections changed since they were computed")
        mask = svmot.road_mask(svmot_root, seq)
        line = tuple(tuple(p) for p in svmot.line_from_mask(mask)["line"])
        ref_boxes = svmot.gt_boxes(svmot.load_gt(svmot_root, seq))
        sv[seq] = {"array": np.load(path), "count": frames, "width": width, "mask": mask,
                   "line": line, "ref_boxes": ref_boxes,
                   "reference": svmot.count(svmot.centres_of(ref_boxes), line, mask)}
    return {"roundabouthd": rhd, "svmot": sv}


def run_setting(s: dict, venues: dict) -> dict:
    """Crossings, IDs and output hashes for one setting; every replay done twice."""
    out = {"setting": s, "roundabouthd": {}, "svmot": {}}
    for cam, v in venues["roundabouthd"].items():
        first = _replay_rows(s, v["frames"])
        if digest(first) != digest(_replay_rows(s, v["frames"])):
            raise ValueError(f"repeatability mismatch: {label(s)} {cam}")
        result = match(v["reference"], crossings(first, v["line"]))
        out["roundabouthd"][cam] = {k: result[k] for k in ("tp", "fp", "fn")} | {
            "reference": len(v["reference"]), "public_ids": len({k[1] for k in first}),
            "output_sha256": digest(first)}
    for seq, v in venues["svmot"].items():
        first = _replay_array(s, v["array"], v["count"])
        if svmot.digest(first) != svmot.digest(_replay_array(s, v["array"], v["count"])):
            raise ValueError(f"repeatability mismatch: {label(s)} {seq}")
        result = svmot.match(v["reference"], svmot.count(svmot.centres_of(first), v["line"],
                                                         v["mask"]),
                             svmot.PX_FRACTION * v["width"])
        out["svmot"][seq] = result | {
            "reference": len(v["reference"]),
            "id_switches": svmot.id_switches(v["ref_boxes"], first, v["count"]),
            "public_ids": len({k[1] for k in first}), "output_sha256": svmot.digest(first)}
    out["pooled"] = pooled(out)
    return out


def pooled(result: dict) -> dict:
    rows = list(result["roundabouthd"].values()) + list(result["svmot"].values())
    p = {k: sum(r[k] for r in rows) for k in ("tp", "fp", "fn", "reference")}
    p["errors"] = p["fp"] + p["fn"]
    p["svmot_id_switches"] = sum(r["id_switches"] for r in result["svmot"].values())
    return p


# --- selection rules (frozen in the development record) ---------------------

def _closeness(s: dict) -> tuple:
    """Smaller is closer to the default: larger reference ratio, smaller floor."""
    return (-(s["ratio_ref"] or 0.0), s["pixel_floor"] or 0.0)


def rank_key(r: dict) -> tuple:
    p = r["pooled"]
    return (p["errors"], p["fp"], p["svmot_id_switches"], _closeness(r["setting"]))


def choose(results: list[dict], variant: str) -> dict:
    """The best value of one candidate's number, on development crossings only."""
    pool = [r for r in results if r["setting"]["variant"] == variant]
    if not pool:
        raise ValueError(f"no results for {variant}")
    return min(pool, key=rank_key)


def combined_setting(results: list[dict]) -> dict:
    """The combination uses each single candidate's chosen value; no grid of its own."""
    return setting("scaled_ratio_pixel_floor",
                   pixel_floor=choose(results, "pixel_floor")["setting"]["pixel_floor"],
                   ratio_ref=choose(results, "scaled_ratio")["setting"]["ratio_ref"])


def hota_points(value: float) -> float:
    """The evaluator reports HOTA as a fraction; the guard is in points."""
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"expected HOTA as a fraction, got {value}")
    return 100.0 * value


def carry_forward(results: list[dict], hota: dict[str, float]) -> dict:
    """Apply the frozen carry-forward rule.

    ``hota`` maps each chosen setting's label (and ``gate_on``) to its MOT17
    val-half mean HOTA in points (0-100), the scale the 0.5 guard is written in.
    """
    ref = {r["setting"]["variant"]: r["pooled"] for r in results
           if r["setting"]["variant"] in REFERENCES}
    on, off = ref["gate_on"], ref["gate_off"]
    gain = off["tp"] - on["tp"]
    allowance = max(2.0, 0.1 * gain)
    rows = []
    for variant in CANDIDATES:
        best = choose(results, variant)
        p, name = best["pooled"], label(best["setting"])
        recovered = (p["tp"] - on["tp"]) / gain if gain > 0 else 0.0
        checks = {
            "pedestrian_guard": hota[name] >= hota["gate_on"] - HOTA_GUARD,
            "recovers_half": recovered >= HALF,
            "false_within_allowance": p["fp"] - on["fp"] <= allowance,
            "id_switches_within_10pct": p["svmot_id_switches"] <= on["svmot_id_switches"] *
            (1 + IDSW_LIMIT),
        }
        rows.append({"setting": best["setting"], "label": name, "pooled": p,
                     "share_of_gate_off_gain": round(recovered, 4), "checks": checks,
                     "passes": all(checks.values())})
    passing = [r for r in rows if r["passes"]]
    winner = min(passing, key=lambda r: (r["pooled"]["errors"], r["pooled"]["fp"],
                                         r["pooled"]["svmot_id_switches"],
                                         SIMPLICITY.index(r["setting"]["variant"])),
                 default=None)
    return {"gate_on": on, "gate_off": off, "gate_off_gain": gain,
            "false_allowance": allowance, "candidates": rows,
            "carried_forward": winner["label"] if winner else None}


# --- pedestrian guard -------------------------------------------------------

def mot17_mean(s: dict) -> dict:
    import visiontrack.eval.mot17 as mot
    from visiontrack.datasets.cache import CachedSequence
    from visiontrack.datasets.splits import load_split
    from visiontrack.tracking.config import TrackerConfig

    split = load_split("mot17_val_half")
    original = mot.ByteTracker
    per_video = {}
    try:
        mot.ByteTracker = lambda cfg: build(s, cfg)
        for video in MOT17_VIDEOS:
            name = f"{video}-FRCNN"
            first, last = split.range_for(name, "val")
            frames = mot.run_sequence(CachedSequence(Path(f"data/cache/mot17/{name}.npz")),
                                      TrackerConfig(), first, last)
            metrics = mot.evaluate_frames(frames)
            per_video[video] = {k: round(float(v), 4) for k, v in metrics.items()
                                if isinstance(v, (int, float))}
    finally:
        mot.ByteTracker = original
    keys = ("HOTA", "IDF1", "MOTA")
    mean = {k: round(float(np.mean([per_video[v][k] for v in per_video])), 4) for k in keys}
    mean["IDSW"] = int(sum(per_video[v]["IDSW"] for v in per_video))
    return {"per_video": per_video, "mean_over_videos": mean}


def dancetrack_mean(s: dict) -> dict:
    import visiontrack.eval.mot17 as mot
    from visiontrack.datasets.cache import CachedSequence
    from visiontrack.tracking.config import TrackerConfig

    original = mot.ByteTracker
    per_video = {}
    try:
        mot.ByteTracker = lambda cfg: build(s, cfg)
        for det in sorted(Path("data/cache/dancetrack").glob("dancetrack*.npz")):
            if det.name.endswith(".emb.npz"):
                continue
            seq = CachedSequence(det)
            metrics = mot.evaluate_frames(mot.run_sequence(seq, TrackerConfig(), 1, len(seq)))
            per_video[det.stem] = {k: round(float(metrics[k]), 4)
                                   for k in ("HOTA", "IDF1", "MOTA", "IDSW")}
    finally:
        mot.ByteTracker = original
    mean = {k: round(float(np.mean([v[k] for v in per_video.values()])), 4)
            for k in ("HOTA", "IDF1", "MOTA")}
    return {"per_video": per_video, "mean_over_videos": mean}


# --- driver -----------------------------------------------------------------

def _load(out: Path, name: str) -> dict:
    path = out / name
    return json.loads(path.read_text()) if path.exists() else {}


def _save(out: Path, name: str, value: dict) -> None:
    (out / name).write_text(json.dumps(value, indent=1))


def run_venues(settings: list[dict], args) -> None:
    done = _load(args.out, "venues.json")
    todo = [s for s in settings if label(s) not in done]
    if not todo:
        print("nothing to do", flush=True)
        return
    venues = load_venues(args.roundabout, args.svmot)
    start = time.monotonic()
    for s in todo:
        if args.max_minutes and (time.monotonic() - start) / 60 > args.max_minutes:
            print("stopping: time limit reached", flush=True)
            break
        done[label(s)] = run_setting(s, venues)
        _save(args.out, "venues.json", done)
        print(label(s), done[label(s)]["pooled"], flush=True)


def chosen(out: Path) -> list[dict]:
    results = list(_load(out, "venues.json").values())
    return [choose(results, v)["setting"] for v in CANDIDATES]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("grid", "combined", "guard", "decide"))
    parser.add_argument("--roundabout", type=Path)
    parser.add_argument("--svmot", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-minutes", type=float)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.step == "grid":
        run_venues(grid(), args)
    elif args.step == "combined":
        run_venues([combined_setting(list(_load(args.out, "venues.json").values()))], args)
    elif args.step == "guard":
        guard = _load(args.out, "guard.json")
        for s in [setting("gate_on"), setting("gate_off"), setting("aspect_free_gate")] + \
                chosen(args.out):
            if label(s) not in guard:
                guard[label(s)] = mot17_mean(s)
                _save(args.out, "guard.json", guard)
                print("MOT17", label(s), guard[label(s)]["mean_over_videos"], flush=True)
    else:
        results = list(_load(args.out, "venues.json").values())
        guard = _load(args.out, "guard.json")
        hota = {k: hota_points(v["mean_over_videos"]["HOTA"]) for k, v in guard.items()}
        decision = carry_forward(results, hota)
        info = _load(args.out, "dancetrack.json")
        names = ["gate_on"] + ([decision["carried_forward"]] if decision["carried_forward"]
                               else [])
        by_label = {label(r["setting"]): r["setting"] for r in results}
        for name in names:
            if name not in info:
                info[name] = dancetrack_mean(by_label[name])
                _save(args.out, "dancetrack.json", info)
                print("DanceTrack", name, info[name]["mean_over_videos"], flush=True)
        decision["dancetrack_for_information"] = {k: v["mean_over_videos"]
                                                  for k, v in info.items()}
        _save(args.out, "decision.json", decision)
        print(json.dumps({k: decision[k] for k in ("gate_off_gain", "carried_forward")}))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
