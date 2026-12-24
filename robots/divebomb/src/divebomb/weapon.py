"""Swinging arm with its gear sector, servo pinion, hooked blade, pivot pin and blade lock."""

from __future__ import annotations

import math

import build123d as bd
import numpy as np

from robot.cad.rounding import at_mid, blend

from . import params as P
from .shapes import gear_x, rod_x, slab_x, solid, span


def _contact_deg():
    return math.degrees(math.atan2(P.SERVO_Z_AXIS - P.PIVOT_Z, P.SERVO_Y_AXIS - P.PIVOT_Y)) % 360


def build_arm():
    hy, hz, py, pz = P.HEAD_Y, P.HEAD_Z, P.PIVOT_Y, P.PIVOT_Z
    plain = [i for i in range(len(P.ARM_OUTLINE)) if i not in P.ARM_BENDS]
    arm = slab_x(P.ARM_OUTLINE, P.ARM_X0, P.ARM_X1, fillet=P.ARM_EDGE_R, only=plain)
    bends = [P.ARM_OUTLINE[i] for i in P.ARM_BENDS]
    arm = bd.fillet(arm.edges().filter_by(lambda e: min(math.dist((e.center().Y, e.center().Z), b) for b in bends) < P.RUN), P.ARM_BEND_R)
    arm = arm + rod_x(P.HEAD_R, P.ARM_X0, P.ARM_X1, hy, hz) + rod_x(P.ARM_SECTOR_ROOT_R, P.ARM_X0, P.ARM_GEAR_X1, py, pz)
    # lightening slot in the neck, open on the outside face (the leads are taped over it)
    arm = arm - span((P.ARM_X0 - 1, P.ARM_X1 - P.WALL), *P.ARM_SLOT)
    c = _contact_deg()
    arm = arm + gear_x(P.ARM_GEAR_X0, P.ARM_GEAR_X1, py, pz, P.ARM_TEETH, P.GEAR_M, c, sector=[c + v for v in P.ARM_SECTOR],
                       root_r=P.ARM_SECTOR_ROOT_R, blank=(P.ARM_X1, P.ARM_GEAR_X0))
    arm = blend(arm, P.ARM_ROOT_R, at_mid(lambda c: P.ARM_X1 - P.RUN < c.X < P.ARM_GEAR_X0 + P.RUN and math.hypot(c.Y - py, c.Z - pz) < P.ARM_SECTOR_ROOT_R))
    arm = arm - rod_x(P.AXLE_D / 2 + P.RUN, P.ARM_X0 - 1, P.ARM_GEAR_X1 + 1, py, pz)
    arm = arm - rod_x(P.MOTOR_SHAFT_R, P.ARM_X0 - 1, P.ARM_X1 + 1, hy, hz)          # motor shaft end
    ly, lz = P.LOCK_POST
    return solid(arm - rod_x(P.LOCK_POST_R + P.SEAT_GAP, P.ARM_X0 - 1, P.ARM_X1 + 1, ly, lz))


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


def build_lock():
    y, z = P.LOCK_POST
    x_out = P.LOCK_X
    fy, fz = sn(*LOCK_WINDOW)
    a = rod_x(P.LOCK_POST_R, P.ARM_X0 - P.LOCK_STICK_OUT, x_out + 2, y, z)
    d = np.array([fy - y, fz - z])
    d /= np.linalg.norm(d)
    n = np.array([-d[1], d[0]]) * P.LOCK_LINK_HALF
    q = [np.array([y, z]) - d * P.LOCK_POST_R, np.array([fy, fz]) + d * P.LOCK_POST_R]
    link = slab_x([tuple(q[0] + n), tuple(q[1] + n), tuple(q[1] - n), tuple(q[0] - n)], x_out, x_out + 2)
    return solid(a + link + rod_x(LOCK_R, P.BLADE_X0 + P.SLACK, x_out + 1, fy, fz))
