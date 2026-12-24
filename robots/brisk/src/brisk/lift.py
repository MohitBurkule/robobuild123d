"""Lid, flipper plate and the four-bar that lifts it."""
import math

import build123d as bd

from . import params as P
from .screws import bores, drill
from .shapes import bar, blend, both, front, on_plate, one, plate_point, rod_x, side, slope, soften, span

BIG = P.BIG
BACK = P.REAR + P.WALL + P.ROOM          # lid parts that hang into the bay start here
ROOF, SEAM = P.LID_TOP - P.LID_T, P.DECK_Z + P.FIT
EAR_FOOT = 1.5                           # clevis ears spread this much over the deck
RIB_T, RIB_IN = 1.6, 0.5                 # hold-down ribs: thickness, how far they run into the roof
SERVO_RIBS, PACK_RIBS = (15.5, 20.5), (-12.0, -21.5)      # left faces
LIP_W, LIP_H, SHIELD_H, EXIT_W, EXIT_Z = 1.0, 3.0, 11.0, 5.0, 0.8          # battery shelf


def shell():
    """Lid deck with a coved step round its sides, open below."""
    (y0, y1), half, z0, c = P.LID_Y, P.LID_X, SEAM, P.TIER_COVE
    outer = side([(y0, z0), (y1, z0), (y1, P.LID_TOP), (P.LID_FLAT_Y, P.LID_TOP), (y0, P.LID_REAR_Z)], -half, half)
    x, z = half - c, P.LID_TIER
    step = span(x, BIG, -BIG, BIG, z + c, BIG) + span(half, BIG, -BIG, BIG, z, BIG) + bd.Pos(half, 0, z + c) * bd.Rot(90, 0, 0) * bd.Cylinder(c, 2 * BIG)
    x, y = P.BAY_X - P.ROOM, y1 - P.LID_T
    inner = side([(BACK, 0), (y, 0), (y, ROOF), (P.LID_FLAT_Y, ROOF), (BACK, SEAM)], -x, x)
    return outer - both(step) - inner


def ears():
    """Clevis for the link, blended down into the deck."""
    (y, z), r, y1, low, top = P.A, P.KNUCKLE_R, P.LID_Y[1], SEAM, P.LID_TOP - 1
    foot = y - r - EAR_FOOT
    out = [rod_x(r, *x, y, z) + side([(y - r, z), (y + r, z), (y1, top), (y1, low), (foot, low), (foot, top)], *x) for x in P.KNUCKLES]
    return out[0] + out[1]


def hold_downs():
    """Side screw boss, and ribs that hold the servo and the battery down."""
    y, z = P.SIDE_SCREW
    out = span(P.BAY_X - P.SIDE_DEPTH, P.BAY_X - P.ROOM, BACK, y + P.SIDE_WALL, z - P.BOSS_IN, ROOF)
    servo_top, pack_top = P.C[1] + P.SERVO_WID / 2 + P.FIT, P.BATTERY_AT[2] + P.BATTERY_SIZE[2] / 2 + P.FIT
    for xs, low in ((SERVO_RIBS, servo_top), (PACK_RIBS, pack_top)):
        for x in xs:
            out += span(x, x + RIB_T, *P.HOLD_DOWN, low, ROOF + RIB_IN)
    return out


def posts():
    """The lid's top screws stand on the tub's bosses through these posts."""
    x, y = P.LID_SCREW
    inner, outer, y1, top = x - P.POST_IN, P.BAY_X - P.ROOM, y + P.BOSS_HALF, ROOF + RIB_IN
    right = span(inner, outer, BACK, y1, SEAM, top)                       # runs back into the side screw's boss
    return right + span(-inner, -outer, y - P.BOSS_HALF, y1, SEAM, top)


def lid():
    top = [(BACK, 0), (P.LID_Y[1], 0), (P.LID_Y[1], ROOF + RIB_IN), (P.LID_FLAT_Y, ROOF + RIB_IN), (BACK, SEAM + RIB_IN)]
    body = shell() + ears() + ((hold_downs() + posts()) & side(top, -P.LID_X, P.LID_X))
    body -= span(P.KNUCKLES[1][1], P.KNUCKLES[0][0], P.NOTCH_Y, BIG, 0, BIG)
    return one(drill(soften(body), "lid") - bores("lid", P.KNUCKLES[1][1]))


