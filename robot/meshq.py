"""Point-to-mesh queries used by every check: nearest surface point, inside test, first ray hit.

closest(mesh, P)   (nearest points, distances, triangle index), as `trimesh.proximity.closest_point`.
distance(mesh, P)  the distances only.
contains(mesh, P)  inside a closed mesh, as `trimesh.Trimesh.contains`.
first_hit(mesh, O, D)  (distance along the unit ray, triangle index) of the nearest crossing; inf and -1 for a miss.

trimesh does both in numpy over an rtree: milliseconds per point on a filleted part, and most of a full verify. With
libigl installed the same exact point-triangle distance comes from a compiled AABB tree, and rays go down the same tree.
The inside test reads the side of the surface at the nearest point on a clean closed mesh (`_Side`), and the winding
number elsewhere: its parity equals the ray-crossing parity trimesh uses. A point whose winding number is not close to a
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


class _Side:
    """Inside or outside read from the surface at the nearest point: one tree lookup instead of a sum over every face.

    On a closed, consistently wound, non-crossing surface the angle-weighted normal at the nearest point (face normal,
    mean of the two faces at an edge, angle-weighted mean at a corner; Baerentzen and Aanaes 2005) gives the exact side.
    `make` returns None for any other mesh, and for one where the winding number disagrees on a sample of points.
    """

    EDGE = 1e-6  # barycentric weight below which the nearest point is on the edge or corner
    CLEAR = 1e-2  # cosine between the offset and the normal below which the side is not decided here

    def __init__(self, mesh, V, F):
        self.V, self.F, self.N = V, F, np.asarray(mesh.face_normals)
        E = V[F[:, [1, 2, 0]]] - V[F]  # edge k runs from corner k to corner k+1
        u = E / np.maximum(np.linalg.norm(E, axis=2, keepdims=True), 1e-300)
        ang = np.arccos(np.clip(-np.einsum("ijk,ijk->ij", u, u[:, [2, 0, 1]]), -1, 1))
        self.VN = np.zeros_like(V)
        for k in range(3):
            np.add.at(self.VN, F[:, k], self.N * ang[:, k, None])
        self.VN /= np.maximum(np.linalg.norm(self.VN, axis=1, keepdims=True), 1e-300)
        a, b = F.ravel(), F[:, [1, 2, 0]].ravel()
        order = np.argsort(np.minimum(a, b) * len(V) + np.maximum(a, b), kind="stable").reshape(-1, 2)
        other = np.empty(len(a), int)
        other[order[:, 0]], other[order[:, 1]] = order[:, 1] // 3, order[:, 0] // 3
        EN = self.N[:, None] + self.N[other.reshape(-1, 3)]
        self.EN = EN / np.maximum(np.linalg.norm(EN, axis=2, keepdims=True), 1e-300)

    @classmethod
    def make(cls, mesh, V, F, tree):
        if not (mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0 and mesh.body_count == 1):
            return None
        _, n = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0,
                         return_counts=True)
        if np.any(n != 2):
            return None
        side = cls(mesh, V, F)
        pick = np.linspace(0, len(F) - 1, min(len(F), 400)).astype(int)
        mid = V[F[pick]].mean(axis=1)
        step = 0.02 * np.ptp(V, axis=0).max()
        Q = np.vstack([mid + side.N[pick] * h for h in (-step, -step / 20, step / 20, step)])
        d2, tri, cp = tree.squared_distance(V, F, _pts(Q))
        yes, sure = side(Q, d2, tri, cp)
        w = np.rint(igl.fast_winding_number(V, F, _pts(Q))).astype(int) % 2 != 0
        off = d2 > SURFACE * SURFACE
        return side if np.array_equal(yes[sure & off], w[sure & off]) else None

    def __call__(self, P, d2, tri, cp):
        """(inside, decided) for each point."""
        A, B, C = (self.V[self.F[tri, k]] for k in range(3))
        n = np.cross(B - A, C - A)
        nn = np.maximum(np.einsum("ij,ij->i", n, n), 1e-300)
        bary = np.stack([np.einsum("ij,ij->i", np.cross(q - p, cp - p), n) / nn for p, q in ((B, C), (C, A), (A, B))], 1)
        low = bary < self.EDGE
        count = low.sum(axis=1)
        N = self.N[tri].copy()
        e = count == 1
        N[e] = self.EN[tri[e], (np.argmax(low[e], axis=1) + 1) % 3]  # corner k has no weight: on the edge facing it
        c = count >= 2
        N[c] = self.VN[self.F[tri[c], np.argmax(bary[c], axis=1)]]
        dot = np.einsum("ij,ij->i", P - cp, N) / np.sqrt(np.maximum(d2, 1e-300))
        return dot < 0, np.abs(dot) > self.CLEAR


def _side(mesh, V, F, tree):
    c = mesh._cache
    hit = c["robot_side"]
    if hit is None:
        hit = c["robot_side"] = (_Side.make(mesh, V, F, tree),)
    return hit[0]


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
        d2, tri, cp = tree.squared_distance(V, F, P[idx])
        d2, tri, cp = np.atleast_1d(d2), np.atleast_1d(tri), np.asarray(cp).reshape(-1, 3)
        off = d2 > SURFACE * SURFACE
        idx, d2, tri, cp = idx[off], d2[off], tri[off], cp[off]
        side = _side(mesh, V, F, tree) if len(idx) else None
        if side is not None:
            yes, sure = side(P[idx], d2, tri, cp)
            out[idx[sure]] = yes[sure]
            idx = idx[~sure]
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
    """Nearest crossing farther than RAY_EPS along each ray (unit directions), from either side of a face.

    A ray that only grazes the outline (along a face of a box, through its corner) is a hit, as in trimesh."""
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
    t, tri = _cast(V, F, tree, O, D)
    miss = np.nonzero((tri < 0) & _near_box(V, O, D))[0]
    if len(miss):  # the compiled test drops a ray exactly on the outline: look a GRAZE to each side of it
        d = D[miss]
        u = np.cross(d, np.eye(3)[np.argmin(np.abs(d), axis=1)])
        u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-300)
        v = np.cross(d, u)
        for a, b in ((0.8, 0.6), (-0.6, 0.8), (-0.8, -0.6), (0.6, -0.8)):
            s, k = _cast(V, F, tree, O[miss] + GRAZE * (a * u + b * v), d)
            nearer = s < t[miss]
            t[miss[nearer]], tri[miss[nearer]] = s[nearer], k[nearer]
    return t, tri


GRAZE = 1e-6  # mm


def _near_box(V, O, D):
    """Rays that pass within GRAZE of the mesh's bounding box."""
    with np.errstate(divide="ignore", invalid="ignore"):
        a = (V.min(axis=0) - 2 * GRAZE - O) / D
        b = (V.max(axis=0) + 2 * GRAZE - O) / D
    lo, hi = np.fmin(a, b), np.fmax(a, b)
    return np.nanmin(hi, axis=1) >= np.maximum(np.nanmax(lo, axis=1), 0.0)


def _cast(V, F, tree, O, D):
    t, tri = np.full(len(O), np.inf), np.full(len(O), -1)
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
