"""Measurements between bodies, on exact mesh booleans (manifold3d) and mesh queries (trimesh)."""

from __future__ import annotations

from dataclasses import dataclass

import manifold3d as mf
import numpy as np
import trimesh

from . import cache, geom, meshq

_QSRC = None


def _qv():
    """Version of the code behind every memoised query: a fix there must not return old answers."""
    global _QSRC
    if _QSRC is None:
        from pathlib import Path
        d = Path(__file__).parent
        _QSRC = cache.h(cache.source_hash(*(d / f for f in ('measure.py', 'geom.py', 'meshq.py', 'world.py'))), cache.lib_versions())
    return _QSRC


@dataclass
class Overlap:
    depth: float  # deepest penetration in mm (0 when touching or apart): radius of the largest ball inside both
    at: np.ndarray
    volume: float  # overlapping volume mm3
    layer: float = 0.0  # mean thickness of the overlap: the squeeze of a press fit, the full wall where one part runs through another


def aabb_overlap(a, b, margin=0.0) -> bool:
    return bool(np.all(a[0] <= b[1] + margin) and np.all(a[1] + margin >= b[0]))


def overlap(a, b, shift=None, cap=None) -> Overlap | None:
    """Overlap of body `a` (moved by `shift`) with body `b`. `cap`: only need to know whether depth exceeds cap."""
    shift = np.zeros(3) if shift is None else np.asarray(shift, float)
    abox = a.aabb + shift
    if not aabb_overlap(abox, b.aabb):
        return None
    return cache.memo("overlap", ("ov2", _qv(), cache.body_sig(a), cache.body_sig(b), shift, cap),
                      lambda: _overlap(a, b, shift, abox, cap))


CLIP_CELL = 12.0      # mm: clip boxes are snapped to this grid, so the small steps of a slide share one clipped solid
CLIP_MARGIN = 0.537   # mm: the cut faces of a clip stay at least this far from the other body (odd, to miss model faces)
CLIP_MIN_VERTS = 1500  # smaller solids are cheap enough as they are


def _near(body, lo, hi):
    """The solid of `body` cut down to a box round lo..hi. An overlap with anything inside lo..hi is the same solid, and
    a boolean with a screw no longer costs a pass over the whole chassis."""
    man = body.manifold
    if man.num_vert() < CLIP_MIN_VERTS:
        return man
    lo = np.floor((lo - CLIP_MARGIN) / CLIP_CELL) * CLIP_CELL - CLIP_MARGIN
    hi = np.ceil((hi + CLIP_MARGIN) / CLIP_CELL) * CLIP_CELL + CLIP_MARGIN
    size = body.aabb[1] - body.aabb[0]
    if np.prod(np.minimum(hi, body.aabb[1]) - np.maximum(lo, body.aabb[0])) > 0.5 * np.prod(size):
        return man
    held = getattr(body, "_clips", None)
    if held is None or held[0] is not man:   # the body was moved or rebuilt
        held = body._clips = (man, {})
    key = (tuple(lo), tuple(hi))
    if key not in held[1]:
        box = mf.Manifold.cube(tuple(float(x) for x in hi - lo)).translate(tuple(float(x) for x in lo))
        held[1][key] = man ^ box
    return held[1][key]


def _overlap(a, b, shift, abox, cap):
    lo = np.maximum(abox[0], b.aabb[0])
    hi = np.minimum(abox[1], b.aabb[1])
    ma = _near(a, lo - shift, hi - shift)
    ma = ma.translate(tuple(float(x) for x in shift)) if np.any(shift) else ma
    inter = ma ^ _near(b, lo, hi)
    vol = float(inter.volume())
    if vol < 1e-7:
        return Overlap(0.0, (lo + hi) / 2, max(vol, 0.0))
    depth, where = geom.inscribed_depth(inter, cap)
    return Overlap(depth, where if where is not None else (lo + hi) / 2, vol, 2 * vol / max(float(inter.surface_area()), 1e-9))


def overlap_exceeds(a, b, thresh, shift=None) -> bool:
    o = overlap(a, b, shift, cap=thresh)
    return bool(o and o.depth > thresh)


