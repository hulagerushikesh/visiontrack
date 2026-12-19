"""Second-tracker check (docs/SECOND_TRACKER_PROTOCOL.md).

Repeats the motion-gate comparison in the authors' official ByteTrack code
(ifzhang/ByteTrack, MIT, pinned commit), on the saved detections of the four
frozen traffic tests. Each test's own runner supplies the lines, counters,
references and matching; only the tracker is swapped. It is not a new traffic
test, and its numbers are never tracking accuracy.

The four ByteTrack files in experiments/bytetrack_official/ are kept exactly as
published and checked by hash. The listed changes are applied here, in memory:
import paths, the unused cv2 and torch imports, a NumPy box overlap in place of
cython_bbox, and, for gate on only, the authors' gate_cost_matrix call.

Datasets stay owner-local. Run once, with the owner's approval:
  python -m experiments.second_tracker --walkthrough <folder holding the intakes> \
    --output <json>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
SOURCE = HERE / "bytetrack_official"
COMMIT = "d1bf0191adff59bc8fcfeaa0b33d3d1642552a99"
PINNED = {
    "basetrack.py": "c938afcf7c516bba4a77155c2499fcae6f926df7a2faa6f73a4be1b073f9bb2d",
    "kalman_filter.py": "9842d0dd9957c97e312d42e5789441add55082066d87cc051ac768143a46eb39",
    "matching.py": "2f54bf0c183f577087391901562ae2bcd3c01633a3e077bd5d4168fafbd899a6",
    "byte_tracker.py": "7cecdcdd7998103969a4ba1772f4c9fb5560fd5eef05ca03e0d2df28346ca50b",
}
VISIONTRACK_GAP = {"gram_rtm": 6, "urban1": 57, "svmot": 82, "roundabouthd": 47}
REFERENCE = {"gram_rtm": 502, "urban1": 272, "svmot": 556, "roundabouthd": 245}
FPS = {"gram_rtm": 30, "urban1": 25, "svmot": 30, "roundabouthd": 15}
POOLED_VT_GAP = sum(VISIONTRACK_GAP.values())  # 192


def bbox_overlaps(boxes: np.ndarray, query: np.ndarray) -> np.ndarray:
    """cython_bbox.bbox_overlaps in NumPy: IoU with the +1 pixel convention."""
    boxes = np.asarray(boxes, dtype=np.float64).reshape(-1, 4)
    query = np.asarray(query, dtype=np.float64).reshape(-1, 4)
    area_q = (query[:, 2] - query[:, 0] + 1) * (query[:, 3] - query[:, 1] + 1)
    area_b = (boxes[:, 2] - boxes[:, 0] + 1) * (boxes[:, 3] - boxes[:, 1] + 1)
    iw = np.minimum(boxes[:, None, 2], query[None, :, 2]) - \
        np.maximum(boxes[:, None, 0], query[None, :, 0]) + 1
    ih = np.minimum(boxes[:, None, 3], query[None, :, 3]) - \
        np.maximum(boxes[:, None, 1], query[None, :, 1]) + 1
    inter = np.where((iw > 0) & (ih > 0), iw * ih, 0.0)
    union = area_b[:, None] + area_q[None, :] - inter
    return np.where(inter > 0, inter / union, 0.0)


FIRST = ("            dists = matching.fuse_score(dists, detections)\n"
         "        matches, u_track, u_detection = "
         "matching.linear_assignment(dists, thresh=self.args.match_thresh)")
UNCONFIRMED = ("            dists = matching.fuse_score(dists, detections)\n"
               "        matches, u_unconfirmed, u_detection = "
               "matching.linear_assignment(dists, thresh=0.7)")


def _gated(block: str, tracks: str) -> str:
    head, tail = block.split("\n")
    call = ("        dists = matching.gate_cost_matrix("
            f"self.kalman_filter, dists, {tracks}, detections)")
    return "\n".join([head, call, tail])


def patched_sources(gate: bool) -> dict:
    """The four files after the listed changes, refusing anything off the pinned bytes."""
    texts = {}
    for name, digest in PINNED.items():
        raw = (SOURCE / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"{name} differs from ByteTrack {COMMIT[:7]}")
        texts[name] = raw.decode()
    m = texts["matching.py"]
    for old, new in (("import cv2\n", ""),
                     ("from cython_bbox import bbox_overlaps as bbox_ious\n",
                      "from experiments.second_tracker import bbox_overlaps as bbox_ious\n"),
                     ("from yolox.tracker import kalman_filter",
                      "import _bt.kalman_filter as kalman_filter")):
        if m.count(old) != 1:
            raise ValueError(f"matching.py: expected one {old!r}")
        m = m.replace(old, new)
    texts["matching.py"] = m
    b = texts["byte_tracker.py"]
    for old, new in (("import torch\n", ""), ("import torch.nn.functional as F\n", ""),
                     ("from .kalman_filter import KalmanFilter",
                      "from _bt.kalman_filter import KalmanFilter"),
                     ("from yolox.tracker import matching", "import _bt.matching as matching"),
                     ("from .basetrack import BaseTrack, TrackState",
                      "from _bt.basetrack import BaseTrack, TrackState")):
        if b.count(old) != 1:
            raise ValueError(f"byte_tracker.py: expected one {old!r}")
        b = b.replace(old, new)
    if gate:
        for block, tracks in ((FIRST, "strack_pool"), (UNCONFIRMED, "unconfirmed")):
            if b.count(block) != 1:
                raise ValueError("byte_tracker.py: association block not found")
            b = b.replace(block, _gated(block, tracks))
    texts["byte_tracker.py"] = b
    return texts


def load_bytetrack(gate: bool) -> types.ModuleType:
    """Load the patched files as package `_bt` and return its byte_tracker module."""
    texts = patched_sources(gate)
    for name, builtin in (("float", float), ("int", int)):  # aliases NumPy 1.24 removed,
        if not hasattr(np, name):  # as already done for TrackEval in svmot_gate
            setattr(np, name, builtin)
    package = types.ModuleType("_bt")
    package.__path__ = []
    sys.modules["_bt"] = package
    loaded = {}
    for name in ("basetrack.py", "kalman_filter.py", "matching.py", "byte_tracker.py"):
        module = types.ModuleType(f"_bt.{name[:-3]}")
        sys.modules[module.__name__] = module
        exec(compile(texts[name], f"bytetrack/{name}", "exec"), module.__dict__)
        setattr(package, name[:-3], module)
        loaded[name] = module
    return loaded["byte_tracker.py"]


class _Args:
    track_thresh = 0.5  # official MOT17 defaults
    track_buffer = 30
    match_thresh = 0.8
    mot20 = False


class _Observation:
    def __init__(self, track_id: int, xyxy: np.ndarray):
        self.track_id = track_id
        self.xyxy = xyxy


class OfficialByteTrack:
    """Adapter giving the official tracker VisionTrack's update() shape."""

    def __init__(self, gate: bool, fps: float):
        self.gate, self.fps = gate, fps
        self.reset()

    def reset(self) -> None:
        self._bt = load_bytetrack(self.gate)
        self._bt.BaseTrack._count = 0  # its IDs are a class counter; restart per tracker
        self._tracker = self._bt.BYTETracker(_Args(), frame_rate=self.fps)

    def update(self, detections) -> list:
        rows = [[*map(float, d.xyxy), float(d.score)] for d in detections]
        array = np.array(rows, dtype=np.float64).reshape(-1, 5)
        size = (1, 1)  # with equal sizes the official scale is 1
        out = []
        for t in self._tracker.update(array, size, size):
            x, y, w, h = t.tlwh
            out.append(_Observation(int(t.track_id), np.array([x, y, x + w, y + h])))
        return out


