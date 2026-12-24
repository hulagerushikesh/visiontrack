"""Do the gate's own limits predict where it costs crossings? (study S4)

Method and readings: docs/GATE_LIMITS_PREDICTION.md. The measured losses were
already published, so this checks an explanation; it is not a frozen test.

``predict`` follows each labelled vehicle with the library's own filter and
flags the reference crossings whose vehicle breaks the gate's limit. It never
reads a detection or a tracker result. ``replay`` repeats the published gate-on
and gate-off runs to learn which crossings each one missed. ``compare`` puts the
two side by side. ``explore`` was added after the comparison: it asks whether the
timing of the refusals matters. Rows that name label frames stay owner-local.

  python -m experiments.gate_limits predict --data <folder of the intakes> --rows <local dir>
  python -m experiments.gate_limits replay  --data <...> --rows <local dir> [--venue svmot]
  python -m experiments.gate_limits compare --rows <local dir>
  python -m experiments.gate_limits explore --data <...> --rows <local dir>
"""
from __future__ import annotations

import argparse
import json
from math import comb, sqrt
from pathlib import Path

import numpy as np

import experiments.gram_rtm_gate as gram
import experiments.svmot_gate as svmot
import experiments.urban1_gate as urban1
from experiments import camera_spread
from experiments.count_reliability_part_a import (
    average_ranks,
    centres_of,
    load_rhd_boxes,
    replay_array,
    replay_rows,
    spearman,
)
from experiments.gate_miss_explanation import TERMS, match_pairs
from experiments.roundabouthd_gate import LINES, crossings
from experiments.roundabouthd_threshold import MAX_FRAMES as RHD_MAX_FRAMES
from experiments.roundabouthd_threshold import MAX_PX as RHD_MAX_PX
from experiments.roundabouthd_threshold import load_detections
from experiments.svmot_extra_scenes import SEQUENCES as SVMOT_EXTRA
from experiments.vehicle_motion_settings_dev import setting
from visiontrack.core.geometry import iou_matrix, xyah_to_xyxy, xyxy_to_xyah
from visiontrack.core.kalman import KalmanBoxTracker, chi2_gating_threshold
from visiontrack.tracking.config import TrackerConfig

HERE = Path(__file__).resolve().parent
PREDICTION = HERE / "gate_limits_v1_prediction.json"
RESULT = HERE / "gate_limits_v1_result.json"
EXPLORATION = HERE / "gate_limits_v1_exploration.json"
GATE = chi2_gating_threshold(4)
MIN_IOU = TrackerConfig().match_iou_thresh
MAX_GAP = TrackerConfig().max_age  # frames without a label before the filter starts again
VARIANTS = ("gate_on", "gate_off")
SHUFFLES, SEED = 100_000, 20261224
LEVEL = 0.05
WINDOWS = (0, 3, 10, 30)  # exploration only: frames before the line that count as a flag


# --- what the gate allows ------------------------------------------------------------

def hand_limits() -> dict:
    """The ratio limits from the noise settings alone, treating the ratio as a slow drift."""
    q, r = 0.01 ** 2, 0.1 ** 2
    p = (q + sqrt(q * q + 4 * q * r)) / 2
    jump = sqrt(GATE * (p + r))
    return {"sudden": jump, "gain": p / (p + r), "steady_per_frame": jump * p / (p + r)}


def settled(kf: KalmanBoxTracker, box: np.ndarray, frames: int = 300):
    """Prediction for the next frame after ``frames`` identical boxes."""
    mean, cov = kf.initiate(box)
    for _ in range(frames):
        mean, cov = kf.update(*kf.predict(mean, cov), box)
    return kf.predict(mean, cov)


