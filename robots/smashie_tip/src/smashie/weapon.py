"""Disc, hub, shaft, the blue motor bracket and the white bearing block."""
import math

import build123d as bd

from . import params as P
from .shapes import box, rod_x, rod_z, sheet_yz, side

TEETH = 2
SPIRAL_STEPS = 24
HOOK_R = 1.2            # inside radius at the root of the hook
TOOTH_REST_DEG = -50.0  # the front tooth parks low, as in the AWS74 photo
SLOT_R = 10.0           # lightening slots: mid radius, half width, half length in degrees
SLOT_W = 4.6
SLOT_DEG = 20.0
N_SLOTS = 4
SCREW_WEB = 0.1


def disc_outline():
    """Two-tooth snail: each half turn grows from ROOT_R to TIP_R, then steps back radially into a hook."""
    pts, step = [], 180 / SPIRAL_STEPS
    for t in range(TEETH):
        for i in range(SPIRAL_STEPS + 1):
            a = math.radians(180 * t + step * i + TOOTH_REST_DEG)
            r = P.TIP_R - (P.TIP_R - P.ROOT_R) * i / SPIRAL_STEPS
            pts.append((r * math.cos(a), r * math.sin(a)))
    n = SPIRAL_STEPS + 1
    a, b = pts[:n], pts[n:]
    edges = [bd.Spline(*a), bd.Line(a[-1], b[0]), bd.Spline(*b), bd.Line(b[-1], a[0])]
    face = bd.make_face(bd.Curve() + edges)
    roots = [v for v in face.vertices() if math.hypot(v.X, v.Y) < (P.ROOT_R + P.TIP_R) / 2]
    return bd.fillet(roots, HOOK_R)


def pilot(clear=0.0):
    return bd.Circle(P.PILOT_R + clear) & bd.Rectangle(2 * (P.PILOT_FLAT + clear), 4 * P.PILOT_R)


def flat_turn(sketch):
    """Turn the drive flats square to the two disc screws, which sit at 45 deg."""
    return bd.Rot(0, 0, -45) * sketch


def disc():
    s = disc_outline() - flat_turn(bd.fillet(pilot(SCREW_WEB).vertices(), P.BLEND / 2))
    arc = bd.CenterArc((0, 0), SLOT_R, -SLOT_DEG, 2 * SLOT_DEG)
    slot = bd.SlotArc(arc, SLOT_W)
    for h in bd.PolarLocations(0, N_SLOTS, 45 + TOOTH_REST_DEG):
        s = s - h * slot
    return sheet_yz(s, -P.DISC_T / 2, P.DISC_T / 2, P.AXIS_Y, P.AXIS_Z)


def disc_hub():
    """Turned hub: flange on the bell, pilot with two flats through the disc."""
    h = rod_x(P.BELL_X, -P.DISC_T / 2, P.AXIS_Y, P.AXIS_Z, P.HUB_R)
    h = h + sheet_yz(flat_turn(pilot()), -P.DISC_T / 2, P.DISC_T / 2 - SCREW_WEB, P.AXIS_Y, P.AXIS_Z)
    return h - rod_x(P.BELL_X - 1, P.DISC_T, P.AXIS_Y, P.AXIS_Z, P.WM_SHAFT_R + P.SNUG / 4)


def disc_collar():
    x0 = P.DISC_T / 2
    c = rod_x(x0, x0 + P.COLLAR_T, P.AXIS_Y, P.AXIS_Z, P.HUB_R)
    return c - rod_x(x0 - 1, P.BB_X0, P.AXIS_Y, P.AXIS_Z, P.WM_SHAFT_R + P.SNUG / 4)


def weapon_shaft():
    return rod_x(P.WM_BASE_X + P.WALL, P.BB_X0 + P.LIP_T + P.BRG_T, P.AXIS_Y, P.AXIS_Z, P.WM_SHAFT_R)


