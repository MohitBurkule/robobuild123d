"""Disc, hub, shaft, the blue motor bracket and the white bearing block."""
import math

import build123d as bd

from . import params as P
from .shapes import box, ease, prism_x, rod_x, rod_z, round_notches

HOOK_R = 1.2            # inside radius where the tooth leaves the round body
PIN_HOLE_R = P.LOCK_PIN_R + 0.35     # the pit pin's hole
BALANCE_AT = (-55, 0, 55)            # balance holes, degrees either side of the heavy (tooth) side
PILOT_FIT = 0.1
WRENCH_AT, WRENCH_R = 0.6, 0.8   # pin-wrench holes in the carrier: place along its radius, hole radius


def _polar(r, deg):
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def disc_outline():
    """Round body with one long tooth that tapers to a blunt tip on the TIP_R circle, parked forward and down."""
    root = P.ROOT_R - P.DISC_T / 2          # starts inside the round body, so the two always join
    half = math.degrees(math.asin(P.TOOTH_TIP_W / 2 / P.TIP_R))
    pts = [_polar(root, P.TOOTH_FRONT), _polar(P.TIP_R, P.TOOTH_DEG + half), _polar(P.TIP_R, P.TOOTH_DEG - half),
           _polar(root, P.TOOTH_BACK)]
    return round_notches(bd.Circle(P.ROOT_R) + bd.make_face(bd.Polyline(*pts, close=True)), HOOK_R)


def pilot(clear=0.0):
    return bd.Circle(P.PILOT_R + clear) & bd.Rectangle(2 * (P.PILOT_FLAT + clear), 4 * P.PILOT_R)


def flat_turn(sketch):
    """Turn the drive flats square to the two disc screws, which sit at 45 deg."""
    return bd.Rot(0, 0, -45) * sketch


def lock_angle():
    """One hole faces the pit pin when the disc is parked."""
    return math.degrees(math.atan2(P.LOCK_Z - P.AXIS_Z, P.LOCK_Y - P.AXIS_Y))


def balance_holes(sketch, reach):
    """Three round holes on the tooth's side, just large enough to bring the mass centre back on the shaft."""
    c = sketch.center(bd.CenterOf.MASS)
    moment, heavy = sketch.area * math.hypot(c.X, c.Y), math.degrees(math.atan2(c.Y, c.X))
    r = math.sqrt(moment / (math.pi * reach * sum(math.cos(math.radians(a)) for a in BALANCE_AT)))
    return [bd.Pos(*_polar(reach, heavy + a)) * bd.Circle(r) for a in BALANCE_AT]


def disc():
    s = disc_outline() - flat_turn(bd.fillet(pilot(PILOT_FIT).vertices(), P.BLEND / 2))
    reach = math.hypot(P.LOCK_Z - P.AXIS_Z, P.LOCK_Y - P.AXIS_Y)
    s = s - bd.Pos(*_polar(reach, lock_angle())) * bd.Circle(PIN_HOLE_R)
    s = s - balance_holes(s, (P.PILOT_R + P.ROOT_R) / 2)      # midway between bore and rim
    return prism_x(s, -P.DISC_T / 2, P.DISC_T / 2, (P.AXIS_Y, P.AXIS_Z))


def disc_hub():
    """Turned hub: flange on the bell, pilot with two flats through the disc."""
    h = rod_x(P.HUB_R, P.BELL_X, -P.DISC_T / 2, P.AXIS_Y, P.AXIS_Z)
    h = h + prism_x(flat_turn(pilot()), -P.DISC_T / 2, P.DISC_T / 2 - P.PILOT_SHY, (P.AXIS_Y, P.AXIS_Z))
    return h - rod_x(P.WM_SHAFT_R + P.SNUG / 4, P.BELL_X - 1, P.DISC_T, P.AXIS_Y, P.AXIS_Z)


def disc_collar():
    x0 = P.DISC_T / 2
    c = rod_x(P.HUB_R, x0, x0 + P.COLLAR_T, P.AXIS_Y, P.AXIS_Z)
    return c - rod_x(P.WM_SHAFT_R + P.SNUG / 4, x0 - 1, P.BB_X0, P.AXIS_Y, P.AXIS_Z)


def weapon_shaft():
    end = P.BB_X0 + P.LIP_T + P.BRG_T + P.SHAFT_PAST
    return rod_x(P.WM_SHAFT_R, P.WM_BASE_X + P.WALL, end, P.AXIS_Y, P.AXIS_Z)


