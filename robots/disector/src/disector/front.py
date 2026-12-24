"""Front: bright sheet, googly eyes, tine mounts with hinged forks, flared outer arms."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import cove, mirrored, rod, rod_x, slab_n, slab_x, solid, span, on_slope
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
    y = P.HINGE_Y - P.CLEVIS_HALF / 2 - P.OVER - P.FORK_GAP + w          # the slot ends in a full round
    m = m - span((c - w, c + w), (y, P.FAR), (-P.FAR, P.FAR)) - rod(w, (c, y, -P.FAR), (0, 0, 1), 2 * P.FAR)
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
    face = [*P.FIN_PAD[:-1], (P.FIN_FOOT_X, P.FIN_PAD[-1][1])]
    pad = _above_belly(slab_n(P.FIN_PAD, -P.SHEET_T, P.FIN_PAD_T, P.ROOT_R) + slab_n(face, 0, P.FIN_PAD_T, P.ROOT_R))
    (x0, y0), (x1, y1) = P.FIN_ROOT, P.FIN_TIP
    d = bd.Vector(x1 - x0, y1 - y0, 0)
    out = bd.Vector(d.Y, -d.X, 0).normalized() * P.FIN_T
    side_face = bd.Face(bd.Wire.make_polygon([bd.Vector(x0, y0, P.Z_BELLY), bd.Vector(x1, y1, P.FIN_Z0), bd.Vector(x1, y1, P.FIN_TOP_TIP),
                                              bd.Vector(x0, y0, P.FIN_TOP_ROOT)], close=True))
    strip = bd.Solid.extrude(side_face, out)
    strip = strip - slab_n([(-P.FAR, -P.FAR), (P.FAR, -P.FAR), (P.FAR, P.FAR), (-P.FAR, P.FAR)], -P.FAR, 0)
    # round corner between the pad's face and the strip's inner face
    up, inward = bd.Vector(0, P.SL_Z, P.SL_Y), out.normalized() * -1
    run = up.cross(inward).normalized()
    foot = bd.Plane(origin=(x0, y0, 0), z_dir=inward).intersect(bd.Plane(origin=on_slope(0, 0, P.FIN_PAD_T), z_dir=up))
    at = bd.Vector(foot.position) + run * (bd.Vector(x0, y0, P.WHEEL_R) - foot.position).dot(run)
    fill = cove(at - run * P.FAR, inward - up * inward.dot(up), up - inward * inward.dot(up), run * (2 * P.FAR), P.ROOT_R)
    fill = fill & _above_belly(slab_n(P.FIN_PAD, 0, P.FAR, P.ROOT_R)) & bd.Solid.extrude(side_face, inward * P.FAR).moved(bd.Location(d.normalized() * -P.FIN_PAD_T))
    fin = solid(pad + strip + fill)
    return mirrored(solid(fin + fin_key()), side)
