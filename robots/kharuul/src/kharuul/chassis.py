"""Printed tray (motor saddles, pockets, nose ribs) and the lid that clamps motors, battery and receiver."""

import build123d as bd

from . import fasteners as F, params as P
from .geo import both, bx, cyl_x, cyl_z, solid
from .shell import under

AXLES = (-P.AXLE_Y, P.AXLE_Y)


def _frame(size, y):
    """Low rails round a box lying on the floor; the corners stay open for wires."""
    hx, hy = size[0] / 2 + P.SLIP, size[1] / 2 + P.SLIP
    z1 = P.FLOOR_Z + P.RAIL_H
    side = both(bx(hx, hx + P.RAIL_T, y - hy / 2, y + hy / 2, P.FLOOR_Z, z1))
    ends = [bx(-hx / 2, hx / 2, y + s * hy, y + s * (hy + P.RAIL_T), P.FLOOR_Z, z1) for s in (-1, 1)]
    return side + ends


def _motor_pocket(y):
    z = P.WHEEL_R
    hy, hz = P.MOT_W / 2 + P.GAP, P.MOT_H / 2 + P.SLIP
    top = P.LID_TOP + P.EPS
    pocket = bx(0, P.IN_X, y - hy, y + hy, z - hz, top)
    shaft = cyl_x(P.SLOT_HW, P.IN_X - P.EPS, P.TRAY_HX + P.EPS, y, z)
    slot = bx(P.IN_X - P.EPS, P.TRAY_HX + P.EPS, y - P.SLOT_HW, y + P.SLOT_HW, z, top)
    return [pocket, shaft, slot]


def _column(x, y, top):
    """Screw column grown out of the side wall."""
    s = 1 if x > 0 else -1
    h = P.COL / 2
    return bx(x - s * h, s * (P.TRAY_HX - P.EPS), y - h, y + h, P.FLOOR_Z, top)


def _nose():
    """Floor, rim and ribs in front of the tray; tops trimmed to the underside of shell and lip."""
    y0, y1 = P.TRAY_HY, P.slope(P.NOSE_TIP_S)[0]
    z0, z1, w = P.FLOOR_Z0, P.NOSE_TOP, P.WALL
    neck = bx(-P.TRAY_HX, P.TRAY_HX, y0 - w, P.NOSE_Y0 + w, z0, z1)
    box = neck + bx(-P.NOSE_HX, P.NOSE_HX, P.NOSE_Y0, y1, z0, z1)
    box = bd.fillet(box.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1], P.CORNER_R)
    room = bx(-P.IN_X, P.IN_X, y0, P.NOSE_Y0 + 2 * w, P.FLOOR_Z, z1 + P.EPS)
    room += bx(w - P.NOSE_HX, P.NOSE_HX - w, P.NOSE_Y0 + w, y1 - w, P.FLOOR_Z, z1 + P.EPS)
    nose = box - bd.fillet(room.edges().filter_by(bd.Axis.Z), P.SOFT_R)
    ribs = []
    for x in P.NOSE_RIB_X:
        rib = bx(x - P.NOSE_RIB_T / 2, x + P.NOSE_RIB_T / 2, y0 - w, y1 - w / 2, z0, z1)
        ribs += both(rib) if x else [rib]
    for s in F.screws():
        if s.id.startswith("f_plate"):
            ribs.append(_nose_boss(s))
    return (nose + ribs) & under()


def _nose_boss(s):
    """Upright post under a plate screw, tied to the nearest side wall."""
    x, y, _ = s.insert_centre()
    h, side = P.NOSE_BOSS / 2, 1 if x > 0 else -1
    return bx(x - side * h, side * (P.NOSE_HX - P.WALL / 2), y - h, y + h, P.FLOOR_Z, P.NOSE_TOP)


