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
OPEN_R = 1.2
PIN_R = 1.25                       # hole for the 2.4 mm pit pin


def _slot(extra=0.0, z0=P.Z_FLOOR):
    """Air for the disc between the bays; `extra` grows it by a wall."""
    top = P.Z_TOP + 2
    zt = -29.2 - P.SLOT_REAR_TOP
    e = extra * S2
    pts = [(BIG, z0), (P.slot_rear_y(z0) - e, z0), (P.SLOT_REAR_TOP - extra, zt - e + extra), (P.SLOT_REAR_TOP - extra, top), (BIG, top)]
    w = P.SLOT_HALF + extra
    return yz(pts, -w, w)


def _round_slot(slot):
    """Round the slot's floor corners, and the bend up its slanted rear wall."""
    y0 = P.slot_rear_y(P.Z_FLOOR)
    bend = [e for e in slot.edges().filter_by(bd.Axis.X) if abs(e.center().Y - y0) < 0.01 and abs(e.center().Z - P.Z_FLOOR) < 0.01]
    slot = slot.fillet(4.0, bend)
    low = [e for e in slot.edges() if abs(abs(e.center().X) - P.SLOT_HALF) < 0.01 and P.SLOT_REAR_TOP + 0.5 < e.center().Y < BIG - 1 and e.center().Z < P.Z_TOP]
    return slot.fillet(SEAT_R, low)


def _bay_plan(sign):
    """Plan of one side's bay with the lid screw columns left standing."""
    xi, xo, xw = P.SLOT_HALF + P.WALL, P.TUB_HALF_W - P.WALL, P.WELL_X - P.WELL_WALL
    yr = P.Y_REAR + P.WALL
    sk = rect(xi, xo, P.WELL_Y + P.WALL, 0.25 - P.WALL) + rect(xi, xw, yr, P.WELL_Y + 5)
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


def _inner_space():
    pts = _inner_profile()
    face = bd.make_face(bd.Polyline(*pts, close=True))
    top = [v for v in face.vertices() if abs(v.X - pts[1][0]) < 1e-6 and abs(v.Y - pts[1][1]) < 1e-6]
    return yz_sketch(bd.fillet(top, SEAT_R), -BIG, BIG)


def build_tub():
    lip = P.Y_CREST - P.WALL
    side = [(0, P.Z_BOT), (0, P.Z_KNEE), (P.Y_CREST, P.Z_TOP), (lip, P.Z_TOP), (lip, P.Z_LID), (P.Y_REAR, P.Z_LID), (P.Y_REAR, P.Z_BOT)]
    seat = bd.make_face(bd.Polyline(*side, close=True))   # the lid's seat under the facet lip has a round corner
    corner = [v for v in seat.vertices() if abs(v.X - lip) < 1e-6 and abs(v.Y - P.Z_LID) < 1e-6]
    tub = yz_sketch(bd.fillet(corner, SEAT_R), -P.TUB_HALF_W, P.TUB_HALF_W)
    for s in (-1, 1):
        tub -= box(s * P.WELL_X, s * BIG, P.WELL_Y, -BIG * 2, 0, BIG)
    # bays: left, right and the rear one behind the slanted slot wall
    inner = _inner_space()
    cav = bd.Part()
    for s in (-1, 1):
        cav += bd.extrude(bd.Plane.XY.offset(P.Z_FLOOR) * _bay_plan(s), 30)
    xi = P.SLOT_HALF + P.WALL + P.CORNER_R
    cav += box(-xi, xi, P.Y_REAR + P.WALL, P.slot_rear_y(P.Z_FLOOR, P.WALL), P.Z_FLOOR, 30) - _slot(P.WALL, z0=P.Z_FLOOR - 3)
    tub -= _round_floor(_round_roof(_low_plate_block(cav & inner)))
    tub -= _under_lid_columns()
    tub += _supports() & yz(side, -P.TUB_HALF_W, P.TUB_HALF_W)
    tub -= _round_slot(_slot())
    # lighter side wall where the side plate covers it anyway
    for y0, y1, s in ((-28.0, -20.0, -1),):
        tub -= box(s * (P.TUB_HALF_W - P.WALL - 0.1), s * BIG, y0, y1, 4.5, 13.0)
    # battery hatch: with the right side plate off the pack slides out sideways
    _, by, bz = P.BAT_AT
    hy, hz = P.BAT[0] / 2 + P.FIT, P.BAT[2] / 2 + P.FIT
    tub -= box(P.TUB_HALF_W - P.WALL - SEAT_R, BIG, P.WELL_Y + P.WALL, by + hy, P.Z_FLOOR, bz + hz)
    # weapon uprights drop in from above, through the facet on the left
    f = 2 * P.FIT + 0.1
    ty0 = P.AXLE_Y - P.TOWER_R - f
    tub -= _opening(P.TOWER_X0 - f, P.TOWER_X1 + f, ty0, 5, P.TOWER_WAIST_Z - f)
    z0 = P.TOWER_WAIST_Z - f      # where the opening runs out of the sloped facet its front end is upright, not a feather edge
    y1 = P.Y_CREST * (z0 - P.Z_KNEE) / (P.Z_TOP - P.Z_KNEE)
    step = box(P.TOWER_X0 - f, -P.SLOT_HALF - P.WALL, y1 - 3 * P.SKIN, y1, z0 - 3 * P.SKIN, z0 + OPEN_R + 0.2)
    tub -= step.fillet(OPEN_R, step.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1])
    tub -= _opening(P.TOWER_X1 - 2, -P.SLOT_HALF + 1.5, ty0, 5, P.TOWER_WAIST_Z - f)
    tub -= _opening(P.SLOT_HALF - 1.5, P.BEARING_X0 + P.BEARING_W + 1.0 + f, P.AXLE_Y - P.POST_HALF_Y - f, P.AXLE_Y + P.POST_HALF_Y + 3.2, P.TOWER_WAIST_Z)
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
    return b.fillet(OPEN_R, [e for e in b.edges() if all(abs(v.Z - z0) < 1e-6 for v in e.vertices()) and abs(e.tangent_at(0.5).Y) > 0.9])


