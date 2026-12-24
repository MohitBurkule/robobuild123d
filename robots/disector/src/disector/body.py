"""Blue tub, curved back, green deck, servo cover, black strip, switch plate, clear side plates and wheel guards."""

from __future__ import annotations

import build123d as bd

from . import params as P
from .fasteners import near_screw
from .front import fin_key
from .shapes import SIDES, mirrored, on_slope, rod, rod_x, slab_x, slab_z, solid, span, window
from .soften import soften


def section(x0, x1, inset=0.0, front=0.0):
    """Body section from x0 to x1, drawn in by `inset`; the slope lies `front` off the sheet's face."""
    n = front - inset
    top, low = P.Z_TOP - inset, P.Z_BELLY + inset
    (ay, _), (by, bz), (cy, cz), (dy, _) = P.REAR
    k = inset / P.SL_Z
    pts = [(P.slope_y(top, n), top), (ay + inset / 2, top), (by + inset, bz + inset / 2), (cy + inset, cz + inset / 2), (dy + k, low), (P.slope_y(low, n), low)]
    return slab_x(pts, x0, x1, only={i + 1: max(r - inset, P.ROOT_R) for i, r in enumerate(P.REAR_R)})


def _cavity():
    return section(-P.IN_X, P.IN_X, P.SKIN, -P.SHEET_T)


def _wide(x0, x1):
    """Everything inside the body between two x."""
    return section(x0, x1, P.EMBED, -P.SHEET_T)


def _drive_walls():
    """Right half: gearbox wall, wheel room wall, front stop of the gearmotor."""
    low, top = P.Z_FLOOR - P.EMBED, P.Z_DECK - P.SLIP
    (g0, g1), (w0, w1) = P.GEAR_WALL_X, P.WHEEL_WALL_Y
    out = span((g0, g1), (P.FLOOR_END, w1), (low, top)) + span((g0, P.IN_X + P.EMBED), (w0, w1), (low, top))
    return out + span(P.MOTOR_STOP_X, (P.MOTOR_STOP_Y, P.MOTOR_STOP_Y + P.MOTOR_STOP_T), (low, P.CHANNEL_Z + P.CHANNEL_T))


def _motor_seats():
    (a, b), low = P.MOTOR_STOP_X, P.Z_FLOOR - P.EMBED
    top = P.WHEEL_R - P.MOTOR_HALF_Z - P.TOUCH
    tail = P.MOTOR_X - P.MOTOR_L
    return span((b - P.CRADLE_T, b + P.EMBED), (P.FLOOR_END, P.MOTOR_STOP_Y + P.EMBED), (low, top)) + \
        span((tail, tail + P.CRADLE_T), (P.FLOOR_END, P.MOTOR_STOP_Y + P.EMBED), (low, top))


def _servo_cradle():
    """End walls the servo stands on, and side walls that hold it along y."""
    low, t, h = P.Z_FLOOR - P.EMBED, P.CRADLE_T, P.SERVO_HALF_T + P.SEAT
    x0, x1 = P.SERVO_X0, P.SERVO_X0 + P.SERVO_H
    y0, y1 = P.PIVOT_Y - h, P.PIVOT_Y + h
    seat = P.SERVO_Z0 - P.TOUCH
    out = span((x0, x0 + P.LEDGE), (P.MOTOR_STOP_Y, y1 + t), (low, seat)) + span((x1 - P.LEDGE, x1 + P.SEAT + t), (y0 - t, y1 + t), (low, seat))
    out = out + span((x0, P.COVER_X[1] - t), (y1, y1 + t), (low, P.Z_DECK - P.SLIP)) + span((x0, x1 + P.SEAT + t), (y1, y1 + t), (low, P.Z_DECK - P.COVER_FLANGE - P.SLIP))
    out = out + span((x1 + P.SEAT, x1 + P.SEAT + t), (y0, y1 + t), (low, P.Z_DECK - P.COVER_FLANGE - P.SLIP))
    room = P.MOTOR_X - P.MOTOR_L - P.FIT
    return out + span((-room, room), (y0 - t, y0), (low, P.Z_DECK - P.SLIP)) + span((x0, x0 + t), (y0 - t - P.OVER, y0), (P.CHANNEL_Z, P.Z_DECK - P.SLIP))


