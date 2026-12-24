"""How a chassis stands in its robot. The generator draws every tub the same way: Y forward, the floor below, the lid on top. A
robot whose spec has another front, or whose lid is its belly, draws it like that too and turns the result with a `Stance`:

    AHEAD = Stance("+x")                        # the robot's front points along +X
    BELLY_LID = Stance(inverted=True, level=9)  # upside down: rolled half a turn about the Y axis at height 9
    tub = AHEAD.solid(CHASSIS.tub())            # `box`, `point` and `pose` turn a part's place and its spec `rot` alike
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from robot import shapes, xform
from robot.cad.bay import Box3

HEADINGS = {"+y": 0, "+x": -90, "-y": 180, "-x": 90}        # degrees about Z that turn +Y there
HALF_TURN = 180
UPRIGHT = 1e-9          # |cos| of the middle angle below which the outer two turn about one axis
DIGITS = 9              # 180 degrees leave 1e-16 where 0 is meant


def angles(turn: np.ndarray) -> tuple:
    """The spec's (rx, ry, rz) in degrees of a rotation matrix, the inverse of `xform.euler`."""
    across = math.hypot(turn[0, 0], turn[1, 0])
    if across > UPRIGHT:
        rad = math.atan2(turn[2, 1], turn[2, 2]), math.atan2(-turn[2, 0], across), math.atan2(turn[1, 0], turn[0, 0])
    else:
        rad = math.atan2(-turn[1, 2], turn[1, 1]), math.atan2(-turn[2, 0], across), 0.0
    return tuple(round(math.degrees(a), DIGITS) + 0.0 for a in rad)


@dataclass(frozen=True)
class Stance:
    """`forward`: where the generator's +Y points in the robot. `inverted`: rolled half a turn about the Y axis at height `level`,
    so that the floor is on top and right and left change sides."""

    forward: str = "+y"
    inverted: bool = False
    level: float = 0.0

    @property
    def matrix(self) -> np.ndarray:
        if self.forward not in HEADINGS:
            raise ValueError(f"forward must be one of {', '.join(HEADINGS)}, not {self.forward!r}")
        roll = HALF_TURN if self.inverted else 0
        return xform.pose((0, 0, 2 * self.level if self.inverted else 0), (0, roll, HEADINGS[self.forward]))

    def solid(self, solid):
        return shapes.place(solid, self.matrix)

    def point(self, at) -> tuple:
        return tuple(round(float(c), DIGITS) + 0.0 for c in xform.apply(self.matrix, at))

    def direction(self, d) -> tuple:
        return tuple(round(float(c), DIGITS) + 0.0 for c in xform.apply_dir(self.matrix, d))

    def box(self, b: Box3) -> Box3:
        return Box3(*(tuple(f(pair) for pair in zip(self.point(b.lo), self.point(b.hi))) for f in (min, max)))

    def pose(self, at, rot=(0, 0, 0)) -> tuple:
        """The (at, rot) in the robot's spec of a part that has this place in the chassis."""
        return self.point(at), angles((self.matrix @ xform.pose(at, rot))[:3, :3])