def _bar(y0, y1, z0, z1):
    """Rectangle in the bracket's side view, by robot coordinates."""
    return bd.Pos((y0 + y1) / 2 - P.AXIS_Y, (z0 + z1) / 2 - P.AXIS_Z) * bd.Rectangle(y1 - y0, z1 - z0)


def _cup():
    """Side view of the bracket's cup round the bell, filled in: foot, front wall, rear wall with the pit pin boss."""
    z0, back = P.PLATE_TOP, P.BR_REAR_Y - P.BR_REAR_T
    pin = bd.Pos(P.LOCK_Y - P.AXIS_Y, P.LOCK_Z - P.AXIS_Z)
    s = _bar(back, P.BR_FRONT_Y1, z0, P.LOCK_Z) + _bar(P.AXIS_Y, P.BR_FRONT_Y1, z0, z0 + P.PILLAR_H)
    return s + pin * bd.Circle(P.LOCK_BOSS_R)


def _bell_room():
    """What the bell turns in: a box open upwards and to the disc, its closed corners rounded."""
    z0 = P.PLATE_TOP + P.SLAB_T
    c = box(P.WM_BASE_X, 0, P.BR_REAR_Y, P.BR_FRONT_Y0, z0, P.AXIS_Z + 2 * P.BR_RING_R)
    c = c.fillet(P.PLAN_R, c.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0])
    return c.fillet(P.BLEND, c.faces().sort_by(bd.Axis.X)[0].edges())


def _motor_wall():
    """End wall of the cup with a ring round the motor base, cut away in front for the pillar screw."""
    z0, top, back = P.PLATE_TOP, P.PLATE_TOP + P.PILLAR_H, P.BR_REAR_Y - P.BR_REAR_T
    s = bd.Circle(P.BR_RING_R) - _bar(P.PILLAR_Y - P.HEAD_ROOM, P.FRONT_Y + P.BR_RING_R, top, top + 2 * P.BR_RING_R)
    s = s + _bar(back, P.BR_FRONT_Y1, z0, P.LOCK_Z) + _bar(P.AXIS_Y, P.BR_FRONT_Y1, z0, top)
    s = s + _bar(P.BR_REAR_Y - P.BR_REAR_T, P.AXIS_Y, z0, P.LOCK_Z + P.LOCK_BOSS_R)         # no valley between ring and pin boss
    return round_notches(s + bd.Pos(P.LOCK_Y - P.AXIS_Y, P.LOCK_Z - P.AXIS_Z) * bd.Circle(P.LOCK_BOSS_R), P.PLAN_R)


def _lug():
    """Rear screw lug: a foot in side view, flared into the rear wall in plan."""
    z0, back, r = P.PLATE_TOP, P.BR_REAR_Y - P.BR_REAR_T, P.PILLAR_R
    foot = _bar(P.LUG_Y - r, P.BR_REAR_Y, z0, z0 + P.LUG_T) + _bar(back, P.BR_REAR_Y, z0, P.LOCK_Z)
    wide = bd.Pos((P.BR_X0 + P.BR_X1) / 2, (back + P.BR_REAR_Y) / 2) * bd.Rectangle(P.BR_X1 - P.BR_X0, P.BR_REAR_T)
    neck = bd.Pos(P.LUG_X, (P.LUG_Y + back) / 2) * bd.Rectangle(2 * r, back - P.LUG_Y)
    plan = round_notches(wide + neck + bd.Pos(P.LUG_X, P.LUG_Y) * bd.Circle(r), P.PLAN_R)
    return prism_x(round_notches(foot, P.BLEND), P.BR_X0, P.BR_X1, (P.AXIS_Y, P.AXIS_Z)) & bd.Pos(0, 0, z0) * bd.extrude(plan, P.LOCK_Z - z0)


def motor_bracket():
    b = prism_x(_motor_wall(), P.BR_X0, P.WM_BASE_X, (P.AXIS_Y, P.AXIS_Z)) + prism_x(_cup(), P.BR_X0, P.BR_X1, (P.AXIS_Y, P.AXIS_Z))
    b = b - _bell_room() + _lug()
    b = b - rod_x(P.LOCK_PIN_R, P.BR_X0 - 1, P.BR_X1 + 1, P.LOCK_Y, P.LOCK_Z)
    return b - rod_z(P.LEAD_HOLE_R, P.PLATE_TOP - 1, P.PLATE_TOP + P.PLAN_R + P.SLAB_T, P.LEAD_X, P.AXIS_Y)


