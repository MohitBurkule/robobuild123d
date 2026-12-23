"""Wheels, belts and nut pockets."""

from math import cos, pi, sin

import build123d as b

from . import params as P
from .shapes import cut, fuse, rod

LOBES = 6
FAR = 60.0


def hexagon(af, p, axis, length):
    pl = b.Plane(origin=p, z_dir=axis)
    r = af / (2 * cos(pi / LOBES))
    pts = [pl.from_local_coords((r * cos(2 * pi * k / LOBES), r * sin(2 * pi * k / LOBES), 0)) for k in range(LOBES)]
    return b.Solid.extrude(b.Face(b.Wire.make_polygon(pts, close=True)), pl.z_dir * length)


def _star():
    x0, r = P.WHEEL_X - P.WHEEL_W / 2, P.STAR_R - P.LOBE_R
    lobe = lambda t: rod(P.LOBE_R, (x0, r * cos(t), r * sin(t)), (1, 0, 0), P.WHEEL_W)
    return fuse(rod(P.CORE_R, (x0, 0, 0), (1, 0, 0), P.WHEEL_W), *[lobe(2 * pi * k / LOBES) for k in range(LOBES)])


def tyre():
    """Cast yellow polyurethane tyre keyed on the hub's six lobes (axis on x, right side)."""
    ring = rod(P.WHEEL_R, (P.WHEEL_X - P.WHEEL_W / 2, 0, 0), (1, 0, 0), P.WHEEL_W)
    return cut(ring.fillet(P.TYRE_EDGE, ring.edges().filter_by(b.GeomType.CIRCLE)), _star())


def star():
    """Six-lobe spider, printed in one piece with the pulley sleeve that runs through it."""
    return cut(_star(), rod(P.FLANGE_R - P.FUSE, (0, 0, 0), (1, 0, 0), FAR))


def pulley(driven):
    """Sleeve with the O-ring groove inboard. Driven: pressed on the motor shaft. Idler: runs on the M3 axle screw."""
    g = P.BELT_CS / 2 + P.GROOVE_GAP
    sleeve = rod(P.FLANGE_R, (P.HUB_IN, 0, 0), (1, 0, 0), P.HUB_OUT - P.HUB_IN)
    trench = cut(rod(P.CORE_R, (P.BELT_X - g, 0, 0), (1, 0, 0), 2 * g), rod(P.PULLEY_R, (P.BELT_X - 1, 0, 0), (1, 0, 0), 2))
    s = cut(sleeve, trench, b.Solid.make_torus(P.PULLEY_R, g, b.Plane(origin=(P.BELT_X, 0, 0), z_dir=(1, 0, 0))))
    if driven:
        return cut(s, rod(P.SHAFT_BORE_R, (0, 0, 0), (1, 0, 0), P.MOTOR_X + P.MOTOR_SHAFT + P.FIT))
    return cut(s, rod(P.AXLE_BORE_R, (0, 0, 0), (1, 0, 0), FAR), rod(P.AXLE_HEAD_R, (P.AXLE_HEAD_X, 0, 0), (1, 0, 0), FAR))


def belt():
    """Stretched O-ring round both grooves (right side, world frame)."""
    r, y, z = P.PULLEY_R, P.AXLE_Y, P.AXLE_Z
    v = lambda a, c: b.Vector(P.BELT_X, a, c)
    path = b.Wire([b.Edge.make_line(v(-y, z + r), v(y, z + r)), b.Edge.make_three_point_arc(v(y, z + r), v(y + r, z), v(y, z - r)),
                   b.Edge.make_line(v(y, z - r), v(-y, z - r)), b.Edge.make_three_point_arc(v(-y, z - r), v(-y - r, z), v(-y, z + r))])
    pl = b.Plane(origin=path.position_at(0), z_dir=path.tangent_at(0))
    return b.Solid.sweep(b.Face(b.Wire(b.Edge.make_circle(P.BELT_CS / 2, pl))), path)
