"""Ribbed rubber tyre on a printed hub with three lens-shaped windows. Built on the +x side."""

from math import pi

import build123d as bd

from robot.shapes import box as bx, one as solid, rod_x

from . import params as P

MID = (P.WHEEL_IN + P.WHEEL_OUT) / 2


def _plane(x, y):
    return bd.Plane(origin=(x, y, P.WHEEL_R), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def _bead(y, grow=0.0):
    """Triangular ridge round the middle of the rim (45 deg flanks, prints unsupported)."""
    b, r = P.BEAD, P.RIM_R + grow
    ring = bd.make_face(bd.Polyline((-b, r), (0, r + b), (b, r), (b, r - b), (-b, r - b), close=True))
    ring = bd.Plane(origin=(MID, y, P.WHEEL_R), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * ring
    return bd.revolve(ring, bd.Axis((MID, y, P.WHEEL_R), (1, 0, 0)), 360)


def build_tyre(y):
    root = P.WHEEL_R - P.TOOTH_H
    gap = 2 * pi * P.WHEEL_R / P.TEETH * (1 - P.TOOTH_FRAC)
    groove = bd.Pos(root + P.TOOTH_H, 0) * bd.Rectangle(2 * P.TOOTH_H, gap)
    sk = bd.Circle(P.WHEEL_R) - bd.Circle(P.RIM_R) - bd.PolarLocations(0, P.TEETH) * groove
    return solid(bd.extrude(_plane(P.WHEEL_IN, y) * sk, P.WHEEL_W) - _bead(y))


def _window():
    """Lens between the rim and a chord-side arc of the same radius."""
    r = P.WIN_R
    return bd.Circle(r) & bd.Pos(0, 2 * r - P.WIN_DEPTH) * bd.Circle(r)


def build_hub(y):
    face = P.WHEEL_OUT - P.FACE_IN
    back = P.WHEEL_IN + P.FACE_IN
    rim = bd.Circle(P.RIM_R) - bd.Circle(P.RIM_R - P.RIM_T)
    web = bd.Circle(P.RIM_R - P.RIM_T / 2) - bd.PolarLocations(0, P.WINDOWS) * (bd.Rot(0, 0, -90) * _window())
    h = bd.extrude(_plane(back, y) * rim, face - back) + bd.extrude(_plane(face - P.WEB_T, y) * web, P.WEB_T)
    inner = P.WHEEL_IN - P.HUB_BOSS
    h += rod_x(P.HUB_R, inner, face, y, P.WHEEL_R)
    h += _bead(y)
    rb = P.SHAFT_D / 2 + P.BORE_ALLOW
    x0, x1 = inner - P.EPS, face + P.EPS
    bore = rod_x(rb, x0, x1, y, P.WHEEL_R)
    bore -= bx(x0, x1, y - rb, y + rb, P.WHEEL_R + P.SHAFT_FLAT + P.BORE_ALLOW, P.WHEEL_R + 2 * rb)
    return solid(h - bore)