def flipper():
    w, l, cu, cv, t = P.PLATE_W / 2, P.PLATE_L, P.CORNER_U, P.CORNER_V, P.PLATE_T
    a, b, d, x = P.SLOT_W / 2, P.SLOT_W_IN / 2, l - P.SLOT_L, -P.SLOT_X
    pts = [(-w, 0), (w, 0), (w, l - cv), (w - cu, l), (x + a, l), (x + b, d), (x - b, d), (x - a, l), (-w + cu, l), (-w, l - cv)]
    plate = slope() * bd.Pos(0, 0, -t) * bd.extrude(bd.make_face(bd.Polyline(*pts, close=True)), t)
    plate = one(plate & span(-BIG, BIG, -BIG, P.PLATE_FRONT - (P.LIP + P.LIP_T) / P.TAN, P.LIP, BIG))
    c = P.TAIL_BEVEL
    tail = bd.Rot(0, 90, 0) * bd.extrude(bd.Rectangle(c * math.sqrt(2), c * math.sqrt(2), rotation=45), BIG, both=True)
    plate -= slope() * bd.Pos(0, l, -t) * tail
    corners = [bd.Vector(*plate_point(P.SLOT_X + s * b, d, -t / 2)) for s in (-1, 1)]
    return one(drill(blend(one(plate), P.BLEND, [corners])[0], "flipper"))


def bracket():
    """Printed frame under the plate: two screw ribs, a web in front of the slot, three pin lugs."""
    t, x, half = P.PLATE_T, P.PLATE_SCREWS[0][0], P.RIB_HALF
    v0, v1 = P.WEB_V
    body = both(on_plate(x - half, x + half, *P.RIB_V, -t - P.RIB_DEPTH, -t)) + on_plate(-x - half, x + half, v0, v1, -t - P.WEB_T, -t)
    root, rr = plate_point(0, (v0 + v1) / 2, -t - P.WEB_T / 2)[1:], P.WEB_T / 2
    lugs = bar(P.B, P.LUG_B_R, root, rr, *P.LUG_A) + bar(P.B, P.LUG_B_R, root, rr, *P.LUG_R) + bar(P.B, P.LUG_B_R, P.D, P.PIN_BOSS, *P.LUG_A_THIN)
    lugs += bar(P.D, P.PIN_BOSS, P.ELBOW, P.ELBOW_R, *P.LUG_E) + bar(P.ELBOW, P.ELBOW_R, root, rr, *P.LUG_E)
    body = soften(body + (lugs - on_plate(-BIG, BIG, -BIG, BIG, -t, BIG)))
    return one(drill(body, "bracket") - bores("link", P.LUG_A[1]) - bores("arm", P.LUG_E[1]))


def link():
    waist = tuple(a + (b - a) * P.LINK_WAIST_AT for a, b in zip(P.A, P.B))
    body = bar(P.A, P.LINK_R, waist, P.LINK_WAIST, *P.LINK_X) + bar(P.B, P.LINK_R, waist, P.LINK_WAIST, *P.LINK_X)
    return one(one(body) - bores("lid", 0) - bores("link", 0))


def arm():
    """Servo arm: the hub sits on the servo spline and flares into the bar with a cove."""
    (x0, x1), c, r, hub = P.ARM_X, P.BLEND_UP, P.ARM_R, P.SERVO_FRONT_X - P.SPLINE_GAP
    turned = bd.make_face([bd.Polyline((x0, 0), (x0, r), (x1, r)), bd.Line((x1, r), (x1, r + c)), bd.RadiusArc((x1, r + c), (x1 + c, r), -c),
                           bd.Line((x1 + c, r), (hub, r)), bd.Line((hub, r), (hub, 0)), bd.Line((hub, 0), (x0, 0))])
    turned = bd.Pos(0, *P.C) * bd.revolve(turned, bd.Axis.X)
    body = bar(P.C, r + c, P.D, P.PIN_BOSS, x0, x1) + turned
    return one(drill(body, "arm") - bores("arm", x0))


def tray():
    """Battery shelf over the left motor; its fin stands between the two motors and stops them sliding inwards."""
    bx, by, bz = P.BATTERY_AT
    hx, hy, w = P.BATTERY_SIZE[0] / 2 + P.ROOM, P.BATTERY_SIZE[1] / 2 + P.ROOM, P.WALL
    z1 = bz - P.BATTERY_SIZE[2] / 2 - P.ROOM
    z0, x0, y0, y1 = z1 - P.TRAY_T, P.BOSS_IN + P.FIT - P.LID_SCREW[0], BACK, by + hy + LIP_W
    shelf = span(x0, bx + hx + LIP_W, y0, y1, z0, z1 + LIP_H) - span(-BIG, bx + hx, -BIG, by + hy, z1, BIG)
    shelf += span(x0, bx + hx + LIP_W, by + hy, y1, z0, z1 + SHIELD_H)             # covers the pack where the plate's slot opens
    shelf -= span(bx, BIG, by - EXIT_W, by + EXIT_W, z1 + EXIT_Z, BIG)            # lead exit
    f0, f1 = P.FIN_Y                                                # H plan: the low bars meet the motor tails, leads pass above them
    low, bar_top = P.FLOOR + P.FIT, P.FLOOR + P.FIN_BAR
    fin = span(-w / 2, w / 2, f0, f1, low, z1) + span(bx, w / 2, f0, f1, z0, z1)
    for y in (f0, f1 - w):
        fin += span(-P.fin_x(), P.fin_x(), y, y + w, low, bar_top)
    return one(soften(shelf + fin))
