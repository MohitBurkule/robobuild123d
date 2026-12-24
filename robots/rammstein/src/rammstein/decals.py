"""Rammstein: the two vinyl stickers on the top plate, their ink as strokes."""
import math

import build123d as bd

from . import params as P


def bars(segs, w, round_ends=False):
    """Union of strokes `w` wide between the given end points."""
    out = None
    for (x0, y0), (x1, y1) in segs:
        length = math.hypot(x1 - x0, y1 - y0) + w
        shape = bd.SlotOverall(length, w) if round_ends else bd.Rectangle(length, w)
        b = bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rot(0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))) * shape
        out = b if out is None else out + b
    return out


# param: organic lettering traced from the photo
def logo_ink():
    """The band's cross: a broken outline round a cross, an R in the middle. Read from the ramp end (x mirrored)."""
    segs = [((-3, 11), (-6, 11)), ((-6, 11), (-6, 7.6)), ((0.5, 11), (4, 11)), ((4, 11), (4, 6)), ((4, 6), (11, 6)),
            ((11, 6), (11, 2)), ((11, -1), (11, -5)), ((11, -5), (4.5, -5)), ((4.5, -5), (4.5, -10.6)),
            ((4.5, -10.6), (0, -10.6)), ((-3.5, -10.6), (-7, -10.6)), ((-7, -10.6), (-7, -7.4)),
            ((-11, 1), (-11, 5.5)), ((-11, 5.5), (1, 5.5)), ((1, 5.5), (0, 0.5)), ((0, 0.5), (2, -5)), ((2, -5), (-2, -5)),
            ((-2, -5), (-4.5, -1)), ((-4.5, -1), (-4.5, -5)), ((-4.5, -5), (-11, -5)), ((-11, -5), (-11, -1.8))]
    return bars(segs, 1.2, round_ends=True)


LETTERS = {  # block capitals as strokes on a 3 x 4 grid
    "R": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((3, 4), (3, 2)), ((3, 2), (0, 2)), ((2, 2), (3, 0))],
    "A": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((3, 4), (3, 0)), ((0, 2), (3, 2))],
    "M": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((3, 4), (3, 0)), ((1.5, 4), (1.5, 0))],
    "S": [((3, 4), (0, 4)), ((0, 4), (0, 2)), ((0, 2), (3, 2)), ((3, 2), (3, 0)), ((3, 0), (0, 0))],
    "T": [((0, 3), (3, 3)), ((1.5, 4), (1.5, 0))],
    "E": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((0, 2), (3, 2)), ((0, 0), (3, 0))],
    "I": [((1.5, 0), (1.5, 4))],
    "N": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((3, 4), (3, 0))],
}


# param: organic corner probe sizes, no part dimension
def rounded(sketch, r=0.15):
    """Laser radius in every inside corner: the corners with material on more than half of a small circle."""
    probe, n = 0.05, 16
    out = None
    for face in sketch.faces():
        inside = [v for v in face.vertices()
                  if sum(face.is_inside(v.center() + bd.Vector(probe, 0).rotate(bd.Axis.Z, 360 * (k + 0.5) / n))
                         for k in range(n)) > 0.6 * n]
        f = bd.fillet(inside, r) if inside else face
        out = bd.Sketch() + f if out is None else out + f
    return out


def title_ink():
    w, h, pitch, stroke = P.TITLE_GRID
    out = None
    for i, ch in enumerate(P.TITLE_TEXT):
        x0 = (i - (len(P.TITLE_TEXT) - 1) / 2) * pitch - w / 2
        segs = [tuple((x0 + x * w / 3, (y / 4 - 0.5) * h) for x, y in seg) for seg in LETTERS[ch]]
        letter = bars(segs, stroke)
        out = letter if out is None else out + letter
    return out


def sticker(kind):
    art, (cx, cy), size = ((logo_ink(), P.LOGO_AT, P.LOGO) if kind == "logo" else (title_ink(), P.TITLE_AT, P.TITLE))
    return P.PLATE_TOP, (cx, cy), size, bd.Rot(0, 0, 180) * rounded(art)


def sticker_back(kind):
    z, (cx, cy), size, _ = sticker(kind)
    return bd.Pos(cx, cy, z) * bd.extrude(bd.Rectangle(*size), P.STICKER_T)


def sticker_ink(kind):
    z, (cx, cy), _, art = sticker(kind)
    return bd.Pos(cx, cy, z + P.STICKER_T) * bd.extrude(art, P.STICKER_T)
