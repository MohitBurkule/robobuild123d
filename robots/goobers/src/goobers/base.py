"""Small shape helpers shared by the tub and the lid."""

from build123d import Align, Box, Circle, Cylinder, Edge, Face, Kind, Plane, Polyline, Pos, Rectangle, Wire, extrude, fillet, make_face, mirror, offset

from . import params as P

FAR = 200.0
UP = (Align.CENTER, Align.CENTER, Align.MIN)


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=UP)


def post(x, y, r, z0, z1):
    return Pos(x, y, z0) * Cylinder(r, z1 - z0, align=UP)


def both(shape):
    return shape + mirror(shape, Plane.YZ)


def plan(half, bow=P.REAR_BOW, inset=0.0):
    """Face from a right-hand outline (front to rear), mirrored; the rear edge is an arc bowed back by `bow`."""
    right = list(half)
    left = [(-x, y) for x, y in reversed(right)]
    (xr, yr) = right[-1]
    edges = [Edge.make_line((*a, 0), (*b, 0)) for a, b in zip(right, right[1:])]
    edges += [Edge.make_three_point_arc((xr, yr, 0), (0, yr - bow, 0), (-xr, yr, 0))]
    edges += [Edge.make_line((*a, 0), (*b, 0)) for a, b in zip(left, left[1:])]
    edges += [Edge.make_line((-right[0][0], right[0][1], 0), (*right[0], 0))]
    face = Face(Wire(edges))
    return face if not inset else Face(face.outer_wire().offset_2d(-inset))


def prism(face):
    """Stand a plan face up from the floor."""
    return extrude(face, FAR, dir=(0, 0, 1))


def side(points, soften=None, radius=0.0):
    """Solid of the full width from a (y, z) side view; the corner `soften` is rounded with `radius`."""
    face = make_face(Polyline(*points, close=True))
    if soften:
        face = fillet(face.vertices().sort_by_distance((*soften, 0))[0], radius)
    return extrude(Plane.YZ * face, FAR / 2, both=True)


def room(half, inset, islands, r):
    """Plan of a hollow: the outline moved in by the wall, less the solid `islands`, every corner rounded with `r`."""
    face = plan(half, inset=inset)
    for i in islands:
        face -= i
    small = max(offset(face, -r).faces(), key=lambda f: f.area)
    return offset(small, r, kind=Kind.ARC)  # shrink and grow again: a rolling ball of radius r


def disc(x, y, r):
    return Pos(x, y) * Circle(r)


def corner_post(x, y, r):
    """Plan of a square post round (x, y) that runs on into the rear corner of the outline behind it."""
    return Pos(x - r, y + r) * Rectangle(FAR, FAR, align=(Align.MIN, Align.MAX))
