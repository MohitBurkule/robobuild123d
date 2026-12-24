"""Solids of I Never Asked For This, every dimension from params."""
from __future__ import annotations

import build123d as bd

from robot.cad.four_wheel import FAR, by_screws, cut_holes, lever_slot, switch_seat
from robot.cad.parts_lib import both, mirror_of, one, rod_z, span
from robot.cad.rounding import round_notches, soften, watertight

from . import params as P
from .fasteners import screws

D, W = P.DRIVE, P.WEDGE


def posts(base):
    """Rear screw posts, and beside the radio a solid nose that takes the front lid screws and the plate screws."""
    x, y = P.LOBES[1]
    r = P.POST_R
    rear = rod_z(r, base, P.LID_Z, x, y) + span(x - r, x + r, y, P.AXLES[1] + P.MOTOR.half_y + P.SNUG, base, P.LID_Z)
    nose = span(x - r, P.BAY_X, P.NOSE_IN_Y, W.foot[0], base, P.LID_Z)
    lane = span(P.ESC_SIZE[0] / 2 + P.SNUG, x, P.NOSE_IN_Y, W.foot[0], base, P.FLOOR_Z + P.FENCE_H)       # motor wires run over it
    return [both(rear), both(nose), both(lane)]


def near_screws():
    """Corners in the load path of a screw, but none of a motor's seat."""
    near = by_screws(screws(), P.POST_REACH)
    return lambda e: near(e) and not D.in_seat(e @ 0.5)


def tub():
    shape = W.nose(P.REAR, P.BOTTOM, P.BODY_X, toe=P.TOE) & span(-FAR, FAR, -FAR, FAR, -FAR, P.LID_Z)
    s = shape - D.bay(P.NOSE_IN_Y, P.FLOOR_R, P.CORNER_REAR)
    s -= W.room(P.NOSE_IN_Y - 1, P.FLOOR_Z, P.BAY_X, P.NOSE_WALL, P.ROOM_TOE, P.LID_Z, P.LIP)
    base = P.FLOOR_Z - P.BITE
    ribs = [*D.cradles(base), *posts(base), *switch_seat(P.SWITCH, P.SW_X, P.SW_Y, P.FLOOR_Z + P.SW_PAD_H, base, turn=0),
            D.fence((0, P.BAT_Y), P.BAT, base, P.FLOOR_Z + P.FENCE_H, "+x"), D.fence((0, P.ESC_Y), P.ESC_SIZE, base, P.FLOOR_Z + P.FENCE_H, "-y", P.ESC_SIZE[0])]
    for r in ribs:
        s += r & shape
    for c in D.axle_slots(FAR):
        s -= c
    s = soften(s, P.POST_FIL, near_screws(), checks=(watertight,))
    s -= lever_slot(P.SWITCH, P.SW_X, P.SW_Y, P.BOTTOM - 1, P.FLOOR_Z + P.SW_PAD_H, P.CORNER, turn=0)
    return one(cut_holes(s, "tub", screws(), host="tub"))


def lid():
    s = span(-P.BODY_X, P.BODY_X, P.REAR, -P.GAP, P.LID_Z, P.DECK)
    root = P.LID_Z + P.BITE
    for r in D.hold_downs(root):
        s += r
    for name, size, low in (("battery", P.BAT, P.BAT_Z), ("esc", P.ESC_SIZE, P.ESC_Z)):
        for v in P.HOLD_Y[name]:
            s += span(-size[0] / 3, size[0] / 3, v - P.RIB / 2, v + P.RIB / 2, low + size[2] / 2 + P.SNUG, root)
    y = P.ESC_Y - P.ESC_SIZE[1] / 2 - P.SNUG         # stop behind the radio, its fence is open there for the leads
    s += span(-P.ESC_STOP_X, P.ESC_STOP_X, y - P.RIB, y, P.ESC_Z, root)
    return one(cut_holes(s, "lid", screws()))


def guard_r():
    """Overlay strips, bridge and hanging guard of the right side, one print."""
    a, b = P.BRIDGE_Y
    x1 = P.GUARD_X
    plan = bd.make_face(bd.Polyline((x1, a), *P.ARM_FRONT, *reversed(P.NECK_IN), *reversed(P.ARM_REAR), (x1, b), close=True))
    for x, y in P.LOBES:
        plan += bd.Pos(x, y) * bd.Circle(P.LOBE_R)
    plan = round_notches(plan, P.CORNER)
    s = bd.Pos(0, 0, P.DECK) * bd.extrude(plan, P.STRIP_T)
    (y0, y1), (z0, z1) = P.GUARD_Y, P.GUARD_Z
    side = bd.Plane.YZ * bd.Pos((y0 + y1) / 2, (z0 + z1) / 2) * bd.RectangleRounded(y0 - y1, z1 - z0, P.GUARD_R)
    s += bd.Pos(x1 - P.GUARD_T, 0, 0) * bd.extrude(side, P.GUARD_T, dir=(1, 0, 0))
    s += span(x1 - P.GUARD_T, x1, b, a, 0, P.STRIP_TOP)
    inner = [e for e in s.edges().filter_by(bd.Axis.Y) if abs(e.center().X - x1 + P.GUARD_T) < P.SNUG and abs(e.center().Z - P.DECK) < P.SNUG]
    s = s.fillet(P.CORNER, inner)
    return one(cut_holes(s, "guard_r", screws()))


PARTS = {"tub": tub, "lid": lid, "wedge": lambda: one(cut_holes(W.build(), "wedge", screws())), "guard_r": guard_r, "guard_l": mirror_of(guard_r),
         "tyre": D.tyre, "hub": D.hub}
