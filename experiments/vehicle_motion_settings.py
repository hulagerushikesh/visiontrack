"""Experiment-only candidates for the vehicle motion-settings study.

The library's Kalman filter uses pedestrian settings: the box is (centre,
aspect ratio, height), the aspect-ratio noise is a fixed 0.1, and the
position noise is a fixed fraction of the box height. The traffic tests found
that switching the gate off helps on vehicles, and the gate-miss explanation
found why: large vehicles are refused for changing shape, small fast ones for
moving sideways further than their height allows.

This module builds the four candidates fixed in
docs/VEHICLE_MOTION_SETTINGS_STUDY_PLAN.md, each with the gate kept on:

* ``wh_box`` - the filter tracks width and height instead of aspect ratio and
  height, with noise scaled by width for x/width and by height for y/height,
  as BoT-SORT does. This changes the state and the noise together.
* ``scaled_ratio`` - every aspect-ratio noise term is multiplied by
  ``a / ratio_ref``, so the allowed shape change is proportional to the box's
  own ratio instead of fixed. At ``a == ratio_ref`` it equals the default.
* ``pixel_floor`` - the centre-x and centre-y noise never falls below
  ``pixel_floor`` pixels (standard deviation). Large boxes are unchanged.
* ``scaled_ratio_pixel_floor`` - both of the above.

Each candidate's one number is chosen in Phase 1 on development crossings only,
from the short lists in ``PIXEL_FLOOR_CHOICES`` and ``RATIO_REF_CHOICES``. Those
lists are proposals until the development record freezes them before the first
run. The library default, TrackerConfig and the C++ parity contract do not
change.
"""
from __future__ import annotations

import numpy as np

from visiontrack.core.geometry import xyah_to_xyxy
from visiontrack.core.kalman import KalmanBoxTracker
from visiontrack.tracking.config import TrackerConfig
from visiontrack.tracking.track import Track
from visiontrack.tracking.tracker import ByteTracker

CANDIDATES = ("wh_box", "scaled_ratio", "pixel_floor", "scaled_ratio_pixel_floor")
REFERENCES = ("gate_on", "gate_off", "aspect_free_gate")
VARIANTS = REFERENCES + CANDIDATES

# Proposed short lists for Phase 1 (frozen in the development record).
PIXEL_FLOOR_CHOICES = (1.5, 2.0, 3.0, 4.0)
RATIO_REF_CHOICES = (0.3, 0.4, 0.5)
DEFAULT_PIXEL_FLOOR = 2.0
DEFAULT_RATIO_REF = 0.4  # about an upright pedestrian's width / height

# Default aspect-ratio noise terms of the library filter.
_A_INIT, _A_PROC, _A_MEAS, _VA_INIT, _VA_PROC = 1e-2, 1e-2, 1e-1, 1e-5, 1e-5


def _eye_batch(std: np.ndarray) -> np.ndarray:
    return np.square(std)[:, :, None] * np.eye(std.shape[1])[None]


