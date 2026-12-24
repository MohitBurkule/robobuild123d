"""Printed name label for a flat front face: the paper strip with the letters let into it, or the letters, as thin film."""

from build123d import Circle, Plane, Pos, Rectangle, Sketch, Text, extrude

FONT = "DejaVu Sans"
DOT = 0.05                    # probe radius that tells real corners from smooth joints in an outline, mm


def corners(letter):
    dots = [(v, Pos(*v) * Circle(DOT)) for v in letter.vertices()]
    share = lambda dot: sum(f.area for f in (dot & letter).faces()) / dot.area
    return [v for v, dot in dots if abs(share(dot) - 0.5) > 0.1]


def lettering(text, height, radius):
    """Letters with every corner rounded, as a printer or a cutter leaves them."""
    return Sketch() + [f.fillet_2d(radius, corners(f)) for f in Text(text, height, font=FONT).faces()]


def build(at, thickness, text, height, size=None, shift=(0, 0), radius=0.15):
    """`at`: centre of the lettering on a surface that looks along +y; the text reads right from in front.
    With `size` (width, height) it is the strip round the letters, its centre `shift` (right, up) from theirs."""
    film = lettering(text, height, radius)
    if size:
        film = Pos(*shift) * Rectangle(*size) - film
    return extrude(Plane(origin=tuple(at), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)) * film, thickness)
