"""Red lid with deep screw holes, a notch over the gearbox, and the battery hatch."""
import build123d as bd

from . import params as P
from .shapes import box, ease, rod_z, round_notches
from .tub import both, rect, slab


def outline(inset=0.0):
    s = rect(-P.HALF_W + inset, P.HALF_W - inset, P.REAR_Y + inset, P.FRONT_Y - inset)
    front = [v for v in s.vertices() if v.Y > 0]
    s = bd.fillet(front, P.FRONT_R - inset)
    return bd.fillet([v for v in s.vertices() if v.Y < P.REAR_Y + inset + P.SNUG], max(P.REAR_R - inset, 0.6))


def hatch_plan(grow=0.0):
    x0, x1, y0, y1 = P.HATCH
    s = bd.fillet(rect(x0 - grow, x1 + grow, y0 - grow, y1 + grow).vertices(), P.HATCH_R + grow)
    if grow < -P.SNUG:
        return s
    r = P.HATCH_EAR_R + grow
    ear = bd.Pos(0, P.HATCH_SCREW_Y) * bd.Circle(r) + rect(-r, r, y1 - 1, P.HATCH_SCREW_Y)
    return round_notches(s + ear, P.BLEND)


def lid():
    top = slab(outline(), P.SEAM_Z, P.LID_TOP)
    top = top.fillet(1.0, [e for e in top.edges().group_by(bd.Axis.Z)[-1]])
    room = outline(P.WALL)
    keep = bd.Sketch()
    bosses = [(P.PIVOT, P.ARM_BOSS_R - 1.2), (P.REAR_SCREW, P.REAR_POST_R)]
    for (x, y), r in bosses:
        for s in (1, -1):
            keep += bd.Pos(s * x, y) * bd.Circle(r)
    keep += bd.Pos(0, P.HATCH_SCREW_Y) * bd.Circle(P.HATCH_EAR_R)
    room = round_notches(room - keep, P.BLEND)
    for f in room.faces():
        if f.area > 20:
            top = top - slab(f, 0, P.LID_TOP - P.LID_T)
    top = top + both(motor_ribs())
    top = top - box(-P.NOTCH_HALF, P.NOTCH_HALF, P.FRONT_Y - 2 * P.WALL, P.FRONT_Y + 1, 0, P.NOTCH_Z)
    top = ease(top, (1.0, 0.6))
    top = top - rod_z(0, P.HATCH_SCREW_Y, 0, P.HATCH_BOSS_Z, P.HATCH_EAR_R + 1)
    top = top - slab(hatch_plan(P.SNUG), P.LID_TOP - P.HATCH_T, P.LID_TOP + 1)
    return top - slab(hatch_plan(-P.LEDGE), 0, P.LID_TOP + 1)


def motor_ribs():
    """Ribs down to the top of the right drive motor."""
    half = P.MOTOR_W / 2 - 1
    return [box(x, x + P.RIB, P.WHEEL_Y - half, P.WHEEL_Y + half, P.AXLE_Z + P.MOTOR_H / 2 + P.TOUCH, P.LID_TOP - P.LID_T / 2) for x in P.MOTOR_RIBS]


def hatch():
    y0, y1 = P.PRESS_Y
    under, over = P.BAT_Z0 + P.BAT[2] + P.SNUG, P.LID_TOP - P.HATCH_T / 2
    ribs = both([box(P.PRESS_X, P.PRESS_X + P.RIB, y0, y1, under, over)])
    return slab(hatch_plan(), P.LID_TOP - P.HATCH_T, P.LID_TOP) + ribs
