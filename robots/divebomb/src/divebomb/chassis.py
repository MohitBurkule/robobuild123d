"""Printed tub (with forks, cheeks and pivot blocks in one print), aluminium top plate and polycarbonate fork strips."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import hull, round_inside_corners, rod_x, rod_z, slab_x, solid, span

SIDES = (-1, 1)


def _sx(side, a, b):
    return tuple(sorted((side * a, side * b)))


def fork(x, tip_y, k, toe_y):
    """One ramp: flat on the bed, sloped top from the front wall to the toe."""
    top_y = tip_y - (P.Z_DECK - P.TIP_Z) / k
    prof = [(P.IN_FRONT, P.Z_BELLY), (toe_y, P.Z_BELLY), (toe_y, P.ramp(toe_y, tip_y, k))]
    if top_y > P.Y_FRONT:
        prof += [(top_y, P.Z_DECK), (P.IN_FRONT, P.Z_DECK)]
    else:
        prof += [(P.Y_FRONT, P.ramp(P.Y_FRONT, tip_y, k)), (P.IN_FRONT, P.ramp(P.Y_FRONT, tip_y, k))]
    return slab_x(prof, *x)


def fork_pocket(x, tip_y, k, y0, y1):
    """Lightening pocket under the strip."""
    w = P.WALL
    return span((x[0] + w, x[1] - w), (y0, y1), (P.Z_FLOOR, P.ramp(y0, tip_y, k) + 1))


def cheek_points(side):
    """Deflector between the side fork and the floor in front of the wheel (photo: flat faces, sharp outer corner)."""
    x = P.SIDE_FORK_X[1] - 1.0
    y0, z0 = P.WHEEL_R + P.FRONT_Y + 1.9, P.Z_BELLY
    ztop = P.ramp(y0 + 1.5, P.SIDE_TIP_Y, P.SIDE_K) - 1.2
    pts = [(x, y0, z0), (x, y0, ztop), (x, 63.0, z0), (x, 61.0, P.ramp(61.0, P.SIDE_TIP_Y, P.SIDE_K) - 1.2),
           (53.4, y0, z0), (53.4, y0, z0 + 2.2), (56.2, 37.5, z0), (56.2, 37.5, z0 + 1.2)]
    return [(side * a, b, c) for a, b, c in pts]


def _motor_cradle(side):
    yc = P.MOTOR_Y[side]
    x_in = P.MOTOR_X - P.MOTOR_TAIL
    y0, y1 = yc - P.MOTOR_HALF_Y, yc + P.MOTOR_HALF_Y
    seat = P.WHEEL_R - P.MOTOR_HALF_Z - 0.05
    block = span(_sx(side, x_in - P.FIT - P.WALL, P.IN_X), (max(P.IN_REAR, y0 - P.FIT - P.WALL), y1 + P.FIT + P.WALL), (P.Z_FLOOR, P.Z_DECK))
    pocket = span(_sx(side, x_in - P.FIT, P.IN_X), (y0 - P.FIT, y1 + P.FIT), (seat, P.Z_DECK))
    block = block - pocket
    # open the seat into cross ribs, and the tail wall for the terminals
    for x0, x1 in ((x_in + 1.8, x_in + 9.4), (x_in + 11.2, x_in + 18.8)):
        block = block - span(_sx(side, x0, x1), (y0 + 0.4, y1 - 0.4), (P.Z_FLOOR, seat))
    return block - span(_sx(side, x_in - 3, x_in), (yc - 3.2, yc + 3.2), (P.Z_FLOOR + 1.5, P.Z_DECK))


def _axle_bores(side):
    """(y, inner end of the boss, bore radius) of every axle boss on one side."""
    out = [(P.IDLER_Y, P.AXLE_IN, P.AXLE_D / 2)]
    if side > 0:
        return out + [(P.FRONT_Y, P.AXLE_IN, P.AXLE_D / 2)]
    return out + [(P.REAR_Y, P.LIVE_AXLE_IN, P.AXLE_D / 2 + 0.12)]


def _servo_cradle():
    """Two end posts slotted for the servo ears plus floor ribs; the plate closes the top."""
    f, w = P.FIT, P.WALL
    ear_x0, ear_x1 = P.SERVO_X - P.SERVO_EAR_Z1, P.SERVO_X - P.SERVO_EAR_Z0
    y0, y1 = P.SERVO_Y - P.SERVO_HALF_L, P.SERVO_Y + P.SERVO_HALF_L
    e0, e1 = P.SERVO_Y - P.SERVO_EAR, P.SERVO_Y + P.SERVO_EAR
    bottom = P.SERVO_Z_AXIS - P.SERVO_HALF_T - 0.05
    out = None
    for a, b in ((e0 + 0.6, y0 - f), (y1 + f, P.IN_FRONT)):
        post = span((ear_x0 - f - w, ear_x1 + f + 2.4), (a, b), (P.Z_FLOOR, P.Z_DECK - 0.4))
        post = post - span((ear_x0 - f, ear_x1 + f), (e0 - f, e1 + f), (bottom, P.Z_DECK))
        out = post if out is None else out + post
    back = P.SERVO_X + P.SERVO_HALF_H + f
    for x in (P.SERVO_FACE_X + 3.6, back - 5):
        out = out + span((x, x + w), (y0 + 3, y1 - 1), (P.Z_FLOOR, bottom))
    return out + span((back, back + w), (y0 + 5, y1 - 3), (P.Z_FLOOR, P.Z_DECK - 4))


def _battery_rails():
    """Cross rails under the pack, two stops in front of it and one at each end; the lid holds it down."""
    (x, y, z), (hx, hy, hz), f, w = P.BATTERY_AT, P.BATTERY_HALF, P.FIT, P.WALL
    front, seat, top = y + hy + f, z - hz - 0.05, z + 2.0
    out = None
    for dx in (-13.0, 11.4):
        r = span((x + dx, x + dx + w), (P.IN_REAR, front + w), (P.Z_FLOOR, seat)) + span((x + dx, x + dx + w), (front, front + w), (P.Z_FLOOR, top))
        out = r if out is None else out + r
    right = x + hx + f
    out = out + span((right, right + w), (P.IN_REAR, y + 2), (P.Z_FLOOR, top))
    for y0 in (P.IN_REAR, y + hy - 3.2):    # left end stops, either side of the live axle head
        out = out + span((-P.IN_X, x - hx - f), (y0, y0 + 2.4), (P.Z_FLOOR, top))
    return out


def _switch_posts():
    x, y, z = P.SWITCH_AT
    out = None
    for dy in (-7.5, 7.5):
        s = span((x - 2.6, x + 2.6), (y + dy - (2.0 if dy > 0 else 2.6), y + dy + (2.6 if dy > 0 else 2.0)), (z - 6.5, z + 1.7))
        # carry it out to the side wall
        s = s + span((x + 2.0, P.IN_X), (y + dy - 1.2, y + dy + 1.2), (z - 6.5, z + 1.7))
        out = s if out is None else out + s
    return out


def _pivot_block(x, foot_z, back):
    y0, y1, r = P.Y_FRONT - P.WALL, P.BLOCK_Y1, 2.5
    pts = [(y0, foot_z), (y1 - 3.5, foot_z) if back else (y1, foot_z), (y1, foot_z + 7), (y1, P.BLOCK_Z1 - r),
           (y1 - r, P.BLOCK_Z1), (y0 + r, P.BLOCK_Z1), (y0, P.BLOCK_Z1 - r)]
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    return slab_x(pts, *x)


def build_tub():
    tub = span((-P.HALF_W, P.HALF_W), (P.Y_REAR, P.Y_FRONT), (P.Z_BELLY, P.Z_DECK))
    tub = tub - span((-P.IN_X, P.IN_X), (P.IN_REAR, P.IN_FRONT), (P.Z_FLOOR, P.Z_DECK + 1))

    for s in SIDES:
        tub = tub + _motor_cradle(s)
        # shaft slot, open to the rim so the gearmotor drops in
        ym = P.MOTOR_Y[s]
        tub = tub - span(_sx(s, P.IN_X - 1, P.HALF_W + 1), (ym - 1.9, ym + 1.9), (P.WHEEL_R - 1.9, P.Z_DECK + 1))
        for y, x_in, _ in _axle_bores(s):
            tub = tub + rod_x(P.AXLE_BOSS_R, s * x_in, s * (P.GEAR_X0 - 0.4), y, P.WHEEL_R)
        tub = tub + span(_sx(s, *P.CLIP_X), P.CLIP_Y, (P.Z_DECK - 4, P.CLIP_Z))
    for x, y in P.PLATE_SCREWS:
        tub = tub + (rod_z(min(2.7, abs(x) - 39.0) if x == P.PLATE_SCREWS[0][0] else 2.7, x, y, P.Z_FLOOR, P.Z_DECK) & span((-P.IN_X, P.IN_X), (P.IN_REAR, P.IN_FRONT), (0, 30)))
    tub = tub + _servo_cradle() + _battery_rails() + _switch_posts()

    for s in SIDES:
        x = _sx(s, *P.SIDE_FORK_X)
        tub = tub + fork(x, P.SIDE_TIP_Y, P.SIDE_K, P.SIDE_TOE_Y)
        tub = tub - fork_pocket(x, P.SIDE_TIP_Y, P.SIDE_K, 49.0, 57.0) - fork_pocket(x, P.SIDE_TIP_Y, P.SIDE_K, 58.6, 65.5)
        pts = cheek_points(s)
        tub = tub + hull(pts)
        cav = hull(pts, wall=P.WALL, open_down=1.0) & span(_sx(s, P.SIDE_FORK_X[1], 70), (0, 90), (0, 30))
        tub = tub - cav
    tub = tub + fork(P.MID_FORK_X, P.MID_TIP_Y, P.MID_K, P.MID_TOE_Y)
    tub = tub - fork_pocket(P.MID_FORK_X, P.MID_TIP_Y, P.MID_K, 51.0, 58.0)

    # pivot blocks in front of the front wall; the right one is hollowed from the front as in the photo
    tub = tub + _pivot_block(P.BLOCK_R_X, P.Z_BELLY, False) + _pivot_block(P.BLOCK_L_X, P.Z_BELLY + 6, True)
    bx = P.BLOCK_R_X
    tub = tub - span((bx[0] + P.WALL + 1, bx[1] - P.WALL - 1), (P.IN_FRONT + 3.4, P.BLOCK_Y1 + 0.5), (P.ramp(37.5, P.MID_TIP_Y, P.MID_K) + 0.4, P.PIVOT_Z - 3.0))
    # slot for the arm gear sector through the front wall
    r_clear = P.GEAR_M * P.ARM_TEETH / 2 + 1.6
    tub = tub - (rod_x(r_clear, P.ARM_GEAR_X0 - 0.8, P.BLOCK_R_X[0], P.PIVOT_Y, P.PIVOT_Z)
                 & span((-20, 0), (P.IN_FRONT - 1, P.Y_FRONT + 0.01), (0, 40)))
    # bores
    tub = tub - rod_x(P.AXLE_D / 2, P.PIN_X0, P.PIN_X1, P.PIVOT_Y, P.PIVOT_Z)
    for s in SIDES:
        for y, x_in, r in _axle_bores(s):
            tub = tub - rod_x(r, s * (x_in + (0.8 if x_in == P.AXLE_IN else -1)), s * (P.HALF_W + 3), y, P.WHEEL_R)
    # cable-tie slots for the weapon ESC
    ex, ey, _ = P.ESC_AT
    for sy in SIDES:
        tub = tub - span((ex - 1.5, ex + 1.5), (ey + sy * 6.4, ey + sy * 8.0), (0, P.Z_FLOOR + 1))
    return solid(tub)


def build_top_plate():
    """0.8 mm aluminium lid: front corner tabs, side notches, switch notch, arm gear slot, lead hole."""
    def rect(x, y):
        return span(x, y, (P.Z_DECK, P.Z_TOP))
    p = rect((-P.HALF_W, P.HALF_W), (P.Y_REAR, P.Y_FRONT - 0.7))
    for x in ((-P.CLIP_X[0] + 0.15, -29.6), (33.0, P.CLIP_X[0] - 0.15)):
        p = p + rect(x, (20, P.Y_FRONT + 1.0))
    cuts = [rect((-50, -39.2), (-9.0, 0.8)),                                              # left side notch (photo)
            rect((P.SWITCH_AT[0] - 2.4, 50), (5.2, 18.6)),                                # switch lever notch (photo), also clears one switch screw
            rod_z(2.1, P.SWITCH_AT[0], P.SWITCH_AT[1] - 7.5, 0, 40),                       # driver hole, other switch screw
            rect((P.ARM_GEAR_X0 - 0.8, P.SERVO_FACE_X + 0.4), (P.SERVO_Y_AXIS - 8.4, 40)),  # gears
            rect(P.LEAD_HOLE[:2], P.LEAD_HOLE[2:])]
    cuts += [rect((b[0] - 0.15, b[1] + 0.15), (P.IN_FRONT - 0.15, 40)) for b in (P.BLOCK_L_X, P.BLOCK_R_X)]
    cuts += [rect(_sx(s, P.CLIP_X[0] - 0.15, 60), (P.CLIP_Y[0] - 0.15, 40)) for s in SIDES]
    for c in cuts:
        p = p - c
    return round_inside_corners(solid(p), 0.6)


def build_strip(which):
    """Clear polycarbonate strip: lies on the ramp, its free end is the floor lip."""
    if which == "mid":
        x, tip, k, y0 = P.MID_FORK_X, P.MID_TIP_Y, P.MID_K, P.MID_STRIP_Y0
    else:
        x, tip, k, y0 = _sx(-1 if which == "l" else 1, *P.SIDE_FORK_X), P.SIDE_TIP_Y, P.SIDE_K, P.SIDE_STRIP_Y0
    n = 1 / math.hypot(1, k)
    dy, dz = P.STRIP_T * k * n, P.STRIP_T * n
    return slab_x([(y0, P.ramp(y0, tip, k)), (tip, P.TIP_Z), (tip + dy, P.TIP_Z + dz), (y0 + dy, P.ramp(y0, tip, k) + dz)],
                  x[0] + 0.5, x[1] - 0.5)
