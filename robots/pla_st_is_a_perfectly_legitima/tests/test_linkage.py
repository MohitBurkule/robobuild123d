"""Moves the real closed loop (servo horn, link, arm with wedge) through its stroke and measures overlaps with the fixed parts."""
import sys
from math import cos, radians, sin
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build123d import Axis, Pos  # noqa: E402
from plast import params as P  # noqa: E402
from plast.parts import PARTS  # noqa: E402

ARM = ("arm", "wedge_mount", "wedge")
CRANK = ("horn", "link_pin")
FIXED = ("body", "lid_front", "lid_rear", "lid_tower_r", "lid_tower_l", "saddle", "skirt_r", "skirt_l", "wheel_fr", "wheel_fl")


@pytest.fixture(scope="module")
def solids():
    return {k: PARTS[k]() for k in (*ARM, *CRANK, *FIXED, "link")}


def pose(solids, deg):
    pivot, servo = Axis((0, *P.PIVOT), (1, 0, 0)), Axis((0, *P.SERVO_OUT), (1, 0, 0))
    out = {k: solids[k].rotate(pivot, deg) for k in ARM} | {k: solids[k].rotate(servo, deg) for k in CRANK}
    t0, t1 = radians(P.LEVER_DEG), radians(P.LEVER_DEG + deg)
    return out | {"link": Pos(0, P.LEVER * (cos(t1) - cos(t0)), P.LEVER * (sin(t1) - sin(t0))) * solids["link"]}


def overlap(a, b):
    c = a & b
    return 0.0 if c is None else sum(s.volume for s in c.solids())


@pytest.mark.parametrize("deg", [0, 5, 15, 30, P.ARM_MAX])
def test_stroke_is_clear(solids, deg):
    moved = pose(solids, deg)
    pairs = [(m, f, moved[m], solids[f]) for m in moved for f in FIXED]
    names = list(moved)
    pairs += [(a, b, moved[a], moved[b]) for i, a in enumerate(names) for b in names[i + 1:] if {a, b} != set(CRANK)]
    hits = {(a, b): round(v, 3) for a, b, p, q in pairs if (v := overlap(p, q)) > .01}
    assert not hits


def test_horn_and_arm_are_a_parallelogram():
    lever = [(p[0] - c[0], p[1] - c[1]) for p, c in ((P.ARM_PIN, P.PIVOT), (P.HORN_PIN, P.SERVO_OUT))]
    assert lever[0] == pytest.approx(lever[1])


def test_wedge_lifts():
    y, z = -P.PIVOT[0], P.WEDGE_GAP - P.PIVOT[1]
    a = radians(P.ARM_MAX)
    assert y * sin(a) + z * cos(a) - z > 60
