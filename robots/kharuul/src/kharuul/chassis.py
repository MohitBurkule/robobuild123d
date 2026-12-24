"""Printed tray (motor saddles, pockets, nose ribs) and the lid that clamps motors, battery and receiver."""

from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.shapes import box as bx, one as solid, pair as both, rod_x, rod_z

from . import fasteners as F
from . import params as P
from .shell import under

ease = partial(rounding.ease, upright=rounding.AXIS_R, passes=2, checks=(rounding.no_new_slivers,))     # neighbours change after each fillet: look again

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
    s = 1 if y > 0 else -1
    pocket = bx(P.POCKET_X, P.IN_X, y - s * hy, s * P.IN_Y, z - hz, top)
    corner = pocket.edges().filter_by(bd.Axis.Z).sort_by(lambda e: e.center().X + s * e.center().Y)[-1]
    pocket = bd.fillet(corner, P.SOFT_R)
    shaft = rod_x(P.SLOT_HW, P.IN_X - P.EPS, P.TRAY_HX + P.EPS, y, z)
    slot = bx(P.IN_X - P.EPS, P.TRAY_HX + P.EPS, y - P.SLOT_HW, y + P.SLOT_HW, z, top)
    return [pocket, shaft, slot]


def _column(x, y, top, h=P.COL / 2):
    """Screw column grown out of the side wall."""
    s = 1 if x > 0 else -1
    return bx(x - s * h, s * (P.TRAY_HX - P.EPS), y - h, y + h, P.FLOOR_Z, top)


def _nose():
    """Floor, rim and ribs in front of the tray; tops trimmed to the underside of shell and lip."""
    y0, y1, y2 = P.TRAY_HY, P.slope(P.NOSE_TIP_S)[0], P.slope(P.NOSE_SOLID_S)[0]
    z0, z1, w = P.FLOOR_Z0, P.NOSE_TOP, P.WALL
    neck = bx(-P.TRAY_HX, P.TRAY_HX, y0 - w, P.NOSE_Y0 + w, z0, z1)
    box = neck + bx(-P.NOSE_HX, P.NOSE_HX, P.NOSE_Y0, y1, z0, z1)
    box = bd.fillet(box.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1], P.CORNER_R)
    room = bx(-P.IN_X, P.IN_X, y0, P.NOSE_Y0 + 2 * w, P.FLOOR_Z, z1 + P.EPS)
    room += bx(w - P.NOSE_HX, P.NOSE_HX - w, P.NOSE_Y0 + w, y1, P.FLOOR_Z, z1 + P.EPS)
    nose = box - (bd.fillet(room.edges().filter_by(bd.Axis.Z), P.SOFT_R) - _tip())
    ribs = []
    for x in P.NOSE_RIB_X:
        rib = bx(x - P.NOSE_RIB_T / 2, x + P.NOSE_RIB_T / 2, y0 - w, y2 + w, z0, z1)
        ribs += both(rib) if x else [rib]
    for s in F.screws():
        if s.id.startswith("f_plate"):
            ribs.append(_nose_boss(s))
    return (nose + ribs) & under()


def _tip():
    """Everything in front of a plane square to the slope: the nose tip stays solid, with no feather edge."""
    s0, s1, n = -P.NOSE_SOLID_S, P.NOSE_SOLID_S, P.TOP
    prof = bd.Polyline(P.slope(s0, n), P.slope(s1, n), P.slope(s1, -n), P.slope(s0, -n), close=True)
    return bd.extrude(bd.Plane.YZ * bd.make_face(prof), P.FLAP_HX, both=True)


def _nose_boss(s):
    """Upright post under a plate screw, tied to the nearest side wall."""
    x, y, _ = s.insert_centre(P.INSERT_L)
    (h, fore, aft), side = P.NOSE_BOSS, 1 if x > 0 else -1
    return bx(x - side * h, side * (P.NOSE_HX - P.WALL / 2), y - aft, y + fore, P.FLOOR_Z, P.NOSE_TOP)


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
        add += [_column(x, y, P.LID_Z0, P.POST_FOOT), rod_z(P.POST_R, P.FLOOR_Z, P.TOP - P.SHELL_T, x, y)]
    ear = P.SW_BOSS_L - P.TRAY_HY
    for s in (-1, 1):
        add.append(bx(0, s * P.SW_BOSS_X, -P.TRAY_HY + P.EPS, ear, P.FLOOR_Z, P.SW_Z + P.SW_BOSS_HZ))
    t += add
    for y in AXLES:
        for c in _motor_pocket(y):
            t -= both(c)
    hx, hz = P.SW_BODY[0] / 2 + P.SW_GAP[0], P.SW_BODY[1] / 2 + P.SW_GAP[1]
    window = bx(-hx, hx, -P.TRAY_HY - P.EPS, ear + P.EPS, P.SW_Z - hz, P.SW_Z + hz)
    t -= bd.fillet(window.edges().filter_by(bd.Axis.Y), P.SOFT_R)
    t -= bx(-hx, hx, -P.IN_Y, ear + P.EPS, P.SW_Z, P.LID_TOP)  # no bridge over the switch body
    return solid(F.cut("tray", ease(solid(t), P.EASE, rounding.at_mid(lambda p: not _seat(p)))))


def _seat(at):
    """Edges the square motors, battery and receiver sit in stay sharp."""
    if at.Z < P.FLOOR_Z + P.RAIL_H + P.SLIP and abs(at.X) < P.ESC[0] / 2 + 2 * P.RAIL_T and abs(at.Y) < P.AXLE_Y:
        return True
    near = abs(abs(at.Y) - P.AXLE_Y) < P.CRADLE_HY and at.Z > P.WHEEL_R - P.MOT_H
    return near and abs(at.X) > P.TAIL_X - P.EPS


def _motor_stop(y):
    """Finger behind the motor tail; it stands between the terminals."""
    x1 = P.TAIL_X - P.SLIP
    return bx(x1 - P.STOP_T, x1, y - P.STOP_HY, y + P.STOP_HY, P.WHEEL_R, P.LID_Z0)


def _facing_motor(at):
    return abs(at.X) > P.TAIL_X - 2 * P.SLIP and abs(abs(at.Y) - P.AXLE_Y) < P.CRADLE_HY


def build_lid():
    p = bx(-P.TRAY_HX, P.TRAY_HX, -P.TRAY_HY, P.TRAY_HY, P.LID_Z0, P.LID_TOP)
    p = bd.fillet(p.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0], P.CORNER_R)
    add = []
    for y in AXLES:
        add += both(_motor_stop(y))
    for size, y in ((P.BAT, P.BAT_Y), (P.ESC, P.ESC_Y)):
        z = P.FLOOR_Z + size[2] + P.SLIP
        add += both(
            bx(P.PRESS_X, P.PRESS_X + P.RAIL_T, y - P.PRESS_L / 2, y + P.PRESS_L / 2, z, P.LID_Z0)
        )
    p += add
    for x, y in P.TOP_SCREWS:  # the shell posts stand through the lid
        r = P.POST_FOOT
        s = 1 if x > 0 else -1
        p -= rod_z(r, P.LID_Z0 - P.EPS, P.LID_TOP + P.EPS, x, y)
        p -= bx(x, s * (P.TRAY_HX + P.EPS), y - r, y + r, P.LID_Z0 - P.EPS, P.LID_TOP + P.EPS)
    return solid(F.cut("lid", ease(solid(p), P.EASE, rounding.at_mid(lambda p: not _facing_motor(p)))))
