"""Multi-camera identity score (IDF1): does a vehicle keep one ID across cameras?

Method and worked example: docs/MULTI_CAMERA_SCORE.md. Each file has one box per line,
separated by spaces, tabs or commas: camera, ID, frame, left, top, width, height.
Further columns are ignored.

  python -m experiments.multi_camera_score labels.txt predictions.txt --min-overlap 0.3
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from visiontrack.eval.geometry import metric_iou

COLUMNS = 7  # camera, ID, frame, left, top, width, height


def as_rows(rows) -> np.ndarray:
    """Checked ``(n, 7)`` array. Odd input is refused, never repaired."""
    rows = np.asarray(rows, dtype=np.float64)
    if rows.size == 0:
        return np.empty((0, COLUMNS))
    if rows.ndim != 2 or rows.shape[1] != COLUMNS:
        raise ValueError(f"each row needs {COLUMNS} values")
    if not np.isfinite(rows).all():
        raise ValueError("every value must be finite")
    if (rows[:, :3] != np.round(rows[:, :3])).any():
        raise ValueError("camera, ID and frame must be whole numbers")
    if (rows[:, 5:] <= 0).any():
        raise ValueError("every box needs a positive width and height")
    if len(np.unique(rows[:, :3], axis=0)) != len(rows):
        raise ValueError("an ID may appear only once in one frame of one camera")
    return rows


def load_rows(path: Path) -> np.ndarray:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    fields = [re.split(r"[,\s]+", line.strip()) for line in lines if line.strip()]
    if any(len(row) < COLUMNS for row in fields):
        raise ValueError(f"each line needs at least {COLUMNS} columns")
    return as_rows([[float(value) for value in row[:COLUMNS]] for row in fields])


def only_multi_camera(rows) -> np.ndarray:
    """Drop every ID seen in a single camera. Not neutral: see the document."""
    rows = as_rows(rows)
    seen = defaultdict(set)
    for camera, identity in rows[:, :2]:
        seen[identity].add(camera)
    return rows[np.array([len(seen[identity]) > 1 for identity in rows[:, 1]], dtype=bool)]


def _by_frame(rows: np.ndarray) -> dict:
    groups = defaultdict(list)
    for index, (camera, frame) in enumerate(rows[:, [0, 2]]):
        groups[camera, frame].append(index)
    return groups


def agreement(labels: np.ndarray, predictions: np.ndarray, min_overlap: float) -> np.ndarray:
    """How many boxes each labelled vehicle (row) shares with each predicted ID (column)."""
    vehicles, vehicle_of = np.unique(labels[:, 1], return_inverse=True)
    identities, identity_of = np.unique(predictions[:, 1], return_inverse=True)
    shared = np.zeros((len(vehicles), len(identities)), dtype=np.int64)
    corners = [np.column_stack([rows[:, 3:5], rows[:, 3:5] + rows[:, 5:7]])
               for rows in (labels, predictions)]
    predicted_in = _by_frame(predictions)
    for key, left in _by_frame(labels).items():
        right = predicted_in.get(key)
        if right:
            rows, cols = np.nonzero(metric_iou(corners[0][left], corners[1][right]) >= min_overlap)
            # IDs are unique in a frame, so no pair is counted twice here.
            shared[vehicle_of[np.array(left)[rows]], identity_of[np.array(right)[cols]]] += 1
    return shared


def _summary(right: int, labelled: int, predicted: int) -> dict:
    def share(part, whole):
        return part / whole if whole else 0.0

    return {"idf1": share(2 * right, labelled + predicted), "idp": share(right, predicted),
            "idr": share(right, labelled), "idtp": right, "idfp": predicted - right,
            "idfn": labelled - right, "labelled_boxes": labelled, "predicted_boxes": predicted}


def _score(labels: np.ndarray, predictions: np.ndarray, min_overlap: float) -> dict:
    shared = agreement(labels, predictions, min_overlap)
    pairs = linear_sum_assignment(shared, maximize=True)
    return _summary(int(shared[pairs].sum()), len(labels), len(predictions))


def score(labels, predictions, min_overlap: float = 0.5) -> dict:
    """IDF1 with one ID per vehicle everywhere, and again with IDs paired per camera."""
    if not 0 < min_overlap <= 1:
        raise ValueError("min_overlap must be above 0 and at most 1")
    labels, predictions = as_rows(labels), as_rows(predictions)
    if not len(labels):
        raise ValueError("there are no labels to score against")
    cameras = np.unique(labels[:, 0])
    if not np.isin(predictions[:, 0], cameras).all():
        raise ValueError("predictions contain a camera that has no labels")
    per_camera = {int(camera): _score(labels[labels[:, 0] == camera],
                                      predictions[predictions[:, 0] == camera], min_overlap)
                  for camera in cameras}
    return {"min_overlap": min_overlap,
            "across_cameras": _score(labels, predictions, min_overlap),
            "inside_cameras": _summary(sum(row["idtp"] for row in per_camera.values()),
                                       len(labels), len(predictions)),
            "per_camera": per_camera}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("labels", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--min-overlap", type=float, default=0.5)
    parser.add_argument("--only-multi-camera", action="store_true",
                        help="drop predicted IDs that appear in a single camera")
    args = parser.parse_args()
    predictions = load_rows(args.predictions)
    if args.only_multi_camera:
        predictions = only_multi_camera(predictions)
    print(json.dumps(score(load_rows(args.labels), predictions, args.min_overlap), indent=2))


if __name__ == "__main__":
    main()
