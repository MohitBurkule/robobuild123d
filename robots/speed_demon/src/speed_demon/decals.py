"""The printed film on the clear sheets: demon face on the face plate, tiger stripes on the cover.

Outlines are traced from the AWS 72 photo through its plane homography. Right half only, the left half is its mirror image.
"""
import build123d as bd

from . import params as P

INK_T = 0.15
KERF_R = 0.25           # inside corners of the print
MARGIN = 0.6            # film ends this far inside the sheet's edge
HEAD_R = 2.6            # stays clear of the screw heads
PUPIL, PUPIL_R = (21.0, 14.3), 1.4
TEETH_X, TEETH_S, TEETH_N = 22.5, (24.9, 31.2), 11
ROW_T = 0.5             # drawn line along the row of teeth

# (x, s): s runs down the face plate
EYE = ((28.2, 3.4), (22.3, 9.0), (24.7, 11.8), (25.7, 15.8), (29.0, 15.6), (31.7, 13.4), (32.1, 10.2), (31.5, 7.0), (30.2, 4.5))
IRIS = ((22.2, 9.2), (19.3, 11.9), (17.2, 14.5), (17.6, 17.0), (25.5, 15.9), (24.5, 11.8))
BROW = ((26.9, 1.6), (26.3, 1.6), (13.0, 15.9), (13.9, 16.9), (27.4, 2.9))
FACE_STRIPES = (
    ((40.3, 0.6), (35.8, 0.6), (36.8, 2.0), (38.8, 1.4)),
    ((41.7, 1.8), (40.5, 1.7), (37.7, 3.9), (39.8, 3.5)),
    ((43.4, 3.4), (38.2, 4.9), (38.8, 6.0), (43.8, 5.0)),
    ((45.0, 9.0), (39.4, 10.2), (39.8, 11.3), (45.6, 10.4)),
    ((46.8, 14.6), (39.5, 15.7), (39.9, 17.3), (47.4, 16.4)),
    ((47.4, 20.3), (38.1, 20.9), (43.6, 21.9), (47.4, 21.9)),
    ((47.4, 24.3), (40.4, 25.7), (38.3, 27.8), (33.9, 28.8), (31.0, 34.8), (36.7, 34.8), (47.4, 26.5)),
)
# (x, y) on the cover
COVER_STRIPES = (
    ((16.0, -26.2), (23.5, -17.4), (31.3, -5.4), (30.1, -9.9), (24.4, -18.0)),
    ((15.9, -24.8), (13.3, -23.3), (17.6, -13.9), (24.2, 3.2), (28.4, 14.9), (29.5, 14.2), (26.6, 3.5), (21.6, -12.7)),
    ((10.5, -19.7), (8.0, -18.2), (9.5, -10.8), (11.6, 4.0), (10.2, 16.7), (11.2, 17.2), (13.7, 7.1), (13.7, -6.1)),
    ((29.9, -29.5), (27.9, -29.5), (27.6, -23.8), (30.2, -21.9)),
    ((22.3, 6.1), (21.4, 11.1), (20.6, 21.5), (22.6, 21.5), (23.6, 11.6)),
    ((16.0, -12.9), (14.8, -12.2), (17.4, 5.6), (17.2, 21.5), (18.9, 21.5), (19.7, 7.5)),
    ((5.4, -26.5), (2.4, -26.2), (2.0, -10.3), (4.6, -11.8)),
)


def poly(points):
    return bd.make_face(bd.Polyline(*points, close=True))


def pair(faces):
    """Sketch of the faces and their mirror images."""
    out = bd.Sketch() + faces
    return out + bd.mirror(out, bd.Plane.YZ)


def teeth():
    """Row of black zigzag teeth hanging from a line."""
    s0, s1 = TEETH_S
    pitch = 2 * TEETH_X / TEETH_N
    row = [poly([(-TEETH_X + k * pitch, s0), (-TEETH_X + (k + 1) * pitch, s0), (-TEETH_X + (k + 0.5) * pitch, s1)]) for k in range(TEETH_N)]
    return bd.Sketch() + row + [bd.Pos(0, s0) * bd.Rectangle(2 * TEETH_X, 2 * ROW_T)]


def face_sketch(ink):
    """Black ink or green irises of the demon face, in (x, s)."""
    pupils = pair([bd.Pos(*PUPIL) * bd.Circle(PUPIL_R)])
    if not ink:
        return pair([poly(IRIS)]) - pupils
    sheet = [(x, k * P.FACE_L) for k, x in P.FACE_X]
    outline = bd.offset(poly(sheet + [(-x, s) for x, s in reversed(sheet)]), -MARGIN)
    sk = pair([poly(EYE), poly(BROW), *map(poly, FACE_STRIPES)]) - pair([poly(IRIS)]) + pupils + teeth()
    sk -= [bd.Pos(x, P.FACE_SCREW_S * P.FACE_L) * bd.Circle(HEAD_R) for x in (-P.FACE_SCREW_X, 0, P.FACE_SCREW_X)]
    sk &= outline
    return bd.offset(bd.offset(sk, KERF_R), -KERF_R)


def cover_ink():
    """Tiger stripes on the flat of the cover."""
    sk = pair([poly(q) for q in COVER_STRIPES])
    sk -= pair([bd.Pos(x, y) * bd.Circle(HEAD_R) for x, y in P.COVER_SCREWS])
    window = (P.WINDOW_X + MARGIN, P.WINDOW_Y - MARGIN)
    sk -= bd.Pos(0, window[1] + P.TALL / 2) * bd.Rectangle(2 * window[0], P.TALL)
    return bd.Pos(0, 0, P.BODY_TOP + P.FILM_T) * bd.extrude(sk, amount=INK_T)
