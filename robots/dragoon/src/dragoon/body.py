"""Blue printed body: tub (floor, walls, bevel, post sockets), the flat lid, and the wheels."""

import math

import build123d as bd

from . import params as P
from .geo import box, flip, one, rod, round_void, slab

SIDES = (-1.0, 1.0)


def _envelope():
    """Outer shape of the closed body, lid included."""
    side = ((P.REAR_Y, P.FLOOR_Z), (P.FRONT_Y, P.FLOOR_Z), (P.FRONT_Y, P.BEVEL_Z), (P.BREAK_Y, P.DECK_Z), (P.REAR_Y, P.DECK_Z))
    body = slab(side, -P.BODY_HW, P.BODY_HW)
    xz = ((-P.BODY_HW, P.FLOOR_Z), (P.BODY_HW, P.FLOOR_Z), (P.BODY_HW, P.SHOULDER_Z), (P.DECK_HW, P.DECK_Z),
          (-P.DECK_HW, P.DECK_Z), (-P.BODY_HW, P.SHOULDER_Z))
    section = bd.Plane.XZ.offset(-P.FRONT_Y) * bd.Polygon(*xz, align=None)
    return body & bd.extrude(section, P.FRONT_Y - P.REAR_Y, dir=(0, -1, 0))


def _wells(grow=0.0):
    """Both wheel wells, open to the rear, top and bottom; `grow` adds the wall seen from inside."""
    x0, r = P.REAR_HW - grow, P.WELL_R + grow
    drum = rod((x0, P.WHEEL_Y, P.WHEEL_R), (1, 0, 0), r, P.BODY_HW)
    back = box(x0, P.BODY_HW + P.RUN, P.REAR_Y - P.RUN, P.WHEEL_Y, -P.RUN, P.DECK_Z + P.RUN)
    over = box(x0, P.BODY_HW + P.RUN, P.REAR_Y - P.RUN, P.WHEEL_Y + r, P.WHEEL_R, P.DECK_Z + P.RUN)
    under = box(x0, P.BODY_HW + P.RUN, P.REAR_Y - P.RUN, P.WHEEL_Y + r, -P.RUN, P.WHEEL_R)
    w = drum.fuse(back, over, under)
    return w.fuse(flip(w))


def _slot(grow=0.0):
    """The weapon slot, its rear corners rounded."""
    slot = box(P.SLOT_L - grow, P.SLOT_R + grow, P.SLOT_REAR - grow, P.FRONT_Y + P.RUN, P.FLOOR_Z - P.RUN, P.DECK_Z + P.RUN)
    return slot.fillet(P.ROUND, slot.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0])


def _cavity():
    """Inside of the shell: everything but walls, floor and bevel skin."""
    w = P.WALL
    y0, y1 = P.REAR_Y + w, P.FRONT_Y - w
    side = ((y0, P.FLOOR_TOP), (y1, P.FLOOR_TOP), (y1, P.bevel_z(y1, w)), (P.BREAK_Y, P.bevel_z(P.BREAK_Y, 1.5 * w)),
            (P.LID_Y1, P.bevel_z(P.BREAK_Y, 1.5 * w)),
            (P.LID_Y1, P.DECK_Z), (y0, P.DECK_Z))
    room = slab(side, -P.BODY_HW + w, P.BODY_HW - w)
    lean = (P.BODY_HW - P.DECK_HW) / (P.DECK_Z - P.SHOULDER_Z)
    top = P.DECK_HW - w + lean * P.EPS
    xz = ((-P.BODY_HW + w, 0), (P.BODY_HW - w, 0), (P.BODY_HW - w, P.SHOULDER_Z - w / 2), (top, P.DECK_Z), (-top, P.DECK_Z),
          (-P.BODY_HW + w, P.SHOULDER_Z - w / 2))
    section = bd.Plane.XZ.offset(-P.FRONT_Y) * bd.Polygon(*xz, align=None)
    knee = P.SHOULDER_Z - w / 2
    rim_z = P.TUB_TOP - P.RIM_EDGE
    rim = top + (P.BODY_HW - w - top) * (P.DECK_Z - rim_z) / (P.DECK_Z - knee)
    section += bd.Plane.XZ.offset(-P.FRONT_Y) * bd.Polygon((-rim, rim_z), (rim, rim_z), (rim, P.DECK_Z), (-rim, P.DECK_Z), align=None)
    room = room & bd.extrude(section, P.FRONT_Y - P.REAR_Y, dir=(0, -1, 0))
    room = one(room.cut(_wells(w), _slot(w)))
    return round_void(room, P.ROUND)


