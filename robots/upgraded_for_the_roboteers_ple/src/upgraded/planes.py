"""The facets of the plough and what every part takes from them."""
import math

import build123d as bd

from robot.cad.parts_lib import one
from robot.cad.rounding import combined
from robot.cad.servo_lifter import FAR

from . import params as P


C = P.CORE
ALONG = math.hypot(P.HALF_W - P.FRONT_HW, P.LIP_Y - P.CORNER_Y)
NX, NY = (P.LIP_Y - P.CORNER_Y) / ALONG, (P.HALF_W - P.FRONT_HW) / ALONG         # the corner facet's direction in the plan
def corner_points(inset):
    """Ends of the corner facet's bottom edge when all edges move in by `inset`."""
    reach = P.FRONT_HW * NX + P.LIP_Y * NY - inset
    x, y = P.HALF_W - inset, P.LIP_Y - inset
    return (x, (reach - x * NX) / NY), ((reach - y * NY) / NX, y)


def outline(inset=0.0):
    """Half plan of the tub: narrow between the wheels, full width ahead of them, then the plough's edge."""
    x, y, in_ = C.well_x1 - inset, C.well_r + inset, P.BLUNT / P.FRONT_TAN + inset
    return [(x, P.REAR_Y + inset), (x, y), (P.HALF_W - inset, y), *corner_points(in_)]


def over_facets(v=0.0):
    """Rooms over the three facets, their planes moved out by v."""
    def over(nx, ny, tan):
        up = bd.Vector(nx * math.sin(math.atan(tan)), ny * math.sin(math.atan(tan)), math.cos(math.atan(tan)))
        return bd.Plane(origin=bd.Vector(P.FRONT_HW * (nx > 0), P.LIP_Y, P.LIP_Z) + up * v, z_dir=up) * bd.Box(
            3 * FAR, 3 * FAR, FAR, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    corner = over(NX, NY, P.CORNER_TAN)
    return [over(0, 1, P.FRONT_TAN), corner, one(bd.mirror(corner, bd.Plane.YZ))]


def clipped(body, rooms):
    for room in rooms:
        body = combined(body, room, cut=True)
    return body


def plan_at(z):
    """Half plan of the body at height z, front part."""
    front, x = front_y(z), P.HALF_W
    reach = P.FRONT_HW * NX + P.LIP_Y * NY - (z - P.LIP_Z) / P.CORNER_TAN
    return (x, (reach - x * NX) / NY), ((reach - front * NY) / NX, front)


def front_y(z):
    return P.LIP_Y - (z - P.LIP_Z) / P.FRONT_TAN


def links():
    """Screws of the hood's bridge, on both sides of the gear."""
    x, y = P.LINK
    return (P.GEAR_X + x, y), (P.GEAR_X - x, y)
