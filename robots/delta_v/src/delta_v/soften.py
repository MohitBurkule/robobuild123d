"""Round the inside corners of the printed parts where screws and uprights load them."""

from __future__ import annotations

import build123d as bd
import numpy as np

from . import params as P

R = 1.12                 # just over the 1 mm a printed load path needs
FOOT_HALF = 3.0          # half width of an upright's foot along y
ZONE = 3.1               # load zone round a screw


def _segments(part_id):
    from .fasteners import AXLE_FRAME, screws

    off = np.array([0.0, P.AXLE_Y, P.AXLE_Z]) if part_id in AXLE_FRAME else np.zeros(3)
    for s in screws():
        if part_id not in (*s.through, s.into):
            continue
        ax = np.asarray(s.axis, float)
        a = np.asarray(s.at, float) - off
        yield a - 1.3 * ax, a, 1.9 + ZONE                                  # head
        yield a, a + float(s.size.split("x")[1]) * ax, 1.0 + ZONE          # shank


def _boxes(part_id):
    """Volumes of the uprights (for the tub) or of the tub's floor and facet (for the uprights), as (lo, hi)."""
    if part_id == "tub":
        fy = P.AXLE_Y + P.TOWER_FOOT_DY[0] - FOOT_HALF, P.AXLE_Y + P.TOWER_FOOT_DY[1] + FOOT_HALF
        yield (P.TOWER_X0, fy[0], P.Z_PAD), (P.TOWER_X1, fy[1], P.Z_TOP)
        yield (P.TOWER_X0, P.AXLE_Y - P.TOWER_R, P.TOWER_WAIST_Z), (P.TOWER_RIM_X, P.AXLE_Y + P.TOWER_R, P.Z_TOP)
        yield (P.POST_X0, P.AXLE_Y - P.POST_HALF_Y, P.Z_PAD), (P.POST_X0 + P.POST_T, P.AXLE_Y + P.POST_HALF_Y, P.Z_TOP)
        for x0, feet in ((P.TOWER_X0, P.TOWER_FOOT_DY), (P.POST_X0, P.POST_FOOT_DY)):
            for dy in feet:
                yield (x0, P.AXLE_Y + dy - FOOT_HALF, P.Z_PAD), (x0 + P.FOOT, P.AXLE_Y + dy + FOOT_HALF, P.Z_FLOOR + P.FOOT_H)
    elif part_id in ("tower", "post"):
        yield (-P.HALF_W, P.Y_REAR, 0), (P.HALF_W, 0, P.Z_TOP)


def _loaded(edge, segs, boxes):
    n = max(2, int(edge.length / 1.0) + 1)
    pts = np.array([tuple(edge @ t) for t in np.linspace(0, 1, n)])
    for a, b, reach in segs:
        d = b - a
        t = np.clip((pts - a) @ d / (d @ d), 0, 1)
        if np.linalg.norm(pts - a - t[:, None] * d, axis=1).min() < reach:
            return True
    return any((np.linalg.norm(np.maximum(np.maximum(np.asarray(lo) - pts, pts - np.asarray(hi)), 0), axis=1) < 3.2).any() for lo, hi in boxes)


def _key(e):
    c = e.position_at(0.5)
    return (round(c.X, 2), round(c.Y, 2), round(c.Z, 2))


def _clusters(edges):
    """Edges that share a corner are rounded together."""
    groups = []
    for e in edges:
        ends = {tuple(round(float(q), 2) for q in v) for v in (e @ 0, e @ 1)}
        hit = [g for g in groups if g[1] & ends]
        merged = ([e], ends)
        for g in hit:
            merged = (merged[0] + g[0], merged[1] | g[1])
            groups.remove(g)
        groups.append(merged)
    return [g[0] for g in groups]


def _try(solid, keys, r):
    es = [e for e in solid.edges() if _key(e) in keys]
    if not es:
        return None
    try:
        out = solid.fillet(r, es)
    except Exception:  # noqa: BLE001  OCC refuses many blends; the caller splits the set
        return None
    s = out.solids()
    return s[0] if len(s) == 1 and s[0].is_valid else None


def _round(solid, keys, r):
    """Fillet as many of `keys` as the kernel can do: all, then halves."""
    got = _try(solid, keys, r)
    if got is not None:
        return got
    if len(keys) == 1:
        return solid
    ks = sorted(keys)
    for half in (ks[: len(ks) // 2], ks[len(ks) // 2:]):
        solid = _round(solid, set(half), r)
    return solid


def _todo(solid, segs, boxes, upright):
    out = []
    for e in solid.edges():
        try:
            if e.is_interior and _loaded(e, segs, boxes) and (abs(e.tangent_at(0.5).Z) > 0.99) == upright:
                out.append(e)
        except ValueError:
            continue
    return out


def soften(part_id, solid, r=R):
    """Upright corners first and a little larger: three equal fillets would meet in a ball with a degenerate pole."""
    segs, boxes = list(_segments(part_id)), list(_boxes(part_id))
    for upright, rad in ((True, r + 0.4), (True, r + 0.15), (False, r)):
        for g in _clusters(_todo(solid, segs, boxes, upright)):
            solid = _round(solid, {_key(e) for e in g}, rad)
    return solid
