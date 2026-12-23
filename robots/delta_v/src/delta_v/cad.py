"""Small build123d helpers shared by the part files."""

from __future__ import annotations

import build123d as bd


def box(x0, x1, y0, y1, z0, z1):
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def cyl(r, a, b):
    """Cylinder from point a to point b."""
    a, b = bd.Vector(a), bd.Vector(b)
    return bd.Plane(origin=a, z_dir=(b - a).normalized()) * bd.Cylinder(
        r, (b - a).length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def yz(points, x0, x1):
    """Polygon in the (y, z) plane extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    return bd.extrude(bd.Plane.YZ.offset(x0) * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def yz_sketch(sk, x0, x1):
    x0, x1 = sorted((x0, x1))
    return bd.extrude(bd.Plane.YZ.offset(x0) * sk, x1 - x0)


def rounded(sk, r):
    """Round the convex corners of a cavity sketch (= the inside corners of the printed part)."""
    return bd.offset(bd.offset(sk, -r, kind=bd.Kind.INTERSECTION), r, kind=bd.Kind.ARC)


def rect(x0, x1, y0, y1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(abs(x1 - x0), abs(y1 - y0))


def circ(x, y, r):
    return bd.Pos(x, y) * bd.Circle(r)


def one(shape):
    """The single solid of a finished part; anything else is a modelling error."""
    s = shape.solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)}: {[round(q.volume, 1) for q in s]}")
    return s[0].clean()


def flip(shape):
    return bd.mirror(shape, about=bd.Plane.YZ)
