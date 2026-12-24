"""Rear wheels: printed hubs with three swept windows, ribbed TPU tyres."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import mirrored, rod_x, slab_x, solid, span


def _lens(deg):
    """Window in the wheel face: two arcs meeting in points."""
    a = math.radians(deg)
    h, w = P.LENS_L / 2, P.LENS_W / 2
    r = (h * h + w * w) / (2 * w)
    n = 8
    t = math.asin(h / r)
    arc = [(r * math.sin(-t + 2 * t * i / n), r * math.cos(-t + 2 * t * i / n) - (r - w)) for i in range(n + 1)]
    pts = arc + [(u, -v) for u, v in reversed(arc[1:-1])]
    rot = [(P.LENS_R - 1.2 + v, -u) for u, v in pts]
    return [(P.AXLE_Y + u * math.cos(a) - v * math.sin(a), P.WHEEL_R + u * math.sin(a) + v * math.cos(a)) for u, v in rot]


def build_hub(side):
    y, z, x0, x1 = P.AXLE_Y, P.WHEEL_R, P.WHEEL_X0, P.WHEEL_X1
    h = rod_x(P.RIM_R, x0, x1, y, z) + rod_x(P.LIP_R, x1 - P.LIP_T, x1, y, z)
    h = h - rod_x(P.RIM_R - P.RIM_T, x0 - 1, x1 - P.WEB_T, y, z) + rod_x(P.HUB_BOSS_R, x0, x1, y, z)
    for d in P.LENS_AT:
        h = h - (slab_x(_lens(d), x0, x1 + 1) - rod_x(P.HUB_BOSS_R, x0 - 1, x1 + 2, y, z))
    h = h - (rod_x(P.SHAFT_R, x0 - 1, P.SHAFT_END, y, z) & span((0, P.FAR), (y - 9, y + 9), (z - 9, z + P.D_FLAT)))
    return mirrored(solid(h), side)


def build_tyre(side):
    y, z, x0, x1 = P.AXLE_Y, P.WHEEL_R, P.WHEEL_X0, P.WHEEL_X1 - P.LIP_T
    pts = []
    for k in range(P.TREAD_N):
        for r, f in ((P.WHEEL_R - P.TREAD_H, -P.TREAD_ROOT), (P.WHEEL_R, -P.TREAD_TIP), (P.WHEEL_R, P.TREAD_TIP), (P.WHEEL_R - P.TREAD_H, P.TREAD_ROOT)):
            a = -math.pi / 2 + 2 * math.pi * (k + f) / P.TREAD_N
            pts.append((y + r * math.cos(a), z + r * math.sin(a)))
    return mirrored(solid(slab_x(pts, x0, x1) - rod_x(P.RIM_R, x0 - 1, x1 + 1, y, z)), side)
