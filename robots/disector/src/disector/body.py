"""Blue tub, curved back, green deck, servo cover, black strip, switch plate, clear side plates and wheel guards."""

from __future__ import annotations

import build123d as bd

from . import params as P
from .fasteners import near_screw
from .front import fin_key
from .shapes import SIDES, cove, mirrored, on_slope, rod, rod_x, slab_x, slab_z, solid, span, window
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
    out = span((g0, g1), (P.BACK_BLOCK_Y[0], w1), (low, top)) + span((g0, g1), (P.FLOOR_END, w1), (low, 2 * P.WHEEL_R)) + span((g0, P.IN_X + P.EMBED), (w0, w1), (low, top))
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
    out = out + span((x0, P.COVER_X[1] - P.COVER_WALL - P.SLIP), (y1, y1 + t), (low, P.Z_DECK - P.SLIP)) + span((x0, x1 + P.SEAT + t), (y1, y1 + t), (low, P.Z_DECK - P.COVER_FLANGE - P.SLIP))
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


def _slope_line(s, n):
    """(y, z) of a point on the front slope's section."""
    return on_slope(0, s, n)[1:]


def _block(x, hollow, end=None):
    """Solid behind the slope over x, less the hollow whose (y, z) outline is given. The outline's corners are the block's
    round feet; with `end` the hollow stops at that x in a rounded end wall and the block fills the rest."""
    (x0, x1), far = x, P.FAR
    y = min(p[0] for p in hollow if p[0] > -far and p[1] < far)
    stop = x1 + P.OVER if end is None else end
    h = slab_x(hollow, x0 - P.OVER, stop, P.FOOT_R)
    if end is not None:
        h = h.fillet(P.ROOT_R, h.faces().sort_by(bd.Axis.X)[-1].edges().filter_by(lambda e: abs((e @ 0.5).Y) < far / 2 and abs((e @ 0.5).Z) < far / 2))
    return (span(x, (y, far), (P.Z_FLOOR - P.EMBED, P.Z_DECK)) - h) & _wide(x0, x1)


def _outline(low=None, top=None):
    """Outline of the hollow behind the slope: `low` = (depth, first s) of the foot block, `top` = rear face of the deck block."""
    skin, far, floor = -P.SHEET_T - P.SKIN, P.FAR, P.Z_FLOOR
    if low is None:
        pts = [(P.slope_y(floor, skin), floor)]
    else:
        depth, s0 = low
        pts = [(P.slope_y(floor, -depth), floor), _slope_line(s0, -depth), _slope_line(s0, skin)]
    if top is None:
        pts += [(P.slope_y(far, skin), far)]
    else:
        z0, z1 = P.TOP_BLOCK_Z
        pts += [(P.slope_y(z1, skin), z1), (top, z0), (top, far)]
    return [(-far, far), (-far, floor), *pts]


def _front_blocks():
    """Material for the screws in the slope, the deck and the front of the side plates."""
    foot, mid, end, wall = P.LOW_BLOCK, P.MID_BLOCK, P.SIDE_BLOCK_X, P.BODY_X
    (r0, right), (l0, left), f0 = P.TOP_BLOCK_R, P.TOP_BLOCK_L, P.LOW_BLOCK_X
    out = _block(P.MID_BLOCK_X, _outline(mid)) + _block((f0, r0), _outline(foot)) + _block((r0, wall), _outline(foot, right), end)
    out = out + (_block((l0, f0), _outline(None, left)) + _block((f0, wall), _outline(foot, left), end)).mirror(bd.Plane.YZ)
    for s, y in ((1, right), (-1, left)):         # round corner between the block and the side wall
        out = out + cove((s * P.IN_X, y, P.Z_FLOOR - P.EMBED), (-s, 0, 0), (0, -1, 0), (0, 0, P.Z_DECK - P.Z_FLOOR + P.EMBED), P.ROOT_R)
    return out


def _bosses():
    """Column for the cover's screws, posts for the two upper sheet screws in the middle."""
    b, z = P.COLUMN_HALF, (P.Z_FLOOR - P.EMBED, P.Z_DECK - P.TOUCH - P.COVER_FLANGE)
    x = P.COVER_SCREWS[0][0]
    rear, wall = P.COVER_SCREWS[0][1] - P.BOSS_R, P.PIVOT_Y + P.SERVO_HALF_T + P.SEAT + P.CRADLE_T
    out = span((P.COLUMN_X, x + b), (rear, P.COLUMN_Y1), z) + span((P.SERVO_X0 + P.SERVO_H, x), (rear, wall), z)
    out = out + cove((P.COLUMN_X, wall, z[0]), (-1, 0, 0), (0, 1, 0), (0, 0, z[1] - z[0]), P.ROOT_R)
    for s in SIDES:
        x, v = P.SHEET_SCREWS[2]
        out = out + rod(P.SHEET_BOSS_R, on_slope(s * x, v, -P.SHEET_T - P.EMBED), (0, -P.SL_Z, -P.SL_Y), P.SHEET_BOSS_L)
    return out


def _side_bosses():
    """Posts on the side walls behind the front blocks; the two beside the wheel room's wall are blocks that merge with it."""
    out = None
    x = (P.BODY_X - P.SIDE_BOSS, P.BODY_X - P.EMBED)
    (rear, high, low), wall, b = P.GUARD_SCREWS, P.WHEEL_WALL_Y[0] + P.EMBED, P.BOSS_R
    for y, z in (rear, P.PLATE_REAR_SCREW):
        c = rod_x(b, *x, y, z)
        out = c if out is None else out + c
    out = out + span(x, (high[0] - b, wall), (high[1] - P.CLEAR_OF_SCREW, P.Z_DECK - P.SLIP)) + span(x, (low[0] - b, wall), (P.Z_FLOOR - P.EMBED, low[1] + P.CLEAR_OF_SCREW))
    return out + out.mirror(bd.Plane.YZ)


