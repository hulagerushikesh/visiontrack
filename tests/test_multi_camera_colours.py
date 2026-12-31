"""Learning each camera's colour shift (docs/MULTI_CAMERA_COLOURS.md), on made-up traffic."""
import numpy as np
import pytest

from experiments.multi_camera_colours import CASES, Case, Shifts, first_camera, make_seen
from experiments.multi_camera_joint import JointSettings, joint_pairs, learn_roads
from experiments.multi_camera_looks import SIZE, likeness, make_looks
from experiments.multi_camera_made_up_town import Town

SETTINGS = JointSettings(rounds=40)


@pytest.fixture(scope="module")
def town():
    recordings = [Town(7).record(part, 40) for part in range(2)]
    return [r.tracks for r in recordings], [r.vehicle for r in recordings]


def spread(shifts: Shifts, true: np.ndarray) -> float:
    """Typical error of the shifts; a change shared by all cameras does not matter."""
    error = shifts.now - true
    return float(np.sqrt(((error - error.mean(axis=0)) ** 2).mean()))


def test_no_shift_gives_the_looks_used_before(town):
    tracks, vehicles = town
    seen, clean = make_seen(Case("x"), 3, 1, vehicles, tracks)
    rng = np.random.default_rng((3, 1))
    for look, same, vehicle in zip(seen, clean, vehicles, strict=True):
        assert np.allclose(look, make_looks(vehicle, 1.1, None, rng))
        assert np.array_equal(look, same)


def test_shift_is_one_change_per_camera(town):
    tracks, vehicles = town
    for case in (Case("x", 1.0), Case("x", 1.0, each_time=True)):
        seen, clean = make_seen(case, 3, 0, vehicles, tracks)
        found = []
        for look, same, t in zip(seen, clean, tracks, strict=True):
            change = {c: (look - same)[t.keys[:, 0] == c] for c in np.unique(t.keys[:, 0])}
            assert all(np.allclose(rows, rows[0]) for rows in change.values())
            found.append(np.array([rows[0] for rows in change.values()]))
        assert np.allclose(found[0], found[1]) != case.each_time


def test_first_camera_is_the_earliest(town):
    tracks, vehicles = town
    home = first_camera(vehicles[0], tracks[0])
    for v in np.unique(vehicles[0])[:20]:
        rows = np.flatnonzero(vehicles[0] == v)
        first = rows[np.argmin(tracks[0].start[rows])]
        assert (home[rows] == tracks[0].keys[first, 0]).all()


def test_true_matches_give_the_true_shift(town):
    """With mixed traffic the average is wrong; matches of one vehicle still show the shift."""
    tracks, vehicles = town
    case = Case("x", 1.0, noise=0.3, mix=0.5)
    seen, clean = make_seen(case, 3, 0, vehicles, tracks)
    shifts = Shifts(seen, tracks, case.noise)
    true = np.zeros_like(shifts.now)
    matches = []
    for look, same, where, vehicle in zip(seen, clean, shifts.where, vehicles, strict=True):
        true[where] = look - same
        a, b = np.nonzero(np.triu(vehicle[:, None] == vehicle[None, :], 1))
        matches.append((a, b, np.ones(len(a))))
    before = spread(shifts, true)
    for look, table in zip(shifts(matches), shifts.tables(), strict=True):
        assert np.array_equal(look, table)
    assert spread(shifts, true) < before / 2


def test_no_matches_leave_the_average(town):
    tracks, vehicles = town
    seen, _ = make_seen(Case("x", 1.0), 3, 0, vehicles, tracks)
    shifts = Shifts(seen, tracks, 1.1)
    shifts([(np.array([], int), np.array([], int), np.array([]))] * 2)
    assert np.allclose(shifts.now, shifts.first)
    assert shifts.now.shape[1] == SIZE


def test_learning_the_shift_finds_more_right_pairs(town):
    tracks, vehicles = town
    case = Case("x", 2.0, noise=0.5)
    seen, _ = make_seen(case, 3, 0, vehicles, tracks)
    plain = [likeness(look, look, case.noise, None) for look in seen]
    shifts = Shifts(seen, tracks, case.noise)
    roads = learn_roads(tracks, SETTINGS, shifts.tables(), shifts)

    def right(roads, looks):
        return sum(vehicle[a] == vehicle[b]
                   for t, look, vehicle in zip(tracks, looks, vehicles, strict=True)
                   for a, b in joint_pairs(t, roads, SETTINGS, look))

    assert right(roads, shifts.tables()) > 1.5 * right(learn_roads(tracks, SETTINGS, plain), plain)


def test_case_names_differ():
    assert len({case.name for case in CASES}) == len(CASES)
