"""Swinging arm, saw, saw clamp, pivot pin and saw lock."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import rod_x, slab_x, solid, span
from .soften import soften


def _polar(r, v, deg):
    """(y, z) at radius r and sideways v from the spin axis."""
    a = math.radians(deg)
    return P.HEAD_Y + r * math.cos(a) - v * math.sin(a), P.HEAD_Z + r * math.sin(a) + v * math.cos(a)


def _bar(r0, r1, half, x0, x1):
    """Straight block along the lock direction."""
    d = P.LOCK_ANGLE
    return slab_x([_polar(r0, -half, d), _polar(r1, -half, d), _polar(r1, half, d), _polar(r0, half, d)], x0, x1)


def lock_direction():
    a = math.radians(P.LOCK_ANGLE)
    return [0, round(math.cos(a), 4), round(math.sin(a), 4)]


def build_arm():
    plate = slab_x(P.ARM_TOP + P.ARM_REAR, P.ARM_X0, P.ARM_X1, P.ARM_EDGE_R, bend=P.ARM_BEND)
    plate = plate + rod_x(P.HEAD_R, P.ARM_X0, P.ARM_X1, P.HEAD_Y, P.HEAD_Z)
    plate = plate + rod_x(P.HUB_R, P.ARM_X0, P.HUB_X1, P.PIVOT_Y, P.PIVOT_Z)
    arm = solid(plate + _bar(0, P.LOCK_EAR_R, P.LOCK_EAR_W / 2, P.ARM_X0, P.ARM_X1))
    arm = soften(arm, P.ROOT_R).solids()[0]
    g = P.SLIP
    arm = arm - _bar(P.LOCK_TONGUE_R - g, P.FAR, (P.LOCK_W - P.PIN_PRESS) / 2, P.LOCK_X0 - g, P.LOCK_X0 + P.LOCK_TONGUE_T + g)
    arm = arm - rod_x(P.MOTOR_TAIL_R, P.ARM_X0 - 1, P.ARM_X1 + 1, P.HEAD_Y, P.HEAD_Z)
    arm = arm - rod_x(P.SPLINE_SCREW_R, P.ARM_X0 - 1, P.HUB_X1 + 1, P.PIVOT_Y, P.PIVOT_Z)
    return solid(arm - rod_x(P.PIN_R, P.ARM_X0 - 1, P.SPLINE_BORE_END, P.PIVOT_Y, P.PIVOT_Z))


def build_pin():
    return rod_x(P.PIN_R, P.PIN_X0, P.SPLINE_BORE_END - P.TOUCH, P.PIVOT_Y, P.PIVOT_Z)


def build_saw():
    """Segmented saw with six keyhole slots. Own frame: the origin is on the spin axis, on the motor side."""
    b = rod_x(P.DISC_R, 0, P.DISC_T, 0, 0) - rod_x(P.DISC_BORE, -P.FAR, P.FAR, 0, 0)
    w = P.SLOT_W / 2
    for k in range(P.SLOTS):
        a = math.radians(P.SLOT_PHASE + 360 * k / P.SLOTS)
        c, s = math.cos(a), math.sin(a)
        out = P.DISC_R + P.OVER
        b = b - slab_x([(r * c - v * s, r * s + v * c) for r, v in ((P.KEY_AT, -w), (out, -w), (out, w), (P.KEY_AT, w))], -P.FAR, P.FAR)
        b = b - rod_x(P.KEY_R, -P.FAR, P.FAR, P.KEY_AT * c, P.KEY_AT * s)
    return solid(b)


def build_clamp():
    """Black printed washer; its spigot centres the saw. Same frame as the saw."""
    c = rod_x(P.CLAMP_R, P.DISC_T, P.DISC_T + P.CLAMP_T, 0, 0)
    outer = c.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.X)[-1]
    c = c.chamfer(P.CLAMP_EDGE, None, [outer])
    return solid(c + bd.Solid.make_cone(P.SPIGOT_R, P.SPIGOT_TIP_R, P.SPIGOT_H, bd.Plane(origin=(P.DISC_T, 0, 0), z_dir=(-1, 0, 0))))


def build_lock():
    """Bar behind the saw with a fin in one slot and a tongue in the arm head."""
    h = P.LOCK_W / 2
    r0 = P.LOCK_EAR_R + P.SLIP
    bar = _bar(r0, P.LOCK_ROOT_R, h, P.LOCK_X0, P.LOCK_X1) + _bar(r0, P.LOCK_BAR_R1, h, P.LOCK_X1 - P.LOCK_HANDLE_T, P.LOCK_X1)
    fin = _bar(r0, P.LOCK_BAR_R1, P.LOCK_FIN_W / 2, P.LOCK_X1 - P.EMBED, P.DISC_X1)
    tongue = _bar(P.LOCK_TONGUE_R, r0 + P.EMBED, h, P.LOCK_X0, P.LOCK_X0 + P.LOCK_TONGUE_T)
    return solid(bar + fin + tongue)
