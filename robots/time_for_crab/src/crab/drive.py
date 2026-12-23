"""Printed spoked hubs on the gearmotors' D shafts with ribbed tyres."""
import build123d as bd

from . import params as P
from .shapes import box, mirror_x, rod_x

SPOKES, SPOKE_W, WEB_T = 5, 3.0, 2.0
HUB_R, HUB_X0 = 3.4, P.HALF_W + 0.8
RIM_T = 1.6
RIBS, RIB_DEPTH, RIB_W = 48, 0.35, 0.8
SEAT_LIP = 0.6


def _tube(r0, r1, x0, x1):
    return rod_x(x0, x1, P.WHEEL_Y, P.AXLE_Z, r1) - rod_x(x0 - 1, x1 + 1, P.WHEEL_Y, P.AXLE_Z, r0)


def hub_right():
    x0, x1, rim = P.WHEEL_X0, P.WHEEL_X0 + P.WHEEL_W, P.WHEEL_R - P.TYRE_T
    h = _tube(rim - RIM_T, rim, x0, x1) + rod_x(HUB_X0, x1, P.WHEEL_Y, P.AXLE_Z, HUB_R)
    spoke = box(x0, x0 + WEB_T, -SPOKE_W / 2, SPOKE_W / 2, 0, rim - RIM_T / 2)
    for i in range(SPOKES):
        h = h + bd.Pos(0, P.WHEEL_Y, P.AXLE_Z) * bd.Rot(360 / SPOKES * i, 0, 0) * spoke
    bore = rod_x(HUB_X0 - 1, P.MOTOR_X + P.MOTOR_TIP + P.SNUG, P.WHEEL_Y, P.AXLE_Z, P.SHAFT_R)
    flat = box(HUB_X0 - 1, x1, P.WHEEL_Y - 3, P.WHEEL_Y + 3, P.AXLE_Z + P.SHAFT_FLAT, P.AXLE_Z + 4)
    return h - (bore - flat)


def tyre_right():
    t = _tube(P.WHEEL_R - P.TYRE_T, P.WHEEL_R, P.WHEEL_X0, P.WHEEL_X0 + P.WHEEL_W)
    groove = box(P.WHEEL_X0 - 1, P.WHEEL_X0 + P.WHEEL_W + 1, -RIB_W / 2, RIB_W / 2, P.WHEEL_R - RIB_DEPTH, P.WHEEL_R + 1)
    cuts = [bd.Pos(0, P.WHEEL_Y, P.AXLE_Z) * bd.Rot(360 / RIBS * (i + 0.5), 0, 0) * groove for i in range(RIBS)]
    return t - cuts


def hub_left():
    return mirror_x(hub_right())


def tyre_left():
    return mirror_x(tyre_right())
