"""Swinging arm: gear sector, printed beam, steel-look hammer plate, and the hooked blade with its cap and lock pin.

Outlines are written in the photo pose (arm lying back) and turned up into the stowed pose by `_stowed`."""

from __future__ import annotations

import math

import build123d as bd
from shapely.geometry import Polygon, box

from robot.cad.fastener_catalog import tap_drill
from robot.cad.rounding import at_mid, blend

from . import params as P
from .shapes import floor_round, gear_x, rod_x, slab_x, solid, span


def _stowed(s):
    """Quarter turn about the pivot: the size-check pose."""
    return s.rotate(bd.Axis((0, P.PIVOT_Y, P.PIVOT_Z), (1, 0, 0)), -P.STOW)


def build_arm():
    y, z, x = P.PIVOT_Y, P.PIVOT_Z, (P.ARM_X0, P.ARM_X1)
    arm = slab_x(P.ARM_OUTLINE, *x, fillet=P.ARM_EDGE_R)
    arm = arm + gear_x(*x, y, z, P.ARM_TEETH, P.GEAR_M, P.CONTACT, sector=P.SECTOR, root_r=P.HUB_R)
    arm = blend(solid(arm), P.ROOT_R, at_mid(lambda c: P.HUB_R - 1 < math.hypot(c.Y - y, c.Z - z) < P.HUB_R + 2 and c.Y < y - P.HUB_R / 2))
    arm = arm + rod_x(P.HUB_BOSS[0], *P.HUB_BOSS[1], y, z)
    arm = arm - rod_x(P.PIN_D / 2 + P.RUN, P.HUB_BOSS[1][0] - 1, P.HUB_BOSS[1][1] + 1, y, z)
    # hollowed from the blade side, solid round the hub and the plate screws
    inside = Polygon(P.ARM_OUTLINE).buffer(-P.ARM_RIM, join_style="mitre")
    ribs = [(P.ARM_RIB_Y, P.ARM_RIB_T / 2)] + [(q[0], P.ARM_BOSS_R) for q in P.HP_SCREWS]
    ends = [P.ARM_BAY_Y1] + [v for q, half in ribs for v in (q + half, q - half)]
    for y1, y0 in zip(ends[0::2], ends[1::2]):
        bay = (inside & box(y0, 0, y1, P.FAR)).simplify(P.SLACK)
        arm = arm - floor_round(slab_x(list(bay.exterior.coords)[:-1], P.ARM_X0 - 2, P.ARM_X1 - P.ARM_WEB, fillet=P.ARM_EDGE_R), P.ROOT_R)
    for q in P.HP_SCREWS:      # pilots run right through the boss: a blind hole would leave a paper-thin floor
        arm = arm - rod_x(tap_drill(P.HP_SCREW_D) / 2, P.ARM_X0 - 1, P.ARM_X1 + 1, *q)
    return _stowed(solid(arm))


def build_hammer():
    """Cut plate on the arm's right side: motor mount, and the spike that lands on the opponent."""
    h = slab_x(P.HP_OUTLINE, *P.HP_X, fillet=P.ARM_EDGE_R / 2) + rod_x(P.HP_HEAD_R, *P.HP_X, P.HEAD_Y, P.HEAD_Z)
    h = blend(solid(h), P.ARM_EDGE_R / 2, at_mid(lambda c: P.HP_X[0] < c.X < P.HP_X[1]))
    h = h - rod_x(P.MOTOR_SHAFT_R, P.HP_X[0] - 1, P.HP_X[1] + 1, P.HEAD_Y, P.HEAD_Z)
    h = h - rod_x(P.LOCK_R + P.FIT, P.HP_X[0] - 1, P.HP_X[1] + 1, *P.LOCK_AT)
    h = h - rod_x(P.LEAD_EYE_R, P.HP_X[0] - 1, P.HP_X[1] + 1, P.HEAD_Y, P.HEAD_Z + P.PHASE_PORT[1])
    return _stowed(solid(h))


