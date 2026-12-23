"""The blue printed box and its lid."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import both, rod_x, slab_x, slab_z, solid, span
from .soften import soften

SIDES = (-1, 1)


def _servo_posts():
    """Two posts behind the servo ears; the ear screws pull it back against them."""
    x1 = P.SERVO_X + P.SERVO_EAR_Z0
    x = (x1 - P.SERVO_POST_L, x1)
    top = P.PIVOT_Z + P.SERVO_HALF_T
    rear = (P.SERVO_Y - P.SERVO_EAR, P.SERVO_Y - P.SERVO_HALF_L - P.FIT)
    front = (P.SERVO_Y + P.SERVO_HALF_L + P.FIT, P.IN_FRONT)
    return span(x, rear, (P.Z_FLOOR, top)) + span(x, front, (P.Z_FLOOR, top))


def _tie_slots(at, half, axis):
    """Two floor slots for a cable tie across a part; the tie runs along `axis` ('x' or 'y')."""
    out = None
    for s in SIDES:
        d = [half[0], half[1]]
        i = "xy".index(axis)
        lo = s * (d[i] + P.TIE_OUT)
        run = tuple(sorted((at[i] + lo, at[i] + lo + s * P.TIE_T)))
        wide = (at[1 - i] - P.TIE_HALF, at[1 - i] + P.TIE_HALF)
        x, y = (run, wide) if axis == "x" else (wide, run)
        c = span(x, y, (0, P.Z_FLOOR + 1))
        out = c if out is None else out + c
    return out


def build_tub():
    z = (P.Z_FLOOR, P.Z_RIM)
    tub = span((-P.HALF_W, P.HALF_W), (P.Y_REAR, 0), (P.Z_BELLY, P.Z_RIM)) - span((-P.IN_X, P.IN_X), (P.IN_REAR, P.IN_FRONT), (P.Z_FLOOR, P.FAR))
    side = span((P.CORNER_X, P.HALF_W - 0.1), (P.CORNER_Y, -0.1), z)                                       # lid screw and upper jaw screw
    side = side + span((P.LOW_BOSS_X, P.CORNER_X + 1), (P.CORNER_Y, -0.1), (P.Z_FLOOR - 0.1, P.LOW_BOSS_Z))        # lower jaw screw
    y_stop = P.AXLE_Y + P.MOTOR_HALF_Y + P.FIT
    tail = P.MOTOR_X - P.MOTOR_L - P.FIT
    side = side + span((tail, P.HALF_W - 0.1), (y_stop, y_stop + P.MOTOR_RIB_T), (P.Z_FLOOR - 0.1, P.MOTOR_FRONT_Z))
    for y in ((P.Y_REAR + 0.1, P.AXLE_Y - P.MOTOR_TAIL_OPEN), (P.AXLE_Y + P.MOTOR_TAIL_OPEN, y_stop + P.MOTOR_RIB_T)):
        side = side + span((tail - P.MOTOR_TAIL_T, tail), y, (P.Z_FLOOR - 0.1, P.MOTOR_FRONT_Z))
    seat = P.WHEEL_R - P.MOTOR_HALF_Z - P.SEAT
    for x in P.MOTOR_RIB_X:
        side = side + span((x, x + P.MOTOR_RIB_T), (P.Y_REAR + 0.1, y_stop + 0.1), (P.Z_FLOOR - 0.1, seat))
    side = side + slab_x([(0, P.FOOT_Z), (0, P.Z_FLOOR), (-P.FOOT_L, P.Z_FLOOR), (-P.FOOT_L, P.Z_BELLY), (-P.FOOT_FLAT, P.FOOT_Z)],
                         P.HALF_W - P.FOOT_W, P.HALF_W)
    tub = tub + both(side)
    for x, y in P.LID_SCREWS[2:]:
        lo = P.Y_REAR + 0.1 if y < P.AXLE_Y else y - P.BOSS_HALF
        tub = tub + span((x - P.BOSS_HALF, x + P.BOSS_HALF), (lo, y + P.BOSS_HALF), z)
    tub = tub + _servo_posts()
    tub = tub + span(P.PIN_POST_X, (P.PIVOT_Y - P.PIN_POST_HALF, P.PIVOT_Y + P.PIN_POST_HALF), (P.Z_FLOOR - 0.1, P.PIVOT_Z + P.PIN_POST_HALF))
    # fence that stops the battery sliding back under its strap; the front wall is the other stop
    (bx, by, bz), (hl, hw, _) = P.BATTERY_AT, P.BATTERY_HALF
    y0 = by - hl - P.FIT
    tub = tub + span((bx - hw, bx + hw), (y0 - P.WALL, y0), (P.Z_FLOOR - 0.1, bz))
    tub = soften(solid(tub), P.ROOT_R, lambda p: p.Z > P.Z_BELLY - 0.1 and p.Y < -0.2).solids()[0]
    for s in SIDES:
        tub = tub - span((s * (P.IN_X - 1), s * (P.HALF_W + 1)), (P.AXLE_Y - P.SHAFT_SLOT, P.AXLE_Y + P.SHAFT_SLOT), (P.WHEEL_R - P.SHAFT_SLOT, P.FAR))
    tub = tub - span(P.SLOT_X, (P.IN_FRONT - 1.2, 1), (P.SLOT_Z - 0.9, P.FAR))
    tub = tub - rod_x(P.PIN_R, P.PIN_POST_X[0] - 1, P.PIN_POST_X[1] + 1, P.PIVOT_Y, P.PIVOT_Z)
    tub = tub - _tie_slots(P.BATTERY_AT, (P.BATTERY_HALF[1], P.BATTERY_HALF[0]), "x") - _tie_slots(P.RX_AT, (P.RX_HALF[1], P.RX_HALF[0]), "x")
    tub = tub - _tie_slots(P.ESC_AT, (P.ESC_HALF[1], P.ESC_HALF[0]), "x")
    return solid(tub)


def _window_rows():
    keep = [(x, y, P.TRI_KEEP) for x, y in P.LID_SCREWS]
    keep += [(P.SWITCH_AT[0], P.SWITCH_AT[1] + d, P.TRI_KEEP + 1) for d in (-7, 0, 7)]
    for y, up in P.TRI_ROWS:
        for x in P.TRI_X:
            if all(math.hypot(x - a, y - b) > r for a, b, r in keep):
                yield x, y, up


def build_lid():
    z = (P.Z_RIM, P.Z_LID)
    lid = span((-P.HALF_W, P.HALF_W), (P.Y_REAR, 0), z)
    lid = lid + span(P.CLIP_X, P.CLIP_Y, (P.Z_RIM, P.Z_LID + P.CLIP_H))
    x, y, zs = P.SWITCH_AT
    under = zs + P.SWITCH_UNDER
    for s in SIDES:
        lid = lid + span((x - 2.9, x + 2.9), [y + s * v for v in P.SWITCH_POST], (P.Z_RIM, under))
    pads = None
    for px in P.MOTOR_PAD_X:
        p = span((px, px + P.PAD_T), P.MOTOR_PAD_Y, (P.WHEEL_R + P.MOTOR_HALF_Z + P.TOUCH, P.Z_RIM + 0.1))
        pads = p if pads is None else pads + p
    lid = soften(solid(lid + both(pads)), P.ROOT_R).solids()[0]
    cy, cz = sum(P.CLIP_Y) / 2, P.Z_LID + P.CLIP_H / 2 + 0.2
    lid = lid - rod_x(P.CLIP_HOLE, P.CLIP_X[0] - 1, P.CLIP_X[1] + 1, cy, cz)
    c = P.ROOT_R
    lid = lid - slab_z([(P.LID_SLOT_X[0], 1), (P.LID_SLOT_X[0], P.WINDOW_Y[1]), (P.WINDOW_X[0] - 0.0, P.WINDOW_Y[1]), (P.WINDOW_X[0], P.WINDOW_Y[0]),
                        (P.WINDOW_X[1], P.WINDOW_Y[0]), (P.WINDOW_X[1], P.WINDOW_Y[1]), (P.LID_SLOT_X[1], P.WINDOW_Y[1]), (P.LID_SLOT_X[1], 1)],
                       0, P.Z_LID + 0.01, c, only=(3, 4))
    lid = lid - span((x - 3.4, x + 3.4), (y - P.SWITCH_POST[0], y + P.SWITCH_POST[0]), (0, P.FAR))                                       # switch pins go through
    w, h = P.TRI_W / 2, P.TRI_H / 2
    for tx, ty, up in _window_rows():
        lid = lid - slab_z([(tx - w, ty - up * h), (tx + w, ty - up * h), (tx, ty + up * h)], *z, P.TRI_R)
    return solid(lid)
