"""32 x 7 mm wheel: black five-spoke hub on the motor's D-shaft and a ribbed rubber tyre."""

import build123d as bd

from robot.shapes import box as bx, one as solid, rod_x

from . import params as P


def _plane(x, y):
    return bd.Plane(origin=(x, y, P.WHEEL_R), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def build_tyre(y):
    r = P.WHEEL_R
    tread = bd.PolarLocations(r, P.RIBS) * bd.Rectangle(2 * P.RIB_DEPTH, P.RIB_CUT_W)
    ring = bd.Circle(r) - bd.Circle(r - P.TYRE_T) - tread
    return solid(bd.extrude(_plane(P.WHEEL_IN, y) * ring, P.WHEEL_W))


def build_hub(y):
    rim_r = P.WHEEL_R - P.TYRE_T
    inner = rim_r - P.RIM_T
    spokes = bd.Sketch() + [
        bd.Rot(0, 0, 360 * i / P.SPOKES) * bd.Pos(inner / 2, 0) * bd.Rectangle(inner + P.RIM_T, P.SPOKE_W)
        for i in range(P.SPOKES)
    ]
    rim = bd.Circle(rim_r) - bd.Circle(inner)
    web = (spokes & bd.Circle(rim_r)) + bd.Circle(P.BOSS_R) + rim
    web = bd.fillet([v for v in web.vertices() if (v.X**2 + v.Y**2) ** 0.5 < inner + P.PRESS], P.SPOKE_R)
    h = bd.extrude(_plane(P.WHEEL_IN, y) * rim, P.WHEEL_W)
    h += bd.extrude(_plane(P.WHEEL_OUT - P.EPS - P.SPOKE_T, y) * web, P.SPOKE_T)
    start = P.TRAY_HX + 2 * P.GAP
    h += rod_x(P.BOSS_R, start, P.WHEEL_OUT + P.HUB_BOSS, y, P.WHEEL_R)
    tip = P.MOT_X + P.MOT_SHAFT + P.GAP
    rb = P.SHAFT_D / 2 + P.BORE_ALLOW
    bore = rod_x(rb, start - P.EPS, tip, y, P.WHEEL_R)
    bore -= bx(start - P.EPS, tip, y - rb, y + rb, P.WHEEL_R + P.SHAFT_FLAT + P.BORE_ALLOW, P.WHEEL_R + 2 * rb)
    return solid(h - bore)
