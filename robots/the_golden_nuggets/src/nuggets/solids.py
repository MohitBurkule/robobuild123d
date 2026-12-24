"""Small solid helpers and the rounding of inside corners."""
from collections import Counter

import build123d as bd

from . import params as P

YZ = bd.Plane.YZ


def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def front_profile(points, y0, y1):
    """Extrude an (x, z) outline along Y."""
    return bd.Pos(0, y1, 0) * bd.extrude(bd.Plane.XZ * bd.make_face(bd.Polyline(*points, close=True)), y1 - y0)


def hull(*points):
    """Convex solid of the given corners."""
    from scipy.spatial import ConvexHull
    import numpy as np
    p = np.array(points, float)
    h = ConvexHull(p)
    planes = {}
    for simplex, eq in zip(h.simplices, h.equations):
        planes.setdefault(tuple((eq / 1.0).round(5)), set()).update(simplex)
    faces = []
    for eq, ids in planes.items():
        ids = list(ids)
        c, n = p[ids].mean(axis=0), np.array(eq[:3])
        u = p[ids[0]] - c
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        ids.sort(key=lambda i: np.arctan2((p[i] - c) @ v, (p[i] - c) @ u))
        faces.append(bd.Face(bd.Wire.make_polygon([tuple(p[i]) for i in ids], close=True)))
    s = bd.Solid(bd.Shell(faces))
    return bd.Part([s if s.volume > 0 else bd.Solid(bd.Shell([-f for f in faces]))])


def mirrored(part):
    return bd.mirror(part, YZ)


def both(part):
    """The part and its mirror image left / right."""
    return part + mirrored(part)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[(round(v.volume, 2), v.center()) for v in s]}"
    return s[0]


# ------------------------------------------------------------------------------------------------ inside corners
def _key(v):
    return tuple(round(c, 3) for c in (v.X, v.Y, v.Z))


def _pick(shape, axis):
    return shape.edges().filter_by(axis) if axis else shape.edges()


def inside_corners(solid, axis=None, wanted=None):
    """Mid points of the concave edges (along `axis`)."""
    owners = {}
    for f in solid.faces():
        for e in _pick(f, axis):
            owners.setdefault(_key(e @ 0.5), []).append((e, f))
    out = []
    for pair in owners.values():
        if len(pair) == 2:
            e, m = pair[0][0], pair[0][0] @ 0.5
            n = [f.normal_at(m) for _, f in pair]
            if (n[0] - n[1]).length > P.FIT and (wanted is None or wanted(m)):
                d = (n[0] - n[1]).normalized() * P.EPS / 2
                if solid.is_inside(m + d) and solid.is_inside(m - d):
                    out.append(e)
    return out


def _chains(edges):
    groups = []
    for e in edges:
        ends = {_key(e @ 0), _key(e @ 1)}
        near = [g for g in groups if g[0] & ends]
        groups = [g for g in groups if not g[0] & ends]
        groups.append((ends.union(*(g[0] for g in near)), [e @ 0.5] + [m for g in near for m in g[1]]))
    return sorted((g[1] for g in groups), key=len, reverse=True)


def soften(solid, axis=None, r=P.ROOT_R, wanted=None):
    """Round the inside corners chain by chain; a chain the kernel refuses is halved until the odd edge is alone."""
    def attempt(solid, mids):
        edges = [e for e in _pick(solid, axis) if any((e @ 0.5 - m).length < P.EPS for m in mids)]
        if not edges:
            return solid
        try:
            new = solid.fillet(r, edges)
            if new.is_valid and len(new.solids()) == 1 and new.volume > solid.volume and closed(new.solids()[0]):
                return new.solids()[0]
        except Exception:  # noqa: BLE001 - the kernel refuses crowded corners
            pass
        k = len(mids) // 2
        return attempt(attempt(solid, mids[:k]), mids[k:]) if k else solid
    for mids in _chains(inside_corners(solid, axis, wanted)):
        solid = attempt(solid, mids)
    return solid


def closed(solid):
    """Every edge of the solid's mesh is shared by exactly two triangles."""
    points, faces = solid.tessellate(P.EPS)
    index, count = {}, Counter()
    ids = [index.setdefault(tuple(round(v, 5) for v in p), len(index)) for p in points]
    for f in faces:
        a, b, c = (ids[i] for i in f)
        count.update(tuple(sorted(e)) for e in ((a, b), (b, c), (c, a)))
    return all(n == 2 for n in count.values())


def round_inside(solid, axis, wanted=None):
    """Inside corners along `axis` first and a little rounder, then the others (equal fillets would meet in a sphere patch)."""
    return one(soften(soften(solid, axis, P.BLEND, wanted), None, P.ROOT_R, wanted))