def _fences():
    """Low ribs that box in the battery, the receiver and the speed controller, all standing on edge."""
    low, t, g = P.Z_FLOOR - P.EMBED, P.FENCE_T, P.SEAT
    out = None
    for (x, y, _), (hx, hy), lift in ((P.BATTERY_AT, (P.BATTERY_HALF[0], P.BATTERY_HALF[2]), 0), (P.RX_AT, (P.RX_HALF[0], P.RX_HALF[2]), P.RX_LIFT),
                                      (P.ESC_AT, (P.ESC_HALF[1], P.ESC_HALF[2]), P.ESC_LIFT)):
        base = P.Z_FLOOR + lift
        rear = y - hy - g - t / 2 if (x, y) == tuple(P.RX_AT[:2]) else y - hy + P.ROOT_R      # the others lean on the wheel room's wall
        fence = span((x - hx - g - t, x + hx + g + t), (rear, y + hy + g + t), (low, base + P.FENCE_H))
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


def _fin_slots():
    """Slots for the tongues of the flared arms."""
    return fin_key(P.SLIP) + fin_key(P.SLIP).mirror(bd.Plane.YZ)


def _loaded(edge):
    """Corners of the tub that need a round foot; the deck's seat is far enough from every screw and stays square."""
    return abs((edge @ 0.5).Z - P.Z_DECK) > 2 * P.SLIP and near_screw("tub", P.LOAD_REACH)(edge)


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
    inside = ((inside - arm_room + _servo_cradle() + _fences()) & clear) + (_bosses() & _wide(-P.BODY_X, P.BODY_X)) + _front_blocks()
    switch = _switch_window() & span((-P.FAR, P.FAR), (-P.FAR, P.FAR), (P.CHANNEL_Z, P.FAR))
    duct = span(P.DUCT_X, (P.PILLAR_Y[1], 0), (P.Z_FLOOR, P.DUCT_Z))
    inside = inside - servo - arm_room - switch - duct
    side = _side_bosses() & (clear + section(-P.BODY_X, -P.IN_X, P.EMBED, -P.SHEET_T) + section(P.IN_X, P.BODY_X, P.EMBED, -P.SHEET_T))
    tub = solid(skin + inside + side - _wheel_slots() - _shaft_slots() - _fin_slots())
    tub = soften(tub, P.ROOT_R, _loaded).solids()[0]
    pin = rod_x(P.PIN_R + P.PIN_RUN, P.PIN_X0 - P.SLIP, P.CHANNEL_X[0] + P.OVER, P.PIVOT_Y, P.PIVOT_Z)
    r = P.PIN_R + P.PIN_RUN
    for x, d in P.EYE_AT:
        tub = tub - rod(P.PEG_R + P.SLIP, on_slope(x, d), (0, -P.SL_Z, -P.SL_Y), P.PEG_L + P.SLIP)
    return solid(tub - pin - span((P.PIN_X0 - P.SLIP, P.CHANNEL_X[0] + P.OVER), (P.PIVOT_Y - r, P.PIVOT_Y + r), (P.PIVOT_Z, P.FAR)))


def _arm_slot(x1):
    """Slot for the swinging arm, up to x1 on its right."""
    g = P.HUB_ROOM
    return span((P.ARM_X0 - g, x1), (-P.FAR, P.PIVOT_Y + P.HUB_R + g), (P.CHANNEL_Z + P.TOUCH, P.FAR))


def _dish(at):
    """Head recess with a round foot, open to the rear."""
    d = rod(P.BACK_DISH_R + P.ROOT_R, at, (0, -1, 0), P.FAR)
    return d.fillet(P.ROOT_R, d.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Y)[-1:])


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
        back = back + (rod(P.BACK_BOSS_R, (s * P.BACK_SCREW_X, -P.FAR, P.BACK_SCREW_Z), (0, 1, 0), P.FAR + P.BACK_BLOCK_Y[0] - P.TOUCH) & room)
    back = soften(solid(back), P.ROOT_R, near_screw("back", P.LOAD_REACH)).solids()[0]
    for s in SIDES:
        back = back - _dish((s * P.BACK_SCREW_X, P.BACK_SCREW_Y, P.BACK_SCREW_Z))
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
        deck = deck + span((px - 1.5 * t, px + 1.5 * t), (py - t, py + t), (top + P.TOUCH, P.Z_TOP - P.EMBED))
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
    y0, y1 = P.GUARD_FIN_Y
    face = x + P.GUARD_T
    outline = slab_x(P.GUARD, x, x + P.FAR, P.ROOT_R)
    pts = [bd.Vector(x + a, y0, z) for a, z in P.GUARD_FIN]
    fin = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(pts, close=True)), bd.Vector(0, y1 - y0, 0))
    root = cove((face, y1, 0), (1, 0, 0), (0, 1, 0), (0, 0, P.GUARD_FIN[-1][1]), P.ROOT_R) + cove((face, y0, 0), (1, 0, 0), (0, -1, 0), (0, 0, P.GUARD_FIN[-1][1]), P.ROOT_R)
    return mirrored(solid(slab_x(P.GUARD, x, face, P.ROOT_R) + fin + (root & outline)), side)
