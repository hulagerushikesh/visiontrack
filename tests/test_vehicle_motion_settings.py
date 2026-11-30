"""Experiment-only vehicle motion-settings candidates, checked on made-up data."""
import numpy as np
import pytest

from experiments.vehicle_motion_settings import (
    CANDIDATES,
    VARIANTS,
    VehicleNoiseKalman,
    WidthHeightKalman,
    WidthHeightTrack,
    make_tracker,
)
from visiontrack.core.geometry import xyxy_to_xyah
from visiontrack.core.kalman import KalmanBoxTracker
from visiontrack.detection.base import Detection
from visiontrack.tracking.config import TrackerConfig


def _run(kf, first, later):
    mean, cov = kf.initiate(first)
    for z in later:
        mean, cov = kf.predict(mean, cov)
        mean, cov = kf.update(mean, cov, z)
    return kf.predict(mean, cov)


def _ids(variant, boxes):
    tracker = make_tracker(variant)
    seen = set()
    for box in boxes:
        seen |= {o.track_id for o in tracker.update([Detection(np.array(box, float), 0.9, 2)])}
    return len(seen)


# A vehicle turning: width drops from 120 to 80 px, height fixed.
TURNING = [[200 + 3 * k, 300, 200 + 3 * k + (120 if k < 6 else 80), 360] for k in range(12)]
# A small (30 px tall) fast vehicle that jumps 10 px sideways once.
SMALL_FAST = [[100 + 8 * k + (10 if k >= 6 else 0), 200, 140 + 8 * k + (10 if k >= 6 else 0), 230]
              for k in range(12)]


def test_neutral_noise_filter_matches_library_filter():
    first = np.array([100.0, 80.0, 1.8, 60.0])
    later = [np.array([103.0, 81.0, 1.7, 61.0]), np.array([107.0, 83.0, 1.75, 61.5])]
    m0, p0 = _run(KalmanBoxTracker(), first, later)
    m1, p1 = _run(VehicleNoiseKalman(), first, later)
    np.testing.assert_allclose(m1, m0, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(p1, p0, rtol=1e-12, atol=1e-12)
    meas = np.array([[110.0, 85.0, 1.3, 62.0]])
    d0 = KalmanBoxTracker().gating_distance_batch(m0[None], p0[None], meas)
    d1 = VehicleNoiseKalman().gating_distance_batch(m1[None], p1[None], meas)
    np.testing.assert_allclose(d1, d0, rtol=1e-12)


def test_pixel_floor_widens_small_boxes_only():
    floor = 3.0
    kf = VehicleNoiseKalman(pixel_floor=floor)
    small = kf.predict(*kf.initiate(np.array([0.0, 0.0, 1.5, 30.0])))
    _, s_small = kf.project(*small)
    assert np.sqrt(s_small[0, 0]) > np.sqrt(
        KalmanBoxTracker().project(*KalmanBoxTracker().predict(
            *KalmanBoxTracker().initiate(np.array([0.0, 0.0, 1.5, 30.0]))))[1][0, 0])
    big = np.array([0.0, 0.0, 1.5, 400.0])  # 1/20 of 400 = 20 px, above the floor
    np.testing.assert_allclose(
        kf.project(*kf.predict(*kf.initiate(big)))[1],
        KalmanBoxTracker().project(*KalmanBoxTracker().predict(*KalmanBoxTracker().initiate(big)))[1],
        rtol=1e-12,
    )


def test_scaled_ratio_matches_default_at_reference_ratio_and_widens_for_cars():
    ref = 0.4
    kf = VehicleNoiseKalman(ratio_ref=ref)
    lib = KalmanBoxTracker()
    ped = np.array([50.0, 50.0, ref, 100.0])
    np.testing.assert_allclose(
        kf.project(*kf.predict(*kf.initiate(ped)))[1],
        lib.project(*lib.predict(*lib.initiate(ped)))[1],
        rtol=1e-12,
    )
    car = np.array([50.0, 50.0, 2.0, 60.0])
    s_kf = kf.project(*kf.predict(*kf.initiate(car)))[1]
    s_lib = lib.project(*lib.predict(*lib.initiate(car)))[1]
    assert s_kf[2, 2] == pytest.approx(s_lib[2, 2] * (2.0 / ref) ** 2, rel=1e-9)
    assert s_kf[3, 3] == pytest.approx(s_lib[3, 3], rel=1e-12)


def test_width_height_filter_round_trips_and_gates_in_pixels():
    kf = WidthHeightKalman()
    xyah = np.array([100.0, 80.0, 2.0, 50.0])
    mean, _ = kf.initiate(xyah)
    np.testing.assert_allclose(mean[:4], [100.0, 80.0, 100.0, 50.0])
    track = WidthHeightTrack(1, np.array([50.0, 55.0, 150.0, 105.0]), kf)
    np.testing.assert_allclose(track.to_xyxy(), [50.0, 55.0, 150.0, 105.0])
    np.testing.assert_allclose(track.to_xyah(), xyxy_to_xyah(np.array([50.0, 55.0, 150.0, 105.0])))
    # A car whose width drops by a third is inside this gate but outside the default.
    m, p = kf.predict(*kf.initiate(xyah))
    lm, lp = KalmanBoxTracker().predict(*KalmanBoxTracker().initiate(xyah))
    shrunk = np.array([[100.0, 80.0, 2.0 * 2 / 3, 50.0]])
    assert kf.gating_distance_batch(m[None], p[None], shrunk)[0, 0] < 9.4877
    assert KalmanBoxTracker().gating_distance_batch(lm[None], lp[None], shrunk)[0, 0] > 9.4877


def test_variants_build_and_library_default_is_untouched():
    for variant in VARIANTS:
        assert make_tracker(variant) is not None
    for variant in CANDIDATES:
        assert make_tracker(variant).cfg.use_mahalanobis_gating is True
    assert type(make_tracker("gate_on").kf) is KalmanBoxTracker
    assert type(make_tracker("scaled_ratio").kf).__name__ == "VehicleNoiseKalman"
    assert make_tracker("scaled_ratio").kf.pixel_floor is None
    assert make_tracker("pixel_floor").kf.ratio_ref is None
    assert TrackerConfig().use_mahalanobis_gating is True
    with pytest.raises(ValueError):
        make_tracker("nope")
    with pytest.raises(ValueError):
        make_tracker("wh_box", TrackerConfig(use_oru=True))
    with pytest.raises(ValueError):
        make_tracker("pixel_floor", TrackerConfig(use_mahalanobis_gating=False))
    with pytest.raises(ValueError):
        VehicleNoiseKalman(pixel_floor=0.0)


@pytest.mark.parametrize(
    ("variant", "turning_ids", "small_fast_ids"),
    [
        ("gate_on", 2, 2),
        ("gate_off", 1, 1),
        ("wh_box", 1, 1),
        ("scaled_ratio", 1, 2),
        ("pixel_floor", 2, 1),
        ("scaled_ratio_pixel_floor", 1, 1),
    ],
)
def test_each_candidate_fixes_the_cause_it_targets(variant, turning_ids, small_fast_ids):
    assert _ids(variant, TURNING) == turning_ids
    assert _ids(variant, SMALL_FAST) == small_fast_ids


def test_replay_is_deterministic():
    def run():
        tracker = make_tracker("scaled_ratio_pixel_floor")
        frames = []
        for b in TURNING + SMALL_FAST:
            out = tracker.update([Detection(np.array(b, float), 0.9, 2)])
            frames.append([(o.track_id, *np.round(o.xyxy, 9)) for o in out])
        return frames

    assert run() == run()