def _motor_seats():
    """Saddle under each gearmotor plus a wall in front of it; the rear wall and well wall hold the other sides."""
    z = P.WHEEL_R - P.MOTOR_H / 2
    front = P.WHEEL_Y + P.MOTOR_D / 2 + P.FIT
    out = []
    for s in SIDES:
        inner = s * (P.MOTOR_IN_X + P.FIT)
        for x in (inner, s * (P.REAR_HW - P.WALL - 2 * P.HOLD_W)):
            out.append(box(x, x + s * P.WALL, P.REAR_Y + P.WALL - P.EPS, front + P.WALL, P.FLOOR_TOP - P.EPS, z))
        out.append(box(s * (P.MOTOR_X - P.HOLD_W), s * (P.REAR_HW - P.EPS), front, front + P.WALL, P.FLOOR_TOP - P.EPS, P.WHEEL_R))
        stop = P.MOTOR_IN_X - P.FIT
        out.append(box(s * (stop - P.WALL), s * stop, P.WHEEL_Y - P.MOTOR_D / 2, P.WHEEL_Y - P.HOLD_W, P.FLOOR_TOP - P.EPS, P.WHEEL_R))
    return out


def _battery_stops():
    x0, y = P.BAT_X - P.BAT[0] / 2 - P.FIT / 2, P.BAT[1] / 2 + P.FIT
    z = P.FLOOR_TOP - P.EPS
    top = P.BAT_Z + P.BAT[2] / 2 + P.FIT / 2
    wall = P.SLOT_R + P.WALL - P.EPS
    out = [box(wall, x0, P.BAT_Y - y / 2, P.BAT_Y + y / 2, z, top + P.WALL), box(wall, x0 + P.HOLD_W, P.BAT_Y - y / 2, P.BAT_Y + y / 2, top, top + P.WALL)]
    for s in SIDES:
        a, b = sorted((P.BAT_Y + s * y, P.BAT_Y + s * (y + P.WALL)))
        out.append(box(P.BAT_X + P.HOLD_W, P.BODY_HW - P.WALL + P.EPS, a, b, z, P.BAT_Z))
    return out


def _board_stops():
    """Fences for the receiver board and the weapon ESC, both standing on edge along y."""
    z, h = P.FLOOR_TOP - P.EPS, P.HOLD_W
    out = []
    for cx, (dx, dy, _) in ((P.RX_X, P.RX), (P.ESC_X, P.ESC)):
        hx, hy = dx / 2 + P.FIT, dy / 2 + P.FIT / 2
        for s in SIDES:
            for y in (P.BOARD_Y - dy / 4, P.BOARD_Y + dy / 4):
                out.append(box(cx + s * hx, cx + s * (hx + P.WALL), y - h, y + h, z, z + 2 * h))
            a, b = sorted((P.BOARD_Y + s * hy, P.BOARD_Y + s * (hy + P.WALL)))
            out.append(box(cx - hx, cx + hx, a, b, z, z + h))
    return out


def _bosses():
    r, w = P.M2_BOSS_R, P.WALL
    lx, ly = P.LID_SIDE
    out = [rod((s * lx, ly, P.FLOOR_TOP - P.EPS), (0, 0, 1), r, P.TUB_TOP - P.FLOOR_TOP) for s in SIDES]
    rx, ry = P.LID_REAR
    out.append(box(rx - r, rx + r, P.REAR_Y + w - P.EPS, ry + r, P.TUB_TOP - 2 * r - w, P.TUB_TOP))
    for s in SIDES:
        out.append(box(s * (P.POD_SCREW_X - r), s * (P.POD_SCREW_X + r), P.FRONT_Y - w - 2.5 * r, P.FRONT_Y - w + P.EPS,
                       P.FLOOR_TOP - P.EPS, P.POD_SCREW_Z + r))
        for y, z in P.GUARD_SCREWS:
            out.append(rod((s * (P.BODY_HW - w + P.EPS), y, z), (-s, 0, 0), P.GUARD_BOSS_R, 2 * r + P.RUN))
        out.append(box(s * (P.SWITCH_EAR - P.SWITCH_BOSS + P.FIT), s * (P.SWITCH_EAR + P.SWITCH_BOSS), P.REAR_Y + w - P.EPS, P.REAR_Y + w + r,
                       P.SWITCH_Z - r, P.SWITCH_Z + r))
    return out


