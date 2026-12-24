"""Wheels: printed hub on the gearmotor's D shaft with a rubber tyre."""
import math

import build123d as bd

from . import params as P
from .shapes import box, mirror_x, rod_x

BOSS_R, BOSS_L = 3.0, 5.0
TYRE_T = 1.6
RIBS, RIB_DEPTH, RIB_W = 32, 0.4, 0.9       # aws64: fine straight knurl
WEB_T = 1.2


def _tube(d, r0, r1, x0, x1):
    return rod_x(x0, x1, P.WHEEL_Y, d.axle_z, r1) - rod_x(x0 - 1, x1 + 1, P.WHEEL_Y, d.axle_z, r0)


def rim_r(d):
    return d.wheel_r - TYRE_T


def hub(d):
    x0, x1 = d.wheel_x, d.wheel_x + d.wheel_w
    face = rod_x(x1 - WEB_T, x1, P.WHEEL_Y, d.axle_z, rim_r(d) - P.RIB / 2)
    h = _tube(d, rim_r(d) - P.RIB, rim_r(d), x0, x1) + face + rod_x(x1 - min(BOSS_L, d.wheel_w), x1, P.WHEEL_Y, d.axle_z, BOSS_R)
    fit = P.SNUG / 4
    bore = rod_x(x0 - 1, x1 + 1, P.WHEEL_Y, d.axle_z, P.SHAFT_R + fit)
    flat = box(x0 - 1, x1 + 1, P.WHEEL_Y + P.SHAFT_FLAT + fit, P.WHEEL_Y + d.wheel_r, d.axle_z - P.POST, d.axle_z + P.POST)
    return h - (bore - flat)


def tyre(d):
    x0, x1 = d.wheel_x, d.wheel_x + d.wheel_w
    t = _tube(d, rim_r(d), d.wheel_r, x0, x1)
    if d.cap:
        return t
    groove = box(x0 - 1, x1 + 1, -RIB_W / 2, RIB_W / 2, d.wheel_r - RIB_DEPTH, d.wheel_r + 1)
    turn = [bd.Rot(360 / RIBS * (i + math.sin(math.pi / 6)), 0, 0) * groove for i in range(RIBS)]
    return t - [bd.Pos(0, P.WHEEL_Y, d.axle_z) * g for g in turn]


def left(part):
    return lambda d: mirror_x(part(d))
