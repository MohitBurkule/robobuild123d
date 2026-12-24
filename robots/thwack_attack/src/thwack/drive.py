"""Belt-linked wheels: rear pair on the gearmotors, front pair on headed axles."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import rod_x, slab_x, solid, span


def _side(s, side):
    return s if side > 0 else s.mirror(bd.Plane.YZ)


def _y(front):
    return P.FRONT_Y if front else P.REAR_Y


def _torus(r, y):
    return bd.Solid.make_torus(P.BELT_R, r, bd.Plane(origin=(P.BELT_X, y, P.WHEEL_R), z_dir=(1, 0, 0)))


def _sleeve(x0, x1, y, z):
    """Round key with two flats that joins pulley and wheel."""
    return rod_x(P.KEY_R, x0, x1, y, z) & span((x0, x1), (y - z, y + z), (z - P.KEY_FLAT, z + P.KEY_FLAT))


def build_pulley(front, side):
    """Belt pulley with the sleeve that carries the wheel; bored for the motor's D-shaft or the front axle."""
    y, z = _y(front), P.WHEEL_R
    x0, x1 = P.PULLEY_X[0], P.WHEEL_X[0]
    p = rod_x(P.FLANGE_R, x0, x1, y, z) - _torus(P.BELT_CS / 2 + P.GROOVE_CLEAR, y)
    half = P.BELT_CS / 2 + P.GROOVE_CLEAR            # straight flanks above the round groove bottom
    p = p - (rod_x(P.FLANGE_R + 1, P.BELT_X - half, P.BELT_X + half, y, z) - rod_x(P.BELT_R, x0, x1, y, z))
    p = p + _sleeve(x0, P.AXLE_SEAT, y, z)
    if front:
        p = p + rod_x(P.AXLE_BOSS_R, x0 - P.HUB_SPACER, x0, y, z) - rod_x(P.AXLE_D / 2 + P.RUN, P.HALF_W, x1 + z, y, z)
    else:                                            # the motors lie with the shaft flat to the rear
        p = p - (rod_x(P.AXLE_D / 2, x0 - 1, P.WHEEL_X[1], y, z) & span((0, P.FAR), (y - P.D_FLAT, y + z), (0, P.FAR)))
    return _side(solid(p), side)


def build_hub(front, side):
    y, z = _y(front), P.WHEEL_R
    x0, x1 = P.WHEEL_X
    h = rod_x(P.RIM_R, x0, x1, y, z)
    h = h - (rod_x(P.RIM_R - P.RIM_T, x0 + P.WEB_T, x1 + 1, y, z) - rod_x(P.HUB_BOSS_R, x0, P.AXLE_SEAT, y, z))
    return _side(solid(h - _sleeve(x0 - 1, x1, y, z)), side)


def build_tyre(front, side):
    y, z = _y(front), P.WHEEL_R
    ro, ri, half, draft = P.WHEEL_R, P.WHEEL_R - P.TREAD_H, P.TREAD_FILL, P.TREAD_DRAFT
    pts = []
    for k in range(P.TREAD_N):
        for r, f in ((ri, -half), (ro, -half + draft), (ro, half - draft), (ri, half)):
            a = -math.pi / 2 + 2 * math.pi * (k + f) / P.TREAD_N
            pts.append((y + r * math.cos(a), z + r * math.sin(a)))
    return _side(solid(slab_x(pts, P.TYRE_X0, P.WHEEL_X[1]) - rod_x(P.RIM_R, 0, P.FAR, y, z)), side)


def build_axle(side):
    """Turned steel stub pressed into the tub boss; its head keeps the wheel on."""
    y, z = P.FRONT_Y, P.WHEEL_R
    return _side(solid(rod_x(P.AXLE_D / 2, P.AXLE_IN, P.AXLE_SEAT + P.FIT, y, z) + rod_x(P.AXLE_HEAD_R, P.AXLE_SEAT + P.FIT, P.AXLE_SEAT + P.FIT + P.AXLE_HEAD_T, y, z)), side)


def build_belt(side):
    """Stretched O-ring: two straights and two half rings."""
    r, x, z = P.BELT_CS / 2, P.BELT_X, P.WHEEL_R
    box = lambda a, b: span((0, P.FAR), (a, b), (-P.FAR, P.FAR))  # noqa: E731
    out = (_torus(r, P.FRONT_Y) & box(P.FRONT_Y, P.FAR)) + (_torus(r, P.REAR_Y) & box(-P.FAR, P.REAR_Y))
    for s in P.SIDES:
        out = out + bd.Solid.make_cylinder(r, P.FRONT_Y - P.REAR_Y, bd.Plane(origin=(x, P.REAR_Y, z + s * P.BELT_R), z_dir=(0, 1, 0)))
    return _side(solid(out), side)
