"""Small drawing helpers: boxes by limits, side profiles, discs across the robot."""
from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.cad.rounding import round_notches  # noqa: F401 - used by the part modules

ease = partial(rounding.ease, together=True, min_turn=rounding.NOTCH_TURN)     # corners that meet each other only round together


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rod_x(x0, x1, y, z, r):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def rod_z(x, y, z0, z1, r):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side(points, x0, x1):
    """A profile drawn in (y, z), extruded from x0 to x1."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def sheet_yz(sketch, x0, x1, y, z):
    """A sketch in (y, z) round the point (y, z), extruded from x0 to x1."""
    return bd.Pos(x0, y, z) * bd.extrude(bd.Plane.YZ * sketch, x1 - x0)


def mirror_x(solid):
    return bd.mirror(solid, bd.Plane.YZ)


def touches(edge, centre, size, gap):
    """True when the edge's box comes within `gap` of a part's box."""
    b = edge.bounding_box()
    return all(lo - gap < c + s / 2 and hi + gap > c - s / 2 for lo, hi, c, s in zip(b.min, b.max, centre, size))
