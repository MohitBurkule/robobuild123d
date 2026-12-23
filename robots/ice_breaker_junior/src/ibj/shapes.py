"""Small drawing helpers shared by the part files (all in the body frame)."""
import build123d as bd

MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def _face(points):
    return bd.make_face(bd.Polyline(*points, close=True))


def yz(points, x0, x1):
    """Prism: outline [(y, z)] extruded from x0 to x1."""
    lo, hi = sorted((x0, x1))
    return bd.extrude(bd.Plane.YZ.offset(lo) * _face(points), hi - lo)


def xy(points, z0, z1):
    return bd.extrude(bd.Plane.XY.offset(z0) * _face(points), z1 - z0)


def xcyl(r, x0, x1, y, z):
    lo, hi = sorted((x0, x1))
    return bd.Pos(lo, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, hi - lo, align=MIN)


def ycyl(r, y0, y1, x, z):
    return bd.Pos(x, y1, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, y1 - y0, align=MIN)


def zcyl(r, z0, z1, x, y):
    return bd.Pos(x, y, z0) * bd.Cylinder(r, z1 - z0, align=MIN)


def hull_yz(circles, x0, x1):
    """Convex hull of circles [(y, z, r)] extruded along x."""
    lo, hi = sorted((x0, x1))
    sk = bd.make_hull((bd.Sketch() + [bd.Pos(y, z) * bd.Circle(r) for y, z, r in circles]).edges())
    return bd.extrude(bd.Plane.YZ.offset(lo) * sk, hi - lo)


def mirror_x(s):
    return s.mirror(bd.Plane.YZ)


def side(part, sgn):
    """Parts are drawn for the right side; sgn = -1 gives the left one."""
    return part if sgn > 0 else mirror_x(part)
