"""The blue printed box and its lid."""

from __future__ import annotations

import math

import build123d as bd

from robot.cad.rounding import at_mid, soften

from . import params as P
from .shapes import both, rod_x, slab_x, slab_z, slot_y, solid, span

SIDES = (-1, 1)


def _servo_posts():
    """Two posts behind the servo ears; the ear screws pull it back against them."""
    x1 = P.SERVO_X + P.SERVO_EAR_Z0
    x = (x1 - P.SERVO_POST_L, x1)
    top = P.PIVOT_Z + P.SERVO_HALF_T
    rear = (P.SERVO_Y - P.SERVO_EAR, P.SERVO_Y - P.SERVO_HALF_L - P.FIT)
    front = (P.SERVO_Y + P.SERVO_HALF_L + P.FIT, P.IN_FRONT)
    return span(x, rear, (P.Z_FLOOR, top)) + span(x, front, (P.Z_FLOOR, top))


def _tie_slots(at, half):
    """Two floor slots for a cable tie that runs along x over a part `half` wide each way."""
    out = None
    for s in SIDES:
        x = [at[0] + s * (half + P.TIE_OUT + d) for d in (0, P.TIE_T)]
        c = span(x, (at[1] - P.TIE_HALF, at[1] + P.TIE_HALF), (0, P.Z_FLOOR + P.OVER))
        out = c if out is None else out + c
    return out


def _corner_blocks():
    """Right half: screw bosses at the front, gearmotor seat at the rear, and the foot under the front corner."""
    e, low = P.EMBED, P.Z_FLOOR - P.EMBED
    skin = P.HALF_W - e
    jx = P.JAW_SCREWS[1][0]
    # column for a lid screw and the upper jaw screw; it leaves the floor free for the receiver
    out = slab_x([(-e, P.CORNER_Z), (P.CORNER_Y, P.CORNER_Z - P.CORNER_Y), (P.CORNER_Y, P.Z_RIM), (-e, P.Z_RIM)], P.CORNER_X, skin)
    out = out + span((jx - P.BOSS_HALF, jx + P.BOSS_HALF), (P.LOW_BOSS_Y, -e), (low, P.LOW_BOSS_Z))         # lower jaw screw
    y_stop, y_back = P.AXLE_Y + P.MOTOR_HALF_Y + P.FIT, P.Y_REAR + e
    tail = P.MOTOR_X - P.MOTOR_L - P.FIT
    seat = P.WHEEL_R - P.MOTOR_HALF_Z - P.SEAT
    for x in ((tail, tail + P.MOTOR_STOP_L), (P.IN_X - P.MOTOR_STOP_L, skin)):
        out = out + span(x, (y_stop, y_stop + P.MOTOR_RIB_T), (low, P.MOTOR_FRONT_Z))
    for y in ((y_back, P.AXLE_Y - P.MOTOR_TAIL_OPEN), (P.AXLE_Y + P.MOTOR_TAIL_OPEN, y_stop + P.MOTOR_RIB_T)):
        out = out + span((tail - P.MOTOR_TAIL_T, tail), y, (low, P.MOTOR_FRONT_Z))
    out = out + span((tail - P.MOTOR_TAIL_T, tail + P.MOTOR_RIB_T), (y_back, y_stop + e), (low, seat))
    out = out + span((P.IN_X - P.MOTOR_RIB_T, skin), (y_back, y_stop + e), (low, seat))
    foot = [(0, P.FOOT_Z), (0, P.Z_FLOOR), (-P.FOOT_L, P.Z_FLOOR), (-P.FOOT_L, P.Z_BELLY), (-P.FOOT_FLAT, P.FOOT_Z)]
    return out + slab_x(foot, P.HALF_W - P.FOOT_W, P.HALF_W)


