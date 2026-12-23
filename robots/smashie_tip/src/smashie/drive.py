"""Printed wheels: spoked hub on the gearmotor's D shaft with a ribbed TPU tyre."""
import build123d as bd

from . import params as P
from .shapes import box, mirror_x, rod_x

SPOKES = 5
SPOKE_W = 2.0
WEB_T = 2.0
HUB_BOSS_R = 3.4
RIBS = 20
RIB_DEPTH = 0.4


def _tube(r0, r1, x0, x1):
    return rod_x(x0, x1, P.WHEEL_Y, P.AXLE_Z, r1) - rod_x(x0 - 1, x1 + 1, P.WHEEL_Y, P.AXLE_Z, r0)


def hub_right():
    rim_r = P.WHEEL_R - P.TYRE_T
    h = _tube(rim_r - P.RIB, rim_r, P.WHEEL_X0, P.WHEEL_X1) + rod_x(P.WHEEL_X0, P.WHEEL_X1, P.WHEEL_Y, P.AXLE_Z, HUB_BOSS_R)
    spoke = box(P.WHEEL_X0, P.WHEEL_X0 + WEB_T, -SPOKE_W / 2, SPOKE_W / 2, 0, rim_r - P.RIB / 2)
    for i in range(SPOKES):
        h = h + bd.Pos(0, P.WHEEL_Y, P.AXLE_Z) * bd.Rot(360 / SPOKES * i, 0, 0) * spoke
    bore = rod_x(P.WHEEL_X0 - 1, P.SHAFT_END_X + P.SNUG, P.WHEEL_Y, P.AXLE_Z, P.SHAFT_R)
    flat = box(P.WHEEL_X0 - 1, P.WHEEL_X1, P.WHEEL_Y + P.SHAFT_FLAT, P.WHEEL_Y + P.WHEEL_R, P.AXLE_Z - P.WALL, P.AXLE_Z + P.WALL)
    return h - (bore - flat)


def tyre_right():
    t = _tube(P.WHEEL_R - P.TYRE_T, P.WHEEL_R, P.WHEEL_X0, P.WHEEL_X1)
    groove = box(P.WHEEL_X0 - 1, P.WHEEL_X1 + 1, -RIB_DEPTH, RIB_DEPTH, P.WHEEL_R - RIB_DEPTH, P.WHEEL_R + 1)
    for i in range(RIBS):
        t = t - bd.Pos(0, P.WHEEL_Y, P.AXLE_Z) * bd.Rot(360 / RIBS * (i + 0.5), 0, 0) * groove
    return t


def hub_left():
    return mirror_x(hub_right())


def tyre_left():
    return mirror_x(tyre_right())