def motor_bracket():
    y0, y1, z0 = P.BR_REAR_Y - P.WALL, P.BR_FRONT_Y1, P.PLATE_TOP
    foot = box(P.BR_X0, P.BR_X1, y0, y1, z0, z0 + P.SLAB_T)
    # motor wall: ring round the motor base, straight sides down to the foot
    ring = bd.Circle(P.BR_RING_R) + bd.Pos(0, (z0 - P.AXIS_Z) / 2) * bd.Rectangle(2 * P.BR_RING_R, P.AXIS_Z - z0)
    wall = sheet_yz(ring, P.BR_X0, P.WM_BASE_X, P.AXIS_Y, P.AXIS_Z)
    front = box(P.BR_X0, P.BR_X1, P.BR_FRONT_Y0, y1, z0, P.BR_FRONT_TOP) + box(P.BR_X0, P.BR_X1, P.FRONT_Y, y1, P.BR_SKIRT_Z, z0)
    rear = box(P.BR_X0, P.WM_X, y0, y0 + P.WALL, z0, P.BR_FRONT_TOP)
    pillar = rod_z(P.PILLAR_X, P.PILLAR_Y, z0, z0 + P.PILLAR_H, P.PILLAR_R)
    b = foot + wall + front + rear + pillar
    b = b - rod_x(P.WM_BASE_X, P.BR_X1 + 1, P.AXIS_Y, P.AXIS_Z, P.WM_BELL_R + P.RUN)
    return b - rod_z(P.WM_BASE_X + 1, P.AXIS_Y, z0 - 1, z0 + P.SLAB_T + 1, P.LEAD_HOLE_R)


def bearing_block():
    z0 = P.PLATE_TOP
    y0, y1 = P.BLOCK_SCREWS[1][1] - P.BOSS_R, P.FRONT_Y
    web = bd.Circle(P.BB_R)
    base = bd.make_face(bd.Polyline((y0 - P.AXIS_Y, z0 - P.AXIS_Z), (y1 - P.AXIS_Y, z0 - P.AXIS_Z), (P.BB_R, 0),
                                    (-P.BB_R, 0), close=True))
    plate = sheet_yz(web + base, P.BB_X0, P.BB_X1, P.AXIS_Y, P.AXIS_Z)
    pads = [rod_z(x, y, z0, z0 + P.BB_FOOT_T, P.BOSS_R + P.WALL / 2) +
            box(P.BB_X0, x, y - P.BOSS_R, y + P.BOSS_R, z0, z0 + P.BB_FOOT_T) for x, y in P.BLOCK_SCREWS]
    b = plate + pads
    b = b - rod_x(P.BB_X0 + P.LIP_T, P.BB_X1 + 1, P.AXIS_Y, P.AXIS_Z, P.CARRIER_R)
    a = math.radians(P.LOCK_DEG)
    pin = (P.AXIS_Y + P.LOCK_R * math.cos(a), P.AXIS_Z + P.LOCK_R * math.sin(a))
    b = b - rod_x(P.BB_X0 - 1, P.BB_X1 + 1, *pin, P.LOCK_PIN_R)
    return b - rod_x(P.BB_X0 - 1, P.BB_X1, P.AXIS_Y, P.AXIS_Z, P.BRG_OD_R - P.SNUG)


def bearing_carrier():
    """Black insert pressed in the block: the 681X sits in its inner face, two pin-wrench holes in the outer one."""
    x0, x1 = P.BB_X0 + P.LIP_T, P.BB_X1 + P.CARRIER_PROUD
    c = rod_x(x0, x1, P.AXIS_Y, P.AXIS_Z, P.CARRIER_R)
    c = c - rod_x(x0 - 1, x0 + P.BRG_T, P.AXIS_Y, P.AXIS_Z, P.BRG_OD_R)
    for s in (-1, 1):
        c = c - rod_x(x1 - P.BRG_T, x1 + 1, P.AXIS_Y, P.AXIS_Z + s * P.CARRIER_R / 2, 1)
    return c


def bearing():
    x0 = P.BB_X0 + P.LIP_T
    return rod_x(x0, x0 + P.BRG_T, P.AXIS_Y, P.AXIS_Z, P.BRG_OD_R) - rod_x(x0 - 1, x0 + P.BB_T, P.AXIS_Y, P.AXIS_Z, P.WM_SHAFT_R)
