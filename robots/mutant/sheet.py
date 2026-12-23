"""Bent sheet: a strip profile with true cylindrical folds, extruded to the sheet's width."""

from build123d import Align, Box, BuildPart, BuildSketch, Cylinder, Location, Mode, Plane, Polygon, add, extrude, fillet


def build(outer, inner, radius, thickness, x0, x1, holes=(), notches=()):
    """`outer` / `inner`: matching (y, z) corner lists of the sheet's two faces, folds at every middle corner.
    `holes`: [x, y, z, r] vertical through holes; `notches`: [x0, x1, y0, y1, z] rectangular cut-outs."""
    with BuildPart() as part:
        with BuildSketch(Plane.YZ.offset(x0)) as sk:
            Polygon(*map(tuple, outer), *map(tuple, reversed(inner)), align=None)
            at = lambda pts: [v for v in sk.sketch_local.vertices() if any(abs(v.X - p[0]) + abs(v.Y - p[1]) < 1e-3 for p in pts)]
            fillet(at(inner[1:-1]), radius)
            fillet(at(outer[1:-1]), radius + thickness)
        extrude(amount=x1 - x0)
        for x, y, z, r in holes:
            add(Cylinder(r, 4 * thickness, align=(Align.CENTER,) * 3, mode=Mode.PRIVATE).moved(Location((x, y, z))), mode=Mode.SUBTRACT)
        for a, b, c, d, z in notches:
            add(Box(b - a, d - c, 4 * thickness, mode=Mode.PRIVATE).moved(Location(((a + b) / 2, (c + d) / 2, z))), mode=Mode.SUBTRACT)
    return part.part
