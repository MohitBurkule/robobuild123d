"""Small shape helpers shared by the tub and the lid."""

from build123d import Align, Box, Cylinder, Plane, Polyline, Pos, extrude, fillet, make_face

from robot.cad.parts_lib import both  # noqa: F401

FAR = 200.0
UP = (Align.CENTER, Align.CENTER, Align.MIN)


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=UP)


def post(x, y, r, z0, z1):
    return Pos(x, y, z0) * Cylinder(r, z1 - z0, align=UP)


def prism(face):
    """Stand a plan face up from the floor."""
    return extrude(face, FAR, dir=(0, 0, 1))


def side(points, soften=None, radius=0.0):
    """Solid of the full width from a (y, z) side view; the corner `soften` is rounded with `radius`."""
    face = make_face(Polyline(*points, close=True))
    if soften:
        face = fillet(face.vertices().sort_by_distance((*soften, 0))[0], radius)
    return extrude(Plane.YZ * face, FAR / 2, both=True)
