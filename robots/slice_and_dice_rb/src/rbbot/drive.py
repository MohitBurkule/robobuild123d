"""Wheels: a black star-shaped hub on the gearmotor's D shaft in a yellow soft wheel."""
import build123d as bd

from . import params as P
from .shapes import box, in_yz, rod_x, round_notches



def star(grow=0.0):
    arm = bd.Rectangle(2 * (P.STAR_R - P.STAR_W / 2), P.STAR_W + 2 * grow)
    tip = [bd.Pos(k * (P.STAR_R - P.STAR_W / 2), 0) * bd.Circle(P.STAR_W / 2 + grow) for k in (1, -1)]
    s = bd.Circle(P.STAR_HUB_R + grow)
    for i in range(P.STAR_N // 2):
        s = s + bd.Rot(0, 0, 360 / P.STAR_N * i) * (bd.Sketch() + arm + tip)
    return round_notches(s, P.STAR_W / 5)


def placed(sketch, x0, x1):
    return bd.Pos(0, P.WHEEL_Y, P.WHEEL_R) * in_yz(sketch, x0, x1)


def hub():
    x0, x1 = P.WHEEL_X, P.WHEEL_X + P.WHEEL_W
    fit = P.SNUG / 4
    bore = rod_x(P.SHAFT_R + fit, x0 - 1, x1 + 1, P.WHEEL_Y, P.WHEEL_R)
    flat = box(x0 - 1, x1 + 1, P.WHEEL_Y - P.WHEEL_R, P.WHEEL_Y + P.WHEEL_R, P.WHEEL_R + P.SHAFT_FLAT + fit, 2 * P.WHEEL_R)
    return placed(star(), x0, x1) - (bore - flat)


def tyre():
    x0, x1 = P.WHEEL_X, P.WHEEL_X + P.WHEEL_W
    return placed(bd.Circle(P.WHEEL_R) - star(), x0, x1)