def _socket(x0, x1):
    """Solid block that receives a post (pod leg or cheek) and the hole for the post."""
    f, w = P.FIT, P.WALL
    block = box(x0 - f - w, x1 + f + w, P.POST_Y0 - f - w, P.FRONT_Y, P.FLOOR_Z, P.DECK_Z)
    hole = round_void(box(x0 - f, x1 + f, P.POST_Y0 - f, P.POST_Y1 + f, P.POST_Z0, P.DECK_Z + P.RUN), P.ROUND)
    lip = box(x0 - f, x1 + f, P.POST_Y1 + f - P.ROUND, P.FRONT_Y + P.RUN, P.BEVEL_Z, P.DECK_Z)  # flat front edge instead of a bevelled sliver
    return block, hole.fuse(lip)


def _battery_window():
    hy, hz = P.BAT[1] / 2 + P.FIT, P.BAT[2] / 2 + P.FIT / 2
    return box(P.BODY_HW - 2 * P.WALL, P.BODY_HW + P.RUN, P.BAT_Y - hy, P.BAT_Y + hy, P.BAT_Z - hz, P.BAT_Z + hz)


def build_tub():
    env = _envelope()
    leg, leg_hole = _socket(P.LEG_X0, P.LEG_X1)
    cheek, cheek_hole = _socket(P.CHEEK_X0, P.CHEEK_X1)
    tub = env.cut(_cavity())
    inside = [*_motor_seats(), *_battery_stops(), *_board_stops(), *_bosses(), leg, cheek]
    tub = tub.fuse(*inside) & env
    tub = tub.cut(_wells(), leg_hole, cheek_hole, _battery_window())
    # the lid's place, and the slot (its floor stays as the bridge between the blocks behind SLOT_FLOOR_Y)
    tub = tub.cut(box(-P.BODY_HW, P.BODY_HW, P.REAR_Y - P.RUN, P.LID_Y1, P.TUB_TOP, P.DECK_Z + P.RUN))
    tub = tub.cut(_slot() & box(P.SLOT_L, P.SLOT_R, P.SLOT_REAR, P.FRONT_Y + P.RUN, P.FLOOR_TOP, P.DECK_Z + P.RUN))
    tub = tub.cut(box(P.SLOT_L, P.SLOT_R, P.SLOT_FLOOR_Y, P.FRONT_Y + P.RUN, 0, P.DECK_Z))
    for s in SIDES:  # shaft slots, open to the lid so the gearmotors drop in
        h = P.SHAFT_SLOT / 2
        x0, x1 = s * (P.REAR_HW - 2 * P.WALL), s * (P.REAR_HW + P.RUN)
        tub = tub.cut(box(x0, x1, P.WHEEL_Y - h, P.WHEEL_Y + h, P.WHEEL_R, P.DECK_Z))
        tub = tub.cut(rod((min(x0, x1), P.WHEEL_Y, P.WHEEL_R), (1, 0, 0), h, abs(x1 - x0)))
    sw, sh = P.SWITCH_HOLE
    tub = tub.cut(box(-sw / 2, sw / 2, P.REAR_Y - P.RUN, P.REAR_Y + 2 * P.HOLD_W, P.SWITCH_Z - sh / 2, P.SWITCH_Z + sh / 2))
    return one(tub)


