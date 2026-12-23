"""Tub, lid and side plates."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .cad import box, circ, cyl, flip, rect, rounded, yz, yz_sketch

S2 = 2 ** 0.5
WT = 1.2                           # ribs round the parts
PAD = P.FOOT / 2 + 0.2
BIG = 60.0
PIN_R = 1.25                       # hole for the 2.4 mm pit pin


def _slot(extra=0.0, z0=P.Z_FLOOR):
    """Air for the disc between the bays; `extra` grows it by a wall."""
    top = P.Z_TOP + 2
    zt = -29.2 - P.SLOT_REAR_TOP
    e = extra * S2
    pts = [(BIG, z0), (P.slot_rear_y(z0) - e, z0), (P.SLOT_REAR_TOP - extra, zt - e + extra), (P.SLOT_REAR_TOP - extra, top), (BIG, top)]
    w = P.SLOT_HALF + extra
    return yz(pts, -w, w)


def _bay_plan(sign):
    """Plan of one side's bay with the lid screw columns left standing."""
    xi, xo, xw = P.SLOT_HALF + P.WALL, P.TUB_HALF_W - P.WALL, P.WELL_X - P.WELL_WALL
    yr = P.Y_REAR + P.WALL
    sk = rect(xi, xo, P.WELL_Y + P.WALL, 0.0 - P.WALL) + rect(xi, xw, yr, P.WELL_Y + 5)
    c = P.LID_BOSS
    for x, y in P.LID_SCREWS[::2]:
        front = y > P.WHEEL_Y
        sk -= rect(x - c, xw + 1 if front else x + c, y - c if front else yr - 1, P.WELL_Y + P.WALL if front else y + c)
    sk = rounded(sk, P.CORNER_R)
    return sk if sign > 0 else bd.mirror(sk, about=bd.Plane.YZ)


def _inner_profile():
    """Side view of the inside: floor, front wall, facet skin, open top."""
    run, rise = -P.Y_CREST, P.Z_TOP - P.Z_KNEE
    drop = P.SKIN * math.hypot(run, rise) / run   # vertical thickness of the sloped skin
    y1 = -P.WALL
    lip = P.Y_CREST - P.WALL
    return [(y1, P.Z_FLOOR), (y1, P.facet_z(y1) - drop), (lip, P.facet_z(lip) - drop), (lip, P.Z_TOP + 1), (-90, P.Z_TOP + 1), (-90, P.Z_FLOOR)]


def build_tub():
    lip = P.Y_CREST - P.WALL
    side = [(0, P.Z_BOT), (0, P.Z_KNEE), (P.Y_CREST, P.Z_TOP), (lip, P.Z_TOP), (lip, P.Z_LID), (P.Y_REAR, P.Z_LID), (P.Y_REAR, P.Z_BOT)]
    tub = yz(side, -P.TUB_HALF_W, P.TUB_HALF_W)
    for s in (-1, 1):
        tub -= box(s * P.WELL_X, s * BIG, P.WELL_Y, -BIG * 2, 0, BIG)
    # bays: left, right and the rear one behind the slanted slot wall
    inner = yz(_inner_profile(), -BIG, BIG)
    cav = bd.Part()
    for s in (-1, 1):
        cav += bd.extrude(bd.Plane.XY.offset(P.Z_FLOOR) * _bay_plan(s), 30)
    xi = P.SLOT_HALF + P.WALL + P.CORNER_R
    cav += box(-xi, xi, P.Y_REAR + P.WALL, 0, P.Z_FLOOR, 30) - _slot(P.WALL, z0=P.Z_FLOOR - 3)
    tub -= cav & inner
    tub += _supports() & yz(side, -P.TUB_HALF_W, P.TUB_HALF_W)
    tub -= _slot()
    # weapon uprights drop in from above, through the facet on the left
    f = 2 * P.FIT
    ty0, ty1 = P.AXLE_Y - P.TOWER_R - f, P.AXLE_Y + P.TOWER_R + f
    tub -= box(P.TOWER_X0 - f, P.TOWER_X1 + f, ty0, ty1, P.Z_PAD, BIG)
    tub -= box(P.TOWER_X1, -(P.SLOT_HALF + P.WALL), ty0, ty1, P.TOWER_RIM_Z - f, BIG)
    tub -= box(P.POST_X0 - 0.1, P.POST_X0 + P.POST_T + f, P.AXLE_Y - P.POST_HALF_Y - f, P.AXLE_Y + P.POST_HALF_Y + f, P.Z_PAD, BIG)
    # motor shafts drop in through slots in the wheel-well walls
    for s in (-1, 1):
        x0, x1 = s * (P.WELL_X - P.WELL_WALL - 1), s * (P.WELL_X + 1)
        tub -= cyl(P.SHAFT_SLOT_R, (x0, P.WHEEL_Y, P.WHEEL_R), (x1, P.WHEEL_Y, P.WHEEL_R))
        tub -= box(x0, x1, P.WHEEL_Y - P.SHAFT_SLOT_R, P.WHEEL_Y + P.SHAFT_SLOT_R, P.WHEEL_R, BIG)
    y, z = P.LOCK_PIN
    tub -= cyl(PIN_R, (-BIG, y, z), (BIG, y, z))
    return tub


