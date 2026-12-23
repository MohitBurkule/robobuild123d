"""Moves the real closed loop (servo horn, link, arm) through its stroke and measures overlaps with the fixed parts."""
import sys
from math import cos, radians, sin
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build123d import Axis, Pos  # noqa: E402
from tiger import params as P  # noqa: E402
from tiger.parts import PARTS  # noqa: E402

ARM = ("arm", "tube_front", "tube_rear_r", "tube_rear_l", "scoop_plate", "clamp_strip")
FIXED = ("body", "lid", "nose_fork", "fork_r", "fork_l")


@pytest.fixture(scope="module")
def solids():
    return {k: PARTS[k]() for k in (*ARM, *FIXED, "link", "horn", "link_pin", "nose_wedge")}


def pose(solids, deg):
    pivot, servo = Axis((0, *P.PIVOT), (1, 0, 0)), Axis((0, *P.SERVO_YZ_OUT), (1, 0, 0))
    out = {k: solids[k].rotate(pivot, deg) for k in ARM}
    out |= {k: solids[k].rotate(servo, deg) for k in ("horn", "link_pin")}
    t0, t1 = radians(P.LEVER_DEG), radians(P.LEVER_DEG + deg)
    dy, dz = P.LEVER * (cos(t1) - cos(t0)), P.LEVER * (sin(t1) - sin(t0))
    out["link"] = Pos(0, dy, dz) * solids["link"]
    return out


def overlap(a, b):
    c = a & b
    return 0.0 if c is None else sum(s.volume for s in c.solids())


@pytest.mark.parametrize("deg", [0, 15, 30, P.ARM_MAX])
def test_stroke_is_clear(solids, deg):
    moved = pose(solids, deg)
    hits = {(m, f): v for m, s in moved.items() for f in (*FIXED, "nose_wedge") if (v := overlap(s, solids[f])) > .01}
    names = list(moved)
    hits |= {(a, b): v for i, a in enumerate(names) for b in names[i + 1:] if {a, b} != {"horn", "link_pin"} and (v := overlap(moved[a], moved[b])) > .01}
    assert not hits


def test_scoop_lifts():
    y, z = (u - v for u, v in zip(P.SCOOP_TIP, P.PIVOT))
    a = radians(P.ARM_MAX)
    assert y * sin(a) + z * cos(a) - z > 60
