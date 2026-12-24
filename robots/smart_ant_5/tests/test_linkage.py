"""Moves the closed loop (servo horn, link, door) through its stroke and measures overlaps with each other and with the fixed parts."""
import sys
from math import atan2, degrees
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build123d import Axis, Pos  # noqa: E402
from smart_ant import params as P  # noqa: E402
from robot.cad import rounding  # noqa: E402
from smart_ant.parts import PARTS  # noqa: E402
from smart_ant.shapes import SLOPE, slab  # noqa: E402

DOOR = ("door", "strip", "sheet", "door_pin")
HORN = ("horn", "horn_pin")
STROKE = [0, 10, 20, 30, 40, 50, 60, P.DOOR_MAX]
THREADED = ({"horn", "horn_pin"}, {"door", "door_pin"}, {"strip", "sheet"}, {"door", "sheet"})     # screwed into or lying on each other
TOUCH = 0.01


@pytest.fixture(scope="module")
def solids():
    rounding.ROUND = False                                        # corner rounding is slow and lies away from the linkage
    s = {k: PARTS[k]() for k in (*HORN, "link", "body", "base", "brass", "hinge_pin")}
    s |= {k: SLOPE * PARTS[k]() for k in DOOR}
    along = [(P.SERVO_CT - h, P.SERVO_CT + h) for h in (P.SERVO_L / 2, P.EAR_HALF)]
    ns = (P.SERVO_TOP - P.SERVO_T, P.SERVO_TOP)
    s["servo"] = slab((P.SERVO_FACE, P.SERVO_FACE + P.SERVO_H), along[0], ns) + slab(P.EAR_X, along[1], ns)
    half = P.BATTERY_T / 2
    s["battery"] = slab((P.BATTERY_CX - P.BATTERY_W / 2, P.BATTERY_CX + P.BATTERY_W / 2),
                        (P.BATTERY_CT - P.BATTERY_L / 2, P.BATTERY_CT + P.BATTERY_L / 2), (P.BATTERY_N - half, P.BATTERY_N + half))
    for name, x, ct, n in (("servo_strap", sum(P.EAR_X) / 2, P.SERVO_CT, P.SERVO_TOP), ("battery_strap", P.BATTERY_CX, P.BATTERY_CT, P.BATTERY_TOP)):
        s[name] = SLOPE * (Pos(x, ct, n) * PARTS[name]())
    rounding.ROUND = True
    return s


def pose(solids, deg):
    turn, pin, horn_pin = P.crank(deg)
    out = {k: solids[k].rotate(Axis((0, *P.HINGE), (1, 0, 0)), deg) for k in DOOR}
    out |= {k: solids[k].rotate(Axis((0, *P.SERVO_YZ), (1, 0, 0)), turn - P.HORN_REST) for k in HORN}
    rest = atan2(P.PIN[1] - P.HORN_PIN[1], P.PIN[0] - P.HORN_PIN[0])
    now = atan2(pin[1] - horn_pin[1], pin[0] - horn_pin[0])
    link = solids["link"].rotate(Axis((0, *P.HORN_PIN), (1, 0, 0)), degrees(now - rest))
    return out | {"link": Pos(0, horn_pin[0] - P.HORN_PIN[0], horn_pin[1] - P.HORN_PIN[1]) * link}


def volume(a, b):
    c = a & b
    return 0.0 if c is None else sum(s.volume for s in c.solids())


@pytest.mark.parametrize("deg", STROKE)
def test_stroke_is_clear(solids, deg):
    moved = pose(solids, deg)
    fixed = [k for k in solids if k not in moved]
    hits = {(m, f): v for m, s in moved.items() for f in fixed if (v := volume(s, solids[f])) > TOUCH}
    names = list(moved)
    hits |= {(a, b): v for i, a in enumerate(names) for b in names[i + 1:] if {a, b} not in THREADED and (v := volume(moved[a], moved[b])) > TOUCH}
    assert not hits


def test_crank_never_locks():
    """The link keeps a lever arm on both the door and the horn, and the horn turns one way all through the stroke."""
    turns = []
    for deg in STROKE:
        t, pin, hp = P.crank(deg)
        turns.append(t)
        u = [(a - b) / P.LINK_LEN for a, b in zip(pin, hp)]
        on_door = abs((pin[0] - P.HINGE[0]) * u[1] - (pin[1] - P.HINGE[1]) * u[0])
        on_horn = abs((hp[0] - P.SERVO_YZ[0]) * u[1] - (hp[1] - P.SERVO_YZ[1]) * u[0])
        assert on_door > 5 and on_horn > 1, (deg, on_door, on_horn)
    assert turns == sorted(turns)
    assert turns[-1] - turns[0] == pytest.approx(P.HORN_TRAVEL)
