"""Verty Big Secret as it fought at AWS 72 (build123d). Units mm.

Same chassis as the AWS 74 and 76 builds (../verty_big_secret/vbs.py), but the solved camera puts the weapon axle at the height of
Verty Little Secret's, so the low uprights of that robot carry it. Drawn here: the spiral weapon and the thin cove forks.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from build123d import GeomType, Line, Spline, fillet, make_face

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "verty_big_secret"


def private(name, path):
    """A copy of a module of its own, so its masters can be changed without touching the other builds."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        sys.modules[name] = m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    return sys.modules[name]


B = private("vbs72_base", SHARED / "vbs.py")
V = B.V

# ---------------------------------------------------------------- masters
AS_BUILT = private("vls_for_vbs72", B.VLS)
V.WPN_Z = AS_BUILT.WPN_Z                # axle height read off the AWS 72 photo: the low uprights
V.SKIRT_Z0 = 0.6                        # the skirts hang lower: the front skirt screw has to clear the low weapon
V.SKIRT_FRONT = (V.SKIRT_FRONT[0], (V.SKIRT_FRONT[0][0], 2.0), (52.7, V.SKIRT_Z0))
V.SKIRT_REAR = ((V.SKIRT_REAR[0][0], V.SKIRT_Z0), V.SKIRT_REAR[1])
V.SKIRT_SCREWS = ((29.0, 3.6), (50.4, 3.6))

# fork, side view (y, z): a cove off the nose, a thin arm, a chisel tip
PRONG_COVE = ((V.Y_NOSE, 14.6), (59.2, 9.6), (63.0, 5.6), (69.0, 4.0))
PRONG_TIP = ((85.5, 6.4), (86.2, 8.4), (V.TIP_Y - 0.5, V.FORK_LIP_Z + 1.2), (V.TIP_Y, V.FORK_LIP_Z), (91.0, V.FORK_LIP_Z), (V.Y_NOSE, 0.0))

# weapon, one half (y, z) about the axle, traced from the photo
HALF = ((1.5, 28.6), (7.0, 27.8), (13.0, 24.5), (18.0, 19.5), (22.0, 13.0), (24.0, 6.0), (24.4, 0.0), (23.4, -7.0), (19.5, -13.6),
        (13.5, -19.6), (7.0, -23.0), (0.0, -24.4))
HALF_WINDOW = ((4.0, 18.8), (9.0, 17.3), (13.5, 14.0), (17.5, 8.6), (19.3, 2.0), (19.2, -4.4), (17.3, -10.2), (13.4, -14.8), (8.6, -17.6),
               (4.0, -18.8), (3.4, -12.6), (7.8, -9.6), (11.0, -5.6), (12.2, -1.0), (11.6, 4.0), (9.0, 8.0), (4.4, 11.4))


def turned(pts):
    return tuple((-y, -z) for y, z in pts)


V.PIN_AT = B.in_corner(*turned((HALF_WINDOW[-2], HALF_WINDOW[-1], HALF_WINDOW[0])), V.PIN_R + V.SNUG)      # lower end of the rear window


def lid_l():
    """The pin lies level with the lid here, so the lid gets a slot for it to slide in."""
    y, r = V.WPN_Y + V.PIN_AT[0], V.PIN_R + V.SNUG
    return SHARED_LID_L() - V.flip(B.bx(V.SLOT_X + V.UP_TL, 1 - V.PIN_X[0], y - r, y + r, V.ZT - 1, V.ZT + V.LID_T + 1))


def spiral():
    """Two spiral arms, each ending in a step that is the tooth."""
    back = turned(HALF)
    return B.weapon(dict(outline=(HALF, (HALF[-1], back[0]), back, (back[-1], HALF[0])), roots=(HALF[-1], back[-1]),
                         windows=(HALF_WINDOW, turned(HALF_WINDOW))))


def fork72():
    """Same bolt tab, thinner prong that sweeps down off the nose and ends in a raised chisel tip."""
    tab = B.bx(V.FORK_TAB_X[0] - V.FORK_X, V.FORK_TAB_X[1] - V.FORK_X, V.Y_NOSE - V.FORK_TAB_T, V.Y_NOSE, 0, V.ZT)
    pts = [PRONG_COVE[-1], *PRONG_TIP, PRONG_COVE[0]]
    side = make_face([Spline(*PRONG_COVE)] + [Line(a, b) for a, b in zip(pts, pts[1:])])
    s = tab + B.pyz(side, -V.FORK_T / 2, V.FORK_T / 2)
    root = [e for e in s.edges().filter_by(GeomType.LINE) if e.length > V.ZT / 2 and abs(e.center().Y - V.Y_NOSE) < V.SNUG
            and abs(abs(e.center().X) - V.FORK_T / 2) < V.SNUG]
    s = fillet(root, V.FORK_ROOT_R)
    for x in V.FORK_BOLTS:
        s -= V.cy(V.M3_CLR, x - V.FORK_X, V.Y_IN, V.Y_NOSE + 2, V.FORK_BOLT_Z)
    return s


SHARED_LID_L = V.lid_l
V.upright_face = B.low_upright_face
V.PARTS.update(lid_l=lid_l, spiral=spiral, fork72=fork72)
build = V.build