class VehicleNoiseKalman(KalmanBoxTracker):
    """The library filter (xyah state) with optional vehicle noise rules.

    ``ratio_ref`` scales every aspect-ratio noise term by ``a / ratio_ref``;
    ``pixel_floor`` puts a lower bound on the centre-x and centre-y standard
    deviations. With both ``None`` it is numerically the library filter.
    """

    def __init__(
        self,
        std_weight_position: float = 1.0 / 20.0,
        std_weight_velocity: float = 1.0 / 160.0,
        *,
        ratio_ref: float | None = None,
        pixel_floor: float | None = None,
    ) -> None:
        super().__init__(std_weight_position, std_weight_velocity)
        if ratio_ref is not None and not ratio_ref > 0:
            raise ValueError("ratio_ref must be positive")
        if pixel_floor is not None and not pixel_floor > 0:
            raise ValueError("pixel_floor must be positive")
        self.ratio_ref = ratio_ref
        self.pixel_floor = pixel_floor

    def _ratio_scale(self, a: np.ndarray) -> np.ndarray:
        if self.ratio_ref is None:
            return np.ones_like(a)
        return np.maximum(a, 0.0) / self.ratio_ref

    def _centre_std(self, base: np.ndarray, factor: float) -> np.ndarray:
        if self.pixel_floor is None:
            return base
        return np.maximum(base, factor * self.pixel_floor)

    def initiate(self, measurement):
        measurement = np.asarray(measurement, dtype=np.float64)
        mean = np.concatenate([measurement, np.zeros_like(measurement)])
        h = measurement[3:4]
        s = self._ratio_scale(measurement[2:3])[0]
        spw, svw = self._std_weight_position, self._std_weight_velocity
        pos = self._centre_std(2 * spw * h, 2.0)[0]
        std = np.array(
            [pos, pos, _A_INIT * s, 2 * spw * h[0],
             10 * svw * h[0], 10 * svw * h[0], _VA_INIT * s, 10 * svw * h[0]]
        )
        return mean, np.diag(np.square(std))

    def predict(self, mean, covariance):
        single = mean.ndim == 1
        m = np.atleast_2d(mean)
        p = covariance[None] if single else covariance
        h, s = m[:, 3], self._ratio_scale(m[:, 2])
        spw, svw = self._std_weight_position, self._std_weight_velocity
        pos = self._centre_std(spw * h, 1.0)
        q = _eye_batch(np.stack(
            [pos, pos, _A_PROC * s, spw * h, svw * h, svw * h, _VA_PROC * s, svw * h],
            axis=1,
        ))
        m = m @ self._F.T
        p = self._F[None] @ p @ self._F.T[None] + q
        return (m[0], p[0]) if single else (m, p)

    def _r(self, m: np.ndarray) -> np.ndarray:
        h, s = m[:, 3], self._ratio_scale(m[:, 2])
        pos = self._centre_std(self._std_weight_position * h, 1.0)
        return _eye_batch(np.stack([pos, pos, _A_MEAS * s, self._std_weight_position * h], axis=1))

    def project(self, mean, covariance):
        single = mean.ndim == 1
        m = np.atleast_2d(mean)
        p = covariance[None] if single else covariance
        proj_mean = m @ self._H.T
        proj_cov = self._H[None] @ p @ self._H.T[None] + self._r(m)
        return (proj_mean[0], proj_cov[0]) if single else (proj_mean, proj_cov)

    def update(self, mean, covariance, measurement):
        proj_mean, proj_cov = self.project(mean, covariance)
        pht = covariance @ self._H.T
        gain = np.linalg.solve(proj_cov, pht.T).T
        new_mean = mean + gain @ (np.asarray(measurement, dtype=np.float64) - proj_mean)
        ikh = np.eye(2 * self.ndim) - gain @ self._H
        r = self._r(mean[None])[0]
        new_cov = ikh @ covariance @ ikh.T + gain @ r @ gain.T
        return new_mean, 0.5 * (new_cov + new_cov.T)


def _xyah_to_xywh(b: np.ndarray) -> np.ndarray:
    out = np.array(b, dtype=np.float64, copy=True)
    out[..., 2] = b[..., 2] * b[..., 3]
    return out


def _xywh_to_xyah(b: np.ndarray) -> np.ndarray:
    out = np.array(b, dtype=np.float64, copy=True)
    out[..., 2] = b[..., 2] / np.maximum(b[..., 3], 1e-9)
    return out


class WidthHeightKalman(KalmanBoxTracker):
    """Constant-velocity filter over (cx, cy, w, h), as in BoT-SORT.

    The tracker hands it boxes as (cx, cy, aspect, height); it converts them to
    width and height on the way in. The state it keeps is in width and height,
    so tracks using it must read their box with :class:`WidthHeightTrack`.
    """

    def initiate(self, measurement):
        z = _xyah_to_xywh(np.asarray(measurement, dtype=np.float64))
        w, h = z[2], z[3]
        spw, svw = self._std_weight_position, self._std_weight_velocity
        std = np.array([2 * spw * w, 2 * spw * h, 2 * spw * w, 2 * spw * h,
                        10 * svw * w, 10 * svw * h, 10 * svw * w, 10 * svw * h])
        return np.concatenate([z, np.zeros(4)]), np.diag(np.square(std))

    def predict(self, mean, covariance):
        single = mean.ndim == 1
        m = np.atleast_2d(mean)
        p = covariance[None] if single else covariance
        w, h = m[:, 2], m[:, 3]
        spw, svw = self._std_weight_position, self._std_weight_velocity
        q = _eye_batch(np.stack(
            [spw * w, spw * h, spw * w, spw * h, svw * w, svw * h, svw * w, svw * h], axis=1
        ))
        m = m @ self._F.T
        p = self._F[None] @ p @ self._F.T[None] + q
        return (m[0], p[0]) if single else (m, p)

    def _r(self, m: np.ndarray) -> np.ndarray:
        w, h, spw = m[:, 2], m[:, 3], self._std_weight_position
        return _eye_batch(np.stack([spw * w, spw * h, spw * w, spw * h], axis=1))

    def project(self, mean, covariance):
        single = mean.ndim == 1
        m = np.atleast_2d(mean)
        p = covariance[None] if single else covariance
        proj_mean = m @ self._H.T
        proj_cov = self._H[None] @ p @ self._H.T[None] + self._r(m)
        return (proj_mean[0], proj_cov[0]) if single else (proj_mean, proj_cov)

    def update(self, mean, covariance, measurement):
        z = _xyah_to_xywh(np.asarray(measurement, dtype=np.float64))
        proj_mean, proj_cov = self.project(mean, covariance)
        pht = covariance @ self._H.T
        gain = np.linalg.solve(proj_cov, pht.T).T
        new_mean = mean + gain @ (z - proj_mean)
        ikh = np.eye(2 * self.ndim) - gain @ self._H
        r = self._r(mean[None])[0]
        new_cov = ikh @ covariance @ ikh.T + gain @ r @ gain.T
        return new_mean, 0.5 * (new_cov + new_cov.T)

    def gating_distance(self, mean, covariance, measurements):
        meas = _xyah_to_xywh(np.asarray(measurements, dtype=np.float64).reshape(-1, 4))
        return super().gating_distance(mean, covariance, meas)

    def gating_distance_batch(self, means, covariances, measurements):
        meas = _xyah_to_xywh(np.asarray(measurements, dtype=np.float64).reshape(-1, 4))
        return super().gating_distance_batch(means, covariances, meas)


