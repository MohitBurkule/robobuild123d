"""Corner rounding with this robot's settings; the drawing helpers come from robot.shapes."""
from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.cad.parts_lib import extrude_z as slab  # noqa: F401 - used by the part modules
from robot.cad.rounding import round_notches  # noqa: F401
from robot.shapes import box, mirror_x, one, prism_x, prism_y, rod_x, rod_y, rod_z  # noqa: F401

from . import params as P

FAR = 200.0
ease = partial(rounding.ease, together=True, min_turn=40)     # corners that meet each other only round together


def poly(*pts):
    return bd.make_face(bd.Polyline(*pts, close=True))


def area(x0, x1, y0, y1):
    """Plan rectangle from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(abs(x1 - x0), abs(y1 - y0))


def in_yz(sketch, x0, x1):
    """A sketch drawn as (y, z), extruded along x."""
    s = bd.extrude(bd.Plane.YZ * sketch, x1 - x0)
    return bd.Pos(x0, 0, 0) * s


def softened(solid, pick=None):
    return ease(solid, (0.95 * P.BLEND, P.BLEND / 2), pick=pick)          # a little under BLEND, so no face coincides with a rounded wall