def _channel():
    """Closed channel the arm swings in, open to the top and the rear; its outer wall carries the pivot pin."""
    (c0, c1), z, t = P.CHANNEL_X, P.CHANNEL_Z, P.CHANNEL_T
    front = P.PIVOT_Y + P.HUB_R + P.HUB_ROOM
    out = span((-P.GEAR_WALL_X[1], c1), (P.FLOOR_END, P.WHEEL_WALL_Y[1]), (z, z + t)) + span((P.SADDLE_X[0], c1), (P.FLOOR_END, front + t), (z, z + t))
    out = out + span((c0 - t, c0), (P.FLOOR_END, front + t), (z, P.Z_DECK - P.SLIP)) + span((c0 - t, c1), (front, front + t), (z, P.Z_DECK - P.SLIP))
    out = out + span((P.SADDLE_X[0], c0), (P.PIVOT_Y - P.SADDLE_HALF, P.PIVOT_Y + P.SADDLE_HALF), (z, P.Z_DECK - P.SLIP))
    # the servo's output face is stopped above and in front of the hub
    y1 = P.PIVOT_Y + P.SERVO_HALF_T + P.SEAT
    return out + span((c1, P.SERVO_X0 + P.EMBED), (y1, front + t), (z, P.Z_DECK - P.SLIP))


def _bosses():
    """Columns for the vertical screws, blocks for the screws in the slope and in the side walls."""
    b, top = P.BOSS_R, P.Z_DECK - P.TOUCH
    out = None
    y = P.STRIP_SCREW_Y
    spots = [(s * x, y) for s in SIDES for x in P.STRIP_SCREWS] + [(P.SWITCH_X + s * P.SWITCH_EAR, P.SWITCH_Y) for s in SIDES]
    for x, yy in spots:
        c = slab_x([(yy - b, top), (yy - b, top - P.BOSS_L), (P.slope_y(top - 2 * P.BOSS_L), top - 2 * P.BOSS_L), (P.slope_y(top), top)], x - b, x + b)
        out = c if out is None else out + c
    for x, yy in P.COVER_SCREWS:
        z = (P.Z_FLOOR - P.EMBED, top - P.COVER_FLANGE)
        out = out + span((P.COLUMN_X, x + b), (yy - b, min(yy + b, P.COLUMN_Y1)), z) + span((P.SERVO_X0 + P.SERVO_H, x), (yy - b, P.PIVOT_Y + P.SERVO_HALF_T + P.SEAT + P.CRADLE_T), z)
    return out


def _slope_bosses():
    spots = [(s * x, v) for s in SIDES for x, v in P.SHEET_SCREWS + P.FIN_SCREWS]
    spots += [(s * (P.MOUNT_X + x), v) for s in SIDES for x, v in P.MOUNT_SCREWS]
    out = None
    for x, v in spots:
        r, long = (P.SHEET_BOSS_R, P.SHEET_BOSS_L) if (abs(x), v) in P.SHEET_SCREWS else (P.BOSS_R, P.MOUNT_BOSS_L)
        c = rod(r, on_slope(x, v, -P.SHEET_T - P.EMBED), (0, -P.SL_Z, -P.SL_Y), long)
        out = c if out is None else out + c
        _, y, z = on_slope(x, v, -P.SHEET_T - long)
        if z < 2 * r + P.Z_FLOOR:               # a low boss grows out of the floor
            out = out + span((x - r, x + r), (y, P.FAR), (P.Z_FLOOR - P.EMBED, z))
    return out


def _side_bosses():
    out = None
    for y, z in P.PLATE_SCREWS + [P.PLATE_REAR_SCREW] + P.GUARD_SCREWS:
        for s in SIDES:
            c = rod_x(P.BOSS_R, s * (P.BODY_X - P.EMBED), s * (P.BODY_X - P.SIDE_BOSS), y, z)
            out = c if out is None else out + c
    return out


def _fences():
    """Low ribs that box in the battery, the receiver and the speed controller, all standing on edge."""
    low, t, g = P.Z_FLOOR - P.EMBED, P.FENCE_T, P.SEAT
    out = None
    for (x, y, _), (hx, hy), lift in ((P.BATTERY_AT, (P.BATTERY_HALF[0], P.BATTERY_HALF[2]), 0), (P.RX_AT, (P.RX_HALF[0], P.RX_HALF[2]), P.RX_LIFT),
                                      (P.ESC_AT, (P.ESC_HALF[1], P.ESC_HALF[2]), P.ESC_LIFT)):
        base = P.Z_FLOOR + lift
        fence = span((x - hx - g - t, x + hx + g + t), (y - hy - g - t / 2, y + hy + g + t), (low, base + P.FENCE_H))
        fence = fence - span((x - hx - g, x + hx + g), (y - hy - g, y + hy + g), (base - P.TOUCH, P.FAR))
        if lift:                                    # stands on two feet; the wires leave between them
            fence = fence - span((x - hx + P.FOOT, x + hx - P.FOOT), (-P.FAR, P.FAR), (0, P.FAR))
        else:
            fence = fence - span((x - hx - g, x + hx + g), (y - hy - g, y + hy + g), (0, P.FAR))
        out = fence if out is None else out + fence
    return out