def _pad(x0, x1, y0, y1):
    """Floor pad with 40 degree flanks: no notch where it meets the floor."""
    h = P.Z_PAD - P.Z_FLOOR + 0.4
    grow = h / math.tan(math.radians(40))
    low, top = bd.Plane.XY.offset(P.Z_PAD - h), bd.Plane.XY.offset(P.Z_PAD)
    return bd.loft([low * rect(x0 - grow, x1 + grow, y0 - grow, y1 + grow), top * rect(x0, x1, y0, y1)])


def _flare(sketch, z0, z1):
    """Extrusion that widens upwards by 40 degrees, for a soft foot under the lid."""
    return bd.extrude(bd.Plane.XY.offset(z0) * sketch, z1 - z0, taper=-40)


def _supports():
    """Everything that stands on the floor inside: screw bosses, ribs round the parts."""
    zf, out = P.Z_FLOOR - 0.5, bd.Part()
    # wedge screw bosses behind the front wall, side plate bosses behind the side walls
    for s in (-1, 1):
        for x, z in P.WEDGE_SCREWS:
            out += cyl(P.BOSS_R, (s * x, 0, z), (s * x, -5.2, z))
        for y, z in P.PLATE_SCREWS[s]:
            x0, x1 = s * P.TUB_HALF_W, s * (P.TUB_HALF_W - 7.2)
            if z > P.WHEEL_R:      # hangs from the top edge of the wall; the rear one grows out of the wheel well too
                y0 = P.WELL_Y if y < P.LID_SCREWS[0][1] + 7 else y - P.BOSS_R
                z0 = P.BAT_AT[2] + P.BAT[2] / 2 + P.FIT   # right down to the battery hatch
                out += box(x0, x1, y0, y + P.BOSS_R, z0, P.Z_LID)
            else:
                continue           # stands on the floor, see _low_plate_block
    # floor pads under the uprights: their countersunk screws need more than the bare floor
    c = 0.3
    for x0, dys in ((P.TOWER_X0, P.TOWER_FOOT_DY), (P.POST_X0, P.POST_FOOT_DY)):
        inner = P.SLOT_HALF - 1 if x0 > 0 else x0 - c     # the post's pad runs into the slot wall
        out += _pad(inner, x0 + P.FOOT + c, P.AXLE_Y + dys[0] - 3 - c, P.AXLE_Y + dys[1] + 4.5 + c)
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



def _low_plate_block(cavity):
    """Leave the block for the low front screw of the left side plate standing, with round corners at the wall."""
    y, z = P.PLATE_SCREWS[-1][0]
    wall = -(P.TUB_HALF_W - P.WALL)
    cavity -= box(-BIG, -(P.TUB_HALF_W - 7.2), y - P.BOSS_R, y + P.BOSS_R, 0, z + P.BOSS_R)
    up = [e for e in cavity.edges().filter_by(bd.Axis.Z) if abs(e.center().X - wall) < 0.01 and abs(abs(e.center().Y - y) - P.BOSS_R) < 0.01 and e.center().Z < z + P.BOSS_R]
    return cavity.fillet(P.CORNER_R, up)


