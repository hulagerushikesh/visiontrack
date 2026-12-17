"""LoRFT gate test, label stage only (docs/LORFT_TEST_PROTOCOL_DRAFT.md).

Written before any LoRFT map, label or video file was opened. Two changes since,
both noted in the protocol: ramps no longer set the line (before any label was
read), and a clip file may omit its frame rate.

Result 2026-12-17: 187 reference crossings against the 200 required, so LoRFT does
not qualify and no detector or tracker step was written.

The dataset stays owner-local. Expected layout under <root>:
  map_files/<scene>.json               (centerlines, boundaries, image_size)
  gt/<scene>/<scene>_1/gt/gt.txt       (frame, id, left, top, width, height, c, d, e, label)
  gt/<scene>/<scene>_1/seqinfo.ini
  videos/                              (must not exist yet)

Steps, each run on its own and in this order:
  python -m experiments.lorft_gate lines     --root <root>    (maps only)
  python -m experiments.lorft_gate crossings --root <root>    (labels; no video may be present)
"""
from __future__ import annotations

import argparse
import configparser
import json
from pathlib import Path

import numpy as np

from experiments.crossing_rules import cancel_reversals
from experiments.gram_rtm_gate import sha256
from experiments.roundabouthd_gate import crossings
from experiments.svmot_gate import centres_of, gt_boxes

SCENES = (
    "G0512-K82", "G5-K1540", "G5-K1846", "G5-K2310", "G5013-K114", "G5013-K141",
    "G5013-K147", "G5013-K154", "G5013-K207", "G5013-K212", "G5013-K219", "G5013-K237",
    "G85-K1457", "S1-K6", "S3-K72", "S4-K194", "S8-K75", "SA2-K133", "SA2-K145",
    "SA2-K152", "SA2-K188", "SA2-K201",
)
SIZE = (1920, 1080)
FPS = 25
SAMPLE = 1250  # frames per scene: 50 seconds
WINDOW = 25  # cancel-reversals window: one second
MAX_MISSING = 5  # 0.2 s: more unlabelled frames than this at the line is "unclear"
TANGENT_SPAN = 0.05  # road direction: chord over this share of the length, either side
MAX_STEP = 1.5  # pixels: a longer step means the polyline left the image and came back
MAIN_ROADS = ("upstream", "downstream")  # the two carriageways; every other name is a ramp
MIN_CROSSINGS = 200
MAX_UNCLEAR = 0.05
LINES_FILE = "lines.json"
COUNT_FILE = "crossing-count.json"


def clip_dir(root: Path, scene: str) -> Path:
    return root / "gt" / scene / f"{scene}_1"


def load_map(path: Path) -> dict:
    """{"centerlines": [Nx2, ...], "boundaries": [Nx2, ...]} in 1920x1080 pixels.

    Ramp centrelines are left out, so a ramp never sets the line's place. Ramp boundaries
    stay, so the line still spans a ramp that runs beside the main road.
    """
    raw = json.loads(path.read_text())
    if "image_size" in raw and tuple(raw["image_size"]) != SIZE:
        raise ValueError(f"{path.name}: map is not in {SIZE[0]}x{SIZE[1]} coordinates")
    out = {}
    for kind in ("centerlines", "boundaries"):
        lines = []
        for name, entry in raw[kind].items():
            if kind == "centerlines" and name not in MAIN_ROADS:
                continue
            points = np.asarray(entry["points"], dtype=np.float64)
            if len(points) < 2:
                continue
            if points.ndim != 2 or points.shape[1] != 2 or not np.isfinite(points).all():
                raise ValueError(f"{path.name}: bad {kind} points")
            lines.append(points)
        if not lines:
            raise ValueError(f"{path.name}: no {kind}")
        out[kind] = lines
    return out


def in_image(points: np.ndarray) -> np.ndarray:
    """The polyline in steps of at most one pixel, keeping only points inside the image."""
    parts = []
    for a, b in zip(points, points[1:], strict=False):
        n = max(1, int(np.ceil(np.hypot(*(b - a)))))
        parts.append(a + (b - a) * np.arange(n)[:, None] / n)
    dense = np.vstack([*parts, points[-1:]])
    inside = ((dense >= 0) & (dense <= np.array(SIZE))).all(axis=1)
    return dense[inside]


