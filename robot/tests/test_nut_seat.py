"""Nuts: a modelled nut in its pocket, a nut on the outside of a wall; and collapsed triangles at a fillet's pole."""
import numpy as np

from robot.cad import seat
from robot.geom import drop_collapsed

SCREW = {"id": "s", "designation": "M3x10", "at": [0, 0, 6], "dir": [0, 0, -1], "head": "cap"}


def _wall(P):
    """6 mm plate, z 0..6, with a 3.4 mm hole."""
    return (P[:, 2] > 0) & (P[:, 2] < 6) & (np.hypot(P[:, 0], P[:, 1]) > 1.7)


def _row(hole, inside):
    f = {**SCREW, "hole": {"into": "nut", "grip": 6.0, "clearance_d": 3.4, "head": "cap", **hole}}
    return next(r for r in seat.judge(f, seat.probe(f, inside)) if r[0].startswith("nut_"))


def test_surface_nut_bears_on_the_wall():
    assert _row({"nut_z": 6.0, "nut_fit": "surface"}, _wall)[:2] == ("nut_seat", True)
    assert not _row({"nut_z": 6.0}, _wall)[1]                          # undeclared: a pocket is still expected
    assert not _row({"nut_z": 8.0, "nut_fit": "surface"}, _wall)[1]    # hangs 2 mm below the wall
    assert not _row({"nut_z": 3.0, "nut_fit": "surface"}, _wall)[1]    # buried in it


def test_collapsed_triangle_dropped():
    V = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 0]], float)
    F = np.array([[0, 1, 2], [0, 3, 1]])
    assert drop_collapsed(V, F).tolist() == [[0, 1, 2]]
    assert drop_collapsed(V, F[:0]).shape == (0, 3)
