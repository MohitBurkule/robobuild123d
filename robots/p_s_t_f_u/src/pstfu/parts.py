"""Solids of P.S.T.F.U., every dimension from params."""
from __future__ import annotations

import build123d as bd

from robot.cad.fastener_catalog import head
from robot.cad.four_wheel import FAR, by_screws, cut_holes, lever_slot
from robot.cad.parts_lib import both, one, rect, rod_y, rod_z, span
from robot.cad.rounding import round_notches, soften, watertight

from . import params as P
from .fasteners import screws

D, W = P.DRIVE, P.WEDGE


def bridge():
    """Right-hand rail and the hollow web between the wheels that carries it; the deck closes the web from above."""
    (y0, y1), (x0, x1), w = P.BRIDGE_Y, P.RAIL_X, P.WALL
    r = (x1 - x0) / 2
    skirt, low = P.RAIL_SKIRT
    rail = rod_y(r, *P.RAIL_Y, x0 + r, P.COVER_TOP - r) + span(x0 + r - skirt / 2, x0 + r + skirt / 2, *P.RAIL_Y, low, P.COVER_TOP - r)
    web = span(P.BODY_X, x0 + r, y0, y1, P.BRIDGE_Z, P.COVER_TOP)
    (px, py), r = P.SIDE_SCREWS[2], P.POST_R
    post = span(px - r, FAR, py - r, FAR, -FAR, FAR)                    # screw post in the front outer corner of the web
    room = span(P.BODY_X, x0, y0 - w, y1 + w, P.BRIDGE_Z + P.SKIN, P.LID_Z) - post
    room = room.fillet(P.CORNER, room.edges().filter_by(bd.Axis.Z))
    room = room.fillet(P.FLOOR_R, room.faces().sort_by(bd.Axis.Z)[0].edges())
    mouth = span(P.BODY_X, x0, y0 - w, y1 + w, P.LID_Z, FAR) - post     # square beside the cover
    mouth = mouth.fillet(P.CORNER, [e for e in mouth.edges().filter_by(bd.Axis.Z) if e.center().X > P.BODY_X + w])
    return rail + (web - room - mouth)


def posts(base):
    """Screw posts, each run into the wall beside it."""
    r = P.POST_R
    (fx, fy), (bx, by) = P.SIDE_SCREWS[:2]
    front, back = (y + k * (P.MOTOR.half_y + P.SNUG + P.RIB / 2) for y, k in zip(P.AXLES, (-1, 1)))
    out = [both(span(x - r, P.BODY_X, y, wall, base, P.LID_Z)) for x, y, wall in ((fx, fy - r, front), (bx, by + r, back))]
    x, y = P.REAR_SCREW
    out.append(rod_z(r, base, P.LID_Z, x, y))
    return out


def switch_pads(base):
    """Pads under the ears of the switch, from the battery fence, the left one up to the wall of the front motor."""
    a, c = P.SWITCH.pad
    rear, front = P.BAT_AT[1] + P.BAT[1] / 2 + P.RIB, P.AXLES[0] - P.MOTOR.half_y - P.SNUG - P.RIB / 2
    top = P.FLOOR_Z + P.SW_PAD_H
    return [span(P.SW_X - c, P.SW_X - a, rear, front, base, top), span(P.SW_X + a, P.SW_X + c, rear, P.SW_Y + P.SWITCH.pad_w / 2, base, top)]


def near_screws():
    """Corners in the load path of a screw, but none of a motor's seat and none the cover has to clear."""
    near = by_screws(screws(), P.POST_REACH)
    return lambda e: near(e) and not D.in_seat(e @ 0.5) and abs(abs((e @ 0.5).X) - P.BODY_X) > P.SNUG


