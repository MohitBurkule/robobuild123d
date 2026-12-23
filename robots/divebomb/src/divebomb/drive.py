"""Wheels: printed hubs with a spur gear on the inside, TPU tooth-tread tyres, idler gears and headed axles."""

from __future__ import annotations

import math

from . import params as P
from .shapes import gear_x, rod_x, slab_x, solid, span

LIP_R = P.RIM_R + 1.3
LIP_T = 0.9


def _mirror(s, side):
    import build123d as bd
    return s if side > 0 else s.mirror(bd.Plane.YZ)


def driven(front, side):
    return P.MOTOR_Y[side] == (P.FRONT_Y if front else P.REAR_Y)


def build_hub(front, side):
    y, z, r = P.FRONT_Y if front else P.REAR_Y, P.WHEEL_R, P.RIM_R
    x0, x1 = P.GEAR_X0, P.WHEEL_X1
    h = gear_x(x0, P.GEAR_X1, y, z, P.DRIVE_Z, P.GEAR_M, 0.0)
    h = h + rod_x(r, P.GEAR_X1, x1, y, z) + rod_x(LIP_R, x1 - LIP_T, x1, y, z)
    boss, rim = 3.3, r - 1.8
    if front:    # spoked, pockets open outward
        ring = rod_x(rim, x0 + 1.6, x1 + 1, y, z) - rod_x(boss, x0, x1 + 1, y, z)
        for k in range(5):
            a = math.radians(90 + 72 * k)
            c, s = math.cos(a), math.sin(a)
            w = 1.0
            spoke = slab_x([(y - w * s, z + w * c), (y + rim * c - w * s, z + rim * s + w * c),
                            (y + rim * c + w * s, z + rim * s - w * c), (y + w * s, z - w * c)], x1 - 4.0, x1 - 1.0)
            ring = ring - spoke
        h = h - ring
    else:        # closed face, pocket open inward
        h = h - (rod_x(rim - 0.6, x0 - 1, x1 - 1.6, y, z) - rod_x(boss, x0 - 1, x1, y, z))
    if driven(front, side):    # catalog shaft: 3 mm round with a flat 1.0 mm above the axis
        h = h - (rod_x(1.5, x0 - 1, P.MOTOR_X + 19.75, y, z) & span((0, 90), (y - 5, y + 5), (z - 5, z + 1.0)))
    elif front:                # turns on a fixed axle headed outside
        h = h - rod_x(P.AXLE_D / 2 + 0.12, x0 - 1, x1 + 1, y, z) - rod_x(3.1, x1 - 0.6, x1 + 1, y, z)
    else:                      # pressed on an axle that turns in the tub and is headed inside
        h = h - rod_x(P.AXLE_D / 2, x0 - 1, x1 - 2.4, y, z)
    return _mirror(solid(h), side)


def build_tyre(front, side):
    y, z = P.FRONT_Y if front else P.REAR_Y, P.WHEEL_R
    x0, x1 = P.GEAR_X1 + 1.2, P.WHEEL_X1 - LIP_T
    n, half = P.TREAD_N, 0.27
    ro, ri = P.WHEEL_R, P.WHEEL_R - P.TREAD_H
    pts = []
    for k in range(n):
        for r, f in ((ri, -half), (ro, -half + 0.03), (ro, half - 0.03), (ri, half)):
            a = -math.pi / 2 + 2 * math.pi * (k + f) / n
            pts.append((y + r * math.cos(a), z + r * math.sin(a)))
    t = slab_x(pts, x0, x1) - rod_x(P.RIM_R, x0 - 1, x1 + 1, y, z)
    return _mirror(solid(t), side)


def build_idler(side):
    # gaps (not teeth) face both wheels, whose teeth point along +-y
    g = gear_x(P.GEAR_X0, P.GEAR_X1, P.IDLER_Y, P.WHEEL_R, P.DRIVE_Z, P.GEAR_M, 180.0 / P.DRIVE_Z, bore=P.AXLE_D / 2 + 0.12)
    ring = rod_x(6.6, P.GEAR_X0 + 1.4, P.GEAR_X1 + 1, P.IDLER_Y, P.WHEEL_R) - rod_x(3.3, P.GEAR_X0, P.GEAR_X1 + 1, P.IDLER_Y, P.WHEEL_R)
    return _mirror(solid(g - ring), side)


def build_live_axle(side):
    """Rear axle of the undriven closed wheel: pushed out through the wall boss into the hub, head inside the tub."""
    y, z = P.REAR_Y, P.WHEEL_R
    s = rod_x(P.AXLE_D / 2, P.LIVE_AXLE_IN - 0.1, P.WHEEL_X1 - 2.5, y, z) + rod_x(2.4, P.LIVE_AXLE_IN - 1.1, P.LIVE_AXLE_IN - 0.1, y, z)
    return _mirror(solid(s), side)


def build_axle(front, side):
    """Turned steel stub: plain 3 mm shank pressed into the tub, a head outside keeps the wheel or idler on."""
    y, z = P.FRONT_Y if front else P.IDLER_Y, P.WHEEL_R
    seat = P.WHEEL_X1 - 0.45 if front else P.GEAR_X1 + 0.15
    s = rod_x(P.AXLE_D / 2, P.AXLE_IN + 0.8, seat, y, z) + rod_x(2.6, seat, seat + 1.2, y, z)
    return _mirror(solid(s), side)