class WidthHeightTrack(Track):
    """A track whose filter state is (cx, cy, w, h); boxes are read accordingly."""

    def to_xyah(self) -> np.ndarray:
        return _xywh_to_xyah(self.mean[:4])

    def to_xyxy(self) -> np.ndarray:
        return xyah_to_xyxy(self.to_xyah())


class WidthHeightTracker(ByteTracker):
    """ByteTracker whose new tracks are :class:`WidthHeightTrack`."""

    def _spawn(self, det) -> None:
        self.tracks.append(
            WidthHeightTrack(
                track_id=self._next_id,
                detection_xyxy=det.xyxy,
                kf=self.kf,
                class_id=det.class_id,
                score=det.score,
                n_init=self.cfg.n_init,
                max_age=self.cfg.max_age,
                start_frame=self._frame,
                feature=det.feature,
                ema_alpha=self.cfg.appearance_ema_alpha,
                history_limit=self._history_limit,
            )
        )
        self._next_id += 1


def _weights(cfg: TrackerConfig) -> tuple[float, float]:
    scale = cfg.kf_noise_scale
    return (1.0 / 20.0) * scale, (1.0 / 160.0) * scale


def make_tracker(
    variant: str,
    config: TrackerConfig | None = None,
    *,
    pixel_floor: float = DEFAULT_PIXEL_FLOOR,
    ratio_ref: float = DEFAULT_RATIO_REF,
) -> ByteTracker:
    """Build one of ``VARIANTS`` on top of ``config`` (default config)."""
    base = config or TrackerConfig()
    if variant in REFERENCES:
        from experiments.aspect_gate import make_tracker as make_reference

        return make_reference(variant, base)
    if variant not in CANDIDATES:
        raise ValueError(f"unknown variant: {variant!r}")
    if not base.use_mahalanobis_gating:
        raise ValueError("the candidates keep the gate on")
    spw, svw = _weights(base)
    if variant == "wh_box":
        if base.use_oru or base.use_gmc or base.motion_residual_path is not None:
            raise ValueError("wh_box supports the plain tracker only (no ORU, GMC or residual)")
        tracker = WidthHeightTracker(base)
        tracker.kf = WidthHeightKalman(std_weight_position=spw, std_weight_velocity=svw)
        return tracker
    tracker = ByteTracker(base)
    tracker.kf = VehicleNoiseKalman(
        std_weight_position=spw,
        std_weight_velocity=svw,
        ratio_ref=ratio_ref if variant != "pixel_floor" else None,
        pixel_floor=pixel_floor if variant != "scaled_ratio" else None,
    )
    return tracker


__all__ = [
    "CANDIDATES",
    "REFERENCES",
    "VARIANTS",
    "PIXEL_FLOOR_CHOICES",
    "RATIO_REF_CHOICES",
    "VehicleNoiseKalman",
    "WidthHeightKalman",
    "WidthHeightTrack",
    "WidthHeightTracker",
    "make_tracker",
]
