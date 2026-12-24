"""Small geometry helpers shared by the part builders."""

import build123d as bd


def bx(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box from its bounds (any order)."""
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def cyl_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def cyl_z(r, x, y, z0, z1):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def both(half):
    """`half` (built on the +x side) plus its mirror image."""
    return [half, bd.mirror(half, about=bd.Plane.YZ)]


def yz_face(edges):
    """Face from edges drawn as (y, z) points on the plane x = 0."""
    return bd.Plane.YZ * bd.make_face(edges)


def solid(shape):
    s = shape.solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)}: {[round(x.volume, 1) for x in s]}")
    return s[0]
