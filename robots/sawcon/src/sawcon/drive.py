"""Wheels: orange printed hubs with five spokes, tooth-tread TPU tyres, headed axles for the free front pair."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import rod_x, slab_x, solid, span


def _side(s, side):
    return s if side > 0 else s.mirror(bd.Plane.YZ)


def build_hub(front, side):
    y, z, r = P.FRONT_Y if front else P.REAR_Y, P.WHEEL_R, P.RIM_R
    x0, x1 = P.WHEEL_X0, P.WHEEL_X1
    h = rod_x(r, x0, x1, y, z) + rod_x(P.LIP_R, x1 - P.LIP_T, x1, y, z)
    rim, boss = r - P.RIM_T, P.IDLE_BOSS_R if front else P.HUB_BOSS_R
    ring = rod_x(rim, x0 - 1, x1 + 1, y, z) - rod_x(boss, x0 - 1, x1 + 1, y, z)
    top = x1 - P.SPOKE_DISH
    for k in range(P.SPOKES):
        a = math.radians(90 + 360 * k / P.SPOKES)
        c, s, w = math.cos(a), math.sin(a), P.SPOKE_HALF_W
        ring = ring - slab_x([(y - w * s, z + w * c), (y + rim * c - w * s, z + rim * s + w * c),
                              (y + rim * c + w * s, z + rim * s - w * c), (y + w * s, z - w * c)], top - P.SPOKE_T, top)
    h = h - ring + rod_x(boss, x0 - P.HUB_STEP, x0, y, z)
    if front:
        h = h - rod_x(P.SHAFT_R + P.RUN, x0 - 2, x1 + 1, y, z) - rod_x(P.AXLE_POCKET_R, x1 - P.AXLE_POCKET, x1 + 1, y, z)
    else:       # catalog shaft: 3 mm round with a flat above the axis
        h = h - (rod_x(P.SHAFT_R - P.PRESS, x0 - 2, P.SHAFT_END, y, z) & span((0, P.FAR), (y - r, y + r), (z - r, z + P.D_FLAT - P.PRESS)))
    return _side(solid(h), side)


def build_tyre(front, side):
    y, z = P.FRONT_Y if front else P.REAR_Y, P.WHEEL_R
    n, half, draft, ro, ri = P.TREAD_N, P.TREAD_FILL, P.TREAD_DRAFT, P.WHEEL_R, P.WHEEL_R - P.TREAD_H
    pts = []
    for k in range(n):
        for r, f in ((ri, -half), (ro, -half + draft), (ro, half - draft), (ri, half)):
            a = -math.pi / 2 + 2 * math.pi * (k + f) / n
            pts.append((y + r * math.cos(a), z + r * math.sin(a)))
    t = slab_x(pts, P.WHEEL_X0, P.WHEEL_X1 - P.LIP_T) - rod_x(P.RIM_R, 0, P.FAR, y, z)
    return _side(solid(t), side)


def build_axle(side):
    """Turned steel stub: 3 mm shank pressed into the pod wall boss, the head outside keeps the wheel on."""
    y, z, seat = P.FRONT_Y, P.WHEEL_R, P.WHEEL_X1 - P.AXLE_HEAD_SINK
    s = rod_x(P.SHAFT_R, P.AXLE_IN + P.AXLE_STEP, seat, y, z) + rod_x(P.AXLE_HEAD_R, seat, seat + P.AXLE_HEAD_T, y, z)
    return _side(solid(s), side)
