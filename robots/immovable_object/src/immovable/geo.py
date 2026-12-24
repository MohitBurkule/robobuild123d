"""Small geometry helpers shared by the part builders."""

import build123d as bd
from robot.cad.parts_lib import rod_x as cyl_x, single as solid, span as bx  # noqa: F401


def cyl_z(r, x, y, z0, z1):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def both(half):
    """`half` (built on the +x side) plus its mirror image."""
    return [half, bd.mirror(half, about=bd.Plane.YZ)]


def yz_face(edges):
    """Face from edges drawn as (y, z) points on the plane x = 0."""
    return bd.Plane.YZ * bd.make_face(edges)