def build_pinion():
    x0, y, z = P.ARM_X0, P.AM_Y, P.AM_Z
    g = gear_x(x0, P.ARM_X1, y, z, P.PINION_TEETH, P.GEAR_M, P.CONTACT + 180)     # half the arm's pitch fits a quarter turn: teeth and gaps swap between the poses
    g = g + rod_x(P.PINION_HUB_R, P.ARM_X1, P.PINION_X1, y, z)
    tip = P.AM_FACE_X - (P.ARM_MOTOR.tip - P.ARM_MOTOR.face) - 2 * P.FIT
    flat = span((-P.FAR, P.FAR), (y - z, y + z), (0, z + P.D_FLAT))
    return solid(g - (rod_x(P.AXLE_D / 2, tip, P.FAR, y, z) & flat))


def build_pin():
    return rod_x(P.PIN_D / 2, P.CHEEK_L_X[0], P.CHEEK_R_X[1], P.PIVOT_Y, P.PIVOT_Z)


def ears():
    """(y, z) of the four cap pegs about the spin axis, photo pose."""
    return [(P.EAR_R * math.cos(a), P.EAR_R * math.sin(a)) for a in (math.radians(P.EAR_PHASE + 360 * i / P.EAR_N) for i in range(P.EAR_N))]


def _at_axis(s):
    """Blade frame: the origin is on the spin axis."""
    return s.rotate(bd.Axis.X, -P.STOW)


def build_blade():
    y, z = P.BLADE_OUTLINE[0]
    k = P.BLADE_REACH / math.hypot(y, z)
    b = slab_x([(y * k, z * k), *P.BLADE_OUTLINE[1:]], 0, P.BLADE_T, fillet=P.BLADE_EDGE_R)
    for q in ears():
        b = b + rod_x(P.EAR_BOSS_R, 0, P.BLADE_T, *q)
    b = blend(solid(b), P.BLADE_EDGE_R, at_mid(lambda c: 0 < c.X < P.BLADE_T))
    for mid, r1, half in P.BLADE_WINDOWS:
        turn = [math.radians(mid + half * (2 * i / P.WINDOW_N - 1)) for i in range(P.WINDOW_N + 1)]
        ring = [(r * math.cos(a), r * math.sin(a)) for r, seq in ((r1, turn), (P.WINDOW_R0, turn[::-1])) for a in seq]
        b = b - slab_x(ring, -1, P.BLADE_T + 1, fillet=P.WINDOW_EDGE_R)
    b = b - rod_x(P.MOTOR_SHAFT_R / 2 + P.FIT, -1, P.BLADE_T + 1, 0, 0)
    for q in ears():
        b = b - rod_x(P.PEG[0] + P.PEG[1], -1, P.BLADE_T + 1, *q)
    return _at_axis(solid(b))


def build_cap():
    """Printed four-eared cap that backs the blade; a peg in each ear shares the drive torque."""
    c = rod_x(P.CAP_R, 0, P.CAP_T, 0, 0)
    for q in ears():
        n = P.EAR_BOSS_R / P.EAR_R
        c = c + rod_x(P.EAR_BOSS_R, 0, P.CAP_T, *q) + slab_x([(-q[1] * n, q[0] * n), (q[0] - q[1] * n, q[1] + q[0] * n), (q[0] + q[1] * n, q[1] - q[0] * n), (q[1] * n, -q[0] * n)], 0, P.CAP_T)
    c = blend(solid(c), P.ROOT_R, at_mid(lambda e: P.CAP_R / 2 < math.hypot(e.Y, e.Z) < P.EAR_R))
    for q in ears():
        c = c + rod_x(P.PEG[0], 0, P.CAP_T + P.PEG[2], *q)
    # one slot for shaft end and both bell screws: separate holes would leave a 0.4 mm web of plastic
    r, w = P.BELL_BC_R, P.CAP_SLOT_R
    slot = span((-1, P.CAP_T + 1), (-r, r), (-w, w)) + rod_x(w, -1, P.CAP_T + 1, -r, 0) + rod_x(w, -1, P.CAP_T + 1, r, 0)
    return _at_axis(solid(c - slot.rotate(bd.Axis.X, P.BELL_PHASE + P.STOW)))


def build_lock():
    """Pin through plate, arm and blade window."""
    head = P.HP_X[1] + P.FIT
    s = rod_x(P.LOCK_R, P.BLADE_X1 - P.LOCK_DEPTH, head, *P.LOCK_AT) + rod_x(P.LOCK_HEAD_R, head, head + P.LOCK_HEAD_T, *P.LOCK_AT)
    return _stowed(solid(s))
