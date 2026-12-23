"""AWS72 front: two bolt-on wedge pods with four barbed steel forks, and the sleepy eyes."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .cad import box, circ, cyl, flip, rect, rounded, yz, yz_sketch

X0, X1 = P.SLOT_HALF, P.HALF_W
FORK_BOX = 2.0                     # half width of the solid block round a fork
FORK_FILLET = 0.3                  # inside corners of the cut strip


def _profile(e=0.0):
    """Wedge side view, shrunk by a wall `e` on every closed side (the back is open)."""
    slope = (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L
    d = e * math.hypot(1, slope)
    y1 = P.WEDGE_L - e
    back = -1.0 if e else 0.0
    return [(back, P.Z_BOT + e), (back, P.Z_KNEE - slope * back - d), (y1, P.Z_KNEE - slope * y1 - d), (y1, P.Z_BOT + e)]


def fork_outline():
    """Laser-cut strip: T tail behind the wedge ribs, shank, barbed chisel tip on the floor."""
    a, b, t = P.FORK_Z0, P.FORK_Z1, P.FORK_TIP_Y
    out = P.WEDGE_L + 0.5
    return [(0.1, a), (out, a), (t - 8, 0.8), (t, 0.35), (t - 0.4, 1.0), (t - 7.6, 5.0), (t - 8.2, 2.9), (out, b), (3.0, b), (3.0, b + 3.5), (0.1, b + 3.5)]


def build_fork(sign, i):
    x = P.FORK_X[i]
    sk = bd.make_face(bd.Polyline(*fork_outline(), close=True))
    f = yz_sketch(rounded(sk, FORK_FILLET), x - P.FORK_T / 2, x + P.FORK_T / 2)
    return f if sign > 0 else flip(f)


def build_wedge(sign):
    w = P.WEDGE_WALL
    cav = yz(_profile(w), X0 + w, X1 - w)
    for x, z in P.WEDGE_SCREWS:
        cav -= cyl(3.2, (x, -2, z), (x, 40, z))
    for x in P.FORK_X:
        cav -= box(x - FORK_BOX, x + FORK_BOX, 3.1, 40, 0, P.FORK_Z1 + 1.5)
        cav -= box(x - FORK_BOX, x + FORK_BOX, 3.1, 5.0, 0, 40)
    part = yz(_profile(), X0, X1) - cav
    g = 0.12
    for x in P.FORK_X:
        h = P.FORK_T / 2 + g
        part -= box(x - h, x + h, -1, 40, P.FORK_Z0 - g, P.FORK_Z1 + g)
        part -= box(x - h, x + h, -1, 3.1, P.FORK_Z0 - g, P.FORK_Z1 + 3.5 + g)
    return part if sign > 0 else flip(part)


def _facet_plane(sign):
    """Sketch plane on the eye facet: x = robot right, y = up the slope."""
    run, rise = -P.Y_CREST, P.Z_TOP - P.Z_KNEE
    n = bd.Vector(0, rise, run).normalized()
    return bd.Plane(origin=(sign * P.EYE_X, P.Y_CREST / 2, (P.Z_TOP + P.Z_KNEE) / 2), x_dir=(-1, 0, 0), z_dir=n)


EYE_T = 0.5
EYE_BOND = 0.25                    # the inlay is printed this much into the black skin


def eye_sketch():
    """White of a half-shut eye: upper half disc and a thick C below the lid line."""
    r = P.EYE_R
    ring = circ(0, 0, r - 0.4)
    upper = ring & rect(-r, r, 0.35, r)
    lower = (ring - circ(0, -0.35, 2.0)) & rect(-r, r, -r, -0.35)
    return upper + lower


def eye_inlay(sign, grow=0.0):
    """Coloured inlay, plus the thin web that joins its two pieces under the black line."""
    pl = _facet_plane(sign)
    d = EYE_T + grow
    top = bd.extrude(pl.offset(-d) * eye_sketch(), d)
    return top + bd.extrude(pl.offset(-d) * rect(2.6, 3.8, -1, 1), 0.25 + grow)