def min_gap(a, b, search: float = 5.0) -> float:
    """Smallest distance between the surfaces (0 when touching or overlapping), capped at `search`."""
    if not aabb_overlap(a.aabb, b.aabb, search):
        return float("inf")
    g = cache.memo("min_gap", ("gap", _qv(), cache.body_sig(a), cache.body_sig(b), float(search)),
                   lambda: float(a.manifold.min_gap(b.manifold, search)))
    return g if g < search else float("inf")


def lowest_point(body) -> np.ndarray:
    v = body.mesh.vertices
    z = v[:, 2].min()
    sel = v[v[:, 2] <= z + 1e-3]
    return np.array([sel[:, 0].mean(), sel[:, 1].mean(), z])


def highest_point(body) -> np.ndarray:
    v = body.mesh.vertices
    z = v[:, 2].max()
    sel = v[v[:, 2] >= z - 1e-3]
    return np.array([sel[:, 0].mean(), sel[:, 1].mean(), z])


def inside_any(bodies, P, skip=lambda b: False) -> np.ndarray:
    P = np.atleast_2d(np.asarray(P, float))
    out = np.zeros(len(P), bool)
    for b in bodies:
        if skip(b):
            continue
        rest = ~out
        if rest.any():
            out[rest] |= b.inside(P[rest])
    return out


class Scene:
    """Ray casts against a set of bodies."""

    def __init__(self, bodies):
        self.bodies = list(bodies)
        self._mesh = None

    @property
    def mesh(self):
        if self._mesh is None and self.bodies:
            self._mesh = trimesh.util.concatenate([b.mesh for b in self.bodies])
        return self._mesh

    def first_hit(self, origins, dirs, max_dist=np.inf):
        """Distance to the first surface hit along each ray (inf when none) and the body index hit (-1).

        Computed body by body (each memoised on that body's geometry and placement), so a changed part only re-casts
        its own rays; the nearest hit over bodies equals a cast against the concatenated scene."""
        origins = np.atleast_2d(np.asarray(origins, float))
        dirs = np.atleast_2d(np.asarray(dirs, float))
        n = len(origins)
        dist = np.full(n, np.inf)
        who = np.full(n, -1)
        if not self.bodies or n == 0:
            return dist, who
        for i, b in enumerate(self.bodies):
            d = _body_hits(b, origins, dirs)
            better = d < dist
            dist[better] = d[better]
            who[better] = i
        dist[dist > max_dist] = np.inf
        return dist, who


def _rays_touch_box(lo, hi, O, D) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = 1.0 / D
        t1, t2 = (lo - 1e-6 - O) * inv, (hi + 1e-6 - O) * inv
        t1 = np.where(np.isnan(t1), -np.inf, t1)
        t2 = np.where(np.isnan(t2), np.inf, t2)
    tmin = np.minimum(t1, t2).max(axis=1)
    tmax = np.maximum(t1, t2).min(axis=1)
    return (tmax >= np.maximum(tmin, 0.0))


def _body_hits(b, origins, dirs):
    lo, hi = b.aabb
    m = _rays_touch_box(lo, hi, origins, dirs)
    out = np.full(len(origins), np.inf)
    if not m.any():
        return out
    if not m.all():
        out[m] = _body_hits_all(b, origins[m], dirs[m])
        return out
    return _body_hits_all(b, origins, dirs)


def _body_hits_all(b, origins, dirs):
    def compute():
        # the projection of the hit on `dirs`: the distance for a unit direction, scaled by its length otherwise
        n = np.linalg.norm(dirs, axis=1)
        return meshq.first_hit(b.mesh, origins, dirs / n[:, None])[0] * n

    return cache.memo("ray", ("ray", _qv(), cache.body_sig(b), origins, dirs), compute)


def footprint_mm(points: np.ndarray) -> float:
    """Smallest square, over rotations about Z in 1 degree steps, that holds the XY points."""
    P = np.asarray(points, float)[:, :2]
    best = np.inf
    for deg in range(90):
        a = np.radians(deg)
        c, s = np.cos(a), np.sin(a)
        x = P[:, 0] * c + P[:, 1] * s
        y = -P[:, 0] * s + P[:, 1] * c
        best = min(best, max(x.max() - x.min(), y.max() - y.min()))
    return float(best)
