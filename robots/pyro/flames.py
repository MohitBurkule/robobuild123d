"""The two flame cards on Pyro's wedge pods: painted paper glued on the slope, cut out round the forks and the uprights' feet.

Outlines (x outwards from the middle, y forward, mm) are traced on the event photo through the solved camera. Freehand artwork,
so the points are data, not dimensions. What the disc and the motor hide on the left card is left out.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]

import pyro as K  # noqa: E402
from build123d import Plane, Polygon, extrude  # noqa: E402

from robot.cad.rounding import round_notches  # noqa: E402

CARD_T = 0.1
CUT_GAP = 0.3              # air between the card and what it is cut out for
KNIFE_R = 0.2              # rounds every inside corner
INKS = ("crimson", "orange", "yellow")                 # from the rear to the nose

LOOP = ((25.5, 0.3), (23.9, 3.9), (21.3, 7.5), (19.9, 10.7), (17.0, 12.9), (16.1, 15.5), (14.3, 18.0), (11.9, 20.7), (10.4, 20.9), (7.8, 18.8), (7.7, 21.9),
        (8.6, 23.6), (12.1, 27.5), (14.4, 27.0), (13.6, 25.6), (14.0, 25.0), (17.0, 24.6), (23.2, 24.1), (24.9, 23.7), (26.9, 22.4), (28.4, 20.5), (29.5, 18.0),
        (29.1, 14.5), (28.6, 12.0), (28.0, 7.3), (30.1, 8.3), (32.3, 9.8), (31.4, 5.4), (29.1, 1.9))
LOOP_EYE = ((23.9, 9.0), (25.5, 12.0), (26.4, 16.2), (26.2, 19.9), (22.7, 21.9), (16.7, 23.4), (13.6, 23.1), (13.6, 22.1), (16.0, 18.4), (22.7, 18.8), (23.0, 16.3),
            (22.6, 14.6), (21.2, 11.5), (22.6, 11.0))
BARB = ((36.3, 1.0), (37.4, 1.1), (38.8, 3.3), (38.4, 5.2), (35.4, 2.2))
BAND = ((32.8, 5.1), (33.3, 7.6), (33.1, 11.4), (32.2, 14.3), (31.2, 15.7), (29.3, 17.1), (28.2, 18.4), (23.1, 20.6), (22.5, 20.4), (22.7, 19.1), (25.0, 18.3), (26.9, 16.4),
        (29.2, 12.5), (30.1, 9.0), (30.3, 6.5))
ARM = ((23.5, 7.0), (25.2, 7.1), (25.5, 9.5), (24.8, 13.7), (23.4, 16.3), (18.4, 15.9), (16.4, 16.5), (18.6, 13.6), (20.5, 13.7), (21.1, 11.0))
HOOK = ((13.1, 19.3), (13.5, 21.6), (14.1, 22.3), (16.7, 21.5), (16.5, 22.9), (14.7, 23.2), (14.3, 24.2), (15.0, 25.1), (13.4, 25.3), (11.7, 24.2), (10.7, 22.7), (10.6, 21.1))

# per side: the card's inner, outer and front edge, where the paint changes colour (y), painted outlines, holes in them, the upright's foot
CARDS = {
    "r": dict(edge=(7.5, 33.8, 29.7), turns=(11.6, 18.7), paint=(LOOP,), eyes=(LOOP_EYE,), foot=K.FOOT_R),
    "l": dict(edge=(9.4, 38.2, 28.0), turns=(7.6, 17.0), paint=(BARB, BAND, ARM, HOOK), eyes=(), foot=K.FOOT_L),
}


LEAN = math.atan2(K.CREASE_Z - K.NOSE_Z, K.POD_Y1 - K.CREASE_Y)                          # the pods' slope
WEDGE = Plane((0, 0, K.slope(0)), x_dir=(1, 0, 0), z_dir=(0, math.sin(LEAN), math.cos(LEAN)))


def outline(points):
    """Outline seen from above, laid down on the slope."""
    return Polygon(*((x, y / math.cos(LEAN)) for x, y in points), align=None)


def patch(x0, x1, y0, y1):
    return outline(((x0, y0), (x1, y0), (x1, y1), (x0, y1)))


def card(side):
    """The whole card: from the lid's seam to the nose, open round the fork and the upright's foot."""
    c, g = CARDS[side], CUT_GAP
    (x0, x1, y1), (fx, fy) = c["edge"], (sorted(map(abs, c["foot"]["x"])), c["foot"]["y"])
    half = K.HEEL_W / 2 + g
    return (patch(x0, x1, K.LID_Y1, y1) - patch(K.FORK_X - half, K.FORK_X + half, K.FORK_BACK - g, K.FAR)
            - patch(fx[0] - g, fx[1] + g, fy[0] - g, fy[1] + g))


def paint(side):
    """The painted flame."""
    c = CARDS[side]
    s = outline(c["paint"][0])
    for p in c["paint"][1:]:
        s += outline(p)
    for p in c["eyes"]:
        s -= outline(p)
    return s & card(side)


def ink(side, name):
    """One colour of the flame: a stretch of it from the rear to the nose."""
    i, stops = INKS.index(name), (-K.FAR, *CARDS[side]["turns"], K.FAR)
    return paint(side) & patch(0, K.FAR, stops[i], stops[i + 1])


def glued(flat, side):
    """An outline as a film on the slope of its pod."""
    s = WEDGE * extrude(round_notches(flat, KNIFE_R), CARD_T, dir=(0, 0, 1))
    return s if side == "r" else K.flip(s)


def build(part):
    """`flame_<ink or card>_<side>`"""
    _, name, side = part.split("_")
    return glued(card(side) - paint(side) if name == "card" else ink(side, name), side)


PARTS = [f"flame_{n}_{s}" for s in CARDS for n in ("card", *INKS)]
