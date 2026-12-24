"""Solids of Road Runner, every dimension from params."""
from __future__ import annotations

import math

import build123d as bd

from robot.cad.chassis import Chassis, Lid, Plan, Post, Press, Rails, Shell
from robot.cad.four_wheel import FAR, cut_holes
from robot.cad.parts_lib import both, front_profile, one, rod_z, span
from robot.cad.rounding import soften

from . import params as P
from . import sticker
from .fasteners import screws

D = P.DRIVE


def plus(waist, arm, ends, tabs):
    """Cross-shaped plan: half width `waist` from end to end, `arm` between the wheels; `ends` and `tabs` are (front, rear) y."""
    (yf, yr), (a, b) = ends, tabs
    return Plan(tuple((x, y, 0.0) for x, y in ((waist, yr), (waist, b), (arm, b), (arm, a), (waist, a), (waist, yf))))


# The rooms: the bay from end to end and the room under the lid's tabs between the wells. Its walls are INNER thick, the leaning
# outer wall is that of `lean_room`.
PLAN = plus(D.bay_x + P.INNER, P.WAIST_X - P.WALL + P.INNER, (P.BAY_Y[0] + P.INNER, P.BAY_Y[1] - P.INNER), P.TAB_Y)
LID_PLAN = plus(P.LID_X, P.TAB_X, P.LID_Y, P.TAB_Y)
HELD = {"battery": P.BAT_BOX, "radio": P.ESC_BOX}
CHASSIS = Chassis(
    Shell(PLAN, P.INNER, P.BOTTOM, P.FLOOR_Z, P.TOP, tuple(Post(x, y, P.POST_R, min_gap=P.POST_GAP) for x, y in P.LID_SCREWS),
          corner_r=P.CORNER, notch_r=0.0),
    Lid(LID_PLAN, P.LID_Z, P.TOP, P.LID_GAP),
    motors=D.seats(),
    bays=(Rails("battery", P.BAT_BOX, P.RIB, P.FENCE_H, P.SNUG, lap=(P.BAT_BOX.size[0] - P.LEAD_GAP) / 2 + P.SNUG),
          Rails("radio", P.ESC_BOX, P.RIB, P.FENCE_H, P.SNUG, lap="ring")),
    presses=tuple(Press(n, b, P.RIB, P.PRESS * b.size[1], P.SNUG) for n, b in HELD.items()),
)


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


def lean_room():
    """What bounds the rooms: the inside of the leaning walls."""
    return front_profile(hexagon(P.WALL, P.FLOOR_Z, P.TOP + 1), 0, P.REAR)


def seat():
    """Cutter for the sunk lid; it also clears the round corners of the wells beside the tabs."""
    g, wide = P.LID_GAP, P.LID_GAP + P.CORNER
    (yf, yr), (a, b) = P.LID_Y, P.TAB_Y
    plan = plus(P.LID_X + g, P.TAB_X + g, (yf + g, yr - g), (a + wide, b - wide))
    return bd.Pos(0, 0, P.LID_Z) * bd.extrude(plan.sketch(), FAR)


def webs(base):
    """The posts under the lid's tabs run on to the leaning outer walls."""
    spans = [post.spans(PLAN, P.INNER) for post in CHASSIS.shell.posts if post.x > P.LID_X]
    return [both(span(x0, P.WAIST_X, y0, y1, base, P.LID_Z)) for x0, _, y0, y1 in spans]


def bosses(base):
    """What the screws of the front plate go into: the front lid posts run on to the front wall, and a block at each side."""
    r, top = P.POST_R, P.LID_Z
    inner, outer = P.PLATE_SCREWS[1], P.PLATE_SCREWS[0]
    x, y = P.LID_SCREWS[0]
    return [span(-r, r, y, 0, base, top), both(span(inner - r, x + r, y, 0, base, top)),
            both(span(outer - r, P.LID_X, -P.PLATE_BOSS, 0, P.PLATE_SCREW_Z - r, P.PLATE_SCREW_Z + r))]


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
    shape = outside()
    for w in wells():
        shape -= w
    base = P.FLOOR_Z - P.BITE
    adds = [r & shape for r in (*webs(base), *bosses(base), *ledges())]
    s = CHASSIS.tub(adds, (), shape, lean_room(), finish=lambda b: soften(b - seat(), P.POST_FIL, near_screws))
    return one(cut_holes(s, "tub", screws(), host="tub"))


def lid():
    root = P.LID_Z + P.BITE
    s = CHASSIS.lid(D.hold_downs(root))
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
