"""Two-material wheels: a black star hub on the motor shaft, a red TPU tyre moulded round the star."""

import build123d as bd

from robot.shapes import box as bx, one as solid, rod_x

from . import params as P


def _star(r):
    """Six arms widening outwards to rounded ends, in the wheel plane."""
    end_r = P.ARM_END_W * r / 2
    reach = P.ARM_REACH * r - end_r
    root = P.ARM_ROOT_W * r / 2
    arm = bd.make_face(bd.Polyline((0, -root), (reach, -end_r), (reach, end_r), (0, root), close=True))
    arm += bd.Pos(reach, 0) * bd.Circle(end_r)
    s = bd.Sketch() + bd.Circle(P.HUB_FRAC * r)
    return s + bd.PolarLocations(0, P.ARMS) * arm


def _prism(sk, y, z):
    """Wheel-plane sketch extruded over the tyre width on the +x side."""
    plane = bd.Plane(origin=(P.WHEEL_IN, y, z), x_dir=(0, 0, 1), z_dir=(1, 0, 0))
    return bd.extrude(plane * sk, P.WHEEL_W)


def build_tyre(r, y):
    return solid(_prism(bd.Circle(r) - _star(r), y, r))


def build_hub(r, y):
    inner = P.BODY_HX + 2 * P.GAP
    h = _prism(_star(r), y, r) + rod_x(P.BOSS_R, inner, P.WHEEL_IN + P.EPS, y, r)
    tip = P.MOT_X + P.MOT_SHAFT + P.GAP
    rb = P.SHAFT_D / 2 + P.BORE_ALLOW
    bore = rod_x(rb, inner - P.EPS, tip, y, r)
    bore -= bx(inner - P.EPS, tip, y - rb, y + rb, r + P.SHAFT_FLAT + P.BORE_ALLOW, r + 2 * rb)
    return solid(h - bore)
