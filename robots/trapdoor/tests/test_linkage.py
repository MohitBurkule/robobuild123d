"""Moves horn and arm together through the stroke, as the pin in the slot makes them, and measures overlaps with each other and the fixed parts."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build123d import Axis  # noqa: E402
from robot.cad.parts_lib import span  # noqa: E402
from trapdoor import params as P  # noqa: E402
from trapdoor.parts import PARTS  # noqa: E402

STEPS = 7
TOUCH = 0.01                                        # mm3
ARM = ("plate", "block")


@pytest.fixture(scope="module")
def solids():
    s = {k: PARTS[k]() for k in (*ARM, "horn", "tub", "lid")}
    half = P.SERVO_EAR_T / 2
    z = P.SERVO_TOP - P.SERVO_W, P.SERVO_TOP
    s["servo"] = span(P.SERVO_X - P.SERVO_H / 2, P.SERVO_X + P.SERVO_H / 2, P.SERVO_Y - P.SERVO_CASE / 2, P.SERVO_Y + P.SERVO_CASE / 2, *z)
    s["servo"] += span(P.EAR_X - half, P.EAR_X + half, P.SERVO_BACK, P.SERVO_FRONT, *z)
    return s


def overlap(a, b):
    c = a & b
    return 0.0 if c is None else sum(s.volume for s in c.solids())


@pytest.mark.parametrize("step", range(STEPS))
def test_stroke_is_clear(solids, step):
    turn = P.HORN_REST + P.HORN_TRAVEL * step / (STEPS - 1)
    arm = {k: solids[k].rotate(Axis((0, P.HINGE_Y, P.HINGE_Z), (1, 0, 0)), P.arm_angle(turn) - P.arm_angle(P.HORN_REST)) for k in ARM}
    horn = solids["horn"].rotate(Axis((0, P.SERVO_OUT_Y, P.SERVO_Z), (1, 0, 0)), turn - P.HORN_REST)
    fixed = {k: solids[k] for k in ("tub", "lid", "servo")}
    hits = {(m, f): v for m, s in {**arm, "horn": horn}.items() for f, t in fixed.items() if (v := overlap(s, t)) > TOUCH}
    hits |= {("horn", k): v for k, s in arm.items() if (v := overlap(horn, s)) > TOUCH}
    assert not hits


def test_full_lift():
    assert P.arm_angle(P.HORN_TOP) == pytest.approx(P.LIFT_DEG, abs=0.01)
    assert P.arm_angle(P.HORN_REST) == pytest.approx(0, abs=0.01)


def test_lift_force_beats_an_opponent():
    """At the lip, at half the servo's stall torque, the arm still raises a 150 g robot's front half."""
    torque = 1.8 * 98.07 / 2                        # N mm, CAT: 1.8 kg cm
    force = torque * P.RATIO / (P.LIP_Y - P.HINGE_Y)
    assert force > 0.150 * 9.81 / 2
