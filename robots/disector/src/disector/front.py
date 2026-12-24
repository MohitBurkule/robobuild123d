"""Front: bright sheet, googly eyes, tine mounts with hinged forks, flared outer arms."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import mirrored, rod, rod_x, slab_n, slab_x, solid, span, on_slope
from .soften import soften


def _above_belly(s):
    return s - span((-P.FAR, P.FAR), (-P.FAR, P.FAR), (-P.FAR, P.Z_BELLY))


def build_sheet():
    sheet = slab_n(P.SHEET, -P.SHEET_T, 0, P.SHEET_R)
    for x, s in P.EYE_AT:
        sheet = sheet - _disc(x, s, P.PEG_R - P.PEG_PRESS / 2, -P.FAR, P.FAR)
    return solid(sheet)


def _disc(x, s, r, n0, n1):
    return rod(r, on_slope(x, s, n0), (0, P.SL_Z, P.SL_Y), n1 - n0)


def build_eyes():
    out = None
    for x, s in P.EYE_AT:
        e = _disc(x, s, P.EYE_R, P.TOUCH, P.EYE_T) + _disc(x, s, P.PEG_R, -P.PEG_L, P.EYE_T)
        out = e if out is None else out + e
    for x, s in P.EYE_AT:
        out = out - _disc(x, s, P.IRIS_R, P.EYE_T - P.IRIS_IN, P.FAR)
    return solid(out)


def build_iris(k):
    x, s = P.EYE_AT[k]
    return solid(_disc(x, s, P.IRIS_R, P.EYE_T - 2 * P.IRIS_IN, P.EYE_T + P.IRIS_T))


def build_mount(side):
    """Tine mount: pad on the slope, neck, and a clevis for the fork."""
    c, h = P.MOUNT_X, P.CLEVIS_HALF
    pad = _above_belly(slab_n([(c - x, s) for x, s in P.MOUNT_PAD], -P.SHEET_T, P.MOUNT_T, P.OVER))
    neck = slab_x(P.NECK_SIDE, c - P.MOUNT_NECK_HALF, c + P.MOUNT_NECK_HALF)
    neck = neck - slab_n([(-P.FAR, -P.FAR), (P.FAR, -P.FAR), (P.FAR, P.FAR), (-P.FAR, P.FAR)], -P.FAR, 0)
    clevis = slab_x(P.CLEVIS_SIDE, c - h, c + h, only=P.CLEVIS_ROUND)
    m = soften(solid(pad + neck + clevis), P.ROOT_R).solids()[0]
    w = P.FORK_T / 2 + P.FORK_GAP
    m = m - span((c - w, c + w), (P.HINGE_Y - P.CLEVIS_HALF / 2 - P.OVER, P.FAR), (-P.FAR, P.FAR))
    return mirrored(solid(m), side)


def build_fork(side):
    """Blade on edge, drawn along its own length and turned so that the tip rests on the floor."""
    a = math.radians(-P.FORK_REST)
    pts = [(P.HINGE_Y + u * math.cos(a) - v * math.sin(a), P.HINGE_Z + u * math.sin(a) + v * math.cos(a)) for u, v in P.FORK_SIDE]
    x = P.MOUNT_X
    f = slab_x(pts, x - P.FORK_T / 2, x + P.FORK_T / 2, P.FORK_EDGE_R)
    return mirrored(solid(f - rod_x(P.HINGE_R + P.FORK_GAP, x - P.FAR, x + P.FAR, P.HINGE_Y, P.HINGE_Z)), side)


def fin_key(gap=0.0):
    """Tongue on the back of the fin's pad (grown by `gap` it cuts the slot in the tub)."""
    (x0, x1), (s0, s1) = P.FIN_KEY_X, P.FIN_KEY_S
    pts = [(x0 - gap, s0 - gap), (x1 + gap, s0 - gap), (x1 + gap, s1 + gap), (x0 - gap, s1 + gap)]
    return slab_n(pts, -P.SHEET_T - P.FIN_KEY_L - gap, -P.SHEET_T + P.OVER)


def build_fin(side):
    """Flared outer arm: pad with two screws and an upright strip that runs outward and forward."""
    pad = _above_belly(slab_n(P.FIN_PAD, -P.SHEET_T, P.FIN_PAD_T, P.ROOT_R))
    (x0, y0), (x1, y1) = P.FIN_ROOT, P.FIN_TIP
    d = bd.Vector(x1 - x0, y1 - y0, 0)
    out = bd.Vector(d.Y, -d.X, 0).normalized() * P.FIN_T
    pts = [bd.Vector(x0, y0, P.Z_BELLY), bd.Vector(x1, y1, P.FIN_Z0), bd.Vector(x1, y1, P.FIN_TOP_TIP), bd.Vector(x0, y0, P.FIN_TOP_ROOT)]
    strip = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(pts, close=True)), out)
    strip = strip - slab_n([(-P.FAR, -P.FAR), (P.FAR, -P.FAR), (P.FAR, P.FAR), (-P.FAR, P.FAR)], -P.FAR, 0)
    fin = soften(solid(pad + strip), P.ROOT_R).solids()[0]
    return mirrored(solid(fin + fin_key()), side)
