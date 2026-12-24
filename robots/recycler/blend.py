"""Printed parts with every inside corner rounded (robot/cad/rounding.py), as models for the spec.

`build(radius, shape=...)` takes a spec shape and fillets its concave edges. `round_inside` in robot/shapes.py does the same
for straight edges along one axis only.
`build(radius, box=[x, y, z])` is a centred box with every edge round, used to cut pockets and channels.
"""

from __future__ import annotations

from pathlib import Path

from build123d import Pos, Solid

from robot import shapes
from robot.cad.rounding import AXIS_R, along, soften_closed


def rounded_box(size, radius):
    """Box with every edge round, upright edges a little more: three equal fillets would meet in a sphere patch."""
    box = Solid.make_box(*size)
    box = box.fillet(AXIS_R * radius, [e for e in box.edges() if along("Z")(e)])
    top = size[2]
    return box.fillet(radius, [e for e in box.edges() if min(abs(e.position_at(0.5).Z), abs(e.position_at(0.5).Z - top)) < 1e-6])


def build(radius, shape=None, box=None, axis="Z"):
    if box is not None:
        return Pos(-box[0] / 2, -box[1] / 2, -box[2] / 2) * rounded_box(box, radius)
    return soften_closed(shapes.to_solid(shape, Path(__file__).resolve().parent), radius, axis, passes=3)
