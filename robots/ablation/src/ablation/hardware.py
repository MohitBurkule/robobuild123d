"""Wheels, belts, nuts' pockets: turned / bought / cast parts."""

from math import cos, pi, sin

import build123d as b

from . import params as P
from .shapes import cut, fuse, one, rod


def hexagon(af, p, axis, length):
    pl = b.Plane(origin=p, z_dir=axis)
    r = af / 3 ** 0.5
    pts = [pl.from_local_coords((r * cos(pi / 3 * k), r * sin(pi / 3 * k), 0)) for k in range(6)]
    return b.Solid.extrude(b.Face(b.Wire.make_polygon(pts, close=True)), pl.z_dir * length)


SHAFT_END = 20.25                  # gearmotor origin to shaft tip


def _star(grow=0.0):
    x0 = P.WHEEL_X - P.WHEEL_W / 2
    core = rod(P.CORE_R + grow, (x0, 0, 0), (1, 0, 0), P.WHEEL_W)
    r = P.STAR_R - P.LOBE_R
    return fuse(core, *[rod(P.LOBE_R + grow, (x0, r * cos(k * pi / 3), r * sin(k * pi / 3)), (1, 0, 0), P.WHEEL_W)
                        for k in range(6)])


def tyre():
    """Cast yellow polyurethane tyre keyed on the hub's six lobes (axis on x, right side)."""
    ring = rod(P.WHEEL_R, (P.WHEEL_X - P.WHEEL_W / 2, 0, 0), (1, 0, 0), P.WHEEL_W)
    ring = ring.fillet(0.8, ring.edges().filter_by(b.GeomType.CIRCLE))
    return cut(ring, _star())


def star():
    """Six-lobe spider, printed in one piece with the pulley sleeve that runs through it."""
    return cut(_star(), rod(P.FLANGE_R - P.FUSE, (0, 0, 0), (1, 0, 0), 60))


def pulley(driven):
    """Sleeve with the O-ring groove inboard. Driven: pressed on the motor shaft. Idler: runs on the M3 axle screw."""
    x0, x1 = P.HUB_IN, P.HUB_OUT
    g = P.BELT_CS / 2 + 0.05
    boss = rod(P.FLANGE_R, (x0, 0, 0), (1, 0, 0), x1 - x0)
    c = b.Solid.make_torus(P.PULLEY_R + 0.0, g, b.Plane(origin=(P.BELT_X, 0, 0), z_dir=(1, 0, 0)))
    ring = cut(rod(P.FLANGE_R + 1, (P.BELT_X - g, 0, 0), (1, 0, 0), 2 * g), rod(P.PULLEY_R, (P.BELT_X - 2, 0, 0), (1, 0, 0), 4))
    s = cut(boss, ring, c)
    if driven:
        return cut(s, rod(1.53, (0, 0, 0), (1, 0, 0), P.MOTOR_X + SHAFT_END + 0.1))
    return cut(s, rod(1.62, (0, 0, 0), (1, 0, 0), 60), rod(3.1, (P.AXLE_HEAD_X, 0, 0), (1, 0, 0), 9))


def belt():
    """Stretched O-ring round both grooves (right side, world frame)."""
    r, y, z, x = P.PULLEY_R + 0.0, P.AXLE_Y, P.AXLE_Z, P.BELT_X
    v = lambda a, c: b.Vector(x, a, c)
    path = b.Wire([b.Edge.make_line(v(-y, z + r), v(y, z + r)), b.Edge.make_three_point_arc(v(y, z + r), v(y + r, z), v(y, z - r)),
                   b.Edge.make_line(v(y, z - r), v(-y, z - r)), b.Edge.make_three_point_arc(v(-y, z - r), v(-y - r, z), v(-y, z + r))])
    pl = b.Plane(origin=path.position_at(0), z_dir=path.tangent_at(0))
    return b.Solid.sweep(b.Face(b.Wire(b.Edge.make_circle(P.BELT_CS / 2, pl))), path)
