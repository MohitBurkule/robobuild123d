"""Wheels: printed hub with a D-bore, knurled TPU tyre."""
import math

import build123d as bd

from . import params as P
from .shapes import box, side, xcyl

X0, X1 = P.WHEEL_X0, P.WHEEL_X0 + P.WHEEL_W
Y, Z = P.WHEEL_Y, P.WHEEL_Z


def hub(sgn):
    s = xcyl(P.HUB_R, X0, X1, Y, Z)
    s -= xcyl(P.HUB_R - P.HUB_WALL, X0 + P.HUB_WALL, X1 + 1, Y, Z)
    s += xcyl(P.HUB_CORE_R, X0, X1 - P.HUB_CORE_IN, Y, Z)
    for k in range(P.HUB_HOLES):
        a = 2 * math.pi * (k + 0.5) / P.HUB_HOLES
        s -= xcyl(P.HUB_HOLE_R, X0 - 1, X1 + 1, Y + P.HUB_HOLE_AT * math.cos(a), Z + P.HUB_HOLE_AT * math.sin(a))
    r = P.SHAFT_R + 0.02
    bore = xcyl(r, X0 - 1, X1 + 1, Y, Z) & box(X0 - 2, X1 + 2, Y - 2 * r, Y + 2 * r, Z - 2 * r, Z + P.SHAFT_FLAT)
    return side(s - bore, sgn)


def tyre(sgn):
    s = xcyl(P.WHEEL_R, X0, X1, Y, Z)
    n = P.TREAD_N
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        s -= xcyl(P.TREAD_R, X0 - 1, X1 + 1, Y + (P.WHEEL_R + P.TREAD_R - P.TREAD_D) * math.cos(a),
                  Z + (P.WHEEL_R + P.TREAD_R - P.TREAD_D) * math.sin(a))
    return side(s - xcyl(P.HUB_R, X0 - 1, X1 + 1, Y, Z), sgn)
