"""Moves the real closed loop (servo horn, link, arm) through its stroke and measures overlaps with the fixed parts."""
import sys
from math import acos, atan2, cos, degrees, hypot, radians, sin
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build123d import Axis, Pos  # noqa: E402
from flik import params as P  # noqa: E402
from flik.parts import PARTS, box, cyl_x  # noqa: E402

ARM = ("arm", "flipper", "lid", "pin")
FIXED = ("tub", "deck", "side_r", "side_l", "tab_r", "tab_l", "servo")
STROKE = [0, 10, 20, 30, 40, 50, P.ARM_MAX]
SERVO_LEN = 22.7


def crank(deg):
    """(horn angle, pin, horn pin) for an arm angle: the horn pin is LINK_LEN from the arm's pin."""
    a = radians(deg)
    y, z = P.PIN[0], P.PIN[1] - P.HINGE_Z
    pin = (y * cos(a) - z * sin(a), P.HINGE_Z + y * sin(a) + z * cos(a))
    dy, dz = pin[0] - P.SERVO_YZ[0], pin[1] - P.SERVO_YZ[1]
    d = hypot(dy, dz)
    c = (P.HORN_R ** 2 + d ** 2 - P.LINK_LEN ** 2) / (2 * P.HORN_R * d)
    assert abs(c) < 1, f"the link cannot reach at {deg} deg"
    t = atan2(dz, dy) + acos(c)
    t = t + radians(360) if t < 0 else t
    return degrees(t), pin, (P.SERVO_YZ[0] + P.HORN_R * cos(t), P.SERVO_YZ[1] + P.HORN_R * sin(t))


@pytest.fixture(scope="module")
def solids():
    s = {k: PARTS[k]() for k in (*ARM[:3], *FIXED[:-1], "link", "horn", "link_pin")}
    s["pin"] = cyl_x(P.PIN_R, -P.ARM_X, 25 - P.ARM_X, *P.PIN)
    y, z = P.SERVO_CY, P.SERVO_YZ[1]
    s["servo"] = box(P.SERVO_FACE, P.SERVO_FACE + SERVO_LEN, y - P.SERVO_HY, y + P.SERVO_HY, z - P.SERVO_HZ, z + P.SERVO_HZ)
    return s


def pose(solids, deg):
    turn, pin, horn_pin = crank(deg)
    out = {k: solids[k].rotate(Axis((0, 0, P.HINGE_Z), (1, 0, 0)), deg) for k in ARM}
    out |= {k: solids[k].rotate(Axis((0, *P.SERVO_YZ), (1, 0, 0)), turn - P.HORN_REST) for k in ("horn", "link_pin")}
    rest = atan2(P.PIN[1] - P.HORN_PIN[1], P.PIN[0] - P.HORN_PIN[0])
    now = atan2(pin[1] - horn_pin[1], pin[0] - horn_pin[0])
    link = solids["link"].rotate(Axis((0, *P.HORN_PIN), (1, 0, 0)), degrees(now - rest))
    out["link"] = Pos(0, horn_pin[0] - P.HORN_PIN[0], horn_pin[1] - P.HORN_PIN[1]) * link
    return out


def volume(a, b):
    c = a & b
    return 0.0 if c is None else sum(s.volume for s in c.solids())


@pytest.mark.parametrize("deg", STROKE)
def test_stroke_is_clear(solids, deg):
    moved = pose(solids, deg)
    joined = ({"horn", "link_pin"}, {"arm", "pin"})             # threaded into each other
    hits = {(m, f): v for m, s in moved.items() for f in FIXED if (v := volume(s, solids[f])) > .01}
    names = list(moved)
    hits |= {(a, b): v for i, a in enumerate(names) for b in names[i + 1:]
             if {a, b} not in joined and (v := volume(moved[a], moved[b])) > .01}
    assert not hits


def test_crank_never_locks():
    """The link keeps a lever arm on both the horn and the arm, and the servo travel is what the horn joint declares."""
    turns = []
    for deg in STROKE:
        t, pin, hp = crank(deg)
        turns.append(t)
        u = [(a - b) / P.LINK_LEN for a, b in zip(pin, hp)]
        on_arm = abs(pin[0] * u[1] - (pin[1] - P.HINGE_Z) * u[0])
        on_horn = abs((hp[0] - P.SERVO_YZ[0]) * u[1] - (hp[1] - P.SERVO_YZ[1]) * u[0])
        assert on_arm > 5 and on_horn > 1, (deg, on_arm, on_horn)
    assert turns == sorted(turns, reverse=True)
    assert abs(turns[-1] - turns[0]) <= abs(P.HORN_MIN)


def test_flip_height():
    y, z = P.PLATE_TIP[0], P.PLATE_TIP[1] - P.HINGE_Z
    a = radians(P.ARM_MAX)
    assert y * sin(a) + z * cos(a) - z > 60
