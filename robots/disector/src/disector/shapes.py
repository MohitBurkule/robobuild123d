"""Small shape helpers."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P

SIDES = (-1, 1)
SLOPE_PLANE = bd.Plane(origin=(0, P.Y_TOP, P.Z_TOP), x_dir=(1, 0, 0), z_dir=(0, P.SL_Z, P.SL_Y))       # (x, s, n)


def span(x, y, z):
    """Box from (lo, hi) pairs."""
    (x0, x1), (y0, y1), (z0, z1) = (sorted(v) for v in (x, y, z))
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def rod(r, at, axis, length):
    return bd.Solid.make_cylinder(r, length, bd.Plane(origin=at, z_dir=axis))


def rod_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return rod(r, (x0, y, z), (1, 0, 0), x1 - x0)


def _turn(points, i):
    a, b, c = points[i - 1], points[i], points[(i + 1) % len(points)]
    return (b - a).get_angle(c - b)


def _slab(points, move, fillet, only, bend=0.0):
    face = bd.Face(bd.Wire.make_polygon(points, close=True))
    rounds = {} if only is None else dict(only)
    for i, p in enumerate(points):
        r = rounds.get(i, fillet)
        if r and _turn(points, i) >= bend:
            v = min(face.vertices(), key=lambda q: (bd.Vector(q) - p).length)
            face = face.fillet_2d(r, [v])
    return bd.Solid.extrude(face, move)


def slab_x(points, x0, x1, fillet=0.0, only=None, bend=0.0):
    """Closed (y, z) outline extruded from x0 to x1; corners rounded by `fillet`, or by `only` {index: radius}.
    Corners that turn less than `bend` degrees stay as drawn."""
    return _slab([bd.Vector(x0, y, z) for y, z in points], bd.Vector(x1 - x0, 0, 0), fillet, only, bend)


def slab_z(points, z0, z1, fillet=0.0, only=None):
    return _slab([bd.Vector(x, y, z0) for x, y in points], bd.Vector(0, 0, z1 - z0), fillet, only)


def window(x, y, z, r, only=None):
    """Box from (lo, hi) pairs with rounded upright corners."""
    (x0, x1), (y0, y1) = sorted(x), sorted(y)
    return slab_z([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], *z, r, only)


def slab_n(points, n0, n1, fillet=0.0, only=None):
    """Closed (x, s) outline on the front slope, from height n0 to n1 above the sheet."""
    pts = [SLOPE_PLANE.from_local_coords(bd.Vector(x, s, n0)) for x, s in points]
    return _slab(pts, SLOPE_PLANE.z_dir * (n1 - n0), fillet, only)


def on_slope(x, s, n=0.0):
    return tuple(SLOPE_PLANE.from_local_coords(bd.Vector(x, s, n)))


def solid(s):
    """The one solid of a boolean result (loud when a part fell apart)."""
    out = s.solids()
    if len(out) != 1:
        raise ValueError(f"expected one solid, got {len(out)} (volumes {[round(o.volume, 2) for o in out]})")
    return out[0].clean()


def cove(corner, u, v, move, r):
    """Round filler of an inside corner at `corner` between the face directions u and v, swept along `move`."""
    c, u, v = bd.Vector(corner), bd.Vector(u).normalized(), bd.Vector(v).normalized()
    half = math.radians(u.get_angle(v)) / 2
    a, b = c + u * (r / math.tan(half)), c + v * (r / math.tan(half))
    mid = c + (u + v).normalized() * (r / math.sin(half) - r)
    wire = bd.Wire([bd.Edge.make_line(c, a), bd.Edge.make_three_point_arc(a, mid, b), bd.Edge.make_line(b, c)])
    return bd.Solid.extrude(bd.Face(wire), bd.Vector(move))


def mirrored(s, side):
    """Parts are drawn on the right; side -1 gives the left one."""
    return s if side > 0 else s.mirror(bd.Plane.YZ)


def ring(r, n, phase):
    return [(r * math.cos(math.radians(phase + 360 * i / n)), r * math.sin(math.radians(phase + 360 * i / n))) for i in range(n)]
