"""Small solid helpers and the rounding of inside corners."""
from functools import partial

import build123d as bd

from robot.cad.parts_lib import both, front_profile, mirrored, one, rod_x, rod_z, side_profile, span  # noqa: F401
from robot.cad.rounding import closed_mesh, fills
from robot.cad.rounding import round_inside as _round_inside
from robot.cad.rounding import soften_chains

from . import params as P

YZ = bd.Plane.YZ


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


# ------------------------------------------------------------------------------------------------ inside corners
CHECKS = (fills, closed_mesh())
soften = partial(soften_chains, r=P.ROOT_R, checks=CHECKS)


def round_inside(solid, axis, where=None):
    """Inside corners along `axis` first and a little rounder, then the others."""
    return one(_round_inside(solid, P.ROOT_R, r_along=P.BLEND, axis=axis, where=where, checks=CHECKS))
