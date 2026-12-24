"""Solids of Road Runner, every dimension from params."""
from __future__ import annotations

import math

import build123d as bd

from robot.cad.four_wheel import FAR, cut_holes
from robot.cad.parts_lib import both, front_profile, on_side, one, rod_z, span
from robot.cad.rounding import soften

from . import params as P
from . import sticker
from .fasteners import screws

D = P.DRIVE


def hexagon(inset, z0, z1):
    """Section (x, z) between two heights of the leaning sides, `inset` inside them."""
    lean = (P.WAIST_X - P.FOOT_X) / (P.WAIST_Z - P.PLATE_LOW)
    rise = (P.WAIST_X - P.RIM_X) / (P.TOP - P.WAIST_Z)
    x = P.WAIST_X - inset
    half = [(x - lean * (P.WAIST_Z - z0), z0), (x, P.WAIST_Z), (x - rise * (z1 - P.WAIST_Z), z1)]
    return half + [(-x, z) for x, z in reversed(half)]


def outside():
    return front_profile(hexagon(0, P.BOTTOM, P.TOP), 0, P.REAR)


def inside(y0, y1, x0, z0):
    """Right-hand room between x0 and the leaning outer wall, its upright corners round."""
    room = one(front_profile(hexagon(P.WALL, z0, P.TOP + 1), y0, y1) & span(x0, FAR, y0, y1, -FAR, FAR))
    return room.fillet(P.CORNER, [e for e in room.edges() if e.bounding_box().size.Y < P.SNUG and e.bounding_box().size.Z > P.WALL])


def wells():
    x0 = D.bay_x + D.wall
    return [both(inside(a, b, x0, P.BOTTOM - 1)) for a, b in P.WELL_Y]


def side_rooms():
    """Hollow between the wells under the lid's tabs."""
    a, b = P.TAB_Y
    return both(inside(a - P.INNER, b + P.INNER, D.bay_x - 1, P.FLOOR_Z))


def cross(gap=0.0):
    """Outline of the lid (gap < 0) or of its seat."""
    (yf, yr), (a, b) = P.LID_Y, P.TAB_Y
    s = bd.Pos(0, (yf + yr) / 2) * bd.Rectangle(2 * (P.LID_X + gap), yf - yr + 2 * gap)
    if gap > 0:
        gap += P.CORNER                            # clears the round corners of the wells beside the tabs
    s += bd.Pos(0, (a + b) / 2) * bd.Rectangle(2 * (P.TAB_X + P.LID_GAP * (gap > 0) + min(gap, 0)), a - b + 2 * gap)
    return bd.Pos(0, 0, P.LID_Z) * bd.extrude(s, P.LID_T + (gap > 0))


def posts(base):
    """Screw posts, each run into the wall beside it; the front ones also take the screws of the front plate."""
    r, top = P.POST_R, P.LID_Z
    out = [rod_z(r, base, top, x, y) for x, y in P.LID_SCREWS]
    for x, y in P.LID_SCREWS:
        if abs(x) > P.LID_X:
            out.append(on_side(span(abs(x), P.WAIST_X, y - r, y + r, base, top), x))
        elif y < P.AXLES[1]:
            out.append(span(x - r, x + r, y, P.REAR, base, top))
    inner, outer = P.PLATE_SCREWS[1], P.PLATE_SCREWS[0]
    x, y = P.LID_SCREWS[0]
    out += [span(-r, r, y, 0, base, top), both(span(inner - r, x + r, y, 0, base, top)),
            both(span(outer - r, P.LID_X, -P.PLATE_BOSS, 0, P.PLATE_SCREW_Z - r, P.PLATE_SCREW_Z + r))]
    return out


def ledges():
    """What the lid's edge rests on where the bay is wider than the lid."""
    z0, z1, (yf, yr), (a, b) = P.LID_Z - P.LEDGE_H, P.LID_Z, P.LID_Y, P.TAB_Y
    return [span(-P.LID_X, P.LID_X, yf - P.LEDGE, 0, z0, z1), span(-P.LID_X, P.LID_X, yr + P.LEDGE, P.REAR, z0, z1),
            both(span(P.TAB_X - P.LEDGE, P.WAIST_X, a, b, z0, z1))]