def tub():
    below = span(-FAR, FAR, -FAR, FAR, -FAR, P.LID_Z)
    shape = W.nose(P.REAR, P.BOTTOM, P.BODY_X, toe=P.TOE) & below
    s = shape - D.bay(P.NOSE_IN_Y, P.FLOOR_R, P.CORNER_REAR)
    base = P.FLOOR_Z - P.BITE
    ribs = [*D.cradles(base), *posts(base), *switch_pads(base),
            D.fence(P.BAT_AT, P.BAT, base, P.FLOOR_Z + P.FENCE_H, "-y"), D.fence(P.ESC_AT, P.ESC_SIZE, base, P.FLOOR_Z + P.FENCE_H, "-y", P.ESC_SIZE[0])]
    for r in ribs:
        s += r & shape
    for c in D.axle_slots(FAR):
        s -= c
    s += both(bridge())
    s = soften(s, P.POST_FIL, near_screws(), checks=(watertight,), refind=True)
    s -= lever_slot(P.SWITCH, P.SW_X, P.SW_Y, P.BOTTOM - 1, P.FLOOR_Z + P.SW_PAD_H, P.CORNER, turn=0)
    return one(cut_holes(s, "tub", screws(), host="tub"))


def cover():
    """Black cover of the box: closes the bay under the openings of the deck and holds motors, pack and radio down."""
    s = span(-P.BODY_X, P.BODY_X, P.REAR, -P.GAP - P.DECK_T, P.LID_Z, P.COVER_TOP)
    root = P.LID_Z + P.BITE
    for r in D.hold_downs(root):
        s += r
    for (x, y), size, low in ((P.BAT_AT, P.BAT, P.BAT_Z), (P.ESC_AT, P.ESC_SIZE, P.ESC_Z)):
        for k in (-1, 1):
            u = x + k * size[0] / 4
            s += span(u - P.RIB / 2, u + P.RIB / 2, y - size[1] / 4, y + size[1] / 4, low + size[2] / 2 + P.SNUG, root)
    x, y = P.ESC_AT[0], P.ESC_AT[1] - P.ESC_SIZE[1] / 2 - P.SNUG
    s += span(x - P.ESC_STOP_X, x + P.ESC_STOP_X, y - P.RIB, y, P.ESC_Z, root)
    return one(cut_holes(s, "cover", screws()))


def deck():
    """White sheet over box and bridges."""
    plan = rect(-P.BODY_X, P.BODY_X, P.REAR, -P.GAP) + rect(-P.TAB_X, P.TAB_X, *P.BRIDGE_Y)
    for hole in (P.OPEN_LEFT, P.OPEN_RIGHT):
        plan -= bd.make_face(bd.Polyline(*hole, close=True))
    sheet = bd.Pos(0, 0, P.COVER_TOP) * bd.extrude(round_notches(round_notches(plan, P.CORNER), P.CORNER / 2, notch=False), P.DECK_T)
    return one(cut_holes(sheet, "deck", screws()))


def _patch(points):
    face = bd.make_face(bd.Polyline(*points, close=True))
    return bd.Sketch() + bd.fillet(face.vertices(), P.TAPE_R)


def _tongue():
    """Plan of the round tongue under the rear screw."""
    a, b, side, tip = P.TONGUE
    return bd.make_face([bd.Line(a, b), bd.Line(b, side), bd.ThreePointArc(side, tip, (a[0], side[1])), bd.Line((a[0], side[1]), a)])


def tape(name):
    """One piece of white tape on the deck, cut along the pieces above it and round the screw heads it reaches."""
    plans = {n: _patch(p) for n, p in P.TAPES.items()} | {"tongue": bd.Sketch() + _tongue()}
    above = P.TAPE_UNDER.get(name, ())
    plan = plans[name]
    for n in above:
        plan -= bd.offset(plans[n], P.GAP)
    plan -= [bd.Pos(*s.at[:2]) * bd.Circle(head(s.diameter, s.head)[0] / 2 + P.HEAD_ROOM) for s in screws() if "deck" in s.through]
    return one(bd.Pos(0, 0, P.DECK) * bd.extrude(plan, P.TAPE_T))


PARTS = {**{f"tape_{n}": (lambda n=n: tape(n)) for n in P.TAPE_COLOR},
         "tub": tub, "cover": cover, "deck": deck, "wedge": lambda: one(cut_holes(W.build(), "wedge", screws())), "tyre": D.tyre, "hub": D.hub}