def lengths(points: np.ndarray) -> np.ndarray:
    """Length along the polyline up to each point; jumps outside the image count as zero."""
    steps = np.hypot(*np.diff(points, axis=0).T)
    return np.concatenate([[0.0], np.cumsum(np.where(steps > MAX_STEP, 0.0, steps))])


def point_at(points: np.ndarray, along: np.ndarray, distance: float) -> np.ndarray:
    return np.array([np.interp(distance, along, points[:, i]) for i in (0, 1)])


def offsets_on_normal(middle: np.ndarray, normal: np.ndarray, boundary: np.ndarray) -> list[float]:
    """Signed distances from `middle`, along `normal`, where the boundary meets it."""
    tangent = np.array([normal[1], -normal[0]])
    ahead = (boundary - middle) @ tangent
    across = (boundary - middle) @ normal
    found = [float(across[ahead == 0][i]) for i in range(int((ahead == 0).sum()))]
    joined = np.hypot(*np.diff(boundary, axis=0).T) <= MAX_STEP
    for i in np.nonzero((ahead[:-1] * ahead[1:] < 0) & joined)[0]:
        t = ahead[i] / (ahead[i] - ahead[i + 1])
        found.append(float(across[i] + t * (across[i + 1] - across[i])))
    return found


def line_from_map(road_map: dict) -> dict:
    """Across the road at half the longest centreline, from outermost boundary to boundary."""
    roads = [p for p in map(in_image, road_map["centerlines"]) if len(p) > 1]
    if not roads:
        raise ValueError("no centreline inside the image")
    road = max(roads, key=lambda p: lengths(p)[-1])
    along = lengths(road)
    total = along[-1]
    middle = point_at(road, along, total / 2)
    chord = (point_at(road, along, total * (0.5 + TANGENT_SPAN)) -
             point_at(road, along, total * (0.5 - TANGENT_SPAN)))
    direction = chord / np.hypot(*chord)
    normal = np.array([-direction[1], direction[0]])
    edges = [in_image(b) for b in road_map["boundaries"]]
    found = [o for b in edges if len(b) > 1 for o in offsets_on_normal(middle, normal, b)]
    if not found or min(found) >= 0 or max(found) <= 0:
        raise ValueError("no road boundary on one side of the line: stop for a dated decision")
    ends = [middle + o * normal for o in (min(found), max(found))]
    return {"line": [[round(float(v), 2) for v in end] for end in ends],
            "middle": [round(float(v), 2) for v in middle],
            "road_length_px": round(float(total), 1),
            "centerlines": len(road_map["centerlines"]), "boundary_hits": len(found)}


def set_lines(root: Path) -> dict:
    """All 22 lines from the map files alone."""
    if (root / COUNT_FILE).exists():
        raise ValueError("crossings were already counted: the lines are fixed")
    result = {}
    for scene in SCENES:
        path = root / "map_files" / f"{scene}.json"
        try:
            result[scene] = {**line_from_map(load_map(path)), "map_sha256": sha256(path)}
        except ValueError as error:
            raise ValueError(f"{scene}: {error}") from error
    (root / LINES_FILE).write_text(json.dumps(result, indent=1))
    return result


def sample_window(frames: int) -> tuple[int, int]:
    """First and last frame (from 1, inclusive) of the middle SAMPLE frames."""
    if frames <= SAMPLE:
        return 1, frames
    first = (frames - SAMPLE) // 2 + 1
    return first, first + SAMPLE - 1


def clip_frames(root: Path, scene: str) -> int:
    parser = configparser.ConfigParser()
    parser.read(clip_dir(root, scene) / "seqinfo.ini")
    info = parser["Sequence"]
    # The real files give no frame rate; the README states 25 for every clip.
    if float(info.get("framerate", FPS)) != FPS:
        raise ValueError(f"{scene}: not {FPS} frames per second")
    if (int(info["imwidth"]), int(info["imheight"])) != SIZE:
        raise ValueError(f"{scene}: not {SIZE[0]}x{SIZE[1]}")
    return int(info["seqlength"])


