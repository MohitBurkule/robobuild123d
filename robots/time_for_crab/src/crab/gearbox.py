"""Floating gearbox on the leadscrew: body with the gearmotor, cover, pinion and gear."""
import math

import build123d as bd

from robot.cad import gears

from . import params as P
from .shapes import box, ease, rod_x, round_notches

T = (P.TUBE_Y, P.TUBE_Z)
M = (P.CLAW_MOTOR_Y, P.CLAW_MOTOR_Z)
EASE = (1.0, 0.6)


def _profile():
    """Side view (y, z): the drum round the leadscrew joined to the motor block by its tangents."""
    block = [(P.BOX_Y0, P.BOX_Z0), (P.BOX_Y0, P.BOX_Z1)]
    drum = bd.Pos(*T) * bd.Circle(P.DRUM_R)
    top = (T[0], T[1] + P.DRUM_R)
    bottom = (T[0], T[1] - P.DRUM_R)
    web = bd.make_face(bd.Polyline(*block, (M[0] + 4, P.BOX_Z1), top, bottom, (M[0], P.BOX_Z0), close=True))
    low = bd.Pos(*P.BOX_SCREW_LOW) * bd.Circle(P.BOX_SCREW_R)
    return round_notches(drum + web + low, P.BLEND)


def _plate(x0, x1):
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * _profile(), x1 - x0)


def _well(x0, x1):
    """Room for both gears."""
    c = P.GEAR_CLEAR
    return rod_x(P.GEAR_R + c, x0, x1, *T) + rod_x(P.PINION_R + c, x0, x1, *M)


def body():
    # the motor stands on its narrow side: its screws then clear the big gear
    dy, dz = P.MOTOR_H / 2 + P.SNUG, P.MOTOR_W / 2 + P.SNUG
    b = _plate(P.SPLIT_X, P.BOX_X1) + box(P.SPLIT_X, P.MOTOR_BLOCK_X1, P.BOX_Y0, M[0] + dy + P.BOX_SKIN, P.BOX_Z0, P.BOX_Z1)
    b = ease(b, EASE) - box(P.MOTOR_FACE_X, P.MOTOR_BLOCK_X1 + 1, M[0] - dy, M[0] + dy, M[1] - dz, M[1] + dz)
    for y, z in P.BOX_SCREWS:      # posts across the split
        b = b + rod_x(P.BOX_SCREW_R, P.COVER_X1, P.SPLIT_X, y, z)
    b = b - _well(P.COVER_X1 - 1, P.GEAR_X1 + P.SNUG)
    b = b - rod_x(P.SCREW_R + P.SHAFT_FIT, -BIG, BIG, *T)
    return b - rod_x(P.BUSH_R + P.SNUG, 0, P.MOTOR_FACE_X + 1, *M)


def cover():
    c = _plate(P.COVER_X0, P.COVER_X1) - _well(P.GEAR_X0 - P.SNUG, P.COVER_X1 + 1)
    c = c - rod_x(P.SCREW_R + P.SHAFT_FIT, -BIG, BIG, *T)
    return c - rod_x(P.SHAFT_R + P.SHAFT_FIT, -BIG, BIG, *M)


BIG = 60.0


def _stub(teeth, tip_r, x0, gap):
    """Spur gear with its tooth tips turned down to `tip_r`."""
    width = P.GEAR_X1 - x0
    return gears.spur(P.MODULE, teeth, width, gap=gap) & bd.Cylinder(tip_r, 2 * width)


def gear():
    ang = math.degrees(math.atan2(M[1] - T[1], M[0] - T[0]))
    return _facing(_stub(P.TEETH_GEAR, P.GEAR_R, P.GEAR_X0, True), P.GEAR_X0, T, ang) - (
        rod_x(P.SCREW_R, -BIG, BIG, *T) - box(-BIG, BIG, T[0] + 2.0, T[0] + 5, T[1] - 5, T[1] + 5))


def pinion():
    ang = math.degrees(math.atan2(T[1] - M[1], T[0] - M[0]))
    return _facing(_stub(P.TEETH_PINION, P.PINION_R, P.PINION_X0, False), P.PINION_X0, M, ang) - (
        rod_x(P.SHAFT_R, -BIG, BIG, *M) - box(-BIG, BIG, M[0] + P.SHAFT_FLAT, M[0] + 5, M[1] - 5, M[1] + 5))


def _facing(g, x0, at, ang):
    """Gear axis z -> x; its local +x tooth turned to `ang` degrees in the (y, z) plane."""
    plane = bd.Plane(origin=((x0 + P.GEAR_X1) / 2, *at), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return bd.Location(plane) * bd.Rot(0, 0, ang) * g
