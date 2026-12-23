"""Small sketch and solid helpers shared by the Relativity parts."""
import build123d as bd


def poly(points):
    return bd.make_face(bd.Polyline(*points, close=True))


def prism_z(points, z0, z1):
    return bd.extrude(bd.Pos(0, 0, z0) * poly(points), z1 - z0)


def prism_x(points_yz, x0, x1):
    """(y, z) outline extruded along +x from x0 to x1."""
    plane = bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return bd.extrude(plane * poly(points_yz), x1 - x0)


def cyl_z(r, x, y, z0, z1):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def cyl_x(r, y, z, x0, x1):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def mirrored(shape):
    return bd.mirror(shape, about=bd.Plane.YZ)


def both(shape):
    """The shape plus its mirror image on the left side."""
    return shape + mirrored(shape)


def single(shape):
    """Largest solid of a boolean result."""
    return max(shape.solids(), key=lambda s: s.volume)
