"""Small solid helpers shared by the part modules."""

import build123d as b


def box(x0, x1, y0, y1, z0, z1):
    return b.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(b.Location((x0, y0, z0)))


def rod(r, p, axis, length):
    """Cylinder from point `p` along `axis`."""
    return b.Solid.make_cylinder(r, length, b.Plane(origin=p, z_dir=axis))


def yz(points, x0, x1):
    """Polygon in the YZ plane extruded from x0 to x1."""
    f = b.Face(b.Wire.make_polygon([b.Vector(x0, y, z) for y, z in points], close=True))
    return b.Solid.extrude(f, b.Vector(x1 - x0, 0, 0))


def one(shape):
    s = shape.clean() if hasattr(shape, "clean") else shape
    parts = s.solids()
    if len(parts) != 1:
        raise ValueError(f"expected one solid, got {len(parts)}: {[round(q.volume, 2) for q in parts]}")
    return parts[0]


def fuse(first, *rest):
    return first.fuse(*rest) if rest else first


def cut(base, *tools):
    return base.cut(*tools) if tools else base


def flip(solid, side):
    """Right-hand part (side +1) or its mirror image (side -1)."""
    return solid if side > 0 else solid.mirror(b.Plane.YZ)


def common(a, c):
    """Intersection as a single solid."""
    r = a.intersect(c)
    parts = r.solids() if hasattr(r, "solids") else [q for item in r for q in item.solids()]
    return parts[0] if len(parts) == 1 else parts[0].fuse(*parts[1:])
