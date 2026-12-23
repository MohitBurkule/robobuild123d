"""Floating gearbox on the leadscrew: body with the gearmotor, cover, pinion and gear."""
import build123d as bd

from robot.cad import gears

from . import params as P
from .shapes import box, rod_x, rod_z

T = (P.TUBE_Y, P.TUBE_Z)
M = (P.CLAW_MOTOR_Y, P.CLAW_MOTOR_Z)


def _profile():
    """Side view (y, z): the drum round the leadscrew joined to the motor block by its tangents."""
    block = [(P.BOX_Y0, P.BOX_Z0), (P.BOX_Y0, P.BOX_Z1)]
    drum = bd.Pos(*T) * bd.Circle(P.DRUM_R)
    top = (T[0], T[1] + P.DRUM_R)
    bottom = (T[0], T[1] - P.DRUM_R)
    web = bd.make_face(bd.Polyline(*block, (M[0] + 4, P.BOX_Z1), top, bottom, (M[0], P.BOX_Z0), close=True))
    return bd.fillet((drum + web).vertices().group_by(bd.Axis.X)[0], 1.5) if False else drum + web


def _plate(x0, x1):
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * _profile(), x1 - x0)


def _well(x0, x1):
    """Room for both gears."""
    c = P.GEAR_CLEAR
    return rod_x(x0, x1, *T, P.GEAR_R + c) + rod_x(x0, x1, *M, P.PINION_R + c)


def body():
    y1 = M[0] + P.MOTOR_W / 2 + P.SNUG
    b = _plate(P.SPLIT_X, P.BOX_X1) + box(P.SPLIT_X, P.MOTOR_BLOCK_X1, P.BOX_Y0, y1 + P.BOX_SKIN, P.BOX_Z0, P.BOX_Z1)
    b = b - _well(P.SPLIT_X - 1, P.GEAR_X1 + P.SNUG)
    s, h = P.SNUG, P.MOTOR_H / 2 + P.SNUG
    b = b - box(P.MOTOR_FACE_X, P.MOTOR_BLOCK_X1 + 1, P.BOX_Y0 + P.BOX_SKIN, y1, M[1] - h, M[1] + h)
    for z in (P.BOX_Z0 + P.BOX_SCREW_R, P.BOX_Z1 - P.BOX_SCREW_R):      # posts across the split
        b = b + rod_x(P.COVER_X1, P.SPLIT_X, P.BOX_Y0 + P.BOX_SCREW_R, z, P.BOX_SCREW_R)
    b = b - rod_x(-BIG, BIG, *T, P.SCREW_R + P.SHAFT_FIT)
    return b - rod_x(0, P.MOTOR_FACE_X + 1, *M, 2.0 + s)


def cover():
    c = _plate(P.COVER_X0, P.COVER_X1) - _well(P.GEAR_X0 - P.SNUG, P.COVER_X1 + 1)
    c = c - rod_x(-BIG, BIG, *T, P.SCREW_R + P.SHAFT_FIT)
    return c - rod_x(-BIG, BIG, *M, P.SHAFT_R + P.SHAFT_FIT)


BIG = 60.0


def _on_axis(g, at):
    return bd.Pos((P.GEAR_X0 + P.GEAR_X1) / 2, *at) * bd.Rot(0, 90, 0) * g


def _mesh_turn(z, toward):
    """Turn so the first tooth (or gap) faces the other gear."""
    return z


def gear():
    import math
    ang = math.degrees(math.atan2(M[1] - T[1], M[0] - T[0]))
    return _facing(gears.spur(P.MODULE, P.TEETH_GEAR, P.GEAR_X1 - P.GEAR_X0, gap=True), T, ang) - (
        rod_x(-BIG, BIG, *T, P.SCREW_R) - box(-BIG, BIG, T[0] + 2.0, T[0] + 5, T[1] - 5, T[1] + 5))


def pinion():
    import math
    ang = math.degrees(math.atan2(T[1] - M[1], T[0] - M[0]))
    return _facing(gears.spur(P.MODULE, P.TEETH_PINION, P.GEAR_X1 - P.GEAR_X0), M, ang) - (
        rod_x(-BIG, BIG, *M, P.SHAFT_R) - box(-BIG, BIG, M[0] - 5, M[0] + 5, M[1] + P.SHAFT_FLAT, M[1] + 5))


def _facing(g, at, ang):
    """Gear axis z -> x; its local +x tooth turned to `ang` degrees in the (y, z) plane."""
    plane = bd.Plane(origin=((P.GEAR_X0 + P.GEAR_X1) / 2, *at), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return bd.Location(plane) * bd.Rot(0, 0, ang) * g