def code_limits(height: float = 100.0, ratio: float = 1.5) -> dict:
    """The same limits measured on the library's filter."""
    kf = KalmanBoxTracker()
    box = np.array([0.0, 0.0, ratio, height])
    _, spread = kf.project(*settled(kf, box))
    limit = np.sqrt(GATE * np.diag(spread))

    def refused(step: float) -> bool:
        mean, cov = kf.initiate(box)
        for n in range(1, 301):
            now = box + np.array([0.0, 0.0, step * n, 0.0])
            mean, cov = kf.predict(mean, cov)
            if kf.gating_distance(mean, cov, now)[0] > GATE:
                return True
            mean, cov = kf.update(mean, cov, now)
        return False

    low, high = 0.0, 1.0
    for _ in range(30):
        middle = (low + high) / 2
        low, high = (low, middle) if refused(middle) else (middle, high)
    return {"sudden": float(limit[2]), "steady_per_frame": high,
            "position_heights": float(limit[0] / height)}


# --- the labelled vehicles -------------------------------------------------------------

def refusals(boxes: dict[int, list[float]], kf: KalmanBoxTracker | None = None) -> tuple:
    """Frames where one vehicle's own label breaks the gate, and the frames tested.

    ``boxes`` maps frame to [x1, y1, x2, y2]. Returns ({frame: largest part}, tested).
    """
    kf = kf or KalmanBoxTracker()
    found: dict[int, str] = {}
    tested, last, mean, cov = 0, None, None, None
    for frame in sorted(boxes):
        corners = np.asarray(boxes[frame], dtype=float)
        if corners[2] <= corners[0] or corners[3] <= corners[1]:
            continue  # clipped away: no shape to measure
        box = xyxy_to_xyah(corners[None])[0]
        if last is None or frame - last > MAX_GAP:
            mean, cov = kf.initiate(box)
        else:
            for _ in range(frame - last):
                mean, cov = kf.predict(mean, cov)
            tested += 1
            if kf.gating_distance(mean, cov, box)[0] > GATE and \
                    iou_matrix(xyah_to_xyxy(mean[None, :4]), corners[None])[0, 0] >= MIN_IOU:
                centre, spread = kf.project(mean, cov)
                parts = (box - centre) ** 2 / np.diag(spread)
                found[frame] = TERMS[int(np.argmax(parts))]
            mean, cov = kf.update(mean, cov, box)
        last = frame
    return found, tested


def by_vehicle(boxes: dict) -> dict:
    out: dict[int, dict[int, list[float]]] = {}
    for (frame, ident), box in boxes.items():
        out.setdefault(ident, {})[frame] = box
    return out


def flag(event: dict, found: dict, lookback: int) -> str | None:
    """Largest part of the last refusal in the second up to the crossing, if any."""
    for frame in range(event["frame"], event["frame"] - lookback - 1, -1):
        if frame in found.get(event["id"], {}):
            return found[event["id"]][frame]
    return None


# --- venues ------------------------------------------------------------------------------

def roundabouthd(data: Path):
    root = data / "roundabouthd-intake-v1"
    for cam, line in LINES.items():
        labels = load_rhd_boxes(root / "labels" / f"images{cam}_SCT_GT.txt")

        def tracked(variant, cam=cam):
            frames = load_detections(root / "detection" / cam / "labels_xy")
            boxes = replay_rows(setting(variant), frames)
            return boxes, svmot.digest(boxes)
        yield {"camera": cam, "unit": cam, "lookback": 15, "labels": labels,
               "count": lambda c, line=line: [crossings(c, line)], "tracked": tracked,
               "max_px": RHD_MAX_PX, "max_frames": RHD_MAX_FRAMES}


def _array_runner(cache: Path, unit: str, frames: int, digest):
    def tracked(variant):
        receipt = json.loads((cache / f"{unit}-detections.json").read_text())
        path = cache / f"{unit}-detections.npy"
        if svmot.sha256(path) != receipt["detections_sha256"]:
            raise ValueError(f"{unit}: detections changed since they were computed")
        boxes = replay_array(setting(variant), np.load(path), frames)
        return boxes, digest(boxes)
    return tracked


