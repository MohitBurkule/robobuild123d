"""Purple printed tub and its dark lid."""

import build123d as bd

from robot.shapes import box as bx, one as solid, pair as both, rod_x, rod_z, yz_face

from . import fasteners as F, params as P
from .front import key


def _rim(outer, lid_edge, inward):
    """End wall thickened to the lid edge at the top, with a 45 deg underside so it prints unsupported."""
    face = outer + inward * P.WALL
    ledge = lid_edge + inward * P.RIM_LEDGE
    drop = abs(ledge - face)
    z = P.SEAT_Z - 1.2
    pts = [(face - inward * 0.5, z - drop), (face, z - drop), (ledge, z), (ledge, P.SEAT_Z), (lid_edge, P.SEAT_Z)]
    pts += [(lid_edge, P.TOP), (face - inward * 0.5, P.TOP)]
    return bd.extrude(yz_face(bd.Polyline(*pts, close=True)), P.BODY_HX - 0.5, both=True)


def _motor_cuts(y):
    z = P.WHEEL_R
    hy, hz = P.MOT_W / 2 + P.GAP, P.MOT_H / 2 + P.SLIP
    pocket = bx(P.TAIL_X - P.MOT_TERM, P.MOT_X + P.MOT_FACE + P.SLIP, y - hy, y + hy, z - hz, P.TOP + P.EPS)
    shaft = rod_x(P.SLOT_HW, P.IN_X, P.BODY_HX + P.EPS, y, z)
    slot = bx(P.IN_X, P.BODY_HX + P.EPS, y - P.SLOT_HW, y + P.SLOT_HW, z, P.TOP + P.EPS)
    return [pocket, shaft, slot]


def _rails(cx, cy, size):
    """Low walls round a box on the floor, open at the corners for wires."""
    hx, hy = size[0] / 2 + P.SLIP, size[1] / 2 + P.SLIP
    z1 = P.FLOOR_Z + P.RAIL_H
    out = [bx(cx + s * hx, cx + s * (hx + P.RAIL_T), cy - hy / 2, cy + hy / 2, P.FLOOR_Z, z1) for s in (-1, 1)]
    out += [bx(cx - hx / 2, cx + hx / 2, cy + s * hy, cy + s * (hy + P.RAIL_T), P.FLOOR_Z, z1) for s in (-1, 1)]
    return out


def _plug_well():
    """Box under the lid window: springy walls grip the plug pair, end blocks stop it and hide its leads."""
    x, y = P.LINK_X, P.LINK_Y
    hx, hy = P.LINK[0] / 2, P.LINK[1] / 2
    bottom = P.LINK_TOP - P.LINK[2]
    (x0, x1), (y0, y1) = P.WIN_X, P.WIN_Y
    t, top = P.CLIP_T, P.SEAT_Z - P.GAP
    walls = [bx(x0 - t, x0, y0 - t, y1 + t, P.FLOOR_Z, top), bx(x1, x1 + t, y0 - t, y1 + t, P.FLOOR_Z, top)]
    out = []
    for s, end in ((-1, y0 - t), (1, y1 + t)):
        stop = y + s * (hy + P.SLIP)
        block = bx(x0 - t, x1 + t, stop, end, P.FLOOR_Z, top - P.WELL_DROP)
        lead = bx(x - P.LEAD_HW, x + P.LEAD_HW, stop - s, end + s, bottom, P.LINK_TOP - P.WELL_DROP - t)
        out.append(block - lead)
        c = y + s * (hy - P.CLIP_L / 2 - t)
        out.append(bx(x - hx - t, x + hx + t, c - P.CLIP_L / 2, c + P.CLIP_L / 2, P.FLOOR_Z, bottom))
        grip = bottom + P.LINK[2] * P.CLIP_FRAC
        out += [bx(x + k * hx, x + k * (hx + t), c - P.CLIP_L / 2, c + P.CLIP_L / 2, P.FLOOR_Z, grip) for k in (-1, 1)]
    return walls + out


