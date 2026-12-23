"""Self-righting arm: L-shaped printed bar over the lid, swung by the servo behind the left well."""
import math

import build123d as bd

from . import params as P
from .shapes import box, cyl_x, soften

EYE_R = 5.0


def _link(a, b):
    """Round-ended bar between two (y, z) points, as a sketch."""
    (ya, za), (yb, zb) = a, b
    length = math.hypot(yb - ya, zb - za)
    turn = math.degrees(math.atan2(zb - za, yb - ya))
    return bd.Pos((ya + yb) / 2, (za + zb) / 2) * bd.Rot(0, 0, turn) * bd.SlotCenterToCenter(length, P.ARM_H)


def arm():
    """World frame, stowed. The eye has an upright slot for the horn's tongue."""
    x0, x1 = P.ARM_X
    y, z = P.ARM_PATH[-1]
    side = bd.Pos(*P.ARM_PIVOT) * bd.Circle(EYE_R)
    for a, b in zip(P.ARM_PATH, P.ARM_PATH[1:]):
        side += _link(a, b)
    s = bd.extrude(bd.Plane.YZ.offset(x0) * side, x1 - x0)
    bar = cyl_x(P.ARM_H / 2 - 0.1, y, z, (x0 + x1) / 2, P.ARM_BAR_X + P.ARM_H / 2)
    s += bd.fillet(bar.edges().group_by(bd.Axis.X)[-1], P.ARM_H / 3)
    y, z = P.ARM_PIVOT
    half = P.KEY_W / 2 + P.PRESS
    eye = soften(s)
    slot = box(x1 - P.KEY_H - P.PRESS, x1, y - half, y + half, z - EYE_R, z + EYE_R)
    return eye - slot - cyl_x(P.M2_CLEAR_R, y, z, x0, x1)


def horn():
    """Printed servo horn: splined on the servo output inside the tub wall, upright tongue into the arm's eye."""
    x1 = P.ARM_X[1]
    y, z = P.ARM_PIVOT
    half = P.KEY_W / 2
    s = cyl_x(P.HORN_R, y, z, x1, P.SERVO_X - P.SERVO_SIZE[2] / 2 - P.HORN_GAP)
    s += box(x1 - P.KEY_H, x1, y - half, y + half, z - P.HORN_R + 1, z + P.HORN_R - 1)
    return s - cyl_x(P.M2_CLEAR_R, y, z, x1 - 2 * P.KEY_H, 0)