def bearing_block():
    z0, r = P.PLATE_TOP, P.BOSS_R + P.WALL / 2
    y0, y1 = P.BLOCK_SCREWS[1][1] - r, P.FRONT_Y
    base = bd.make_face(bd.Polyline((y0 - P.AXIS_Y, z0 - P.AXIS_Z), (y1 - P.AXIS_Y, z0 - P.AXIS_Z), (P.BB_R, 0),
                                    (-P.BB_R, 0), close=True))
    b = prism_x(bd.Circle(P.BB_R) + base, P.BB_X0, P.BB_X1, (P.AXIS_Y, P.AXIS_Z))
    for x, y in P.BLOCK_SCREWS:
        pad = bd.Pos((P.BB_X0 + x + r) / 2, y) * bd.Rectangle(x + r - P.BB_X0, 2 * r)
        pad = bd.fillet(pad.vertices().group_by(bd.Axis.X)[-1], r - P.SNUG)
        b = b + bd.Pos(0, 0, z0) * bd.extrude(pad, P.BB_FOOT_T)
    b = ease(b, (P.BLEND,))
    b = b - rod_x(P.CARRIER_R, P.BB_X0 + P.LIP_T, P.BB_X1 + 1, P.AXIS_Y, P.AXIS_Z)
    return b - rod_x(P.BRG_OD_R - P.SNUG, P.BB_X0 - 1, P.BB_X1, P.AXIS_Y, P.AXIS_Z)


def foam_block():
    """Soft foam between the receiver board on the floor and the ESC under the lid: closing the lid clamps both."""
    x, y = P.FOAM
    return box(P.ESC_X - x / 2, P.ESC_X + x / 2, P.ESC_Y - y / 2, P.ESC_Y + y / 2, P.RX_Z + P.RX_H, P.TUB_TOP - P.ESC_T)


def bearing_block():
    z0 = P.PLATE_TOP
    y0, y1 = P.BLOCK_SCREWS[1][1] - P.BOSS_R, P.FRONT_Y
    web = bd.Circle(P.BB_R)
    base = bd.make_face(bd.Polyline((y0 - P.AXIS_Y, z0 - P.AXIS_Z), (y1 - P.AXIS_Y, z0 - P.AXIS_Z), (P.BB_R, 0),
                                    (-P.BB_R, 0), close=True))
    plate = prism_x(web + base, P.BB_X0, P.BB_X1, (P.AXIS_Y, P.AXIS_Z))
    r = P.BOSS_R + P.WALL / 2
    pads = [rod_z(r, z0, z0 + P.BB_FOOT_T, x, y) + box(P.BB_X0, x, y - r, y + r, z0, z0 + P.BB_FOOT_T)
            for x, y in P.BLOCK_SCREWS]
    b = ease(plate + pads, (P.BLEND,))
    b = b - rod_x(P.CARRIER_R, P.BB_X0 + P.LIP_T, P.BB_X1 + 1, P.AXIS_Y, P.AXIS_Z)
    return b - rod_x(P.BRG_OD_R - P.SNUG, P.BB_X0 - 1, P.BB_X1, P.AXIS_Y, P.AXIS_Z)


def bearing_carrier():
    """Black insert pressed in the block: the 681X sits in its inner face, two pin-wrench holes in the outer one."""
    x0, x1 = P.BB_X0 + P.LIP_T, P.BB_X1 + P.CARRIER_PROUD
    c = rod_x(P.CARRIER_R, x0, x1, P.AXIS_Y, P.AXIS_Z)
    c = c - rod_x(P.BRG_OD_R, x0 - 1, x0 + P.BRG_T, P.AXIS_Y, P.AXIS_Z)
    c = c - rod_x(P.RELIEF_R, x0, x0 + P.BRG_T + P.RELIEF_T, P.AXIS_Y, P.AXIS_Z)
    for s in (-1, 1):
        c = c - rod_x(WRENCH_R, x1 - P.WALL, x1 + 1, P.AXIS_Y, P.AXIS_Z + s * WRENCH_AT * P.CARRIER_R)
    return c
