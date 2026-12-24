"""Small build123d helpers shared by the part files."""

from __future__ import annotations

from functools import partial

import build123d as bd

from robot.cad.parts_lib import rect  # noqa: F401
from robot.shapes import box, mirror_x as flip, one as _one, prism_x as yz  # noqa: F401

yz_sketch = yz      # it takes points or a sketch
one = partial(_one, clean="last")


def cyl(r, a, b):
    """Cylinder from point a to point b."""
    a, b = bd.Vector(a), bd.Vector(b)
    return bd.Plane(origin=a, z_dir=(b - a).normalized()) * bd.Cylinder(
        r, (b - a).length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def rounded(sk, r):
    """Round the convex corners of a cavity sketch (= the inside corners of the printed part)."""
    return bd.offset(bd.offset(sk, -r, kind=bd.Kind.INTERSECTION), r, kind=bd.Kind.ARC)


def circ(x, y, r):
    return bd.Pos(x, y) * bd.Circle(r)
