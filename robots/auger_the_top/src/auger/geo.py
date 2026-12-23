"""Small build123d helpers shared by the part modules."""

import build123d as bd


def box(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box from its bounds (either order)."""
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def cyl(r, length, at, axis):
    return bd.Solid.make_cylinder(r, length, bd.Plane(origin=at, z_dir=axis))


def cyl_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return cyl(r, x1 - x0, (x0, y, z), (1, 0, 0))


def _inside_corners(face, points):
    """Vertices of `face` where the outline turns against its winding."""
    n = len(points)
    turn = []
    for i, (y, z) in enumerate(points):
        (ay, az), (by, bz) = points[i - 1], points[(i + 1) % n]
        turn.append((y - ay) * (bz - z) - (z - az) * (by - y))
    area = sum(points[i - 1][0] * points[i][1] - points[i][0] * points[i - 1][1] for i in range(n))
    inner = [points[i] for i in range(n) if turn[i] * area < -1e-9]
    return [v for v in face.vertices() if any(abs(v.Y - y) + abs(v.Z - z) < 1e-6 for y, z in inner)]


def slab_x(points, x0, x1, fillet=0.0, inside_only=False):
    """(y, z) outline extruded from x0 to x1, its corners (or just the inside ones) rounded by `fillet`."""
    x0, x1 = sorted((x0, x1))
    face = bd.make_face(bd.Polyline(*[(0.0, y, z) for y, z in points], close=True)).faces()[0]
    if fillet:
        face = face.fillet_2d(fillet, _inside_corners(face, points) if inside_only else face.vertices())
    if face.normal_at().X < 0:
        face = -face
    return bd.Solid.extrude(face, bd.Vector(x1 - x0, 0, 0)).moved(bd.Location((x0, 0, 0)))


def stadium_x(y0, y1, z, r, x0, x1):
    """Rounded bar in the YZ plane between two end centres."""
    return cyl_x(r, x0, x1, y0, z).fuse(cyl_x(r, x0, x1, y1, z), box(x0, x1, y0, y1, z - r, z + r)).clean()


def mirrored(solid):
    return solid.mirror(bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)}: {[round(q.volume, 1) for q in s]}")
    return s[0]
