"""Wheels, belt and pins. Wheel parts are built round their own axle (X = 0 at the tyre's middle, +X outwards)."""
import math

import build123d as bd

from . import params as P
from .shapes import one, rod_x, span

PULLEY = (P.PULLEY_X0 - P.WHEEL_X, -P.WHEEL_W / 2)        # inner and outer face of the pulley flange
BELT_X = P.BELT_X - P.WHEEL_X


CROWN, CROWN_SOFT = 1.6, (0.4, 0.3)       # rounded tread corner: size, and where its middle point lies
SEAT = 0.1                               # hub is this much proud of the tyre's bore
FLANGE, GROOVE_W, GROOVE_R = 1.0, 1.2, 0.55
FLAT_GAP, SHAFT_ROOM, PIN_GAP, THRUST_R = 0.03, 0.4, 0.1, 2.6


def tyre():
    r, h, w, c = P.WHEEL_R, P.HUB_R, P.WHEEL_W / 2, CROWN
    a, b = (c * v for v in CROWN_SOFT)
    pts = [(-w, h), (w, h), (w, r - c), (w - a, r - b), (w - c, r), (-w + c, r), (-w + a, r - b), (-w, r - c)]
    return one(bd.revolve(bd.Plane.XY * bd.make_face(bd.Polyline(*pts, close=True)), bd.Axis.X))


def hub(rear, side=1):
    """Hub and belt pulley in one print: D bore on the motor shaft (rear) or a plain bore on the 2 mm axle pin (front).
    `side` -1 turns the bore for the left motor, whose hub is the mirror image."""
    r, w = P.pulley_r(), GROOVE_W / 2
    body = rod_x(P.HUB_R + SEAT, -P.WHEEL_W / 2, P.WHEEL_W / 2) + rod_x(r + FLANGE, *PULLEY)
    body -= rod_x(P.BIG, BELT_X - w, BELT_X + w) - rod_x(r, *PULLEY) + bd.Pos(BELT_X, 0, 0) * bd.Rot(0, 90, 0) * bd.Torus(r, GROOVE_R)
    if rear:
        depth = P.MOT.tip + motor_x_local() + SHAFT_ROOM
        bore = rod_x(P.MOT.shaft_r - P.PRESS / 2, PULLEY[0] - 1, depth)
        bore -= span(-P.BIG, P.BIG, -P.HUB_R, P.HUB_R, P.MOT.flat + FLAT_GAP, P.HUB_R)
        return one(body - bd.Rot(side * P.MOT.roll, 0, 0) * bore)
    return one(body + rod_x(THRUST_R, P.WHEEL_W / 2, P.TRAY_IN - P.RUN - P.WHEEL_X) - rod_x(P.PIN_R + PIN_GAP, -P.BIG, P.BIG))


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
