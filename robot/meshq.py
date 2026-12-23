"""Point-to-mesh queries used by every check: nearest surface point, inside test, first ray hit.

closest(mesh, P)   (nearest points, distances, triangle index), as `trimesh.proximity.closest_point`.
distance(mesh, P)  the distances only.
contains(mesh, P)  inside a closed mesh, as `trimesh.Trimesh.contains`.
first_hit(mesh, O, D)  (distance along the unit ray, triangle index) of the nearest crossing; inf and -1 for a miss.

trimesh does both in numpy over an rtree: milliseconds per point on a filleted part, and most of a full verify. With
libigl installed the same exact point-triangle distance comes from a compiled AABB tree, and the inside test from the
winding number; rays go down the same tree. The winding number's parity equals the ray-crossing parity trimesh uses. A point whose winding number is not close to a
whole number (beside a hole in an open mesh) still goes through trimesh, so the fast path only answers where the answer
is not in doubt. A point ON the surface (within SURFACE) is not inside. trimesh answers those by chance: a ray that
leaves along a face or through an edge is re-cast in a random direction, so the answer changed with the other points of
the same call. Without libigl everything falls back to trimesh: slower, and still random on the surface.
`ROBOT_NO_IGL=1` forces that path (to compare the two).
"""

from __future__ import annotations

import os

import numpy as np

try:
    if os.environ.get("ROBOT_NO_IGL"):
        raise ImportError("switched off by ROBOT_NO_IGL")
    import igl
except ImportError:
    igl = None

CHUNK = 1000  # points per trimesh call: it materialises every (point, candidate triangle) pair at once
SURFACE = 1e-6  # mm
WHOLE = 0.05  # a winding number this close to a whole number is decided


def _arrays(mesh):
    """(V, F, tree) in the layout libigl wants, kept in the mesh's own cache (dropped when the mesh changes)."""
    c = mesh._cache
    hit = c["robot_igl"]
    if hit is None:
        V = np.ascontiguousarray(mesh.vertices, np.float64)
        F = np.ascontiguousarray(mesh.faces, np.int64)
        tree = igl.AABB()
        tree.init(V, F)
        hit = c["robot_igl"] = (V, F, tree)
    return hit


def _pts(P):
    return np.ascontiguousarray(np.atleast_2d(np.asarray(P, float)))


def _slow_closest(mesh, P):
    import trimesh

    parts = [trimesh.proximity.closest_point(mesh, P[i:i + CHUNK]) for i in range(0, len(P), CHUNK)]
    return tuple(np.concatenate([x[k] for x in parts]) for k in range(3))


def closest(mesh, P):
    P = _pts(P)
    if not len(P):
        return np.zeros((0, 3)), np.zeros(0), np.zeros(0, int)
    if igl is None or not len(mesh.faces):
        return _slow_closest(mesh, P)
    V, F, tree = _arrays(mesh)
    d2, tri, cp = tree.squared_distance(V, F, P)
    return np.asarray(cp).reshape(-1, 3), np.sqrt(np.maximum(np.atleast_1d(d2), 0.0)), np.atleast_1d(tri)


def distance(mesh, P):
    return closest(mesh, P)[1]


def contains(mesh, P, slow=None):
    """`slow(mesh, Q)` answers the undecided points (default: mesh.contains)."""
    P = _pts(P)
    slow = slow or (lambda m, Q: m.contains(Q))
    if not len(P):
        return np.zeros(0, bool)
    if igl is None or not len(mesh.faces):
        return slow(mesh, P)
    V, F, tree = _arrays(mesh)
    out = np.zeros(len(P), bool)
    idx = np.nonzero(np.all((P >= V.min(axis=0)) & (P <= V.max(axis=0)), axis=1))[0]  # outside the box is outside
    if len(idx):
        d2 = np.atleast_1d(tree.squared_distance(V, F, P[idx])[0])
        idx = idx[d2 > SURFACE * SURFACE]
    if not len(idx):
        return out
    w = np.atleast_1d(igl.fast_winding_number(V, F, P[idx]))
    vague = np.abs(w - np.rint(w)) > WHOLE
    if vague.any():
        w[vague] = np.atleast_1d(igl.winding_number(V, F, P[idx[vague]]))
    out[idx] = np.rint(w).astype(int) % 2 != 0
    undecided = idx[np.abs(w - np.rint(w)) > WHOLE]
    if len(undecided):
        out[undecided] = slow(mesh, P[undecided])
    return out


RAY_EPS = 1e-7  # mm: a crossing this close to the ray's own start is the surface it left from


def first_hit(mesh, O, D):
    """Nearest crossing farther than RAY_EPS along each ray (unit directions), from either side of a face."""
    O, D = _pts(O), _pts(D)
    t, tri = np.full(len(O), np.inf), np.full(len(O), -1)
    if not len(O) or not len(mesh.faces):
        return t, tri
    if igl is None:
        loc, ri, ti = mesh.ray.intersects_location(O, D, multiple_hits=True)
        if len(ri):
            d = np.einsum("ij,ij->i", loc - O[ri], D[ri])
            k = np.nonzero(d > RAY_EPS)[0]
            k = k[np.lexsort((d[k], ri[k]))]
            r, first = np.unique(ri[k], return_index=True)
            t[r], tri[r] = d[k][first], ti[k][first]
        return t, tri
    V, F, tree = _arrays(mesh)
    todo, off = np.arange(len(O)), np.zeros(len(O))
    while len(todo):  # a ray that starts on a face is cast again from just past it
        hit, s, _ = tree.intersect_ray_first(V, F, _pts(O[todo] + D[todo] * off[todo, None]), D[todo])
        hit, d = np.atleast_1d(hit), np.atleast_1d(s) + off[todo]
        got = hit >= 0
        good = got & (d > RAY_EPS)
        t[todo[good]], tri[todo[good]] = d[good], hit[good]
        todo, d = todo[got & ~good], d[got & ~good]
        off[todo] = np.maximum(off[todo], np.maximum(d, 0.0)) + 2 * RAY_EPS
    return t, tri