def motorway(data: Path):
    root = data / "gram-rtm-intake-v1"
    for seq, (frames, width, height) in gram.SEQUENCES.items():
        labels = {(k + gram.EXPECTED_OFFSET, ident): box
                  for k, rows in gram.load_labels(root, seq).items() for ident, box in rows}
        excluded = gram.excluded_mask(root, seq)
        line = ((0.0, 0.5 * height), (float(width), 0.5 * height))
        yield {"camera": seq, "unit": seq, "lookback": 30, "labels": labels,
               "count": lambda c, line=line, excluded=excluded:
                   [gram.count(c, line, excluded)["cancel"]],
               "tracked": _array_runner(root / "gate-cache", seq, frames,
                                        lambda b: gram.digest(centres_of(b))),
               "max_px": gram.PX_FRACTION * width, "max_frames": gram.MAX_FRAMES}


def urban(data: Path):
    root = data / "gram-rtm-intake-v1"
    excluded = urban1.excluded_mask(root)
    lines = [tuple(tuple(p) for p in v) for v in urban1.two_lines(~excluded)["lines"].values()]
    yield {"camera": "Urban1", "unit": "Urban1", "lookback": 30,
           "labels": urban1.reference_boxes(urban1.load_labels(root), urban1.EXPECTED_OFFSET),
           "count": lambda c: [urban1.count(c, line, excluded) for line in lines],
           "tracked": _array_runner(root / "gate-cache", "Urban1", urban1.FRAMES, svmot.digest),
           "max_px": urban1.PX_FRACTION * urban1.WIDTH, "max_frames": urban1.MAX_FRAMES}


def svmot_scenes(data: Path):
    for folder, sequences in (("svmot-extra-v1", SVMOT_EXTRA),
                              ("svmot-test-v1", svmot.TEST_SEQUENCES)):
        root = data / folder
        for seq in sequences:
            frames, width, _ = svmot.seq_info(root, seq)
            mask = svmot.road_mask(root, seq)
            line = tuple(tuple(p) for p in svmot.line_from_mask(mask)["line"])
            yield {"camera": camera_spread.scene_of(seq), "unit": seq, "lookback": 30,
                   "labels": svmot.gt_boxes(svmot.load_gt(root, seq)),
                   "count": lambda c, line=line, mask=mask: [svmot.count(c, line, mask)],
                   "tracked": _array_runner(root / "gate-cache", seq, frames, svmot.digest),
                   "max_px": svmot.PX_FRACTION * width, "max_frames": svmot.MAX_FRAMES}


VENUES = {"roundabouthd": roundabouthd, "motorway": motorway, "urban1": urban,
          "svmot": svmot_scenes}


# --- the three steps -----------------------------------------------------------------------

def predict_venue(name: str, data: Path, window: int | None = None) -> dict:
    """Owner-local rows: per unit, one flag per reference crossing, in counting order.

    ``window`` replaces the one-second look-back, for the exploration only.
    """
    out = {}
    for unit in VENUES[name](data):
        found, tested, refused = {}, 0, 0
        for ident, boxes in by_vehicle(unit["labels"]).items():
            found[ident], n = refusals(boxes)
            tested, refused = tested + n, refused + len(found[ident])
        lookback = unit["lookback"] if window is None else min(window, unit["lookback"])
        flags = [[flag(e, found, lookback) for e in events]
                 for events in unit["count"](centres_of(unit["labels"]))]
        out[unit["unit"]] = {"camera": unit["camera"], "flags": flags,
                             "frames_tested": tested, "frames_refused": refused}
    return out


def camera_order() -> list[str]:
    return list(camera_spread.visiontrack_cameras())


