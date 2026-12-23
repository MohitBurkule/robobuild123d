"""Tub, lid and side plates."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .cad import box, circ, cyl, flip, rect, rounded, yz, yz_sketch

S2 = 2 ** 0.5
WT = 1.0                           # ribs round the parts
PAD = P.FOOT / 2 + 0.2
BIG = 60.0
COL_Z = 6.5                        # where the lid screw columns leave the wall
SEAT_R = 1.05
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
    seat = bd.make_face(bd.Polyline(*side, close=True))   # the lid's seat under the facet lip has a round corner
    corner = [v for v in seat.vertices() if abs(v.X - lip) < 1e-6 and abs(v.Y - P.Z_LID) < 1e-6]
    tub = yz_sketch(bd.fillet(corner, SEAT_R), -P.TUB_HALF_W, P.TUB_HALF_W)
    for s in (-1, 1):
        tub -= box(s * P.WELL_X, s * BIG, P.WELL_Y, -BIG * 2, 0, BIG)
    # bays: left, right and the rear one behind the slanted slot wall
    inner = yz(_inner_profile(), -BIG, BIG)
    cav = bd.Part()
    for s in (-1, 1):
        cav += bd.extrude(bd.Plane.XY.offset(P.Z_FLOOR) * _bay_plan(s), 30)
    xi = P.SLOT_HALF + P.WALL + P.CORNER_R
    cav += box(-xi, xi, P.Y_REAR + P.WALL, 0, P.Z_FLOOR, 30) - _slot(P.WALL, z0=P.Z_FLOOR - 3)
    tub -= _round_floor(cav & inner)
    tub -= _under_lid_columns()
    tub += _supports() & yz(side, -P.TUB_HALF_W, P.TUB_HALF_W)
    tub -= _slot()
    # lighter side wall where the side plate covers it anyway
    for y0, y1, s in ((-28.0, -20.0, -1),):
        tub -= box(s * (P.TUB_HALF_W - P.WALL - 0.1), s * BIG, y0, y1, 4.5, 13.0)
    # battery hatch: with the right side plate off the pack slides out sideways
    _, by, bz = P.BAT_AT
    hy, hz = P.BAT[0] / 2 + P.FIT, P.BAT[2] / 2 + P.FIT
    tub -= box(P.TUB_HALF_W - P.WALL - 0.1, BIG, P.WELL_Y + P.WALL, by + hy, P.Z_FLOOR, bz + hz)
    # weapon uprights drop in from above, through the facet on the left
    f = 2 * P.FIT + 0.1
    ty0 = P.AXLE_Y - P.TOWER_R - f
    tub -= _opening(P.TOWER_X0 - f, P.TOWER_X1 + f, ty0, 5, P.TOWER_WAIST_Z - f)
    tub -= _opening(P.TOWER_X1 - 2, -P.SLOT_HALF, ty0, 5, P.TOWER_WAIST_Z - f)
    tub -= _opening(P.SLOT_HALF, P.BEARING_X0 + P.BEARING_W + 1.0 + f, P.AXLE_Y - P.POST_HALF_Y - f, P.AXLE_Y + P.POST_HALF_Y + f, P.TOWER_WAIST_Z)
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


def _opening(x0, x1, y0, y1, z0):
    """Cutter for an upright's way in: bottom edges round, so the skin it cuts has no sharp notch."""
    b = box(x0, x1, y0, y1, z0, BIG)
    return b.fillet(SEAT_R, [e for e in b.edges() if all(abs(v.Z - z0) < 1e-6 for v in e.vertices()) and abs(e.tangent_at(0.5).Y) > 0.9])


def _pad(x0, x1, y0, y1):
    """Floor pad with 40 degree flanks: no notch where it meets the floor."""
    h = P.Z_PAD - P.Z_FLOOR + 0.4
    grow = h / math.tan(math.radians(40))
    low, top = bd.Plane.XY.offset(P.Z_PAD - h), bd.Plane.XY.offset(P.Z_PAD)
    return bd.loft([low * rect(x0 - grow, x1 + grow, y0 - grow, y1 + grow), top * rect(x0, x1, y0, y1)])