def _round_roof(cavity):
    """Inside corner between the slot walls and the underside of the facet skin."""
    wall = P.SLOT_HALF + P.WALL
    rim = [e for e in cavity.edges() if all(abs(abs(v.X) - wall) < 1e-4 for v in e.vertices()) and min(abs(e.tangent_at(0.5).Y), abs(e.tangent_at(0.5).Z)) > 0.1
           and e.center().Y > P.Y_CREST - P.WALL and e.center().Z > P.Z_KNEE - 3]
    return cavity.fillet(OPEN_R, rim)


def _round_floor(cavity):
    """Inside corner between the floor and every wall."""
    rim = [e for e in cavity.edges() if all(abs(v.Z - P.Z_FLOOR) < 1e-4 for v in e.vertices())]
    return cavity.fillet(SEAT_R, rim)


def _under_lid_columns():
    """The lid screw columns start above the floor, on 45 degree undersides that lean on the wall behind them."""
    c, out = 2 * P.LID_BOSS, bd.Part()
    for x, y in P.LID_SCREWS:
        front = y > P.WHEEL_Y
        y_wall, y_free = (P.WELL_Y, y - P.LID_BOSS) if front else (P.Y_REAR + P.WALL, y + P.LID_BOSS)
        pts = [(y_wall, P.Z_FLOOR + 1.2), (y_wall, COL_Z), (y_free, COL_Z + c), (y_free, P.Z_FLOOR + 1.2)]
        side = P.LID_BOSS + P.CORNER_R + 0.1     # takes the column's coves along, up to the wheel well wall
        x0, x1 = abs(x) - side, abs(x) + (P.LID_BOSS if front else side)
        if front:
            pts[2:] = [(y_free, COL_Z + c), (y_free - P.CORNER_R - 0.1, COL_Z + c), (y_free - P.CORNER_R - 0.1, P.Z_FLOOR + 1.2)]
        out += yz(pts, *sorted(math.copysign(v, x) for v in (x0, x1)))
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
    low = [e for e in lid.edges().filter_by(bd.Axis.X) if abs(e.center().Y - lip) < 1e-6 and abs(e.center().Z - P.Z_LID) < 1e-6]
    lid = lid.chamfer(0.25, None, low)
    # switch: body through the lid, ears let in flush on two bosses
    z_ear = P.SWITCH_AT[2] + 1.75
    lid += _flare(rounded(rect(x - 5.0, x + 5.0, y - P.SWITCH_EAR - 4.2, y + P.SWITCH_EAR + 4.2), P.CORNER_R), z_ear - 1.2, P.Z_LID + 0.1)
    for s in (-1, 1):
        yb = y + s * P.SWITCH_EAR
        lid += cyl(P.BOSS_R, (x, yb, z_ear - 6.6), (x, yb, P.Z_LID)) + _flare(circ(x, yb, P.BOSS_R), z_ear - 2.2, z_ear - 1.1)
    hole = box(x - 3.6, x + 3.6, y - 5.8, y + 5.8, 0, BIG)
    lid -= hole.fillet(P.CORNER_R, hole.edges().filter_by(bd.Axis.Z))
    g = 1.55                # room round the ears for a round corner in the recess
    ears = box(x - 2.9 - g, x + 2.9 + g, y - 10 - g, y + 10 + g, z_ear, BIG)
    ears = ears.fillet(1.9, ears.edges().filter_by(bd.Axis.Z))
    lid -= ears.fillet(1.4, [e for e in ears.edges() if all(abs(v.Z - z_ear) < 1e-6 for v in e.vertices())])
    z = P.Z_LID + 0.3

    def rib(x0, x1, y0, y1, z0):
        return box(x0, x1, y0, y1, z0, z)

    # hold-downs on the motors, the pack and the two boards
    for s in (-1, 1):
        lid += rib(s * (P.MOTOR_X - 3), s * (P.MOTOR_X - 1.6), P.WHEEL_Y - 4, P.WHEEL_Y + 4, P.WHEEL_R + P.MOTOR_HALF_Z + 0.1)
        lid += rib(s * (P.MOTOR_X + 5), s * (P.MOTOR_X + 6.4), P.WHEEL_Y - 4, P.WHEEL_Y + 4, P.WHEEL_R + P.MOTOR_HALF_Z + 0.1)
    bx, by, bz = P.BAT_AT
    for dy in (-9.5, 3.5):
        lid += rib(bx - 4, bx + 4, by + dy, by + dy + 1.4, bz + P.BAT[2] / 2 + 0.1)
    for (x, y, zc), h, dys in ((P.RX_AT, P.RX[1] / 2, (-7.0, 4.0)), (P.ESC_AT, P.ESC[1] / 2, (10.0,))):   # the switch sits over the ESC
        for dy in dys:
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