def near_screws(e):
    c = e.center()
    spots = [*P.LID_SCREWS, *((x, 0) for x in P.PLATE_SCREWS)]
    return c.Z < P.LID_Z - P.SNUG and any(math.dist((c.X, c.Y), s) < P.POST_REACH for s in spots)


def tub():
    s = outside()
    for w in wells():
        s -= w
    bay = span(-D.bay_x, D.bay_x, *P.BAY_Y, P.FLOOR_Z, FAR)
    s -= bd.fillet(bay.edges().filter_by(bd.Axis.Z), P.CORNER)
    s -= side_rooms()
    base = P.FLOOR_Z - P.BITE
    ribs = [*D.cradles(base), *posts(base), *ledges(),
            D.fence(P.BAT_AT, P.BAT, base, P.FLOOR_Z + P.FENCE_H, "+y"), D.fence(P.ESC_AT, P.ESC_SIZE, base, P.FLOOR_Z + P.FENCE_H)]
    shape = outside()
    for r in ribs:
        s += r & shape
    for c in D.axle_slots(FAR):
        s -= c
    s = soften(s - cross(P.LID_GAP), P.POST_FIL, near_screws)
    return one(cut_holes(s, "tub", screws(), host="tub"))


def lid():
    s = cross(-P.LID_GAP)
    root = P.LID_Z + P.BITE
    for r in D.hold_downs(root):
        s += r
    for (x, y), size, low in ((P.BAT_AT, P.BAT, P.BAT_Z), (P.ESC_AT, P.ESC_SIZE, P.ESC_Z)):
        for k in (-1, 1):
            u = x + k * size[0] / 4
            s += span(u - P.RIB / 2, u + P.RIB / 2, y - size[1] / 3, y + size[1] / 3, low + size[2] / 2 + P.SNUG, root)
    x, y, a = P.SWITCH_HOLE
    (fx, fy), side = P.SW_FRAME, x + a / 2
    s += span(x - fx, x + fx, y - fy, y + fy, P.SW_SEAT, root) + span(side, side + P.RIB, y - fy, y + fy, P.SHIELD_Z, root)
    x, y, r = P.ROUND_HOLE
    s += rod_z(r + P.RIB, P.CHIMNEY_Z, root, x, y) - rod_z(r, P.CHIMNEY_Z - 1, P.LID_Z, x, y)
    s -= rod_z(r, P.LID_Z - 1, P.TOP + 1, x, y)
    x, y, a = P.SWITCH_HOLE
    s -= bd.Pos(x, y, P.SW_SEAT - 1) * bd.extrude(bd.RectangleRounded(a, a, P.LID_T / 2), FAR)
    return one(cut_holes(s, "lid", screws()))


def front_plate():
    half = [(P.FOOT_X, P.PLATE_LOW), (P.WAIST_X, P.WAIST_Z), (P.RIM_X, P.PLATE_TOP)]
    s = front_profile([*half, *[(-x, z) for x, z in reversed(half)]], 0, P.PLATE_T)
    x, z, w, deep = P.FLAP
    y0, y1 = P.PLATE_T - deep, P.PLATE_T + 1
    s -= span(-x, FAR, y0, y1, z, z + w) + span(-x - w, -x, y0, y1, -FAR, z + w)      # its left end stands open [photo]
    horn = bd.Pos(P.HORN_X, P.PLATE_T - 1, P.HORN_Z) * bd.Rot(-90 - P.HORN_DROP, 0, 0) * bd.Cone(
        P.HORN_R, P.HORN_TIP_R, P.HORN_L, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    s += both(horn & span(0, FAR, P.PLATE_T / 2, FAR, -FAR, FAR))
    return one(cut_holes(s, "front_plate", screws()))


PARTS = {"tub": tub, "lid": lid, "front_plate": front_plate, "tyre": D.tyre, "hub": D.hub, **sticker.PARTS}