def summarise(rows: dict) -> dict:
    """The publishable prediction: totals per camera, no label frames or IDs."""
    cameras = {}
    for name in camera_order():
        units = [u for u in rows.values() if u["camera"] == name]
        flags = [f for u in units for line in u["flags"] for f in line]
        tested = sum(u["frames_tested"] for u in units)
        refused = sum(u["frames_refused"] for u in units)
        cameras[name] = {
            "reference": len(flags), "flagged": sum(f is not None for f in flags),
            "flagged_per_100": round(100 * sum(f is not None for f in flags) / len(flags), 1),
            "largest_part": {t: flags.count(t) for t in TERMS},
            "frames_tested": tested, "frames_refused": refused,
            "frames_refused_per_100": round(100 * refused / tested, 2)}
    return cameras


def replay_venue(name: str, data: Path) -> dict:
    """Owner-local rows: per unit and variant, whether each reference crossing was found."""
    out = {}
    for unit in VENUES[name](data):
        reference = unit["count"](centres_of(unit["labels"]))
        out[unit["unit"]] = {"camera": unit["camera"], "output_sha256": {}, "found": {}}
        for variant in VARIANTS:
            boxes, digest = unit["tracked"](variant)
            hits = []
            for ref, got in zip(reference, unit["count"](centres_of(boxes)), strict=True):
                pairs = match_pairs(ref, got, unit["max_px"], unit["max_frames"])
                hits.append([i in pairs for i in range(len(ref))])
            out[unit["unit"]]["output_sha256"][variant] = digest
            out[unit["unit"]]["found"][variant] = hits
    return out


def published_digests() -> dict:
    part_a = camera_spread.load("count_reliability_part_a_v1_result.json")["results"]
    out = {}
    for row in part_a.values():
        for variant in VARIANTS:
            for unit, digest in row[variant]["output_sha256"].items():
                out[(unit, variant)] = digest
    for file in ("svmot_extra_scenes_v1_result.json", "svmot_gate_v1_result.json"):
        for unit, row in camera_spread.load(file)["sequences"].items():
            for variant in VARIANTS:
                out[(unit, variant)] = row["output_sha256"][variant]
    return out


def shuffle_p(x, y, shuffles: int = SHUFFLES) -> float:
    """Two-sided share of random orders with a rank correlation at least as strong."""
    rx, ry = average_ranks(x), average_ranks(y)
    rx, ry = (rx - rx.mean()) / np.linalg.norm(rx - rx.mean()), \
        (ry - ry.mean()) / np.linalg.norm(ry - ry.mean())
    rng = np.random.default_rng(SEED)
    drawn = rng.permuted(np.tile(ry, (shuffles, 1)), axis=1) @ rx
    return float((1 + (np.abs(drawn) >= abs(rx @ ry) - 1e-12).sum()) / (shuffles + 1))


def order_check(predicted: list[float], measured: list[float]) -> dict:
    rho = spearman(predicted, measured)
    if rho is None:
        return {"rank_correlation": None, "p": None, "holds": False}
    p = shuffle_p(predicted, measured)
    return {"rank_correlation": round(rho, 3), "p": round(p, 4), "holds": rho > 0 and p < LEVEL}


def within_camera(tables: list[tuple[int, int, int, int]]) -> dict:
    """Are the crossings of a group flagged more often than the others at their camera?

    Each table is (crossings, flagged, in group, flagged in group). Exact: the flags are
    shuffled inside each camera, which makes every count hypergeometric.
    """
    spread = np.array([1.0])
    observed, expected, top, bottom = 0, 0.0, 0.0, 0.0
    for n, flagged, group, both in tables:
        ways = np.array([comb(flagged, k) * comb(n - flagged, group - k) / comb(n, group)
                         for k in range(group + 1)])
        spread = np.convolve(spread, ways)
        observed, expected = observed + both, expected + group * flagged / n
        top += both * (n - flagged - group + both) / n
        bottom += (flagged - both) * (group - both) / n
    upper, lower = spread[observed:].sum(), spread[:observed + 1].sum()
    p = min(1.0, 2 * min(upper, lower))
    return {"flagged": observed, "expected_if_unrelated": round(expected, 1),
            "group": sum(t[2] for t in tables),
            "odds_ratio": round(top / bottom, 2) if bottom else None,
            "p": float(f"{p:.2g}"), "holds": bool(observed > expected and p < LEVEL)}


