"""Swinging arm, saw blade, blade clamp, pivot pin and blade lock."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import rod_x, slab_x, solid, span
from .soften import soften


def build_arm():
    neck = slab_x(P.ARM_FRONT + P.ARM_BACK, P.ARM_X0, P.ARM_X1, P.ARM_EDGE_R)
    neck = neck + rod_x(P.HUB_R, P.ARM_HUB_X0, P.ARM_X1, P.PIVOT_Y, P.PIVOT_Z)
    neck = neck + rod_x(P.LOCK_EAR_R, P.LOCK_EAR_X0, P.ARM_X1, P.LOCK_Y, P.LOCK_Z)
    # the motor pad is open on the right, so its screws can be reached
    neck = neck - rod_x(P.HEAD_R, P.HEAD_X1, P.FAR, P.HEAD_Y, P.HEAD_Z)
    arm = solid(neck + rod_x(P.HEAD_R, P.HEAD_X0, P.HEAD_X1, P.HEAD_Y, P.HEAD_Z))
    arm = soften(arm, P.ROOT_R).solids()[0]
    arm = arm - rod_x(P.MOTOR_TAIL_R, P.HEAD_X0 - 1, P.HEAD_X1 + 1, P.HEAD_Y, P.HEAD_Z)
    arm = arm - rod_x(P.SPLINE_SCREW_R, P.ARM_HUB_X0 - 1, P.ARM_X1 + 1, P.PIVOT_Y, P.PIVOT_Z)
    arm = arm - rod_x(P.PIN_R + P.RUN, P.SPLINE_BORE_END, P.ARM_X1 + 1, P.PIVOT_Y, P.PIVOT_Z)
    return solid(arm - rod_x(P.LOCK_R + P.TOUCH, P.ARM_X0 - 5, P.ARM_X1 + 5, P.LOCK_Y, P.LOCK_Z))


def build_pin():
    return rod_x(P.PIN_R, P.PIN_X0, P.PIN_X1, P.PIVOT_Y, P.PIVOT_Z)


def build_blade():
    """50 x 10 mm multi wheel with six keyhole slots. Own frame: the origin is on the spin axis, on the motor side."""
    b = rod_x(P.DISC_R, -P.DISC_T, 0, 0, 0) - rod_x(P.DISC_BORE, -5, 5, 0, 0)
    w = P.SLOT_W / 2
    for k in range(P.SLOTS):
        a = math.radians(P.SLOT_PHASE + 360 * k / P.SLOTS)
        c, s = math.cos(a), math.sin(a)
        b = b - slab_x([(r * c - v * s, r * s + v * c) for r, v in ((P.KEY_AT, -w), (P.DISC_R + 2, -w), (P.DISC_R + 2, w), (P.KEY_AT, w))], -5, 5)
        b = b - rod_x(P.KEY_R, -5, 5, P.KEY_AT * c, P.KEY_AT * s)
    return solid(b)


def build_clamp():
    """Blue printed washer; its spigot centres the blade. Same frame as the blade."""
    c = rod_x(P.CLAMP_R, -P.DISC_T - P.CLAMP_T, -P.DISC_T, 0, 0)
    outer = c.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.X)[0]
    c = c.chamfer(P.CLAMP_EDGE, None, [outer])
    return solid(c + rod_x(P.SPIGOT_R, -P.DISC_T - 0.5, -P.SPIGOT_GAP, 0, 0) - rod_x(0.9, -9, 1, 0, 0))


def build_lock():
    """Pin through the arm and one keyhole of the blade."""
    x1 = P.ARM_X1 + P.TOUCH
    return solid(rod_x(P.LOCK_R, P.DISC_X0 - P.LOCK_OUT, x1 + 1, P.LOCK_Y, P.LOCK_Z) + rod_x(P.LOCK_KNOB_R, x1, x1 + P.LOCK_KNOB_T, P.LOCK_Y, P.LOCK_Z))
