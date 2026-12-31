"""Three small makers shared by the part files: a prism along x from a (y, z) outline, a rod along x, a box from limits."""
import build123d as bd

BIG = 200.0                          # past everything


def prism(outline, x0, x1):
    """Solid between x0 and x1; `outline` is a list of (y, z) points or a Sketch drawn in (y, z)."""
    points = isinstance(outline, list) and isinstance(outline[0], tuple)
    sk = bd.Sketch() + (bd.make_face(bd.Polyline(*outline, close=True)) if points else outline)
    return bd.Plane.YZ.offset(x0) * bd.extrude(sk, x1 - x0)


def rounded(sk, r):
    """The sketch with its outer corners rounded: a window cut with it has no sharp inside corner."""
    return bd.offset(bd.offset(sk, -r, kind=bd.Kind.INTERSECTION), r, kind=bd.Kind.ARC)


def rod(r, x0, x1, y, z):
    return prism(bd.Sketch() + bd.Pos(y, z) * bd.Circle(r), x0, x1)


def block(x, y, z):
    """Box from (low, high) limits on each axis."""
    size = [b - a for a, b in (x, y, z)]
    return bd.Pos(*[(a + b) / 2 for a, b in (x, y, z)]) * bd.Box(*size)


def post(r, at, axis, length):
    """Round post from `at` along `axis`."""
    return bd.extrude(bd.Plane(origin=at, z_dir=axis) * bd.Circle(r), length)
