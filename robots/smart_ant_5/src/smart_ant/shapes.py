"""Small shape helpers shared by all parts."""
from build123d import Align, Box, Circle, Cylinder, Location, Plane, Polygon, Pos, Rot, Sketch, extrude, make_hull, mirror

from . import params as P

MIN3 = (Align.MIN,) * 3
SLOPE = Location(P.slope(0), (-P.TILT, 0, 0))        # slope frame -> world


def box(xs, ys, zs):
    (x0, x1), (y0, y1), (z0, z1) = (sorted(v) for v in (xs, ys, zs))
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN3)


def slab(xs, ts, ns):
    """Box in the slope frame, in world position."""
    return SLOPE * box(xs, ts, ns)


def yz(points, xs):
    """(y, z) outline extruded along X."""
    x0, x1 = sorted(xs)
    return Pos(x0, 0, 0) * extrude(Plane.YZ * Polygon(*points, align=None), x1 - x0, dir=(1, 0, 0))


def xy(points, zs):
    z0, z1 = sorted(zs)
    return Pos(0, 0, z0) * extrude(Polygon(*points, align=None), z1 - z0)


def rod_x(r, xs, y, z):
    x0, x1 = sorted(xs)
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def rod_z(r, zs, x, y):
    z0, z1 = sorted(zs)
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def rod_n(r, ns, x, t):
    """Cylinder square to the slope."""
    return SLOPE * rod_z(r, ns, x, t)


def hull_x(circles, xs):
    """Convex outline round (y, z, r) circles, extruded along X."""
    x0, x1 = sorted(xs)
    sk = Sketch() + [Pos(y, z) * Rot(0, 0, 200) * Circle(r) for y, z, r in circles]
    return Pos(x0, 0, 0) * extrude(Plane.YZ * make_hull(sk.edges()), x1 - x0, dir=(1, 0, 0))


def total(items):
    items = list(items)
    out = items[0]
    for i in items[1:]:
        out += i
    return out


def both(shape):
    return shape + mirror(shape, Plane.YZ)


def below(point, normal):
    """Everything on the back side of a plane."""
    side = 2 * P.THRU
    return Plane(origin=point, z_dir=normal) * Pos(0, 0, -side / 2) * Box(side, side, side)