def _wheel_slots():
    y0, y1 = -P.FAR, P.WHEEL_WALL_Y[0]
    out = None
    for s in SIDES:
        c = span([s * v for v in P.WHEEL_SLOT_X], (y0, y1), (0, P.Z_FLOOR + P.EMBED))
        out = c if out is None else out + c
    return out


def _shaft_slots():
    z, h = P.WHEEL_R, P.SHAFT_SLOT
    out = None
    for s in SIDES:
        x = [s * (P.GEAR_WALL_X[0] - P.OVER), s * (P.GEAR_WALL_X[1] + P.OVER)]
        c = span(x, (-P.FAR, P.AXLE_Y), (z - h, z + h)) + rod_x(h, x[0], x[1], P.AXLE_Y, z)
        out = c if out is None else out + c
    return out


def _back_room(gap=0.0):
    """Space of the curved back: everything behind the deck and above or behind the floor, between the side walls."""
    x = (-P.IN_X + gap, P.IN_X - gap)
    return span(x, (-P.FAR, P.BACK_Y - gap), (P.Z_FLOOR + gap, P.FAR)) + span(x, (-P.FAR, P.FLOOR_END - gap), (-P.FAR, P.FAR))


def _back_blocks():
    """Blocks on the gearbox walls, over the wheels, for the back's top screws."""
    x = (P.GEAR_WALL_X[1] - P.EMBED, P.BACK_SCREW_X + P.BOSS_R)
    b = span(x, P.BACK_BLOCK_Y, P.BACK_BLOCK_Z)
    return b + b.mirror(bd.Plane.YZ)


def _fin_keys(gap):
    """Slots for the tongues of the flared arms; with a wall's thickness as gap, the blocks round them."""
    return fin_key(gap) + fin_key(gap).mirror(bd.Plane.YZ)


def build_tub():
    shell = section(-P.BODY_X, P.BODY_X, 0, -P.SHEET_T)
    cavity = _cavity()
    room = _back_room()
    skin = shell - cavity - room - span((-P.IN_X, P.IN_X), (P.BACK_Y, P.FAR), (P.Z_DECK, P.FAR)) \
        - span((-P.IN_X, P.IN_X), (P.BACK_Y, P.PIVOT_Y), (P.Z_DECK - P.OVER, P.FAR))       # the skin's bend starts before the deck does
    walls = _drive_walls() + _motor_seats()
    inside = walls + walls.mirror(bd.Plane.YZ) + _channel() + _back_blocks()
    inside = inside + span((-P.PILLAR_HALF, P.PILLAR_HALF), P.PILLAR_Y, (P.Z_FLOOR - P.EMBED, P.BACK_LOW[0][1] + P.BOSS_R + P.TOUCH))
    arm_room = span(P.CHANNEL_X, (-P.FAR, P.PIVOT_Y + P.HUB_R + P.HUB_ROOM), (P.CHANNEL_Z + P.CHANNEL_T, P.FAR))
    servo = span((P.SERVO_X0 - P.SEAT, P.SERVO_X0 + P.SERVO_H + P.SEAT), [P.PIVOT_Y + s * (P.SERVO_HALF_T + P.SEAT) for s in SIDES],
                 (P.SERVO_Z0 - P.TOUCH, P.FAR))
    # everything that stands behind the deck's rear edge stays clear of the back's skin
    clear = section(-P.IN_X - P.EMBED, P.IN_X + P.EMBED, P.SKIN + P.SLIP, -P.SHEET_T) + \
        (_wide(-P.IN_X - P.EMBED, P.IN_X + P.EMBED) & (span((-P.FAR, P.FAR), (P.FLOOR_END + 2 * P.OVER, P.FAR), (0, P.Z_FLOOR + P.OVER))
                                                     + span((-P.FAR, P.FAR), (P.BACK_Y + P.SLIP, P.FAR), (0, P.Z_DECK - P.SLIP))))
    inside = ((inside - arm_room + _servo_cradle() + _fences()) & clear) + (_bosses() & _wide(-P.BODY_X, P.BODY_X)) + ((_slope_bosses() + _fin_keys(P.SKIN)) & _wide(-P.BODY_X, P.BODY_X))
    a, b = P.SWITCH_BODY
    switch = span((P.SWITCH_X - a - P.FIT, P.SWITCH_X + a + P.FIT), (P.SWITCH_Y - b - P.FIT, P.SWITCH_Y + b + P.FIT), (P.Z_DECK - P.OVER, P.FAR))
    duct = span(P.DUCT_X, (P.PIVOT_Y - P.HUB_R - P.SERVO_HALF_T, 0), (P.Z_FLOOR, P.DUCT_Z))
    inside = inside - servo - arm_room - switch - duct
    side = _side_bosses() & (clear + section(-P.BODY_X, -P.IN_X, P.EMBED, -P.SHEET_T) + section(P.IN_X, P.BODY_X, P.EMBED, -P.SHEET_T))
    tub = solid(skin + inside + side - _wheel_slots() - _shaft_slots() - _fin_keys(P.SLIP))
    tub = soften(tub, P.ROOT_R, near_screw("tub", P.LOAD_REACH)).solids()[0]
    pin = rod_x(P.PIN_R + P.PIN_RUN, P.PIN_X0 - P.SLIP, P.CHANNEL_X[0] + P.OVER, P.PIVOT_Y, P.PIVOT_Z)
    r = P.PIN_R + P.PIN_RUN
    for x, d in P.EYE_AT:
        tub = tub - rod(P.PEG_R + P.SLIP, on_slope(x, d), (0, -P.SL_Z, -P.SL_Y), P.PEG_L + P.SLIP)
    return solid(tub - pin - span((P.PIN_X0 - P.SLIP, P.CHANNEL_X[0] + P.OVER), (P.PIVOT_Y - r, P.PIVOT_Y + r), (P.PIVOT_Z, P.FAR)))


