"""Bar, its turned hub and the motor's shaft, drawn round the spin axis; the foam block in the tub."""
import math

import build123d as bd

from . import params as P
from .shapes import box, rod_z, round_notches

DRIVE_FIT = 0.1
WAIST_U = 10.5
TIP_DISH, TIP_BLUNT = 2.4, 0.6


def pilot(clear=0.0):
    return bd.Circle(P.PILOT_R + clear) & bd.Rectangle(2 * (P.PILOT_FLAT + clear), 4 * P.PILOT_R)


def bar(d):
    """Two-ended bar cut from plate: narrow waist, concave flanks that flare to a curved tip as wide as in the photo."""
    tip = math.sqrt(P.BAR_R ** 2 - d.tip_half ** 2)
    flank = bd.Spline((WAIST_U, d.waist), ((WAIST_U + tip) / 2, (2 * d.waist + d.tip_half) / 3), (tip, d.tip_half),
                      tangents=((1, 0), (1, 1)))
    middle = P.BAR_R if d.cap else tip - TIP_DISH               # aws72 ends in an arc, aws64 in a dished fishtail
    arc = bd.ThreePointArc((tip, d.tip_half), (middle, 0), (tip, -d.tip_half))
    end = bd.make_face(bd.Curve() + [flank, arc, bd.mirror(flank, bd.Plane.XZ), bd.Line((WAIST_U, d.waist), (WAIST_U, -d.waist))])
    s = end + bd.mirror(end, bd.Plane.YZ) + bd.Rectangle(2 * WAIST_U, 2 * d.waist) + bd.Circle(P.BOSS_BAR_R)
    s = round_notches(s, P.BLEND)
    s = s if d.cap else round_notches(s, TIP_BLUNT, notch=False)
    s = s - bd.fillet(pilot(DRIVE_FIT).vertices(), P.BLEND / 2)
    for u in (-P.BAR_HOLE_U, P.BAR_HOLE_U) if d.bar_holes else ():
        s = s - bd.Pos(u, 0) * bd.Circle(P.BAR_HOLE_R)
    return bd.extrude(s, P.BAR_T)


def bar_hub(d):
    """Turned hub: flange under the bar, pilot with two flats through it, screwed up into the bell."""
    top = P.BAR_T - P.PILOT_SHY
    h = rod_z(P.HUB_R, -P.HUB_T, 0, 0, 0) + bd.extrude(pilot(), top)
    return h - rod_z(P.WM_SHAFT_R + P.SNUG / 4, SHAFT_Z - P.SNUG, P.BAR_T, 0, 0)


SHAFT_Z = 0.6                 # shaft end above the underside of the bar, inside the hub


def weapon_shaft(d):
    top = P.ARM_Z - P.WM_BASE_T / 2 - P.BAR_Z
    return rod_z(P.WM_SHAFT_R, SHAFT_Z, top, 0, 0)


def foam_block(d):
    """Soft foam between the receiver board on the floor and the ESC under the plate: closing the plate clamps both."""
    x, y = P.FOAM_L / 2, P.FOAM_W / 2
    return box(P.RX_X - x, P.RX_X + x, P.RX_Y - y, P.RX_Y + y, P.RX_Z + P.RX_H, P.TUB_TOP - P.ESC_T)
