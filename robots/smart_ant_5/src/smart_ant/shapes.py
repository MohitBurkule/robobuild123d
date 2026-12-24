"""Drawing helpers of robot.shapes taking (lo, hi) pairs, and the same in the slope frame."""
from build123d import Box, Circle, Location, Plane, Pos, Rot, Sketch, extrude, make_hull

from robot import shapes as S
from robot.shapes import both  # noqa: F401

from . import params as P

SLOPE = Location(P.slope(0), (-P.TILT, 0, 0))        # slope frame -> world


def box(xs, ys, zs):
    return S.box(*xs, *ys, *zs)


def yz(points, xs):
    """(y, z) outline extruded along X."""
    return S.prism_x(points, *xs)


def xy(points, zs):
    return S.prism_z(points, *zs)


def rod_x(r, xs, y, z):
    return S.rod_x(r, *xs, y, z)


def rod_z(r, zs, x, y):
    return S.rod_z(r, *zs, x, y)


def slab(xs, ts, ns):
    """Box in the slope frame, in world position."""
    return SLOPE * box(xs, ts, ns)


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


def below(point, normal):
    """Everything on the back side of a plane."""
    side = 2 * P.THRU
    return Plane(origin=point, z_dir=normal) * Pos(0, 0, -side / 2) * Box(side, side, side)