def build_lid():
    hw = P.DECK_HW + (P.LID_T - P.LID_EDGE) * (P.BODY_HW - P.DECK_HW) / (P.DECK_Z - P.SHOULDER_Z)
    plate = box(-hw, hw, P.REAR_Y, P.LID_Y1 - P.FIT / 2, P.TUB_TOP, P.DECK_Z)
    lid = (plate & _envelope()).cut(_wells(), _slot())
    lx, ly = P.LEAD_HOLE
    lid = lid.cut(box(lx - P.LEAD_SLOT[0] / 2, lx + P.LEAD_SLOT[0] / 2, ly - P.LEAD_SLOT[1] / 2, ly + P.LEAD_SLOT[1] / 2, P.TUB_TOP - P.RUN, P.DECK_Z + P.RUN))
    h, top = P.HOLD_W / 2, P.TUB_TOP + P.EPS
    gap = P.FIT / 2
    posts = [(s * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R + P.MOTOR_H / 2 + gap) for s in SIDES]
    posts += [(x, P.BOARD_Y + P.RX[1] / 4, z + dz / 2 + gap) for x, z, dz in ((P.RX_X, P.RX_Z, P.RX[2]), (P.ESC_X, P.ESC_Z, P.ESC[2]))]
    for x, y, z in posts:
        lid = lid.fuse(box(x - h, x + h, y - h, y + h, z, top))
    return one(lid)


def build_tyre():
    """Soft tyre with a ribbed tread about the local x axis."""
    x0, axis = -P.WHEEL_W / 2, (1, 0, 0)
    tyre = rod((x0, 0, 0), axis, P.WHEEL_R, P.WHEEL_W).cut(rod((x0 - P.RUN, 0, 0), axis, P.TYRE_IN_R, P.WHEEL_W + 2 * P.RUN))
    groove = box(x0 - P.RUN, -x0 + P.RUN, -P.TREAD_D, P.TREAD_D, P.WHEEL_R - P.TREAD_D, P.WHEEL_R + P.RUN)
    return one(tyre.cut(*(groove.rotate(bd.Axis.X, k * 360 / P.TREAD_RIBS) for k in range(P.TREAD_RIBS))))


def _hub_window():
    """Kidney: a round hole swept along its circle."""
    x0, w, axis = -P.WHEEL_W / 2, P.WHEEL_W, (1, 0, 0)
    turn, side = P.HUB_HOLE_SWEEP, abs(P.HUB_HOLE_AT * math.sin(math.radians(P.HUB_HOLE_SWEEP)))
    band = rod((x0, 0, 0), axis, P.HUB_HOLE_AT + P.HUB_HOLE_R, w).cut(rod((x0 - P.RUN, 0, 0), axis, P.HUB_HOLE_AT - P.HUB_HOLE_R, w + 2 * P.RUN))
    reach = 2 * P.HUB_HOLE_AT
    band = band & slab(((0, 0), (-reach * math.tan(math.radians(turn)), reach), (reach * math.tan(math.radians(turn)), reach)), x0, -x0)
    z = P.HUB_HOLE_AT * math.cos(math.radians(turn))
    return band.fuse(*(rod((x0, y, z), axis, P.HUB_HOLE_R, w) for y in (-side, side)))


def build_hub():
    """Printed hub about the local x axis: rim, a plate with three windows, boss with the D bore."""
    x0, w, axis = -P.WHEEL_W / 2, P.WHEEL_W, (1, 0, 0)
    hub = rod((x0, 0, 0), axis, P.TYRE_IN_R, w).cut(rod((x0 - P.RUN, 0, 0), axis, P.TYRE_IN_R - P.HUB_RIM, w + 2 * P.RUN))
    hub = hub.fuse(rod((-P.HUB_WEB / 2, 0, 0), axis, P.TYRE_IN_R - P.HUB_RIM / 2, P.HUB_WEB), rod((x0, 0, 0), axis, P.HUB_BOSS_R, w))
    bore = rod((-w, 0, 0), axis, P.D_BORE_R, 2 * w) & box(-w, w, -P.WHEEL_R, P.WHEEL_R, -P.WHEEL_R, P.D_FLAT)
    window = _hub_window()
    return one(hub.cut(bore, *(window.rotate(bd.Axis.X, k * 360 / P.HUB_HOLES) for k in range(P.HUB_HOLES))))
