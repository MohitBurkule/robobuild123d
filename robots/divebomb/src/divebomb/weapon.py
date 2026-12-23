"""Swinging arm with its gear sector, servo pinion, hooked blade, pivot pin and blade lock."""

from __future__ import annotations

import math

import build123d as bd
import numpy as np

from . import params as P
from .shapes import gear_x, rod_x, slab_x, solid, span


def _contact_deg():
    return math.degrees(math.atan2(P.SERVO_Z_AXIS - P.PIVOT_Z, P.SERVO_Y_AXIS - P.PIVOT_Y)) % 360


def build_arm():
    hy, hz, py, pz = P.HEAD_Y, P.HEAD_Z, P.PIVOT_Y, P.PIVOT_Z
    # S-bend outline read off the photo: head, straight neck, kink, lower limb, hub
    outline = [(hy + 8.2, hz + 3.4), (14.4, 56.0), (14.6, 46.0), (31.0, 37.4), (py + 6.2, pz + 3.6), (py, pz - 4.0),
               (py - 6.4, pz - 2.2), (21.0, 29.4), (4.6, 37.6), (0.9, 44.0), (0.4, 56.0), (hy - 8.4, hz - 3.0)]
    arm = slab_x(outline, P.ARM_X0, P.ARM_X1, fillet=1.2)
    arm = arm + rod_x(P.HEAD_R, P.ARM_X0, P.ARM_X1, hy, hz) + rod_x(P.HUB_R, P.ARM_X0, P.ARM_GEAR_X1, py, pz)
    # lightening slot in the neck, open on the outside face (the leads are taped over it)
    arm = arm - span((P.ARM_X0 - 1, P.ARM_X1 - P.WALL), (4.4, 10.6), (42.5, 53.0))
    c = _contact_deg()
    arm = arm + gear_x(P.ARM_GEAR_X0, P.ARM_GEAR_X1, py, pz, P.ARM_TEETH, P.GEAR_M, c, sector=(c - 14, c + P.SWING + 14),
                       root_r=P.HUB_R + 0.9)
    arm = arm - rod_x(P.AXLE_D / 2 + 0.12, P.ARM_X0 - 1, P.ARM_GEAR_X1 + 1, py, pz)
    arm = arm - rod_x(1.6, P.ARM_X0 - 1, P.ARM_X1 + 1, hy, hz)          # motor shaft end
    ly, lz = LOCK_POST
    return solid(arm - rod_x(1.55, P.ARM_X0 - 1, P.ARM_X1 + 1, ly, lz))


def build_pinion():
    """Servo gear on the output spline."""
    c = _contact_deg() + 180
    return gear_x(P.ARM_GEAR_X0, P.SERVO_FACE_X - 0.02, P.SERVO_Y_AXIS, P.SERVO_Z_AXIS, P.SERVO_TEETH, P.GEAR_M,
                  c + 180.0 / P.SERVO_TEETH, bore=1.1)


def build_pin():
    return rod_x(P.AXLE_D / 2, P.PIN_X0, P.PIN_X1, P.PIVOT_Y, P.PIVOT_Z)


# --- Blade: a one-tooth hooked bar. Outline in (s, n): s along its long straight edge, n toward that edge.
# The two back corners the motor hides in the photo are placed so the blade balances on the spin axis.
BLADE_OUTLINE = [(-9.0, 9.4), (17.0, 9.4), (19.0, 7.6), (18.4, 5.8), (15.8, 5.6), (12.2, 3.2), (10.79, -0.76),
                 (8.7, -6.48), (3.76, -10.48), (-3.32, -11.43), (-9.61, -8.95), (-13.0, -3.05), (-13.08, 3.05), (-12.0, 7.0)]
BLADE_WINDOWS = [[(-8.87, 6.49), (-1.84, 6.49), (-4.69, 4.21), (-7.35, 2.12), (-9.44, 2.31)],
                 [(1.6, 6.6), (12.0, 6.6), (9.2, 2.6), (8.2, 0.2), (6.0, 2.6)]]
LOCK_WINDOW, LOCK_R = (7.57, 4.29), 2.1    # largest round finger that fits the lower window


def sn(s, n):
    """Blade (s, n) to world (y, z)."""
    c, d = P.CHORD
    k = 1 / math.hypot(c, d)
    return P.HEAD_Y + k * (s * c - n * d), P.HEAD_Z + k * (s * d + n * c)


def build_blade():
    """In its own frame: the origin is on the spin axis at the motor face."""
    b = slab_x([sn(*q) for q in BLADE_OUTLINE], P.BLADE_X0, P.BLADE_X1, fillet=0.9)
    for w in BLADE_WINDOWS:
        b = b - slab_x([sn(*q) for q in w], P.BLADE_X0 - 1, P.BLADE_X1 + 1, fillet=0.6)
    b = b - rod_x(0.85, P.BLADE_X0 - 1, P.BLADE_X1 + 1, P.HEAD_Y, P.HEAD_Z)
    return solid(b)


# --- Blade lock: a post in the arm, round the motor, with a finger into the lower blade window
LOCK_POST = (9.6, 54.6)


def build_lock():
    y, z = LOCK_POST
    x_out = P.BLADE_X1 + 0.8
    fy, fz = sn(*LOCK_WINDOW)
    a = rod_x(1.5, P.ARM_X0 - 0.5, x_out + 2, y, z)
    d = np.array([fy - y, fz - z])
    d /= np.linalg.norm(d)
    n = np.array([-d[1], d[0]]) * 1.8
    q = [np.array([y, z]) - d * 1.5, np.array([fy, fz]) + d * 1.5]
    link = slab_x([tuple(q[0] + n), tuple(q[1] + n), tuple(q[1] - n), tuple(q[0] - n)], x_out, x_out + 2)
    return solid(a + link + rod_x(LOCK_R, P.BLADE_X0 + 0.4, x_out + 1, fy, fz))
