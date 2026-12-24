"""Motor mount, bar, hub and shaft. The rotor is drawn round its axis (x), the bar along y."""
import math

import build123d as bd

from . import params as P
from .shapes import area, box, ease, in_yz, prism_y, rod_x, round_notches

DRIVE_FIT = 0.1
WAIST_U = 10.8
SHAFT_END = 0.6                      # shaft end inside the hub, from the outside face of the bar


def mount():
    """Upright plate behind the motor with a foot screwed into the tub."""
    lo, hi = P.AXIS_Y - P.MOUNT_R, P.MOUNT_FRONT_Y
    plan = area(lo, P.AXIS_Y + P.MOUNT_R, P.FLOOR_TOP + P.BLEND + P.SNUG, P.AXIS_Z) + bd.Pos(P.AXIS_Y, P.AXIS_Z) * bd.Circle(P.MOUNT_R)
    plate = in_yz(plan & area(lo, hi, 0, 2 * P.AXIS_Z), P.MOUNT_X, P.BASE_X)
    x0 = P.MOUNT_X - P.FOOT_L
    foot = box(x0, P.MOUNT_X + P.WALL, P.FOOT_Y0, P.FOOT_Y1, P.FOOT_Z, P.FOOT_Z + P.FOOT_T)
    run, z = P.FOOT_L - P.POST, P.FOOT_Z + P.FOOT_T
    top = z + 1.3 * run
    gusset = [prism_y([(P.MOUNT_X + P.WALL, z - P.WALL), (P.MOUNT_X - run, z - P.WALL), (P.MOUNT_X, top), (P.MOUNT_X + P.WALL, top)], y, y + P.GUSSET_T)
              for y in (lo, (P.FOOT_SCREWS[0][1] + P.FOOT_SCREWS[1][1] - P.GUSSET_T) / 2)]
    m = ease(plate + foot + gusset, (P.BLEND, P.BLEND / 2))
    spare = [rod_x(P.SPARE_HOLE_R, P.MOUNT_X - 1, P.BASE_X + 1, y, z) for y, z in P.ring(P.WM_PCD, 2, P.MOUNT_DEG + 90)]       # the motor's other two holes
    return m - rod_x(2 * P.WM_SHAFT_R + P.SNUG, P.MOUNT_X - 1, P.BASE_X + 1, P.AXIS_Y, P.AXIS_Z) - spare


def pilot(clear=0.0):
    return bd.Circle(P.PILOT_R + clear) & bd.Rectangle(4 * P.PILOT_R, 2 * (P.PILOT_FLAT + clear))


def bar():
    """Two-ended bar cut from plate: narrow waist, concave flanks that flare to an arc-shaped tip, two holes in each arm."""
    half, waist = P.BAR_TIP_HALF, P.BAR_WAIST
    tip = math.sqrt(P.BAR_R ** 2 - half ** 2)
    flank = bd.Spline((WAIST_U, waist), ((WAIST_U + tip) / 2, (2 * waist + half) / 3), (tip, half), tangents=((1, 0), (1, 1)))
    arc = bd.ThreePointArc((tip, half), (P.BAR_R, 0), (tip, -half))
    end = bd.make_face(bd.Curve() + [flank, arc, bd.mirror(flank, bd.Plane.XZ), bd.Line((WAIST_U, waist), (WAIST_U, -waist))])
    s = end + bd.mirror(end, bd.Plane.YZ) + bd.Rectangle(2 * WAIST_U, 2 * waist) + bd.Circle(P.BAR_BOSS_R)
    s = round_notches(s, P.BLEND) - bd.fillet(pilot(DRIVE_FIT).vertices(), P.BLEND / 2)
    for u, r in P.BAR_HOLES:
        s = s - [bd.Pos(k * u, 0) * bd.Circle(r) for k in (1, -1)]
    return in_yz(s, P.BAR_X, 0)


def bar_hub():
    """Turned hub: flange outside the bar, pilot with two flats through it, screwed into the bell."""
    h = rod_x(P.HUB_R, 0, P.HUB_T) + in_yz(pilot(), P.BAR_X + P.PILOT_SHY, 0)
    return h - rod_x(P.WM_SHAFT_R + P.SNUG / 4, P.BAR_X - 1, SHAFT_END - 1 + P.SNUG)


def weapon_shaft():
    return rod_x(P.WM_SHAFT_R, P.BASE_X + P.WM_BASE_T / 2, SHAFT_END - 1)


def foam_block():
    """Soft foam between the battery and the receiver board under the lid: closing the lid clamps both."""
    x, y = P.FOAM_L / 2, P.FOAM_W / 2
    return box(P.RX_X - x, P.RX_X + x, P.RX_Y - y, P.RX_Y + y, P.BAT_Z + P.BAT_H, P.LID_Z - P.RX_H)
