"""Wheels: printed hubs with a spur gear on the inside, TPU tooth-tread tyres, idler gears and headed axles."""

from __future__ import annotations

import math

from . import params as P
from .shapes import gear_x, rod_x, slab_x, solid, span


def _mirror(s, side):
    import build123d as bd
    return s if side > 0 else s.mirror(bd.Plane.YZ)


def driven(front, side):
    return P.MOTOR_Y[side] == (P.FRONT_Y if front else P.REAR_Y)


def build_hub(front, side):
    y, z, r = P.FRONT_Y if front else P.REAR_Y, P.WHEEL_R, P.RIM_R
    x0, x1 = P.GEAR_X0, P.WHEEL_X1
    h = gear_x(x0, P.GEAR_X1, y, z, P.DRIVE_Z, P.GEAR_M, 0.0)
    h = h + rod_x(r, P.GEAR_X1, x1, y, z) + rod_x(P.LIP_R, x1 - P.LIP_T, x1, y, z)
    rim = r - P.RIM_T
    boss = P.AXLE_HUB_BOSS_R if front and not driven(front, side) else P.HUB_BOSS_R
    if front:    # spoked, pockets open outward
        ring = rod_x(rim, x0 + P.WEB_T, x1 + 1, y, z) - rod_x(boss, x0, x1 + 1, y, z)
        for k in range(P.SPOKES):
            a = math.radians(90 + 360 * k / P.SPOKES)
            c, s = math.cos(a), math.sin(a)
            w = P.SPOKE_HALF_W
            spoke = slab_x([(y - w * s, z + w * c), (y + rim * c - w * s, z + rim * s + w * c),
                            (y + rim * c + w * s, z + rim * s - w * c), (y + w * s, z - w * c)], x1 - 1 - P.SPOKE_T, x1 - 1)
            ring = ring - spoke
        h = h - ring
    else:        # closed face, pocket open inward
        h = h - (rod_x(rim, x0 - 1, x1 - P.WEB_T, y, z) - rod_x(boss, x0 - 1, x1, y, z))
    if not driven(front, side):
        h = h + rod_x(boss, x0 - P.HUB_SPACER, x0, y, z)
    if driven(front, side):    # catalog shaft: 3 mm round with a flat 1.0 mm above the axis
        h = h - (rod_x(P.AXLE_D / 2, x0 - 1, P.SHAFT_END, y, z) & span((0, P.FAR), (y - r, y + r), (z - r, z + P.D_FLAT)))
    elif front:                # turns on a fixed axle headed outside
        h = h - rod_x(P.AXLE_D / 2 + P.RUN, x0 - 2, x1 + 1, y, z) - rod_x(P.AXLE_HEAD_POCKET_R, x1 - P.AXLE_HEAD_POCKET, x1 + 1, y, z)
    else:                      # pressed on an axle that turns in the tub and is headed inside
        h = h - rod_x(P.AXLE_D / 2, x0 - 2, P.LIVE_AXLE_END + P.SEAT_GAP, y, z)
    return _mirror(solid(h), side)


def build_tyre(front, side):
    y, z = P.FRONT_Y if front else P.REAR_Y, P.WHEEL_R
    x0, x1 = P.TYRE_X0, P.WHEEL_X1 - P.LIP_T
    n, half, draft = P.TREAD_N, P.TREAD_FILL, P.TREAD_DRAFT
    ro, ri = P.WHEEL_R, P.WHEEL_R - P.TREAD_H
    pts = []
    for k in range(n):
        for r, f in ((ri, -half), (ro, -half + draft), (ro, half - draft), (ri, half)):
            a = -math.pi / 2 + 2 * math.pi * (k + f) / n
            pts.append((y + r * math.cos(a), z + r * math.sin(a)))
    t = slab_x(pts, x0, x1) - rod_x(P.RIM_R, x0 - 1, x1 + 1, y, z)
    return _mirror(solid(t), side)


def build_idler(side):
    # gaps (not teeth) face both wheels, whose teeth point along +-y
    g = gear_x(P.GEAR_X0, P.GEAR_X1, P.IDLER_Y, P.WHEEL_R, P.DRIVE_Z, P.GEAR_M, 180 / P.DRIVE_Z, bore=P.AXLE_D / 2 + P.RUN)
    ring = rod_x(P.IDLER_POCKET_R, P.GEAR_X0 + P.IDLER_WEB, P.GEAR_X1 + 1, P.IDLER_Y, P.WHEEL_R) - rod_x(P.HUB_BOSS_R, P.GEAR_X0, P.GEAR_X1 + 1, P.IDLER_Y, P.WHEEL_R)
    spacer = rod_x(P.HUB_BOSS_R, P.GEAR_X0 - P.HUB_SPACER, P.GEAR_X0, P.IDLER_Y, P.WHEEL_R)
    bore = rod_x(P.AXLE_D / 2 + P.RUN, P.GEAR_X0 - 2, P.GEAR_X1, P.IDLER_Y, P.WHEEL_R)
    return _mirror(solid(g - ring + spacer - bore), side)


def build_live_axle(side):
    """Rear axle of the undriven closed wheel: pushed out through the wall boss into the hub, head inside the tub."""
    y, z = P.REAR_Y, P.WHEEL_R
    head = P.LIVE_AXLE_IN - 0.1
    s = rod_x(P.AXLE_D / 2, head, P.LIVE_AXLE_END, y, z) + rod_x(P.LIVE_HEAD_R, head - P.LIVE_HEAD_T, head, y, z)
    return _mirror(solid(s), side)


def build_axle(front, side):
    """Turned steel stub: plain 3 mm shank pressed into the tub, a head outside keeps the wheel or idler on."""
    y, z = P.FRONT_Y if front else P.IDLER_Y, P.WHEEL_R
    seat = P.WHEEL_X1 - P.AXLE_HEAD_SINK if front else P.GEAR_X1 + P.FIT
    s = rod_x(P.AXLE_D / 2, P.AXLE_IN + P.AXLE_BORE_STEP, seat, y, z) + rod_x(P.AXLE_HEAD_R, seat, seat + P.AXLE_HEAD_T, y, z)
    return _mirror(solid(s), side)
