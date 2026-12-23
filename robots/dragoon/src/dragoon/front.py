"""Black front pods with two tines each, their steel chisel tips, and the clear side plates."""

import math

import build123d as bd

from . import params as P
from .geo import box, flip, one, slab

INNER_X = {1.0: P.SLOT_R, -1.0: P.SLOT_L}


def _tip_frame():
    """Plane of the steel tip's top face at its rear edge: x across, y down the slope, z out of the face."""
    a = math.radians(P.TIP_DEG)
    down = bd.Vector(0, math.cos(a), -math.sin(a))
    up = bd.Vector(0, math.sin(a), math.cos(a))
    edge = bd.Vector(0, P.TIP_Y, P.TIP_Z + P.TIP_LAND * math.cos(a))
    return bd.Plane(origin=edge - down * P.TIP_L, x_dir=(1, 0, 0), z_dir=up), down, up


def tip_screw(x):
    """Head-side point on the tip's top face and the drive direction."""
    pl, down, up = _tip_frame()
    at = pl.origin + down * (P.TIP_L / 3)
    return (x, at.Y, at.Z), tuple(-up)


def build_tip(x):
    pl, _, _ = _tip_frame()
    plate = bd.Pos(x, 0, 0) * (pl * bd.Pos(0, P.TIP_L / 2, -P.TIP_T / 2) * bd.Box(P.TINE_W, P.TIP_L, P.TIP_T))
    # ease the rear lower edge, so that the tip clears the rounded corner of its seat
    heel = min(plate.solid().edges().filter_by(bd.Axis.X), key=lambda e: e.position_at(0.5).Y + e.position_at(0.5).Z * P.EPS)
    plate = plate.solid().chamfer(P.TIP_EASE, None, [heel])
    return one(plate.cut(box(-P.PLATE_HW - P.RUN, P.PLATE_HW + P.RUN, 0, P.TIP_Y + P.TIP_L, -P.TIP_L, P.TIP_Z)))


def _tine(x):
    pl, down, up = _tip_frame()
    seat = pl.origin - up * P.TIP_T
    toe = seat + down * (P.TIP_L - P.TIP_T / math.tan(math.radians(P.TIP_DEG)) - P.TIP_T)
    lip = pl.origin + bd.Vector(0, 0, P.TIP_LAND)
    yz = ((P.PLATE_Y1 - P.PLATE_T / 2, P.PLATE_Z0), (P.PLATE_Y1, P.PLATE_Z0), (toe.Y, P.TIP_Z + P.TIP_LAND), (toe.Y, toe.Z),
          (seat.Y, seat.Z), (lip.Y, lip.Z), (lip.Y - P.TINE_LIP, lip.Z + P.TIP_LAND), (P.PLATE_Y1, P.TINE_ROOT_Z),
          (P.PLATE_Y1 - P.PLATE_T / 2, P.TINE_ROOT_Z))
    return slab(yz, x - P.TINE_W / 2, x + P.TINE_W / 2)


def build_pod(side):
    plate = box(INNER_X[side], side * P.PLATE_HW, P.FRONT_Y, P.PLATE_Y1, P.PLATE_Z0, P.PLATE_Z1)
    return one(plate.fuse(*(_tine(side * x) for x in P.TINE_X)))


def build_guard(side):
    g = slab(P.GUARD_YZ, P.GUARD_X0, P.GUARD_X0 + P.GUARD_T, P.RUN)
    return one(g if side > 0 else flip(g))
