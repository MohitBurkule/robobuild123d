"""Wheels, belt and pins. Wheel parts are built round their own axle (X = 0 at the tyre's middle, +X outwards)."""
import math

import build123d as bd

from . import params as P
from .shapes import one, rod_x, span

PULLEY = (P.PULLEY_X0 - P.WHEEL_X, -P.WHEEL_W / 2)        # inner and outer face of the pulley flange
BELT_X = P.BELT_X - P.WHEEL_X


def tyre():
    r, h, w, c = P.WHEEL_R, P.HUB_R, P.WHEEL_W / 2, 1.6
    pts = [(-w, h), (w, h), (w, r - c), (w - c * 0.4, r - c * 0.3), (w - c, r), (-w + c, r), (-w + c * 0.4, r - c * 0.3), (-w, r - c)]
    return one(bd.revolve(bd.Plane.XY * bd.make_face(bd.Polyline(*pts, close=True)), bd.Axis.X))


def hub(rear, flat=-1):
    """Hub and belt pulley in one print: D bore on the motor shaft (rear) or a plain bore on the 2 mm axle pin (front).
    `flat` is the Y side of the motor shaft's flat."""
    r = P.pulley_r()
    body = rod_x(P.HUB_R + 0.05, -P.WHEEL_W / 2, P.WHEEL_W / 2) + rod_x(r + 1.0, *PULLEY)
    groove = rod_x(20, BELT_X - 0.6, BELT_X + 0.6) - rod_x(r, BELT_X - 1, BELT_X + 1) + bd.Pos(BELT_X, 0, 0) * bd.Rot(0, 90, 0) * bd.Torus(r, 0.55)
    body -= groove
    if rear:
        depth = P.SHAFT_END + motor_x_local() + 0.4
        bore = rod_x(P.SHAFT_R, PULLEY[0] - 1, depth) - span(-50, 50, *sorted((flat * (P.SHAFT_FLAT + 0.03), flat * 5)), -5, 5)
        body -= bore
    else:
        body += rod_x(2.6, P.WHEEL_W / 2, P.TRAY_IN - P.RUN - P.WHEEL_X)
        body -= rod_x(P.PIN_R + 0.1, -50, 50)
    return one(body)


def motor_x_local():
    return P.motor_x() - P.WHEEL_X


def belt(s):
    """Stretched O-ring round both pulleys (world frame)."""
    r, y0, y1, c = P.pulley_r(), P.REAR_Y, P.FRONT_Y, P.BELT_CS / 2
    m = (y0 + y1) / 2
    path = bd.Plane.YZ * bd.SlotCenterToCenter(y1 - y0, 2 * r)
    ring = bd.Wire(path.face().outer_wire().edges())
    section = bd.Plane(ring @ 0, z_dir=ring % 0) * bd.Circle(c)
    return one(bd.Pos(s * (P.WHEEL_X + BELT_X), m, P.AXLE_Z) * bd.sweep(section, ring))


def axle(s):
    return one(rod_x(P.PIN_R, *sorted((s * (P.BAY_X + 0.2), s * (P.OUT_X - 0.2))), P.FRONT_Y, P.AXLE_Z))
