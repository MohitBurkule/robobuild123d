"""Small solid helpers and the rounding of inside corners."""
from functools import partial

import build123d as bd

from robot.cad.rounding import closed_mesh, fills
from robot.cad.rounding import round_inside as _round_inside
from robot.cad.rounding import soften_chains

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
CHECKS = (fills, closed_mesh())
soften = partial(soften_chains, r=P.ROOT_R, checks=CHECKS)


def round_inside(solid, axis, where=None):
    """Inside corners along `axis` first and a little rounder, then the others."""
    return one(_round_inside(solid, P.ROOT_R, r_along=P.BLEND, axis=axis, where=where, checks=CHECKS))