def build_tray():
    outer = bx(-P.TRAY_HX, P.TRAY_HX, -P.TRAY_HY, P.TRAY_HY, P.FLOOR_Z0, P.LID_Z0)
    outer = bd.fillet(outer.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0], P.CORNER_R)
    inside = bx(-P.IN_X, P.IN_X, -P.IN_Y, P.IN_Y, P.FLOOR_Z, P.LID_TOP)
    t = outer - bd.fillet(inside.edges().filter_by(bd.Axis.Z), P.SOFT_R)
    t += _nose()
    add = []
    for y in AXLES:
        for x, w in zip(P.CRADLE_X, P.CRADLE_T):
            add += both(bx(x, x + w, y - P.CRADLE_HY, y + P.CRADLE_HY, P.FLOOR_Z, P.WHEEL_R))
    add += [_column(x, y, P.LID_Z0) for x, y in P.LID_SCREWS]
    add += _frame(P.BAT, P.BAT_Y) + _frame(P.ESC, P.ESC_Y)
    for x, y in P.TOP_SCREWS:
        add += [_column(x, y, P.LID_Z0), cyl_z(P.POST_R, x, y, P.FLOOR_Z, P.TOP - P.SHELL_T)]
    ear = P.SW_BOSS_L - P.TRAY_HY
    for s in (-1, 1):
        x = s * P.SW_EAR_X
        add.append(bx(x - P.SW_BOSS_R, x + P.SW_BOSS_R, -P.IN_Y, ear, P.FLOOR_Z, P.SW_Z + P.SW_BOSS_R))
    t += add
    for y in AXLES:
        for c in _motor_pocket(y):
            t -= both(c)
    hx, hz = P.SW_BODY[0] / 2 + P.SW_GAP[0], P.SW_BODY[1] / 2 + P.SW_GAP[1]
    t -= bx(-hx, hx, -P.TRAY_HY - P.EPS, ear + P.EPS, P.SW_Z - hz, P.SW_Z + hz)
    return solid(F.cut("tray", t))


def _motor_clamp(y):
    """Rib over one motor, a finger behind its tail and the tab that closes the shaft slot."""
    top, z = P.LID_Z0, P.WHEEL_R
    x0 = P.TAIL_X - P.STOP_T - P.SLIP
    out = bx(x0, P.CRADLE_X[1] + P.CRADLE_T[1], y - P.STOP_HY, y + P.STOP_HY, z + P.MOT_H / 2 + P.SLIP, top)
    out += bx(x0, P.TAIL_X - P.SLIP, y - P.STOP_HY, y + P.STOP_HY, z, top)
    hw = P.SLOT_HW - P.SLIP
    return out + bx(P.IN_X + P.SLIP, P.TRAY_HX, y - hw, y + hw, z + P.MOT_COLLAR_R + P.GAP, top)


def build_lid():
    p = bx(-P.TRAY_HX, P.TRAY_HX, -P.TRAY_HY, P.TRAY_HY, P.LID_Z0, P.LID_TOP)
    p = bd.fillet(p.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0], P.CORNER_R)
    add = []
    for y in AXLES:
        add += both(_motor_clamp(y))
    for size, y in ((P.BAT, P.BAT_Y), (P.ESC, P.ESC_Y)):
        z = P.FLOOR_Z + size[2] + P.SLIP
        add += both(
            bx(P.PRESS_X, P.PRESS_X + P.RAIL_T, y - P.PRESS_L / 2, y + P.PRESS_L / 2, z, P.LID_Z0)
        )
    p += add
    for x, y in P.TOP_SCREWS:  # the shell posts stand through the lid
        r = P.POST_R + P.GAP
        s = 1 if x > 0 else -1
        p -= cyl_z(r, x, y, P.LID_Z0 - P.EPS, P.LID_TOP + P.EPS)
        p -= bx(x, s * (P.TRAY_HX + P.EPS), y - r, y + r, P.LID_Z0 - P.EPS, P.LID_TOP + P.EPS)
    return solid(F.cut("lid", p))