def fill_short_gaps(centres: dict) -> tuple[dict, dict]:
    """Centres with gaps of up to MAX_MISSING frames filled in a straight line, and the long
    gaps as {id: [(frame, centre, frame, centre), ...]}.

    The counter only sees steps between neighbouring frames, so without this a vehicle
    whose label is missing for one frame at the line would vanish from the reference.
    """
    tracks: dict[int, list] = {}
    for (frame, ident), p in sorted(centres.items()):
        tracks.setdefault(ident, []).append((frame, p))
    filled, long_gaps = dict(centres), {}
    for ident, points in tracks.items():
        for (f0, p), (f1, q) in zip(points, points[1:], strict=False):
            missing = f1 - f0 - 1
            if missing > MAX_MISSING:
                long_gaps.setdefault(ident, []).append((f0, p, f1, q))
                continue
            for f in range(f0 + 1, f1):
                t = (f - f0) / (f1 - f0)
                filled[(f, ident)] = (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
    return filled, long_gaps


def reference_crossings(centres: dict, line) -> tuple[list[dict], int]:
    """(clear crossings, number of unclear ones) for labelled vehicle centres."""
    filled, long_gaps = fill_short_gaps(centres)
    clear = cancel_reversals(crossings(filled, line), WINDOW)
    unclear = sum(len(crossings({(0, 0): p, (1, 0): q}, line))
                  for gaps in long_gaps.values() for _, p, _, q in gaps)
    return clear, unclear


def decide(per_scene: dict) -> dict:
    """The two label-stage stop rules, pooled over the 22 scenes."""
    clear = sum(s["clear"] for s in per_scene.values())
    unclear = sum(s["unclear"] for s in per_scene.values())
    total = clear + unclear
    share = unclear / total if total else 0.0
    enough = clear >= MIN_CROSSINGS
    return {"clear": clear, "unclear": unclear, "unclear_share": round(share, 4),
            "enough_crossings": enough, "gaps_acceptable": share <= MAX_UNCLEAR,
            "go": enough and share <= MAX_UNCLEAR}


def count_crossings(root: Path) -> dict:
    """Reference crossings from the sampled labels, before any video is fetched."""
    if not (root / LINES_FILE).exists():
        raise ValueError("run the lines step first")
    if (root / "videos").exists():
        raise ValueError("videos are present; count crossings before fetching them")
    lines = json.loads((root / LINES_FILE).read_text())
    if set(lines) != set(SCENES):
        raise ValueError("the lines file does not cover the 22 scenes")
    per_scene = {}
    for scene in SCENES:
        first, last = sample_window(clip_frames(root, scene))
        path = clip_dir(root, scene) / "gt" / "gt.txt"
        rows = np.loadtxt(path, delimiter=",", ndmin=2)
        if rows.shape[1] != 10:
            raise ValueError(f"{scene}: expected 10 label columns")
        rows = rows[(rows[:, 0] >= first) & (rows[:, 0] <= last)]
        boxes = gt_boxes(rows)
        if len(boxes) != len(rows):
            raise ValueError(f"{scene}: a vehicle has two labels in one frame")
        line = tuple(tuple(p) for p in lines[scene]["line"])
        clear, unclear = reference_crossings(centres_of(boxes), line)
        per_scene[scene] = {"frames": [first, last], "label_rows": len(rows),
                            "clear": len(clear), "unclear": unclear,
                            "labels_sha256": sha256(path)}
    result = {"protocol": "docs/LORFT_TEST_PROTOCOL_DRAFT.md", "per_scene": per_scene,
              **decide(per_scene), "lines_sha256": sha256(root / LINES_FILE)}
    (root / COUNT_FILE).write_text(json.dumps(result, indent=1))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("lines", "crossings"))
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    result = set_lines(args.root) if args.step == "lines" else count_crossings(args.root)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