def build_tub():
    e, low = P.EMBED, P.Z_FLOOR - P.EMBED
    tub = span((-P.HALF_W, P.HALF_W), (P.Y_REAR, 0), (P.Z_BELLY, P.Z_RIM)) - span((-P.IN_X, P.IN_X), (P.IN_REAR, P.IN_FRONT), (P.Z_FLOOR, P.FAR))
    tub = tub + both(_corner_blocks())
    for x, y in P.LID_SCREWS[2:]:
        back = P.Y_REAR + e if y < P.AXLE_Y else y - P.BOSS_HALF
        tub = tub + span((x - P.BOSS_HALF, x + P.BOSS_HALF), (back, y + P.BOSS_HALF), (low, P.Z_RIM))
    tub = tub + _servo_posts()
    tub = tub + span(P.PIN_POST_X, (P.PIVOT_Y - P.PIN_POST_HALF, P.PIVOT_Y + P.PIN_POST_HALF), (low, P.PIVOT_Z + P.PIN_POST_HALF))
    # fence that stops the battery sliding back under its strap; the front wall is the other stop
    (bx, by, bz), (hl, hw, _) = P.BATTERY_AT, P.BATTERY_HALF
    y0 = by - hl - P.FIT
    tub = tub + span((bx - hw, bx + hw), (y0 - P.WALL, y0), (low, bz))
    tub = soften(solid(tub), P.ROOT_R, at_mid(lambda p: p.Z > P.Z_BELLY - e and p.Y < -e), passes=3).solids()[0]
    for s in SIDES:
        tub = tub - span((s * (P.IN_X - P.OVER), s * P.FAR), (P.AXLE_Y - P.SHAFT_SLOT, P.AXLE_Y + P.SHAFT_SLOT), (P.WHEEL_R - P.SHAFT_SLOT, P.FAR))
    tub = tub - slot_y(P.SLOT_X, (P.IN_FRONT - P.ROOT_R, P.OVER), P.SLOT_Z - P.OVER, P.FAR, P.ROOT_R)
    tub = tub - rod_x(P.PIN_R, P.PIN_POST_X[0] - P.OVER, P.PIN_POST_X[1] + P.OVER, P.PIVOT_Y, P.PIVOT_Z)
    for at, half in ((P.BATTERY_AT, P.BATTERY_HALF), (P.RX_AT, P.RX_HALF), (P.ESC_AT, P.ESC_HALF)):
        tub = tub - _tie_slots(at, half[1])
    return solid(tub)


def _window_rows():
    keep = [(x, y, P.TRI_KEEP) for x, y in P.LID_SCREWS]
    keep += [(P.SWITCH_AT[0], P.SWITCH_AT[1] + d, P.TRI_KEEP + P.OVER) for d in (-P.SWITCH_EAR, 0, P.SWITCH_EAR)]
    for y, up in P.TRI_ROWS:
        for x in P.TRI_X:
            if all(math.hypot(x - a, y - b) > r for a, b, r in keep):
                yield x, y, up


def build_lid():
    z, e, r = (P.Z_RIM, P.Z_LID), P.EMBED, P.ROOT_R
    lid = span((-P.HALF_W, P.HALF_W), (P.Y_REAR, 0), z)
    lid = lid + span(P.CLIP_X, P.CLIP_Y, (P.Z_RIM + e, P.Z_LID + P.CLIP_H))
    x, y, zs = P.SWITCH_AT
    for s in SIDES:
        lid = lid + span((x - P.SWITCH_HALF_W, x + P.SWITCH_HALF_W), [y + s * v for v in P.SWITCH_POST], (P.Z_RIM, zs + P.SWITCH_UNDER))
    pad = span(P.MOTOR_PAD_X, P.MOTOR_PAD_Y, (P.WHEEL_R + P.MOTOR_HALF_Z + P.TOUCH, P.Z_RIM + e))
    # the clip carries no load and its foot runs into the windows, so it stays square
    lid = soften(solid(lid + both(pad)), r, at_mid(lambda p: not (P.CLIP_X[0] - e < p.X < P.CLIP_X[1] + e and P.CLIP_Y[0] - e < p.Y < P.CLIP_Y[1] + e)), passes=3).solids()[0]
    lid = lid - rod_x(P.CLIP_HOLE, *P.CLIP_X, sum(P.CLIP_Y) / 2, P.Z_LID + P.CLIP_H / 2)
    (sx0, sx1), (wx0, wx1), (wy0, wy1) = P.LID_SLOT_X, P.WINDOW_X, P.WINDOW_Y
    lid = lid - slab_z([(sx0, P.OVER), (sx0, wy1), (wx0, wy1), (wx0, wy0), (wx1, wy0), (wx1, wy1), (sx1, wy1), (sx1, P.OVER)],
                       0, P.Z_LID + e, r, only=(3, 4))
    # the switch body and its pins go through
    h, w = P.SWITCH_HOLE_HALF, P.SWITCH_POST[0]
    lid = lid - slab_z([(x - h, y - w), (x + h, y - w), (x + h, y + w), (x - h, y + w)], 0, P.FAR, r)
    w, h = P.TRI_W / 2, P.TRI_H / 2
    for tx, ty, up in _window_rows():
        lid = lid - slab_z([(tx - w, ty - up * h), (tx + w, ty - up * h), (tx, ty + up * h)], 0, P.Z_LID + e, P.TRI_R)
    return solid(lid)
