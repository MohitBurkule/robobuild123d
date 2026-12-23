"""Disc, hub, shaft, the blue motor bracket and the white bearing block."""
import math

import build123d as bd

from . import params as P
from .shapes import box, ease, rod_x, rod_z, sheet_yz

TEETH = 2
SPIRAL_STEPS = 24
HOOK_R = 1.2            # inside radius at the root of the hook
TOOTH_REST_DEG = -50.0  # the front tooth parks low, as in the AWS74 photo
HOLE_R = 2.4            # four round holes: one takes the pit pin, all of them save weight
N_HOLES = 4
PILOT_FIT = 0.1
WRENCH_AT, WRENCH_R = 0.6, 0.8   # pin-wrench holes in the carrier: place along its radius, hole radius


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


def lock_angle():
    """One hole faces the pit pin when the disc is parked."""
    return math.degrees(math.atan2(P.LOCK_Z - P.AXIS_Z, P.LOCK_Y - P.AXIS_Y))


def disc():
    s = disc_outline() - flat_turn(bd.fillet(pilot(PILOT_FIT).vertices(), P.BLEND / 2))
    reach = math.hypot(P.LOCK_Z - P.AXIS_Z, P.LOCK_Y - P.AXIS_Y)
    for h in bd.PolarLocations(reach, N_HOLES, lock_angle()):
        s = s - h * bd.Circle(HOLE_R)
    return sheet_yz(s, -P.DISC_T / 2, P.DISC_T / 2, P.AXIS_Y, P.AXIS_Z)


def disc_hub():
    """Turned hub: flange on the bell, pilot with two flats through the disc."""
    h = rod_x(P.BELL_X, -P.DISC_T / 2, P.AXIS_Y, P.AXIS_Z, P.HUB_R)
    h = h + sheet_yz(flat_turn(pilot()), -P.DISC_T / 2, P.DISC_T / 2 - P.PILOT_SHY, P.AXIS_Y, P.AXIS_Z)
    return h - rod_x(P.BELL_X - 1, P.DISC_T, P.AXIS_Y, P.AXIS_Z, P.WM_SHAFT_R + P.SNUG / 4)


def disc_collar():
    x0 = P.DISC_T / 2
    c = rod_x(x0, x0 + P.COLLAR_T, P.AXIS_Y, P.AXIS_Z, P.HUB_R)
    return c - rod_x(x0 - 1, P.BB_X0, P.AXIS_Y, P.AXIS_Z, P.WM_SHAFT_R + P.SNUG / 4)


def weapon_shaft():
    end = P.BB_X0 + P.LIP_T + P.BRG_T + P.SHAFT_PAST
    return rod_x(P.WM_BASE_X + P.WALL, end, P.AXIS_Y, P.AXIS_Z, P.WM_SHAFT_R)


def _cup():
    """Side view of the bracket's cup round the bell: foot, front wall, rear wall with the pit pin boss."""
    z0 = P.PLATE_TOP - P.AXIS_Z

    def bar(y0, y1, z1):
        return bd.Pos((y0 + y1) / 2 - P.AXIS_Y, (z0 + z1) / 2) * bd.Rectangle(y1 - y0, z1 - z0)

    pin = bd.Pos(P.LOCK_Y - P.AXIS_Y, P.LOCK_Z - P.AXIS_Z)
    s = bar(P.BR_REAR_Y - P.BR_REAR_T, P.BR_FRONT_Y1, z0 + P.SLAB_T)
    s = s + bar(P.BR_FRONT_Y0, P.BR_FRONT_Y1, P.BR_FRONT_TOP - P.AXIS_Z)
    s = s + bar(P.BR_REAR_Y - P.BR_REAR_T, P.BR_REAR_Y, P.LOCK_Z - P.AXIS_Z) + pin * bd.Circle(P.LOCK_BOSS_R)
    return s - pin * bd.Circle(P.LOCK_PIN_R) - bd.Circle(P.WM_BELL_R + P.RUN)