def _supports():
    """Everything that stands on the floor inside: screw bosses, ribs round the parts."""
    zf, out = P.Z_FLOOR - 0.5, bd.Part()
    # wedge screw bosses behind the front wall, side plate bosses behind the side walls
    for s in (-1, 1):
        for x, z in P.WEDGE_SCREWS:
            out += cyl(P.BOSS_R, (s * x, 0, z), (s * x, -5.6, z))
        for y, z in P.PLATE_SCREWS[s]:
            x0, x1 = s * P.TUB_HALF_W, s * (P.TUB_HALF_W - 7.2)
            if z > P.WHEEL_R:      # hangs from the top edge of the wall; the rear one grows out of the wheel well too
                y0 = P.WELL_Y if y < -30 else y - P.BOSS_R
                out += box(x0, x1, y0, y + P.BOSS_R, z - P.BOSS_R, P.Z_LID)
            else:
                out += cyl(P.BOSS_R, (x0, y, z), (x1, y, z))
    # floor pads under the uprights: their countersunk screws need more than the bare floor
    c = 0.3
    for x0, t, dys in ((P.TOWER_X0, P.TOWER_T, P.TOWER_FOOT_DY), (P.POST_X0, P.POST_T, P.POST_FOOT_DY)):
        out += _pad(x0 - c, x0 + t + c, P.AXLE_Y + dys[0] - 3 - c, P.AXLE_Y + dys[1] + 3 + c)
        for dy in dys:
            out += _pad(x0 - c, x0 + P.FOOT + c, P.AXLE_Y + dy - 3 - c, P.AXLE_Y + dy + 3 + c)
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
    # battery: slides in from the right; inner stops here, the side plate closes the hatch
    bx, by, _ = P.BAT_AT
    hx, hy = P.BAT[1] / 2 + P.FIT, P.BAT[0] / 2 + P.FIT
    for y in (by - 13, by + 13):
        out += box(bx - hx - WT, bx - hx, y - 1.5, y + 1.5, zf, 11.0)
    out += box(bx - 6, bx - 3, by - hy - WT, by - hy, zf, 9.0)
    # boards on edge: receiver against the left wall, weapon ESC between the motors
    out += _edge_board(P.RX_AT, P.RX, zf) + _edge_board(P.ESC_AT, P.ESC, zf)
    for dy in (-7, 7):
        out += box(-P.TUB_HALF_W, P.RX_AT[0] - P.RX[2] / 2 - P.FIT, P.RX_AT[1] + dy - 1.5, P.RX_AT[1] + dy + 1.5, zf, 11.0)
    return out



def _round_floor(cavity):
    """Inside corner between the floor and every wall."""
    rim = [e for e in cavity.edges() if all(abs(v.Z - P.Z_FLOOR) < 1e-4 for v in e.vertices())]
    return cavity.fillet(P.CORNER_R - 0.1, rim)


def _under_lid_columns():
    """The lid screw columns start above the floor, on 45 degree undersides that lean on the wall behind them."""
    c, out = 2 * P.LID_BOSS, bd.Part()
    for x, y in P.LID_SCREWS:
        front = y > P.WHEEL_Y
        y_wall, y_free = (P.WELL_Y, y - P.LID_BOSS) if front else (P.Y_REAR + P.WALL, y + P.LID_BOSS)
        pts = [(y_wall, P.Z_FLOOR + 1.2), (y_wall, COL_Z), (y_free, COL_Z + c), (y_free, P.Z_FLOOR + 1.2)]
        out += yz(pts, x - P.LID_BOSS, x + P.LID_BOSS)
    return out


def build_lid():
    """Flat lid: slides under the facet lip in front, four screws behind."""
    lip = P.Y_CREST - P.WALL - P.LID_GAP
    sk = rect(-P.TUB_HALF_W, P.TUB_HALF_W, P.WELL_Y, lip) + rect(-P.WELL_X, P.WELL_X, P.Y_REAR, P.WELL_Y + 1)
    f = 2 * P.FIT
    sk -= rect(-P.SLOT_HALF, P.SLOT_HALF, P.SLOT_REAR_TOP, 5)
    sk -= rect(P.TOWER_X0 - f, 0, P.AXLE_Y - P.TOWER_R - f, 5)
    sk -= rect(0, P.BEARING_X0 + P.BEARING_W + 1.0 + f, P.AXLE_Y - P.POST_HALF_Y - f, 5)
    x, y, _ = P.SWITCH_AT
    lid = bd.extrude(bd.Plane.XY.offset(P.Z_LID) * sk, P.LID_T)
    b = P.LID_T - 0.1              # front edge bevelled to clear the round corner of its seat
    lid -= yz([(lip + 1, P.Z_LID - 1), (lip - b, P.Z_LID - 0.001), (lip + 0.001, P.Z_LID + b), (lip + 1, P.Z_LID + b)], -BIG, BIG)
    # switch: body through the lid, ears let in flush on two bosses
    z_ear = P.SWITCH_AT[2] + 1.75
    for dy in (-P.SWITCH_EAR, P.SWITCH_EAR):
        lid += box(x - 2.4, x + 2.4, y + dy - 2.0, y + dy + 2.6 * (1 if dy > 0 else 0.77), z_ear - 7.5, P.Z_LID + 0.1)
    lid -= box(x - 3.1, x + 3.1, y - 5.45, y + 5.45, 0, BIG)
    lid -= box(x - 3.1, x + 3.1, y - 10.2, y + 10.2, z_ear, BIG)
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

