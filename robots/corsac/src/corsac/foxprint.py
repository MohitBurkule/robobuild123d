"""The fox face printed on paper and glued on the face plate, one flat part per colour, laid side by side.

Outlines (|x| from the middle, distance down the slope, mm) are traced on AWS 72, where the paper is whole, laid flat through the
plate's eight corners; AWS 74 shows the same print. The artwork is mirror-symmetric, so only one half is written down. Freehand
drawing: the points are data, not dimensions.
"""
from functools import cache

import build123d as bd
from shapely.affinity import scale
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from . import params as P

# filled shapes
CHEEK_LINE = ((0.0, 42.45), (0.9, 42.5), (3.5, 41.9), (6.5, 41.1), (7.4, 40.4), (7.5, 41.1), (8.0, 41.25), (9.8, 40.7), (13.0, 39.1), (16.5, 37.4), (20.4, 35.8),
              (23.7, 35.0), (25.6, 34.6), (27.4, 34.5))
TUFT_BACK = ((27.4, 34.5), (25.5, 35.3), (24.0, 36.5))                       # from the tip of the fur tuft back to the next one
TUFT_LOW = ((24.0, 36.5), (25.5, 36.1), (27.5, 35.9), (29.9, 36.1), (32.0, 36.4))      # runs off the sheet
EYE = ((7.7, 38.35), (9.5, 37.4), (12.0, 35.5), (14.5, 33.4), (17.0, 30.8), (19.5, 28.6), (20.3, 30.3), (20.9, 33.0), (20.8, 34.6), (20.4, 35.8), (16.5, 37.4),
       (13.0, 39.1), (9.8, 40.6), (8.9, 40.4), (8.2, 39.6))
NOSE = ((-3.3, 42.75), (-1.8, 43.1), (0.0, 43.25), (1.8, 43.1), (3.3, 42.75), (3.4, 43.0), (2.7, 44.2), (1.0, 46.0), (-1.0, 46.0), (-2.7, 44.2), (-3.4, 43.0))
EAR = ((22.75, -1.0), (21.4, 2.6), (19.5, 5.9), (17.7, 9.0), (15.2, 13.4), (17.5, 13.5), (20.5, 13.8), (24.0, 14.9), (26.5, 16.2), (28.4, 17.6), (28.5, 15.5),
       (28.0, 11.5), (26.6, 6.9), (24.8, 2.6))
EAR_FUR = ((15.2, 13.4), (16.6, 11.2), (17.8, 10.5), (20.5, 10.1), (19.4, 11.6), (20.4, 11.7), (23.0, 11.8), (25.0, 12.4), (26.2, 13.0), (24.9, 12.9), (23.5, 13.3),
           (25.5, 13.9), (27.2, 14.9), (28.4, 15.8), (28.4, 17.6), (26.5, 16.2), (24.0, 14.9), (20.5, 13.8), (17.5, 13.5))
# open pen strokes
STROKES = (
    ((24.0, 36.5), (22.5, 37.9)),                                             # end of the fur tuft
    ((30.6, 36.6), (29.8, 37.8), (28.9, 39.0), (27.4, 40.8)),                 # fur at the edge of the sheet
    ((6.7, 37.9), (7.2, 38.4), (7.7, 38.35)), ((7.2, 38.4), (7.4, 40.4)),     # inner corner of the eye
    ((19.5, 28.6), (19.8, 28.2)),
    ((16.3, 25.9), (14.3, 28.2), (11.3, 31.4), (8.9, 33.7)),                  # brow
    ((19.7, 25.9), (16.5, 28.4), (13.0, 31.7), (10.0, 34.8), (8.1, 36.6), (7.5, 36.7), (7.0, 36.0)),
    ((12.7, 33.4), (10.5, 35.1), (7.7, 37.7)),
    ((11.1, 40.3), (13.5, 39.1), (16.0, 38.2), (20.1, 37.3)),                 # fold under the eye
    ((28.4, 16.0), (27.1, 16.3), (27.9, 17.0)),
)

COLORS = {"white": "#f4f2ee", "cream": "#d9d3c8", "grey": "#a3a2a5", "ink": "#2a2b2c"}     # sampled on the photos


def both(shape):
    """The shape and its mirror image."""
    return unary_union([shape, scale(shape, -1.0, 1.0, origin=(0, 0))])


def pen(points):
    return LineString(points).buffer(P.PEN_W / 2, cap_style="flat", join_style="mitre", mitre_limit=2.0)


def outline(points):
    shape, half = Polygon(points), P.PEN_W / 2
    return shape.buffer(half, join_style="mitre", mitre_limit=2.0) - shape.buffer(-half, join_style="mitre", mitre_limit=2.0)


def polygons(area):
    return [g for g in getattr(area, "geoms", [area]) if g.geom_type == "Polygon" and g.area > P.CRUMB]


def even(ring):
    """The ring walked in even steps: short enough to follow the knife round a corner, too long to leave stubs."""
    steps = int(ring.length / P.STEP)
    return Polygon([ring.interpolate(k / steps, normalized=True) for k in range(steps)]).simplify(P.STEP / 50).exterior


def round_corners(area):
    """The area with every corner, inside and outside, as round as the knife."""
    r = P.KNIFE_R
    return unary_union([Polygon(even(g.exterior), [even(h) for h in g.interiors if Polygon(h).area > P.CRUMB])
                        for g in polygons(area.buffer(r).buffer(-2 * r).buffer(r))])


@cache
def areas(screws=P.FACE_SCREWS):
    """Colour -> polygons. Every colour takes what the ones before it have left, so nothing is printed twice; the fills end
    under the pen lines. The sheet is the plate's outline without the teeth, open round the screw heads."""
    half = [*P.FACE_TOP, P.FACE_CHIN]
    paper = Polygon(half + [(-x, y) for x, y in reversed(half)])
    holes = both(unary_union([Point(p).buffer(P.BTN_D / 2 + P.GAP, quad_segs=P.HOLE_STEPS) for p in screws]))
    inner, core, inmost = (paper.buffer(-P.PAPER_RIM - k * P.PEN_W / 2, join_style="mitre") for k in range(3))
    fur, ear, eye, tuft = CHEEK_LINE + TUFT_BACK + TUFT_LOW, Polygon(EAR), Polygon(EYE), Polygon(EAR_FUR)
    cheek = Polygon([*fur, (fur[-1][0], P.BIG), (0.0, P.BIG)])
    lines = unary_union([pen(p) for p in (fur, *STROKES)] + [outline(p) for p in (EYE, EAR, EAR_FUR)])
    layers = {"ink": unary_union([both(lines) & core, Polygon(NOSE) & core, inner - inmost]),
              "white": unary_union([both(unary_union([eye, tuft])), paper - core]),
              "cream": both(unary_union([cheek, ear])) & core, "grey": core}
    out, used = {}, holes
    for name, area in layers.items():
        area = round_corners(area)
        out[name] = polygons(area - used)
        used = unary_union([used, area])
    return out


def printed(name, screws=P.FACE_SCREWS):
    """One colour of the print, lying on the front of the face plate, in the plate's frame."""
    def face(ring):
        return bd.make_face(bd.Polyline(*ring.coords[:-1], close=True))
    solids = []
    for g in areas(screws)[name]:
        piece = bd.extrude(face(g.exterior), amount=P.PAPER_T, dir=(0, 0, 1))
        for hole in g.interiors:
            piece -= bd.extrude(face(hole), amount=P.PAPER_T, dir=(0, 0, 1))
        solids += piece.solids()
    return bd.Compound(children=solids) if len(solids) > 1 else bd.Part(solids)
