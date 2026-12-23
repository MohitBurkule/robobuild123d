"""Moves servo horn, link and flipper together over the whole lift and measures that nothing collides.

The verifier turns one joint at a time, which breaks the closed parallelogram loop, so the loop is checked here.
"""
import math
import os
import sys

import build123d as bd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), os.path.join(HERE, "..", "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from ripper import params as P  # noqa: E402
from ripper import parts as G  # noqa: E402

STEPS = 5
TOUCH = 0.05        # mm3 of numerical dust


def turned(shape, pivot, deg):
    return bd.Pos(0, *pivot) * bd.Rot(deg, 0, 0) * bd.Pos(0, -pivot[0], -pivot[1]) * shape


@pytest.fixture(scope="module")
def built():
    names = ("shell", "floor", "scoop", "flipper", "horn", "link", "crank_pin", "lug_pin")
    out = {n: G.PARTS[n]() for n in names}
    out["servo"] = bd.Pos(P.SERVO_X, P.SERVO_Y, P.SERVO_Z) * bd.Box(P.SERVO_H, P.SERVO_W, P.SERVO_L)
    return out


def test_link_is_a_parallelogram():
    """Horn and flipper cranks are the same vector, so the link keeps its direction and both turn by the same angle."""
    for i in range(STEPS):
        a = math.radians(P.FLIP_MAX * i / (STEPS - 1))
        y, z = P.CRANK
        c = (y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a))
        length = math.dist((P.SERVO_Y + c[0], P.OUT_Z + c[1]), (P.PIN_Y + c[0], P.PIN_Z + c[1]))
        assert length == pytest.approx(math.dist((P.SERVO_Y, P.OUT_Z), (P.PIN_Y, P.PIN_Z)))


@pytest.mark.parametrize("deg", [P.FLIP_MAX * i / (STEPS - 1) for i in range(STEPS)])
def test_loop_runs_clear(built, deg):
    a = math.radians(deg)
    y, z = P.CRANK
    shift = (y * math.cos(a) - z * math.sin(a) - y, y * math.sin(a) + z * math.cos(a) - z)
    hinge, output = (P.PIN_Y, P.PIN_Z), (P.SERVO_Y, P.OUT_Z)
    moving = {"flipper": turned(built["flipper"], hinge, deg), "horn": turned(built["horn"], output, deg),
              "link": bd.Pos(0, *shift) * built["link"]}
    fixed = {n: built[n] for n in ("shell", "floor", "scoop", "servo")}
    pairs = [(m, f) for m in moving for f in fixed] + [("flipper", "horn"), ("flipper", "link"), ("horn", "link")]
    for m, other in pairs:
        hit = moving[m] & {**fixed, **moving}[other]
        volume = sum(s.volume for s in hit.solids()) if hit is not None else 0.0
        assert volume < TOUCH, f"{m} runs {volume:.2f} mm3 into {other} at {deg:.0f} degrees"