def paired(rows: dict, replays: dict) -> dict:
    """Per camera, (flagged, found with the gate, found without) for every crossing.

    Stops unless each replay is the published run and its counts match.
    """
    measured, digests = camera_spread.visiontrack_cameras(), published_digests()
    crossing_rows: dict[str, list[tuple[bool, bool, bool]]] = {c: [] for c in measured}
    for unit, row in replays.items():
        for variant in VARIANTS:
            if row["output_sha256"][variant] != digests[(unit, variant)]:
                raise ValueError(f"{unit} {variant}: replay differs from the published run")
        for flags, on, off in zip(rows[unit]["flags"], row["found"]["gate_on"],
                                  row["found"]["gate_off"], strict=True):
            crossing_rows[row["camera"]] += [(f is not None, a, b)
                                             for f, a, b in zip(flags, on, off, strict=True)]
    for camera, items in crossing_rows.items():
        got = (len(items), sum(not a for _, a, _ in items), sum(not b for _, _, b in items))
        want = tuple(measured[camera][k] for k in ("reference", "missed_on", "missed_off"))
        if got != want:
            raise ValueError(f"{camera}: {got} differs from the published {want}")
    return crossing_rows


GROUPS = {"recovered": lambda a, b: not a and b, "missed_by_both": lambda a, b: not a and not b,
          "found_only_with_gate": lambda a, b: a and not b}


def tables_of(crossing_rows: dict) -> dict:
    """{group: {camera: (crossings, flagged, in group, flagged in group)}}."""
    def table(items, test):
        group = [f for f, a, b in items if test(a, b)]
        return len(items), sum(f for f, _, _ in items), len(group), sum(group)
    return {k: {c: table(v, test) for c, v in crossing_rows.items()}
            for k, test in GROUPS.items()}


def missed_drop(measured: dict) -> dict:
    return {c: 100 * (m["missed_on"] - m["missed_off"]) / m["reference"]
            for c, m in measured.items()}


def compare(rows: dict, replays: dict, prediction: dict) -> dict:
    measured = camera_spread.visiontrack_cameras()
    tables, drop = tables_of(paired(rows, replays)), missed_drop(measured)
    share = {c: 100 * p["flagged"] / p["reference"] for c, p in prediction.items()}
    frames = {c: p["frames_refused"] / p["frames_tested"] for c, p in prediction.items()}
    names = list(measured)
    sites: dict[str, list[str]] = {}
    for c in names:
        sites.setdefault(camera_spread.SITES.get(c, c), []).append(c)

    def pooled(cameras, value):
        return sum(value(c) for c in cameras) / sum(measured[c]["reference"] for c in cameras)

    between = order_check([share[c] for c in names], [drop[c] for c in names])
    within = within_camera(list(tables["recovered"].values()))
    reading = {2: "the limits predict the loss", 1: "the limits predict the loss in part",
               0: "the limits do not predict the loss"}[between["holds"] + within["holds"]]
    return {
        "method": "docs/GATE_LIMITS_PREDICTION.md",
        "status": "checks an explanation against losses already published; not a frozen test",
        "reading": reading, "between_cameras": between, "within_cameras": within,
        "cameras": {c: {"flagged_per_100": round(share[c], 1), "missed_drop_per_100":
                        round(drop[c], 1),
                        "recovered": tables["recovered"][c][2],
                        "recovered_and_flagged": tables["recovered"][c][3]} for c in names},
        "pooled": {"reference": sum(m["reference"] for m in measured.values()),
                   "flagged": sum(p["flagged"] for p in prediction.values()),
                   "largest_part": {t: sum(p["largest_part"][t] for p in prediction.values())
                                    for t in TERMS}},
        "reported_only": {
            "between_sites": order_check(
                [pooled(s, lambda c: prediction[c]["flagged"]) for s in sites.values()],
                [pooled(s, lambda c: measured[c]["missed_on"] - measured[c]["missed_off"])
                 for s in sites.values()]),
            "share_of_frames_between_cameras": order_check([frames[c] for c in names],
                                                           [drop[c] for c in names]),
            "missed_by_both": within_camera(list(tables["missed_by_both"].values())),
            "found_only_with_gate": within_camera(list(tables["found_only_with_gate"].values()))}}


