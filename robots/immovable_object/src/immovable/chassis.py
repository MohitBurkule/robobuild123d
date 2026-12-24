"""Black printed tub, its lid and the switch pad."""

import build123d as bd

from robot.shapes import box as bx, one as solid, pair as both, rod_x, rod_z

from . import fasteners as F, params as P

AXLES = ((P.REAR_Y, P.REAR_R), (P.FRONT_Y, P.FRONT_R))


def _cradle(y, z):
    """Two saddles from the floor to the axle height; the motor drops in from above."""
    ribs = [bx(x, x + t, y - P.CRADLE_HY, y + P.CRADLE_HY, P.FLOOR_Z, z) for x, t in zip(P.CRADLE_X, P.CRADLE_T)]
    return ribs


def _motor_pocket(y, z):
    hy, hz = P.MOT_W / 2 + P.GAP, P.MOT_H / 2 + P.SLIP
    pocket = bx(0, P.IN_X, y - hy, y + hy, z - hz, P.LID_TOP)
    shaft = rod_x(P.SLOT_HW, P.IN_X - P.EPS, P.BODY_HX + P.EPS, y, z)
    slot = bx(P.IN_X - P.EPS, P.BODY_HX + P.EPS, y - P.SLOT_HW, y + P.SLOT_HW, z, P.LID_TOP)
    return [pocket, shaft, slot]


def _rails(size, y, hx_open):
    """Low rails round a box lying on the floor at x = 0; the corners stay open for wires."""
    hx, hy = size[0] / 2 + P.SLIP, size[1] / 2 + P.SLIP
    z1 = P.FLOOR_Z + P.RAIL_H
    side = both(bx(hx, hx + P.RAIL_T, y - hy + P.RAIL_T, y + hy - P.RAIL_T, P.FLOOR_Z, z1))
    ends = [bx(-hx_open, hx_open, y + s * hy, y + s * (hy + P.RAIL_T), P.FLOOR_Z, z1) for s in (-1, 1)]
    return side + ends


def build_tub():
    x, y0, y1 = P.BODY_HX, P.BODY_Y0, P.BODY_Y1
    box = bx(-x, x, y0, y1, P.BODY_Z0, P.BODY_Z1)
    box = bd.fillet(box.edges().filter_by(bd.Axis.Z), P.CORNER_R)
    inside = bx(-P.IN_X, P.IN_X, y0 + P.WALL, y1 - P.WALL, P.FLOOR_Z, P.LID_TOP)
    inside = bd.fillet(inside.edges().filter_by(bd.Axis.Z), P.SOFT_R)
    t = box - inside
    add = []
    for y, z in AXLES:
        for rib in _cradle(y, z):
            add += both(rib)
    for sx, sy in P.LID_SCREWS:
        cx, cy = (1 if sx > 0 else -1), (1 if sy > 0 else -1)
        h = P.COL / 2
        add.append(
            bx(
                sx - cx * h,
                cx * P.BODY_HX - cx * P.SLIP * 5,
                sy - cy * h,
                (y1 if cy > 0 else y0) - cy * P.SLIP * 5,
                P.FLOOR_Z,
                P.BODY_Z1,
            )
        )
    add += _rails(P.BAT, P.BAT_Y, P.BAT[0] / 4)
    hy = P.ESC[1] / 2 + P.SLIP
    add += both(bx(P.ESC_BAR_X, P.ESC_BAR_X + P.RAIL_T, P.ESC_Y - hy, P.ESC_Y + hy, P.FLOOR_Z, P.ESC_Z))
    for s in (-1, 1):  # end stops for the board
        add += both(
            bx(
                P.ESC_BAR_X - P.RAIL_T,
                P.ESC_BAR_X + 2 * P.RAIL_T,
                P.ESC_Y + s * hy,
                P.ESC_Y + s * (hy + P.RAIL_T),
                P.FLOOR_Z,
                P.ESC_Z + P.ESC[2],
            )
        )
    lo, hi = P.PL_SCREW_Z[0] - P.PL_BOSS_HX, P.BODY_Z1
    add.append(bx(-P.PL_BOSS_HX, P.PL_BOSS_HX, P.TUB_BOSS_Y0, y1 - P.WALL, lo, hi))
    add += both(
        bx(
            P.TONGUE_X - P.TONGUE_HX,
            P.TONGUE_X + P.TONGUE_HX,
            y1 - P.WALL,
            y1 + P.TONGUE_L,
            P.BODY_Z0,
            P.BODY_Z0 + P.TONGUE_T,
        )
    )
    t += add
    for y, z in AXLES:
        for c in _motor_pocket(y, z):
            t -= both(c)
    return solid(F.cut("tub", t))


def _motor_clamp(y, z):
    """Lid rib over one motor with a finger behind its tail, and the tab that closes the shaft slot."""
    top = P.BODY_Z1
    over = bx(
        P.TAIL_X - P.STOP_T - P.SLIP,
        P.CRADLE_X[1] + P.CRADLE_T[1],
        y - P.STOP_HY,
        y + P.STOP_HY,
        z + P.MOT_H / 2 + P.SLIP,
        top,
    )
    finger = bx(P.TAIL_X - P.STOP_T - P.SLIP, P.TAIL_X - P.SLIP, y - P.STOP_HY, y + P.STOP_HY, z, top)
    hw = P.SLOT_HW - P.SLIP
    tab = bx(P.IN_X + P.SLIP, P.BODY_HX - P.SLIP, y - hw, y + hw, z + P.MOT_COLLAR_R + P.GAP, top)
    return over + finger + tab


def build_lid():
    plate = bx(-P.LID_HX, P.LID_HX, P.BODY_Y0, P.LID_Y1, P.BODY_Z1, P.LID_TOP)
    plate = bd.fillet(plate.edges().filter_by(bd.Axis.Z), P.CORNER_R)
    add = []
    for y, z in AXLES:
        add += both(_motor_clamp(y, z))
    bat_top = P.FLOOR_Z + P.BAT[2] + P.SLIP
    hx = P.BAT[0] / 4
    add += both(bx(hx, hx + P.RAIL_T, P.BAT_Y - hx, P.BAT_Y + hx, bat_top, P.BODY_Z1))
    sx, sy = P.SW_XY
    tip = P.SW_Z + P.SW_FLANGE_Z + P.SW_FLANGE_T - P.SW_SCREW_L
    add += both(rod_z(P.SW_BOSS_R, tip, P.BODY_Z1, sx + P.SW_EAR_X, sy))
    lid = plate + add - _switch_window(P.FLOOR_Z, P.LID_TOP + P.EPS)
    return solid(F.cut("lid", lid))


def _switch_window(z0, z1):
    hx, hy = P.SW_BODY[0] / 2 + P.SW_GAP[0], P.SW_BODY[1] / 2 + P.SW_GAP[1]
    x, y = P.SW_XY
    w = bx(x - hx, x + hx, y - hy, y + hy, z0, z1)
    return bd.fillet(w.edges().filter_by(bd.Axis.Z), P.SW_CORNER_R)


def build_pad():
    x, y = P.SW_XY
    top = P.LID_TOP + P.PAD[2]
    pad = bx(x - P.PAD[0] / 2, x + P.PAD[0] / 2, y - P.PAD[1] / 2, y + P.PAD[1] / 2, P.LID_TOP, top)
    pad = bd.fillet(pad.edges().filter_by(bd.Axis.Z), P.CORNER_R)
    return solid(F.cut("switch_pad", pad - _switch_window(P.LID_TOP - P.EPS, top + P.EPS)))