def motor_bracket():
    z0, top = P.PLATE_TOP, P.PLATE_TOP + P.PILLAR_H
    # motor wall: ring round the motor base, straight sides down to the foot
    ring = bd.Circle(P.BR_RING_R) + bd.Pos(0, (z0 - P.AXIS_Z) / 2) * bd.Rectangle(2 * P.BR_RING_R, P.AXIS_Z - z0)
    b = sheet_yz(ring, P.BR_X0, P.WM_BASE_X, P.AXIS_Y, P.AXIS_Z) + sheet_yz(_cup(), P.BR_X0, P.BR_X1, P.AXIS_Y, P.AXIS_Z)
    r = P.PILLAR_R
    b = b + box(P.PILLAR_X - r, P.WM_BASE_X, P.PILLAR_Y - r, P.BR_FRONT_Y1, z0, top)
    b = b - rod_z(P.PILLAR_X, P.PILLAR_Y, top, P.AXIS_Z + P.BR_RING_R, r)          # room for the screw head
    lug = rod_z(P.LUG_X, P.LUG_Y, z0, z0 + P.LUG_T, r)
    b = b + lug + box(P.LUG_X - r, P.LUG_X + r, P.LUG_Y, P.BR_REAR_Y, z0, z0 + P.LUG_T)
    b = ease(b, (P.BLEND + P.SNUG, P.BLEND))
    b = b - rod_x(P.PILLAR_X - 2 * r, P.BR_X1 + 1, P.LOCK_Y, P.LOCK_Z, P.LOCK_PIN_R)
    return b - rod_z(P.WM_BASE_X + 1, P.AXIS_Y, z0 - 1, z0 + P.SLAB_T + 1, P.LEAD_HOLE_R)


def bearing_block():
    z0 = P.PLATE_TOP
    y0, y1 = P.BLOCK_SCREWS[1][1] - P.BOSS_R, P.FRONT_Y
    web = bd.Circle(P.BB_R)
    base = bd.make_face(bd.Polyline((y0 - P.AXIS_Y, z0 - P.AXIS_Z), (y1 - P.AXIS_Y, z0 - P.AXIS_Z), (P.BB_R, 0),
                                    (-P.BB_R, 0), close=True))
    plate = sheet_yz(web + base, P.BB_X0, P.BB_X1, P.AXIS_Y, P.AXIS_Z)
    r = P.BOSS_R + P.WALL / 2
    pads = [rod_z(x, y, z0, z0 + P.BB_FOOT_T, r) + box(P.BB_X0, x, y - r, y + r, z0, z0 + P.BB_FOOT_T)
            for x, y in P.BLOCK_SCREWS]
    b = ease(plate + pads, (P.BLEND + P.SNUG, P.BLEND))
    b = b - rod_x(P.BB_X0 + P.LIP_T, P.BB_X1 + 1, P.AXIS_Y, P.AXIS_Z, P.CARRIER_R)
    return b - rod_x(P.BB_X0 - 1, P.BB_X1, P.AXIS_Y, P.AXIS_Z, P.BRG_OD_R - P.SNUG)


def bearing_carrier():
    """Black insert pressed in the block: the 681X sits in its inner face, two pin-wrench holes in the outer one."""
    x0, x1 = P.BB_X0 + P.LIP_T, P.BB_X1 + P.CARRIER_PROUD
    c = rod_x(x0, x1, P.AXIS_Y, P.AXIS_Z, P.CARRIER_R)
    c = c - rod_x(x0 - 1, x0 + P.BRG_T, P.AXIS_Y, P.AXIS_Z, P.BRG_OD_R)
    c = c - rod_x(x0, x0 + P.BRG_T + P.RELIEF_T, P.AXIS_Y, P.AXIS_Z, P.RELIEF_R)
    for s in (-1, 1):
        c = c - rod_x(x1 - P.WALL, x1 + 1, P.AXIS_Y, P.AXIS_Z + s * WRENCH_AT * P.CARRIER_R, WRENCH_R)
    return c