class _Nothing:
    """Stands in for the aspect-free variant, which this check does not run."""

    def reset(self) -> None:
        pass

    def update(self, detections) -> list:
        return []


def factory(fps: float):
    def make_tracker(variant: str, config=None):
        if variant == "gate_on":
            return OfficialByteTrack(True, fps)
        if variant == "gate_off":
            return OfficialByteTrack(False, fps)
        if variant == "aspect_free_gate":
            return _Nothing()
        raise ValueError(f"unknown variant: {variant!r}")
    return make_tracker


def reading(gap: int) -> str:
    """The frozen table: half of VisionTrack's 192, and about a tenth of it."""
    tenth = round(POOLED_VT_GAP / 10)
    if gap >= POOLED_VT_GAP / 2:
        return "replicates"
    if gap > tenth:
        return "partly replicates"
    if gap >= -tenth:
        return "does not replicate"
    return "reverses"


def _counts(tp_fp_fn: dict) -> dict:
    return {k: int(tp_fp_fn[k]) for k in ("tp", "fp", "fn")}


def run_gram(walk: Path) -> dict:
    import experiments.gram_rtm_gate as gram
    gram.make_tracker = factory(FPS["gram_rtm"])
    root = walk / "gram-rtm-intake-v1"
    out = gram.run(root, root / "gate-cache")
    per = {s: {v: _counts(r["main"]["cancel"][v]) for v in ("gate_on", "gate_off")}
           for s, r in out["sequences"].items()}
    ref = sum(r["main"]["cancel"]["reference"] for r in out["sequences"].values())
    return {"reference": ref, "per_sequence": per, "id_switches": None}