def _edge_board(at, size, zf):
    """Two posts per face and a low stop at each end for a board standing on its long edge."""
    x, y, _ = at
    hx, hy = size[2] / 2 + P.FIT, size[0] / 2 + P.FIT
    out = bd.Part()
    for s in (-1, 1):
        for dy in (-hy / 2, hy / 2):
            out += box(x + s * hx, x + s * (hx + WT), y + dy - 1.5, y + dy + 1.5, zf, P.Z_FLOOR + size[1] * 0.6)
        out += box(x - hx, x + hx, y + s * hy, y + s * (hy + WT), zf, P.Z_FLOOR + 2.0)
    return out


def _supports():
    """Everything that stands on the floor inside: screw bosses, ribs round the parts."""
    zf, out = P.Z_FLOOR - 0.5, bd.Part()
    # wedge screw bosses behind the front wall, side plate bosses behind the side walls
    for s in (-1, 1):
        for x, z in P.WEDGE_SCREWS:
            out += cyl(2.9, (s * x, 0, z), (s * x, -4.6, z))
        for y, z in P.PLATE_SCREWS:
            out += cyl(2.9, (s * P.TUB_HALF_W, y, z), (s * (P.TUB_HALF_W - 5.3), y, z))
    # floor pads: the countersunk screws of the two uprights need more than the bare floor
    for x in (P.TOWER_X0 + P.FOOT / 2, P.POST_X0 + P.FOOT / 2):
        for dy in P.FOOT_DY:
            out += box(x - PAD, x + PAD, P.AXLE_Y + dy - PAD, P.AXLE_Y + dy + PAD, zf, P.Z_PAD)
    # motor cradles
    zm0 = P.WHEEL_R - P.MOTOR_HALF_Z
    yf, yb = P.WHEEL_Y + P.MOTOR_HALF_Y + P.FIT, P.WHEEL_Y - P.MOTOR_HALF_Y - P.FIT
    for s in (-1, 1):
        for x in (P.MOTOR_X - 6.0, P.MOTOR_X + 7.0):
            out += box(s * (x - 0.8), s * (x + 0.8), yb - WT, yf + WT, zf, zm0 - 0.05)
            out += box(s * (x - 2.0), s * (x + 2.0), yf, yf + WT, zf, P.WHEEL_R + 4)
            out += box(s * (x - 2.0), s * (x + 2.0), yb - WT, yb, zf, P.WHEEL_R + 4)
        xb = P.MOTOR_X - P.MOTOR_BACK - 0.1
        out += box(s * (xb - WT), s * xb, yb - WT, P.WHEEL_Y - 1.8, zf, P.WHEEL_R + 2)
        out += box(s * (xb - WT), s * (xb + 3), yb - WT, yb, zf, P.WHEEL_R + 2)
    # battery: stops behind and on both sides, the screw bosses of the wedge stop it in front
    bx, by, _ = P.BAT_AT
    hx, hy = P.BAT[1] / 2 + P.FIT, P.BAT[0] / 2 + P.FIT
    for x in (bx - 5.5, bx + 1.5):
        out += box(x - 1.5, x + 1.5, by - hy - WT, by - hy, zf, 9.0)
    for y in (by - 10, by + 10):
        out += box(bx + hx, P.TUB_HALF_W, y - 0.6, y + 0.6, zf, 9.0)
    out += box(bx - hx - 1.0, bx - hx, by - 1.5, by + 1.5, zf, 9.0)
    # boards on edge: receiver against the left wall, weapon ESC between the motors
    out += _edge_board(P.RX_AT, P.RX, zf) + _edge_board(P.ESC_AT, P.ESC, zf)
    for dy in (-7, 7):
        out += box(-P.TUB_HALF_W, P.RX_AT[0] - P.RX[2] / 2 - P.FIT, P.RX_AT[1] + dy - 1.5, P.RX_AT[1] + dy + 1.5, zf, 11.0)
    # switch columns
    x, y, z = P.SWITCH_AT
    for dy in (-P.SWITCH_EAR, P.SWITCH_EAR):
        o = 0.4 if dy > 0 else -0.4
        out += box(x - 2.9, x + 2.9, y + dy - 2.1 + o, y + dy + 2.1 + o, zf, z + 1.75)
    return out



