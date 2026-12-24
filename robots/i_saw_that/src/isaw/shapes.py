"""Small shape helpers."""

from __future__ import annotations

import math

import build123d as bd


def span(x, y, z):
    """Box from (lo, hi) pairs."""
    (x0, x1), (y0, y1), (z0, z1) = (sorted(v) for v in (x, y, z))
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def rod_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return bd.Solid.make_cylinder(r, x1 - x0, bd.Plane(origin=(x0, y, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))


def rod_z(r, x, y, z0, z1):
    return bd.Solid.make_cylinder(r, z1 - z0, bd.Plane(origin=(x, y, z0)))


def _slab(points, move, fillet, only):
    face = bd.Face(bd.Wire.make_polygon(points, close=True))
    if fillet:
        for p in points if only is None else [points[i] for i in only]:
            v = min(face.vertices(), key=lambda q: (bd.Vector(q) - p).length)
            face = face.fillet_2d(fillet, [v])
    return bd.Solid.extrude(face, move)


def slab_x(points, x0, x1, fillet=0.0, only=None):
    """Closed (y, z) outline extruded from x0 to x1; corners (all, or the indices in `only`) rounded."""
    return _slab([bd.Vector(x0, y, z) for y, z in points], bd.Vector(x1 - x0, 0, 0), fillet, only)


def slab_z(points, z0, z1, fillet=0.0, only=None):
    return _slab([bd.Vector(x, y, z0) for x, y in points], bd.Vector(0, 0, z1 - z0), fillet, only)


def slot_y(x, y, z0, z1, r):
    """Upright slot through a wall that faces y, its two bottom corners rounded."""
    b = span(x, y, (z0, z1))
    low = [e for e in b.edges().filter_by(bd.Axis.Y) if e.center().Z < z0 + r]
    return b.fillet(r, low)


def solid(s):
    """The one solid of a boolean result (loud when a part fell apart)."""
    out = s.solids()
    if len(out) != 1:
        raise ValueError(f"expected one solid, got {len(out)} (volumes {[round(o.volume, 2) for o in out]})")
    return out[0].clean()


def mirrored(s, side):
    """Parts are drawn on the right; side -1 gives the left one."""
    return s if side > 0 else s.mirror(bd.Plane.YZ)


def both(s):
    return s + s.mirror(bd.Plane.YZ)


def ring(r, n, phase):
    return [(r * math.cos(math.radians(phase + 360 * i / n)), r * math.sin(math.radians(phase + 360 * i / n))) for i in range(n)]