def explore(by_window: dict, replays: dict) -> dict:
    """Written after the comparison: does it matter how close to the line the refusal is?"""
    drop = missed_drop(camera_spread.visiontrack_cameras())
    out: dict = {"method": "docs/GATE_LIMITS_PREDICTION.md#a-look-made-after-the-comparison",
                 "status": "exploration, chosen after seeing the comparison; tests nothing",
                 "windows": {}, "one_second_by_source": {}}
    for window, rows in by_window.items():
        tables = tables_of(paired(rows, replays))
        share = {c: round(100 * t[1] / t[0], 1) for c, t in tables["recovered"].items()}
        out["windows"][str(window)] = {
            "flagged_per_100": share,
            "between_cameras": order_check([t[1] / t[0] for t in tables["recovered"].values()],
                                           [drop[c] for c in share]),
            "within_cameras": within_camera(list(tables["recovered"].values())),
            "missed_by_both": within_camera(list(tables["missed_by_both"].values()))}
        if window == max(by_window):
            for name, wanted in (("RoundaboutHD and SVMOT", ("c0", "SVMOT")),
                                 ("GRAM-RTM", ("M-30", "Urban1"))):
                out["one_second_by_source"][name] = within_camera(
                    [t for c, t in tables["recovered"].items() if c.startswith(wanted)])
    return out


def merge(folder: Path, stem: str) -> dict:
    out: dict = {}
    for name in VENUES:
        out.update(json.loads((folder / f"{stem}-{name}.json").read_text()))
    return out


def dump(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=1) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("limits", "predict", "replay", "compare",
                                         "explore"))
    parser.add_argument("--data", type=Path, help="folder that holds the dataset intakes")
    parser.add_argument("--rows", type=Path, help="owner-local folder for per-crossing rows")
    parser.add_argument("--venue", choices=tuple(VENUES), help="one venue only")
    args = parser.parse_args()
    if args.step == "limits":
        print(json.dumps({"hand": hand_limits(), "code": code_limits()}, indent=1))
    elif args.step == "compare":
        prediction = json.loads(PREDICTION.read_text())["cameras"]
        rows = merge(args.rows, "predict")
        if summarise(rows) != prediction:
            raise ValueError("the local rows are not the ones behind the committed prediction")
        result = compare(rows, merge(args.rows, "replay"), prediction)
        dump(RESULT, result)
        print(json.dumps(result, indent=1))
    elif args.step == "explore":
        by_window = {w: {k: v for name in VENUES
                         for k, v in predict_venue(name, args.data, w).items()} for w in WINDOWS}
        result = explore(by_window, merge(args.rows, "replay"))
        dump(EXPLORATION, result)
        print(json.dumps(result, indent=1))
    else:
        step = {"predict": predict_venue, "replay": replay_venue}[args.step]
        for name in [args.venue] if args.venue else VENUES:
            dump(args.rows / f"{args.step}-{name}.json", step(name, args.data))
        done = all((args.rows / f"predict-{name}.json").exists() for name in VENUES)
        if args.step == "predict" and done:
            cameras = summarise(merge(args.rows, "predict"))
            order = sorted(cameras, key=lambda c: -cameras[c]["flagged"] / cameras[c]["reference"])
            dump(PREDICTION, {"method": "docs/GATE_LIMITS_PREDICTION.md",
                              "uses": "labelled boxes and the filter's settings only",
                              "limits": {"hand": hand_limits(), "code": code_limits()},
                              "predicted_order": order, "cameras": cameras})
            print(json.dumps(order))


if __name__ == "__main__":
    main()
