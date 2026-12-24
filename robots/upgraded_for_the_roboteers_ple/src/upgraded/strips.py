"""Clear strips on the facets."""
import math

import build123d as bd

from robot.cad.parts_lib import one, rect

from . import params as P
from .planes import ALONG, NX, NY


def strip(which):
    """Clear strip on the lower end of facet 0 (front), 1 (right) or 2 (left)."""
    low, high, margin, thick = P.STRIP
    if which == 0:
        mid, way, tan, long = (0, P.LIP_Y), (0, 1), P.FRONT_TAN, 2 * P.FRONT_HW
    else:
        mid, way, tan, long = ((P.HALF_W + P.FRONT_HW) / 2, (P.LIP_Y + P.CORNER_Y) / 2), (NX, NY), P.CORNER_TAN, ALONG
    lean = math.atan(tan)
    face = bd.Plane(origin=(*mid, P.LIP_Z), x_dir=(-way[1], way[0], 0), z_dir=(way[0] * math.sin(lean), way[1] * math.sin(lean), math.cos(lean)))
    out = one(face * bd.extrude(rect(margin - long / 2, long / 2 - margin, low, high), thick))
    return one(bd.mirror(out, bd.Plane.YZ)) if which == 2 else out