def build_tub():
    x, y0, y1 = P.BODY_HX, P.BODY_Y0, P.BODY_Y1
    box = bx(-x, x, y0, y1, P.BODY_Z0, P.TOP)
    box = bd.fillet(box.edges().filter_by(bd.Axis.Z), P.CORNER_R)
    inside = bx(-P.IN_X, P.IN_X, y0 + P.WALL, y1 - P.WALL, P.FLOOR_Z, P.TOP + P.EPS)
    inside = bd.fillet(inside.edges().filter_by(bd.Axis.Z), P.SOFT_R)
    t = box - inside
    add = [_rim(y0, P.LID_Y0, 1), _rim(y1, P.LID_Y1, -1)]
    for y in P.AXLES.values():
        for cx in P.CRADLE_X:
            add += both(bx(cx, cx + P.CRADLE_T, y - P.CRADLE_HY, y + P.CRADLE_HY, P.FLOOR_Z, P.WHEEL_R))
    h = P.COL / 2
    for sx, sy in P.LID_SCREWS:
        if sx:
            side = 1 if sx > 0 else -1
            add.append(bx(sx - side * h, side * (P.IN_X + 0.5), sy - h, sy + h, P.FLOOR_Z, P.SEAT_Z))
        else:
            add.append(bx(sx - h, sx + h, y0 + P.WALL / 2, sy + h, P.FLOOR_Z, P.SEAT_Z))
    add += _rails(P.BAT_X, P.BAT_Y, P.BAT) + _rails(P.ESC_X, P.ESC_Y, P.ESC) + _plug_well()
    for sx in P.MOD_SCREWS:
        r = P.MOD_BOSS_HX
        back = y1 - P.MOD_BOSS_L
        add.append(bx(sx - r, sx + r, back, y1 - P.WALL / 2, P.FLOOR_Z, P.MOD_SZ + r))
    k = 2 * P.RAIL_T
    pads = bx(P.KEY_X - P.KEY_HX - k, P.IN_X + 0.5, y1 - P.WALL - 1.2, y1 - P.WALL / 2, P.FLOOR_Z, P.KEY_Z + P.KEY_HZ + k)
    t += add + both(pads)
    t -= bx(-x - P.EPS, x + P.EPS, P.LID_Y0, P.LID_Y1, P.SEAT_Z, P.TOP + P.EPS)
    for y in P.AXLES.values():
        for c in _motor_cuts(y):
            t -= both(c)
    t -= both(key(P.SLIP))
    return solid(F.cut("tub", t))


def _motor_clamp(y):
    """Lid finger behind one motor's tail, and the tab that closes its shaft slot."""
    z, top = P.WHEEL_R, P.SEAT_Z + P.LID_T / 2
    x1 = P.TAIL_X - P.SLIP
    finger = bx(x1 - P.STOP_T, x1, y - P.STOP_HY, y + P.STOP_HY, z - P.MOT_H / 4, top)
    hw = P.SLOT_HW - P.SLIP
    tab = bx(P.BODY_HX - P.LIP_T + P.SLIP, P.BODY_HX, y - hw, y + hw, z + P.MOT_COLLAR_R + P.GAP, top)
    return [finger, tab]


def _press(cx, cy, size, y_len):
    """Two lid ribs that hold a box down on the floor."""
    z = P.FLOOR_Z + size[2] + P.SLIP
    x_off = size[0] / 4
    return [
        bx(
            cx + s * x_off - P.RAIL_T / 2,
            cx + s * x_off + P.RAIL_T / 2,
            cy - y_len / 2,
            cy + y_len / 2,
            z,
            P.SEAT_Z + P.LID_T / 2,
        )
        for s in (-1, 1)
    ]


def build_lid():
    x = P.BODY_HX
    lid = bx(-x, x, P.LID_Y0 + P.SLIP, P.LID_Y1 - P.SLIP, P.SEAT_Z, P.TOP)
    add = []
    for y in P.AXLES.values():
        for c in _motor_clamp(y):
            add += both(c)
    add += _press(P.BAT_X, P.BAT_Y, P.BAT, P.BAT_RIB_L) + _press(P.ESC_X, P.ESC_Y, P.ESC, P.ESC_RIB_L)
    lid += add
    win = bx(*P.WIN_X, *P.WIN_Y, P.FLOOR_Z, P.TOP + P.EPS)
    lid -= bd.fillet(win.edges().filter_by(bd.Axis.Z), P.CORNER_R)
    for sx, sy in P.SPARE_HOLES:
        lid -= rod_z(P.SPARE_D / 2, P.SEAT_Z - P.EPS, P.TOP + P.EPS, sx, sy)
    return solid(F.cut("lid", lid))


def build_tape():
    """Clear tape torn into a U round the rear screw."""
    (x0, x1), (y0, y1), w = P.TAPE_X, P.TAPE_Y, P.TAPE_W
    z = P.TOP, P.TOP + P.TAPE_T
    legs = bx(x0, x0 - w, y0, y1, *z) + bx(x1, x1 + w, y0, y1 + w, *z) + bx(x0, x1, y0, y0 + w, *z)
    inner = legs.edges().filter_by(bd.Axis.Z).filter_by(lambda e: e.center().Y == y0 + w)
    return solid(bd.fillet(inner, P.TAPE_R))
