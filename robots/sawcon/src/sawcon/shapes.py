"""Small shape helpers shared by the Sawcon parts."""

from __future__ import annotations

import build123d as bd
import numpy as np
from scipy.spatial import ConvexHull, HalfspaceIntersection


def span(x, y, z):
    """Box from (lo, hi) pairs."""
    (x0, x1), (y0, y1), (z0, z1) = (sorted(v) for v in (x, y, z))
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def rod_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return bd.Solid.make_cylinder(r, x1 - x0, bd.Plane(origin=(x0, y, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))


def rod_z(r, x, y, z0, z1):
    return bd.Solid.make_cylinder(r, z1 - z0, bd.Plane(origin=(x, y, z0)))


def slab_x(points, x0, x1, fillet=0.0):
    """Closed (y, z) outline extruded from x0 to x1, corners optionally rounded."""
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x0, y, z) for y, z in points], close=True))
    if fillet:
        face = face.fillet_2d(fillet, face.vertices())
    return bd.Solid.extrude(face, bd.Vector(x1 - x0, 0, 0))


TOP_FACING = 0.99


def solid(s):
    """The one solid of a boolean result (loud when a part fell apart)."""
    out = s.solids()
    if len(out) != 1:
        raise ValueError(f"expected one solid, got {len(out)} (volumes {[round(o.volume, 2) for o in out]})")
    return out[0].clean()


def _poly(points):
    hull = ConvexHull(points)
    planes = {}
    for eq, tri in zip(hull.equations, hull.simplices):
        planes.setdefault(tuple(np.round(eq, 4)), set()).update(tri)
    faces = []
    for eq, ids in planes.items():
        n = np.array(eq[:3])
        P = points[sorted(ids)]
        c = P.mean(0)
        u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0])
        u /= np.linalg.norm(u)
        order = np.argsort(np.arctan2((P - c) @ np.cross(n, u), (P - c) @ u))
        faces.append(bd.Face(bd.Wire.make_polygon([bd.Vector(*p) for p in P[order]], close=True)))
    return bd.Solid(bd.Shell(faces))


def hull(points, wall=0.0, open_up=0.0, floor=None):
    """Convex solid through the points; with `wall`, the cavity left inside that wall, running `open_up` mm out of the top; `floor` is the wall under it."""
    points = np.asarray(points, float)
    if not wall:
        return _poly(points)
    eq = ConvexHull(points).equations.copy()
    eq[:, 3] += np.where(eq[:, 2] > TOP_FACING, -open_up, wall)
    if floor is not None:
        eq[:, 3] += np.where(eq[:, 2] < -TOP_FACING, floor - wall, 0.0)
    return _poly(HalfspaceIntersection(np.unique(np.round(eq, 6), axis=0), points.mean(0)).intersections)