def run_urban1(walk: Path) -> dict:
    import experiments.svmot_gate as base
    import experiments.urban1_gate as urban1
    base.make_tracker = factory(FPS["urban1"])
    root = walk / "gram-rtm-intake-v1"
    out = urban1.run(root, root / "gate-cache")["result"]
    return {"reference": out["reference_crossings"],
            "per_sequence": {"Urban1": {v: _counts(out["crossings"][v])
                                        for v in ("gate_on", "gate_off")}},
            "id_switches": {v: out["id_switches"][v] for v in ("gate_on", "gate_off")}}


def run_svmot(walk: Path) -> dict:
    import experiments.svmot_extra_scenes as extra
    import experiments.svmot_gate as base
    base.make_tracker = factory(FPS["svmot"])
    first = base.run(walk / "svmot-test-v1", walk / "svmot-test-v1" / "gate-cache")
    more = extra.run(walk / "svmot-extra-v1", walk / "svmot-extra-v1" / "gate-cache")
    seqs = {**first["sequences"], **more["sequences"]}
    return {"reference": sum(s["crossings"]["reference"] for s in seqs.values()),
            "per_sequence": {q: {v: _counts(s["crossings"][v]) for v in ("gate_on", "gate_off")}
                             for q, s in seqs.items()},
            "id_switches": {v: sum(s["id_switches"][v] for s in seqs.values())
                            for v in ("gate_on", "gate_off")}}


def run_roundabouthd(walk: Path) -> dict:
    from experiments import roundabouthd_gate as rhd
    from experiments.roundabouthd_threshold import (
        digest,
        load_detections,
        load_reference,
        match,
        replay,
    )
    from visiontrack.tracking.config import TrackerConfig
    from visiontrack.tracking.tracker import ByteTracker

    root = walk / "roundabouthd-intake-v1"
    recorded = json.loads((root / "gate-result.json").read_text())["cameras"]
    per, ref = {}, 0
    for cam, line in rhd.LINES.items():
        frames = load_detections(root / "detection" / cam / "labels_xy")
        # No per-file hash was recorded: VisionTrack must reproduce its recorded output.
        for name, overrides in rhd.VARIANTS:
            if digest(replay(ByteTracker(TrackerConfig(**overrides)), frames)) != \
                    recorded[cam]["variants"][name]["output_sha256"]:
                raise ValueError(f"{cam}: detections differ from the recorded gate test")
        centres, _ = load_reference(root / "labels" / f"images{cam}_SCT_GT.txt")
        reference = rhd.crossings(centres, line)
        ref += len(reference)
        per[cam] = {}
        for variant, gate in (("gate_on", True), ("gate_off", False)):
            tracker = OfficialByteTrack(gate, FPS["roundabouthd"])
            first = replay(tracker, frames)
            tracker.reset()
            if digest(first) != digest(replay(tracker, frames)):
                raise ValueError("repeatability mismatch")
            per[cam][variant] = _counts(match(reference, rhd.crossings(first, line)))
    return {"reference": ref, "per_sequence": per, "id_switches": None}


RUNNERS = {"gram_rtm": run_gram, "urban1": run_urban1, "svmot": run_svmot,
           "roundabouthd": run_roundabouthd}


def summarise(sets: dict) -> dict:
    for name, data in sets.items():
        if data["reference"] != REFERENCE[name]:
            raise ValueError(f"{name}: {data['reference']} reference crossings, "
                             f"not {REFERENCE[name]}")
    for data in sets.values():
        data["pooled"] = {v: {k: sum(s[v][k] for s in data["per_sequence"].values())
                              for k in ("tp", "fp", "fn")} for v in ("gate_on", "gate_off")}
        data["gap"] = data["pooled"]["gate_on"]["fn"] - data["pooled"]["gate_off"]["fn"]
    gap = sum(d["gap"] for d in sets.values())
    return {"protocol": "docs/SECOND_TRACKER_PROTOCOL.md",
            "status": "repeats existing comparisons in another codebase; not a traffic test",
            "bytetrack_commit": COMMIT, "pooled_gap": gap, "visiontrack_pooled_gap": POOLED_VT_GAP,
            "reading": reading(gap),
            "reported_only": {n: {"gap": d["gap"], "visiontrack_gap": VISIONTRACK_GAP[n],
                                  "same_sign": (d["gap"] > 0) == (VISIONTRACK_GAP[n] > 0),
                                  "pooled": d["pooled"], "id_switches": d["id_switches"]}
                              for n, d in sets.items()},
            "sets": sets}


def run(walk: Path) -> dict:
    return summarise({name: runner(walk) for name, runner in RUNNERS.items()})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--walkthrough", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("output exists: the protocol allows one run")
    result = run(args.walkthrough)
    args.output.write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k != "sets"}, indent=1))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
