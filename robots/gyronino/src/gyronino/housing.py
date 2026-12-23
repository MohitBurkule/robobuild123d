"""Orange bridge that stands over the motor and holds the middle of the shaft, plus the shaft and its spacer tubes."""
from math import radians, tan

import build123d as bd

from . import params as P
from .solids import block, prism, rod, rounded

TOP_Z = P.SHAFT_Z + P.HOUSE_TOP
SEAT_Z = P.FLOOR_Z + P.FLOOR_T


def housing():
    leg0, leg1 = P.LEG_Y
    half = P.HOUSE_W / 2
    y, z = P.SHAFT_Y, P.SHAFT_Z
    nose, chin = P.HOUSE_NOSE
    side = [(y - leg1, SEAT_Z), (y - leg1, z), (y + nose, z), (y + chin, P.BELL_TOP + P.RUB), (y - leg0, P.BELL_TOP + P.RUB), (y - leg0, SEAT_Z)]
    outline = bd.Sketch() + bd.make_face(bd.Polyline(*side, close=True))
    lobe = bd.Pos(P.SHAFT_Y, P.SHAFT_Z + P.HOUSE_TOP / 2) * bd.RectangleRounded(2 * P.HOUSE_LOBE, P.HOUSE_TOP, P.LOBE_ROUND)
    outline += [lobe, bd.Pos(P.SHAFT_Y, P.SHAFT_Z) * bd.Circle(nose)]
    outline -= bd.Pos(y + P.DEPTH, P.PINION_TOP - P.DEPTH) * bd.Rectangle(2 * P.DEPTH, 2 * P.DEPTH)   # nothing in front of the pinion
    web = prism(outline, P.MOTOR_X - half, P.MOTOR_X + half)
    window = bd.Sketch() + bd.Circle(P.HOUSE_WINDOW[1]) - bd.Circle(P.HOUSE_WINDOW[0])
    window -= bd.Rot(0, 0, 90) * (bd.Sketch() + bd.PolarLocations(leg1 / 2, 3) * bd.Rectangle(leg1, P.HOUSE_SPOKE))
    clear = bd.Pos(y, P.PINION_TOP + P.HOUSE_RIM + P.DEPTH) * bd.Rectangle(2 * P.DEPTH, 2 * P.DEPTH)  # above the pinion
    web -= prism(rounded((bd.Pos(y, z) * window) & bd.offset(outline, -P.HOUSE_RIM) & clear, P.CORNER_R), P.MOTOR_X - P.HOUSE_W, P.MOTOR_X + P.HOUSE_W)
    base = block((P.MOTOR_X - P.HOUSE_BASE_X, P.MOTOR_X + P.HOUSE_BASE_X), (P.SHAFT_Y - leg1, P.SHAFT_Y - leg0 / 2), (SEAT_Z, SEAT_Z + P.HOUSE_BASE_H))
    tunnel = (P.LEADS_X[0] - P.WALL, P.LEADS_X[1] + P.WALL)
    roof = block(tunnel, (P.DEPTH + P.LEADS_GAP, y - leg0), (SEAT_Z, SEAT_Z + P.LEADS_H + P.WALL))
    leads = block(P.LEADS_X, (0, y), (0, SEAT_Z + P.LEADS_H))
    bell = bd.Pos(P.MOTOR_X, P.SHAFT_Y, 0) * bd.Cylinder(leg0, 2 * P.PINION_TOP)
    bell = bd.fillet(bell.edges().group_by(bd.Axis.Z)[-1], P.CORNER_R)
    boss = rod(P.HOUSE_WINDOW[0], P.MOTOR_X - P.BOSS_HALF, P.MOTOR_X + P.BOSS_HALF, P.SHAFT_Y, P.SHAFT_Z)
    return web + base + roof - bell - leads + boss


def shaft():
    return shaft_body(0.0, *P.SHAFT_X)


def shaft_body(play, x0, x1):
    """The shaft with its coned ends, `play` bigger all round: also the tool for the bores it sits in."""
    solid = rod(P.SHAFT_D / 2 + play, x0, x1, P.SHAFT_Y, P.SHAFT_Z)
    ends = [e for e in solid.edges().filter_by(bd.GeomType.CIRCLE)]
    return bd.chamfer(ends, length=P.SHAFT_TIP / tan(radians(P.SHAFT_TIP_DEG)), length2=P.SHAFT_TIP, reference=solid.faces().filter_by(bd.GeomType.CYLINDER)[0])


def bearings():
    """x range of the four MR85ZZ: one in each sheet, one in each gear."""
    s, w = P.SHEET / 2, P.BRG_W
    f = P.GEAR_FRONT
    return {"brg_ring": (P.RING_X + s - w, P.RING_X + s), "brg_gear_ring": (P.MOTOR_X + f, P.MOTOR_X + f + w),
            "brg_gear_bar": (P.MOTOR_X - f - w, P.MOTOR_X - f), "brg_bar": (P.BAR_X - s, P.BAR_X - s + w)}


def spacers():
    """Tubes that fill the shaft between arms, inner races and housing boss, so the end screws clamp one solid stack."""
    b = bearings()
    boss = (P.MOTOR_X - P.BOSS_HALF, P.MOTOR_X + P.BOSS_HALF)
    stops = [(P.X_L, P.ARM_L_X), b["brg_bar"], b["brg_gear_bar"], boss, b["brg_gear_ring"], b["brg_ring"], (P.ARM_R_X, P.X_R)]
    return {f"spacer{i}": (a[1], c[0]) for i, (a, c) in enumerate(zip(stops, stops[1:]))}


def _tube(r, x0, x1):
    return rod(r, x0, x1, P.SHAFT_Y, P.SHAFT_Z) - rod(P.SHAFT_D / 2, x0, x1, P.SHAFT_Y, P.SHAFT_Z)


PARTS = {"housing": housing, "shaft": shaft}
PARTS |= {k: (lambda v=v: _tube(P.SPACER_R, *v)) for k, v in spacers().items()}
PARTS |= {k: (lambda v=v: _tube(P.BRG_OD / 2, *v)) for k, v in bearings().items()}
