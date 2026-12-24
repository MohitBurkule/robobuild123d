"""Fox face print: a paper sheet stuck on the black face plate, one part per colour.

Traced from the AWS 72 photo, squared up on the eight corners of the plate. The points are the robot's right half, (|x|, distance down
the slope) in millimetres; the left half is its mirror image. Ink lines are gaps in the sheet through which the black plate shows.
"""
import cmath
import math

from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from . import params as P

SHEET_T, SHEET_IN = 0.1, 0.5            # sheet thickness, plate edge left bare round the sheet
INK = 0.3                               # line width
LOW = 2 * P.FACE_CHIN[1]                # below the chin, so that cuts run through the lower edge

EYE = [(19.4, 28.2), (17.5, 30.5), (14.2, 33.2), (10.8, 35.75), (7.6, 38.0), (7.9, 39.3), (9.0, 40.1), (10.8, 39.8), (15.0, 37.6),
       (20.0, 35.25), (20.8, 33.0), (20.4, 30.3)]
MUZZLE = [(40.0, 35.4), (29.5, 35.4), (25.8, 35.6), (23.5, 36.5), (22.5, 37.3), (24.0, 35.7), (25.6, 34.7), (27.2, 34.0), (23.3, 34.4),
          (20.0, 35.5), (15.0, 37.5), (10.8, 39.7), (8.1, 41.0), (7.7, 40.1), (6.9, 40.7), (3.3, 41.7), (0.0, 42.4)]
NOSE = [(0.0, 42.6), (3.4, 42.6), (1.0, 45.9), (1.0, LOW), (0.0, LOW)]
EAR = [(22.3, -1.1), (21.5, 1.0), (19.6, 4.3), (17.3, 8.5), (16.25, 10.75), (15.0, 13.0), (17.9, 13.2), (20.0, 13.5), (23.3, 14.3),
       (26.25, 15.75), (27.9, 17.1), (27.9, 14.5), (27.1, 9.5), (25.4, 4.5), (23.75, 1.0)]
TUFT = [(15.0, 13.0), (17.9, 13.2), (20.0, 13.5), (23.3, 14.3), (26.25, 15.75), (27.9, 17.1), (27.9, 15.1), (25.8, 13.9), (23.1, 12.8),
        (25.6, 12.4), (22.5, 11.5), (20.4, 11.25), (19.6, 10.5), (20.1, 9.8), (17.9, 10.1), (16.25, 11.6)]
BROWS = [[(19.6, 25.5), (15.4, 28.7), (11.25, 33.0), (7.7, 37.5)], [(16.25, 25.5), (13.3, 28.9), (8.95, 33.5)],
         [(12.7, 33.2), (10.0, 35.3), (7.9, 36.5), (6.9, 35.75)]]

GREY, CREAM, WHITE = "#8c8d92", "#cfc9bd", "#f1f0ec"
# part -> (colour, what it is)
LAYERS = {"print_fur": (GREY, "grey fur"), "print_cream": (CREAM, "cream muzzle and inner ears"), "print_white": (WHITE, "whites of the eyes and ear tufts")}
CUT_R, SHARP = 0.12, math.radians(25)   # inside corners of a cut sheet, and from which turn on a corner is one
WEB, EDGE = 0.25, 0.3                   # narrowest strip left standing, shortest edge


def _both(shape):
    return unary_union([shape, affinity.scale(shape, -1, 1, origin=(0, 0))])


def outline(name):
    """Plane outlines of one colour of the print: a list of polygons with sharp corners, the holes for the screw heads not cut."""
    half = [*P.FACE_TOP, P.FACE_CHIN]
    sheet = _offsets(Polygon(half + [(-x, y) for x, y in reversed(half)]), -SHEET_IN)
    muzzle, eye, ear, tuft, nose = (Polygon(p) for p in (MUZZLE + [(0.0, LOW), (40.0, LOW)], EYE, EAR, TUFT, NOSE))
    line = INK / 2
    if name == "print_fur":
        lines = [_offsets(p, line) for p in (muzzle, eye, ear)] + [LineString(b).buffer(line, cap_style="flat", join_style="mitre") for b in BROWS]
        keep = [_biggest(sheet - _both(unary_union(lines)))]
    else:
        areas = {"print_cream": (muzzle - _offsets(eye, line) - _offsets(nose, line), ear - _offsets(tuft, line)), "print_white": (tuft, eye)}[name]
        keep = [_biggest(_offsets(a & sheet, -line)) for a in areas]
        keep += [affinity.scale(a, -1, 1, origin=(0, 0)) for a in keep]
    return [_tidy(_biggest(_offsets(k, -WEB / 2, WEB / 2))) for k in keep]      # in and out again drops webs a knife cannot leave standing


def heads():
    """(x, y, radius) of the holes that clear the face screws."""
    return [(s * x, y, P.BTN_D / 2 + P.GAP / 2) for x, y in P.FACE_SCREWS for s in (1, -1)]


def corners(ring):
    """The ring's corners in order as (point, entry, mid, exit): inside corners of the cut are rounded with CUT_R, others stay sharp
    (entry, mid and exit None). `ring` runs with the sheet on its left."""
    pts, out = [complex(*p) for p in list(ring.coords)[:-1]], []
    for a, p, b in zip(pts[-1:] + pts[:-1], pts, pts[1:] + pts[:1]):
        u, v = (p - a) / abs(p - a), (b - p) / abs(b - p)
        turn = cmath.phase(v / u)
        if turn > -SHARP:
            out.append((p, None, None, None))
            continue
        r = min(CUT_R, 0.45 * min(abs(p - a), abs(b - p)) / math.tan(-turn / 2))
        t, into = r * math.tan(-turn / 2), (v - u) / abs(v - u)
        out.append((p, p - u * t, p + into * (r / math.cos(turn / 2) - r), p + v * t))
    return out


def _offsets(shape, *steps):
    for d in steps:
        shape = shape.buffer(d, join_style="mitre")
    return shape


def _tidy(shape):
    """Same outline without edges shorter than EDGE."""
    def ring(r):
        pts = list(r.simplify(P.SHAFT_FIT).coords)[:-1]
        k = 0
        while k < len(pts):
            a, b = pts[k], pts[(k + 1) % len(pts)]
            if math.dist(a, b) < EDGE:
                pts[k] = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                pts.pop((k + 1) % len(pts))
                k = 0
            else:
                k += 1
        return pts
    return orient(Polygon(ring(shape.exterior), [ring(h) for h in shape.interiors]))


def _biggest(shape):
    return max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
