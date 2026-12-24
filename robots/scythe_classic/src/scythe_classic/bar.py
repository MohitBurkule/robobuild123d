"""Weapon bar: laser-cut constant-thickness hardened steel, two teeth, 180 deg symmetric. UNTESTED.

Made as: one 2D profile (one arm built, the other is the same arm turned 180 deg), extruded BAR_T. Part frame: axis
on Z, underside at z = 0, arms along +/-X, spin CCW seen from above (+Z), so each tooth's cutting face is its +Y edge
on the +X arm (and -Y on the -X arm).
Adversarial intent: the tooth bites wheels, forks and skirt hinges at 2 mm floor height, below where a
vertical spinner or wedge lip can reach it; the root is widest because bending moment from a tip hit peaks at the hub.
"""
import build123d as bd

from . import params as P
from ._reuse import plate


def arm_points():
    """+X arm outline (CCW): root at the hub, taper to the tip; the tooth stands BAR_TOOTH_STEP ahead of the leading (+Y) edge,
    with a square face at the tip, so the steep face leads when the bar spins CCW."""
    r = P.bar_sweep_r()
    hr, ht = P.BAR_W_ROOT / 2, P.BAR_W_TIP / 2
    x_step = r - P.BAR_TOOTH_LEN
    return [(0.0, -hr), (r, -ht), (r, ht), (x_step, ht), (x_step, ht - P.BAR_TOOTH_STEP), (0.0, hr)]


def profile():
    arm = bd.Polygon(*arm_points(), align=None)
    face = (arm + bd.Rot(0, 0, 180) * arm).clean().faces()[0]
    tip = (P.bar_sweep_r(), P.BAR_W_TIP / 2, 0.0)
    face = plate.round_corners(face, r_out=P.BAR_CORNER_R, r_in=P.BAR_TOOTH_ROOT_R, keep=(tip, (-tip[0], -tip[1], 0.0)))   # tooth points stay sharp
    bore = bd.Circle(P.SHAFT_D / 2 + P.BAR_BORE_CLR)
    bolts = plate.holes(P.BAR_BOLT_D / 2 + 0.1, P.BAR_BOLT_PCD / 2, P.BAR_BOLT_N, phase=0.0)   # on the bar centreline (16 mm root leaves 6.4 mm each side of a 3.2 hole)
    locks = plate.holes(P.LOCK_PIN_D / 2 + P.LOCK_PIN_CLR, P.LOCK_PIN_R, 2, phase=0.0)   # rule 5f pin: one hole per arm, balanced
    for h in [bore] + locks + bolts:
        face = face - h
    return face


def countersinks():
    """90 deg countersinks on the underside at the two bolt holes: the M3 countersunk heads sit flush inside them."""
    cones = []
    for x in (-P.BAR_BOLT_PCD / 2, P.BAR_BOLT_PCD / 2):
        cones.append(bd.Pos(x, 0, 0) * bd.Cone(P.CSK_D / 2, P.CSK_D / 2 - P.CSK_DEPTH, P.CSK_DEPTH,
                                               align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))
    return cones


def bar():
    part = bd.extrude(profile(), P.BAR_T)
    for cone in countersinks():
        part = part - cone
    return part
