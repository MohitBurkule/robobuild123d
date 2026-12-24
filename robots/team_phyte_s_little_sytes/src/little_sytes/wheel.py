"""Printed wheel: PLA hub on the gearmotor's D-shaft and a ribbed TPU tyre, as in the photos. Wheel axis = local x,
local +x points outboard."""

from math import pi

from build123d import Align, Box, Cylinder, PolarLocations, Pos, Rot

from . import params as P

SHAFT_R, FLAT = 1.5, 1.0
WEB_T = 2.0


def _disc(r, w, x=0.0):
    return Pos(x, 0, 0) * Rot(0, 90, 0) * Cylinder(r, w)


def tyre():
    body = _disc(P.WHEEL_R - P.TREAD_H, P.WHEEL_W)
    rib_w = pi * P.WHEEL_R / P.TREAD_N
    r = P.WHEEL_R - P.TREAD_H
    ring = Rot(0, 90, 0) * PolarLocations(r, P.TREAD_N)
    body += [loc * Box(2 * P.TREAD_H, rib_w, P.WHEEL_W)
             for loc in ring]
    body &= _disc(P.WHEEL_R, P.WHEEL_W)
    return body - _disc(P.HUB_R, P.WHEEL_W + 2)


RIM_T, BOSS_R, BOSS_SHY = 1.5, 3.5, 0.6
WINDOW_R, WINDOWS = 1.8, 6
PRESS = 0.05  # shaft bore under size, per side


def hub():
    """Rim ring, web and boss with a D bore; the outboard side stays open (the dark recess in the photos)."""
    w, far = P.WHEEL_W, 4 * P.WHEEL_W
    rim = _disc(P.HUB_R, w) - _disc(P.HUB_R - RIM_T, far)
    web = _disc(P.HUB_R - RIM_T / 2, WEB_T, (WEB_T - w) / 2)
    boss = _disc(BOSS_R, w - BOSS_SHY, -BOSS_SHY / 2)
    bore = _disc(SHAFT_R - PRESS, far) & Pos(0, 0, FLAT) * Box(far, far, far, align=(Align.CENTER, Align.CENTER, Align.MAX))
    windows = Rot(0, 90, 0) * PolarLocations((P.HUB_R - RIM_T + BOSS_R) / 2, WINDOWS)
    return rim + web + boss - bore - [loc * Cylinder(WINDOW_R, far) for loc in windows]