def _arm_slot(x1):
    """Slot for the swinging arm, up to x1 on its right."""
    g = P.HUB_ROOM
    return span((P.ARM_X0 - g, x1), (-P.FAR, P.PIVOT_Y + P.HUB_R + g), (P.CHANNEL_Z + P.TOUCH, P.FAR))


def build_back():
    shell = section(-P.BODY_X, P.BODY_X, 0, -P.SHEET_T) - section(-P.FAR, P.FAR, P.SKIN, -P.SHEET_T)
    back = shell & _back_room(P.SLIP)
    ribs = None
    top = P.WHEEL_R + P.MOTOR_HALF_Z + P.TOUCH
    y = P.AXLE_Y - P.MOTOR_HALF_Y - P.SEAT
    room = section(-P.IN_X, P.IN_X, P.EMBED, -P.SHEET_T)
    for s in SIDES:
        for x in P.MOTOR_RIB_X:
            r = slab_x([(-P.FAR, P.Z_FLOOR + P.FIT), (y, P.Z_FLOOR + P.FIT), (y, top), (P.AXLE_Y, top), (P.AXLE_Y, top + P.OVER), (y, P.Z_DECK), (-P.FAR, P.Z_DECK)],
                       *[s * v for v in x])
            ribs = r if ribs is None else ribs + r
    back = back + ((ribs - span((-P.FAR, 0), (-P.FAR, P.FAR), (top, P.FAR))) & room)
    for x, z in P.BACK_LOW:
        back = back + (rod(P.BOSS_R, (x, -P.FAR, z), (0, 1, 0), P.FAR + P.PILLAR_Y[0] - P.TOUCH) & room)
    for s in SIDES:
        back = back + (rod(P.BOSS_R + P.FIT, (s * P.BACK_SCREW_X, -P.FAR, P.BACK_SCREW_Z), (0, 1, 0), P.FAR + P.BACK_BLOCK_Y[0] - P.TOUCH) & room)
    back = soften(solid(back), P.ROOT_R).solids()[0]
    for s in SIDES:
        slot = [s * v for v in P.WHEEL_SLOT_X]
        back = back - span(slot, (-P.WHEEL_R + P.AXLE_Y - P.OVER, 0), (0, P.WHEEL_R)) - span(slot, (-P.FAR, 0), (0, P.REAR[2][1]))
    return solid(back - _arm_slot(P.ARM_X1 + P.HUB_ROOM))


def _switch_window():
    a, b = (v + P.FIT + P.TOUCH for v in P.SWITCH_BODY)
    return window((P.SWITCH_X - a, P.SWITCH_X + a), (P.SWITCH_Y - b, P.SWITCH_Y + b), (0, P.FAR), P.ROOT_R)


def _cover_plan(gap):
    """Plan of the cover: round front corners."""
    (c0, c1) = P.COVER_X
    return window((c0 - gap, c1 + gap), (-P.FAR, P.COVER_SIDE[-1][0] + gap), (0, P.FAR), 0, {2: P.ROOT_R + gap, 3: P.ROOT_R + gap})