def build_lid():
    """Flat lid: slides under the facet lip in front, four screws behind."""
    lip = P.Y_CREST - P.WALL - P.LID_GAP
    sk = rect(-P.TUB_HALF_W, P.TUB_HALF_W, P.WELL_Y, lip) + rect(-P.WELL_X, P.WELL_X, P.Y_REAR, P.WELL_Y + 1)
    f = 2 * P.FIT
    sk -= rect(-P.SLOT_HALF, P.SLOT_HALF, P.SLOT_REAR_TOP, 5)
    sk -= rect(P.TOWER_X0 - f, 0, P.AXLE_Y - P.TOWER_R - f, 5)
    sk -= rect(0, P.POST_X0 + P.POST_T + f, P.AXLE_Y - P.POST_HALF_Y - f, 5)
    x, y, _ = P.SWITCH_AT
    sk -= rect(x - 3.2, x + 3.2, y - 10.3, y + 10.3)
    lid = bd.extrude(bd.Plane.XY.offset(P.Z_LID) * sk, P.LID_T)
    z = P.Z_LID + 0.3

    def rib(x0, x1, y0, y1, z0):
        return box(x0, x1, y0, y1, z0, z)

    # hold-downs on the motors, the pack and the two boards
    for s in (-1, 1):
        lid += rib(s * (P.MOTOR_X - 3), s * (P.MOTOR_X - 1.6), P.WHEEL_Y - 4, P.WHEEL_Y + 4, P.WHEEL_R + P.MOTOR_HALF_Z + 0.1)
        lid += rib(s * (P.MOTOR_X + 5), s * (P.MOTOR_X + 6.4), P.WHEEL_Y - 4, P.WHEEL_Y + 4, P.WHEEL_R + P.MOTOR_HALF_Z + 0.1)
    bx, by, bz = P.BAT_AT
    for dy in (-9.5, 6.0):
        lid += rib(bx - 4, bx + 4, by + dy, by + dy + 1.4, bz + P.BAT[2] / 2 + 0.1)
    for (x, y, zc), h in ((P.RX_AT, P.RX[1] / 2), (P.ESC_AT, P.ESC[1] / 2)):
        for dy in (-7.0, 4.0):
            lid += rib(x - 2.0, x + 2.0, y + dy - 0.7, y + dy + 0.7, zc + h + 0.1)
    return lid


def _plate_outline():
    yc, zc = P.Y_REAR + P.CAP_R, P.Z_BOT + P.CAP_R
    face = bd.make_face(bd.Polyline((0, P.Z_BOT), (0, P.Z_KNEE), (P.Y_CREST, P.Z_TOP), (yc, P.Z_TOP), (yc, P.Z_BOT), close=True))
    return face + circ(yc, zc, P.CAP_R)


def build_side_plate(sign):
    plate = yz_sketch(_plate_outline(), P.TUB_HALF_W, P.HALF_W)
    y, z = P.LOCK_PIN
    plate -= cyl(PIN_R, (30, y, z), (BIG, y, z))
    return plate if sign > 0 else flip(plate)

