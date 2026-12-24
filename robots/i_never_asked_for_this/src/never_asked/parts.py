"""Solids of I Never Asked For This, every dimension from params."""
from __future__ import annotations

import build123d as bd

from robot.cad.chassis import Chassis, Lid, Plan, Post, Press, Rails, Shell
from robot.cad.four_wheel import FAR, by_screws, cut_holes, lever_slot, switch_seat
from robot.cad.parts_lib import both, mirror_of, one, span
from robot.cad.rounding import round_notches, soften, watertight

from . import params as P
from .fasteners import screws

D, W = P.DRIVE, P.WEDGE


NOSE_X = P.LOBES[1][0] - P.POST_R          # beside the radio the nose is solid from here: it takes the front lid screws and the plate screws
NOSE = (P.NOSE_IN_Y, W.foot[0])
PLAN = Plan.rect(P.BODY_X, P.REAR, W.foot[0])
CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.BOTTOM, P.FLOOR_Z, P.LID_Z, tuple(Post(s * P.LOBES[1][0], P.LOBES[1][1], P.POST_R) for s in (1, -1)),
          ((NOSE_X, P.BODY_X, *NOSE), (-P.BODY_X, -NOSE_X, *NOSE)), corner_r=P.CORNER_REAR, notch_r=0.0),
    Lid(Plan.rect(P.BODY_X, P.REAR, -P.GAP), P.LID_Z, P.DECK),
    motors=D.seats(),
    bays=(Rails("battery", P.BAT_BOX, P.RIB, P.FENCE_H, P.SNUG, lap=P.FENCE_LAP),
          Rails("radio", P.ESC_BOX, P.RIB, P.FENCE_H, P.SNUG, P.FENCE_SHARE, skip=("-y",), lifts=False)),
    presses=tuple(Press(n, b, P.RIB, length, P.SNUG) for n, b, length in (("battery", P.BAT_BOX, P.PRESS_L[0]), ("radio", P.ESC_BOX, P.PRESS_L[1]))),
)


def braces(base):
    """What ties the rear screw posts to the motor seats, and low lanes beside the radio that the motor wires run over."""
    x, y = P.LOBES[1]
    rear = span(x - P.POST_R, x + P.POST_R, y, P.AXLES[1] + P.MOT.half_y + P.SNUG, base, P.LID_Z)
    lane = span(P.ESC_SIZE[0] / 2 + P.SNUG, x, *NOSE, base, P.FLOOR_Z + P.FENCE_H)
    return both(rear), both(lane)


def near_screws():
    """Corners in the load path of a screw, but none of a motor's seat."""
    near = by_screws(screws(), P.POST_REACH)
    return lambda e: near(e) and not D.in_seat(e @ 0.5)


def tub():
    shape = W.nose(P.REAR, P.BOTTOM, P.BODY_X, toe=P.TOE) & span(-FAR, FAR, -FAR, FAR, -FAR, P.LID_Z)
    room = D.bay(P.NOSE_IN_Y, P.FLOOR_R, P.CORNER_REAR) + W.room(P.NOSE_IN_Y - 1, P.FLOOR_Z, P.BAY_X, P.NOSE_WALL, P.ROOM_TOE, P.LID_Z, P.LIP)
    base = P.FLOOR_Z - P.BITE
    adds = [r & shape for r in (*braces(base), *switch_seat(P.SWITCH, P.SW_X, P.SW_Y, P.FLOOR_Z + P.SW_PAD_H, base, turn=0))]
    slot = lever_slot(P.SWITCH, P.SW_X, P.SW_Y, P.BOTTOM - 1, P.FLOOR_Z + P.SW_PAD_H, P.CORNER, turn=0)
    s = CHASSIS.tub(adds, [slot], shape, room, finish=lambda b: soften(b, P.POST_FIL, near_screws(), checks=(watertight,)))
    return one(cut_holes(s, "tub", screws(), host="tub"))


def lid():
    root = P.LID_Z + P.BITE
    y = P.ESC_BOX.lo[1] - P.SNUG         # stop behind the radio, its fence is open there for the leads
    stop = span(-P.ESC_STOP_X, P.ESC_STOP_X, y - P.RIB, y, P.ESC_Z, root)
    return one(cut_holes(CHASSIS.lid([*D.hold_downs(root), stop]), "lid", screws()))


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
