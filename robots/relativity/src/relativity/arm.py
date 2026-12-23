"""Self-righting arm: L-shaped printed bar over the lid, swung by the servo behind the left well."""
import math

import build123d as bd

from . import params as P
from .shapes import box, cyl_x, soften

EYE_R = 5.0
EYE_CORNER = 4.8     # nearly round: the eye turns close behind the drive rib
LIP_CUT = 1.8        # squares off the thin lips at the mouth of the horn slot


def _link(a, b):
    """Round-ended bar between two (y, z) points, as a sketch."""
    (ya, za), (yb, zb) = a, b
    length = math.hypot(yb - ya, zb - za)
    turn = math.degrees(math.atan2(zb - za, yb - ya))
    return bd.Pos((ya + yb) / 2, (za + zb) / 2) * bd.Rot(0, 0, turn) * bd.SlotCenterToCenter(length, P.ARM_H)


def arm():
    """World frame, stowed. The eye has an upright slot for the servo horn."""
    x0, x1 = P.ARM_X
    y, z = P.ARM_PATH[-1]
    side = bd.Pos(*P.ARM_PIVOT) * bd.RectangleRounded(2 * EYE_R, 2 * EYE_R, EYE_CORNER)
    for a, b in zip(P.ARM_PATH, P.ARM_PATH[1:]):
        side += _link(a, b)
    s = bd.extrude(bd.Plane.YZ.offset(x0) * side, x1 - x0)
    bar = cyl_x(P.ARM_H / 2 - 0.1, y, z, (x0 + x1) / 2, P.ARM_BAR_X + P.ARM_H / 2)
    s += bd.fillet(bar.edges().group_by(bd.Axis.X)[-1], P.ARM_H / 3)
    y, z = P.ARM_PIVOT
    eye = soften(s)
    top = z + P.HORN_W / 2
    slot = _shank(P.HORN_W + 2 * P.PRESS, x1 - P.KEY_H, x1 + 2 * P.KEY_R, z - 2 * EYE_R, top + P.PRESS)
    foot = box(x0, x1, y - EYE_R, y + EYE_R, z - EYE_R, z - EYE_R + LIP_CUT)
    return eye - slot - foot - cyl_x(P.M2_CLEAR_R, y, z, x0, x1)


def _shank(width, x0, x1, z0, z1):
    """Upright bar on the servo axis, rounded over its outboard end and its top corners."""
    y, _ = P.ARM_PIVOT
    bar = box(x0, x1, y - width / 2, y + width / 2, z0, z1)
    bar = bd.fillet(bar.edges().filter_by(bd.Axis.X), P.KEY_EDGE_R)
    return bd.fillet(bar.faces().sort_by(bd.Axis.X)[0].edges(), P.KEY_R)


def horn():
    """Printed servo horn: square shank, splined on the servo output inside the tub wall, outer end in the arm's eye."""
    x0 = P.ARM_X[1] - P.KEY_H
    x1 = P.SERVO_X - P.SERVO_SIZE[2] / 2 - P.HORN_GAP
    y, z = P.ARM_PIVOT
    half = P.HORN_W / 2
    return _shank(P.HORN_W, x0, x1, z - half, z + half) - cyl_x(P.M2_CLEAR_R, y, z, x0, x1)
