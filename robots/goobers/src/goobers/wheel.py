"""Printed wheel: green six-spoke PLA hub on the gearmotor's D-shaft and a plain TPU tyre. Wheel axis = local x, local +x
points outboard."""

from build123d import Align, Axis, Box, Cylinder, Pos, Rot, fillet

from . import params as P

SHAFT_R, FLAT = 1.5, 1.0
RIM_T, BOSS_R, SPOKE_W, SPOKES, SPOKE_T = 1.6, 3.6, 2.4, 6, 4.0
BOSS_IN = 0.8  # boss reaches further inboard than the tyre to grip more shaft
PRESS = 0.05  # shaft bore under size, per side
TYRE_ROUND = 0.8


def _disc(r, w, x=0.0):
    return Pos(x, 0, 0) * Rot(0, 90, 0) * Cylinder(r, w)


def tyre():
    body = _disc(P.WHEEL_R, P.WHEEL_W)
    return fillet(body.edges(), TYRE_ROUND) - _disc(P.HUB_R, P.WHEEL_W + 2)


def hub():
    w, far = P.WHEEL_W, 4 * P.WHEEL_W
    rim = _disc(P.HUB_R, w) - _disc(P.HUB_R - RIM_T, far)
    arm = P.HUB_R - RIM_T / 2
    spokes = [Rot(60 * i, 0, 0) * Pos((SPOKE_T - w) / 2, 0, 0) * Box(SPOKE_T, SPOKE_W, arm, align=(Align.CENTER, Align.CENTER, Align.MIN))
              for i in range(SPOKES)]
    boss = _disc(BOSS_R, w + BOSS_IN - 1, -(BOSS_IN + 1) / 2)
    bore = _disc(SHAFT_R - PRESS, far) & Pos(0, 0, FLAT) * Box(far, far, far, align=(Align.CENTER, Align.CENTER, Align.MAX))
    return rim + spokes + boss - bore