def build_deck():
    x = P.IN_X - P.SLIP
    y0, y1 = P.DECK_Y
    deck = span((-x, x), (y0, y1 - P.SLIP), (P.Z_DECK, P.Z_TOP))
    (rx, ry, rz), (bx, by, bz), (ex, ey, ez) = P.RX_AT, P.BATTERY_AT, P.ESC_AT
    d, t = P.BATTERY_HALF[0] / 2, P.FENCE_T
    # posts that hold the electronics down
    for px, py, top in ((rx, ry, rz + P.RX_HALF[1]), (bx - d, by, bz + P.BATTERY_HALF[1]), (bx + d, by, bz + P.BATTERY_HALF[1]), (ex, ey, ez + P.ESC_HALF[0])):
        deck = deck + span((px - 2 * t, px + 2 * t), (py - t, py + t), (top + P.TOUCH, P.Z_TOP - P.EMBED))
    deck = soften(solid(deck), P.ROOT_R).solids()[0]
    deck = deck - _cover_plan(P.SLIP) - _arm_slot(P.CHANNEL_X[1])
    return solid(deck - _switch_window())


def build_cover():
    """Ridged cap over the servo, with a flange under the deck."""
    (x0, x1), t = P.COVER_X, P.COVER_WALL
    cap = slab_x(P.COVER_SIDE, x0, x1) & _cover_plan(0)
    (y0, z0), (y1, z1), (y2, z2), (y3, z3), (y4, z4), (y5, z5) = P.COVER_SIDE
    room = slab_x([(y0 + t, z0 - P.OVER), (y1 + t, z1), (y2 + t / 2, z2 - t), (y3 - t / 2, z3 - t), (y4 - t, z4), (y5 - t, z5 - P.OVER)], x0 + t, x1 - t)
    r = P.HUB_R + P.HUB_ROOM                    # arch over the arm hub
    left = rod_x(r, x0 - P.OVER, x0 + t + P.EMBED, P.PIVOT_Y, P.PIVOT_Z) + span((x0 - P.OVER, x0 + t + P.EMBED), (P.PIVOT_Y - r, P.PIVOT_Y + r), (0, P.PIVOT_Z))
    cap = cap - room - left
    rib = span((P.SERVO_X0, x1 - t + P.EMBED), (P.PIVOT_Y - t / 2, P.PIVOT_Y + t / 2), (P.SERVO_Z1 + P.TOUCH, z2 - t + P.EMBED))
    f = P.COVER_FLANGE
    ys = [y for _, y in P.COVER_SCREWS]
    z = (P.Z_DECK - f, P.Z_DECK - P.TOUCH)
    ear = span((x1 - t, P.COVER_EAR_X), (min(ys) - P.BOSS_R, P.COLUMN_Y1), z)
    joint = span((x1 - t, x1), (min(ys) - P.BOSS_R, P.COVER_SIDE[-1][0] - P.ROOT_R), (P.Z_DECK - f, P.Z_TOP))
    return solid(soften(solid(cap + rib + ear + joint), P.ROOT_R, near_screw("cover", P.LOAD_REACH)))


def build_strip():
    strip = slab_z(P.STRIP_FRONT + P.STRIP_REAR, P.Z_TOP + P.TOUCH, P.Z_TOP + P.STRIP_T, P.ROOT_R)
    return solid(strip - _switch_window())


def build_switch_plate():
    """Blue plate over the switch ears, with a window for the lever."""
    a, b = P.SWITCH_PLATE
    x, y, z = P.SWITCH_AT
    c = [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)]
    p = slab_z(c, z + P.SWITCH_TOP, z + P.SWITCH_TOP + P.SWITCH_PLATE_T, 2 * P.OVER)
    w, h = P.SWITCH_LEVER
    return solid(p - window((x - w, x + w), (y - h, y + h), (0, P.FAR), P.ROOT_R))


def build_plate(side):
    return mirrored(solid(section(P.BODY_X, P.HALF_W)), side)


def build_guard(side):
    x = P.HALF_W
    g = slab_x(P.GUARD, x, x + P.GUARD_T, P.OVER)
    y0, y1 = P.GUARD_FIN_Y
    pts = [bd.Vector(x + a, y0, z) for a, z in P.GUARD_FIN]
    fin = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(pts, close=True)), bd.Vector(0, y1 - y0, 0))
    return mirrored(solid(soften(solid(g + fin), P.ROOT_R)), side)
