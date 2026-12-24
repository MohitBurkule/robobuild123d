"""Printed frame round the body (tub.py): right arm, rear plate, floor, horns and feet."""
import build123d as bd

from . import joints, params as P
from .solids import BIG, block, prism, rod, rounded


def arm_outline(root):
    """Gusset from the box front (`root` = low and high z there) to the round tip on the shaft line."""
    tip = bd.Pos(P.SHAFT_Y, P.SHAFT_Z) * bd.Circle(P.ARM_TIP_R)
    heel = bd.Pos(P.DEPTH - P.WALL / 2, sum(root) / 2) * bd.Rectangle(P.WALL, root[1] - root[0])
    return bd.Sketch() + bd.make_hull((bd.Sketch() + tip + heel).edges())


def arm_window(outline, rim):
    """Weight window: the gusset less a rim, kept clear of the tip."""
    keep = bd.Pos(P.SHAFT_Y, P.SHAFT_Z) * bd.Circle(P.ARM_TIP_R + rim)
    return rounded(bd.offset(outline, -rim) - keep, P.CORNER_R)


def arm_r():
    x0, x1 = P.ARM_R_X, P.ARM_R_X + P.ARM_T
    outline = arm_outline((P.Z0 + 0.5, P.Z1))
    plate = prism(outline, x0, x1) - block((-BIG, BIG), (-BIG, P.DEPTH), (0, BIG))
    flange = block((x0, P.FLANGE_X1), (P.DEPTH, P.DEPTH + P.FLANGE_T), (P.Z0 + 0.5, P.Z1))
    lip = block((x0, P.FLANGE_X1), (P.DEPTH - P.LIP, P.DEPTH + P.FLANGE_T), (P.Z1, P.Z1 + P.LIP_T))
    toe_l, toe_h = P.ARM_TOE
    toe = prism([(P.DEPTH, P.Z0 + 0.5), (P.DEPTH + P.FLANGE_T + P.WALL, P.Z0 + 0.5), (P.DEPTH + toe_l, P.Z0 + toe_h / 2), (P.DEPTH + toe_l, P.Z0 + toe_h), (P.DEPTH, P.Z0 + toe_h)], x0, x1)
    heel = bd.Vector(P.DEPTH - P.SHAFT_Y, (P.Z0 + P.Z1) / 2 - P.SHAFT_Z).normalized() * P.HUB_BOLT_R
    pin = rod(P.PIN_D / 2, x0, x1, P.SHAFT_Y + heel.X, P.SHAFT_Z + heel.Y)   # lock pin, on the hole circle of the ring hub
    return plate + flange + toe + lip - pin


def rear_plate():
    ny, nz = joints.chamfer_normal()
    a, b = (0, P.CHAMFER_Z), (P.CHAMFER_Y, P.Z1)
    t = P.REAR_T
    return prism([a, b, (b[0] + ny * t, b[1] + nz * t), (a[0] + ny * t, a[1] + nz * t)], P.X_L, P.X_R)


def floor():
    z = (P.FLOOR_Z, P.FLOOR_Z + P.FLOOR_T)
    x0, x1 = P.FLOOR_X
    y0, y1 = P.FLOOR_Y
    nose = P.FOOT_R_ROOT / 2
    corners = [(x0, y0), (x1, y0), (x1, P.SHAFT_Y), (P.MOTOR_X + nose, y1), (P.MOTOR_X - nose, y1), (x0, P.SHAFT_Y)]
    plate = bd.Pos(0, 0, z[0]) * bd.extrude(bd.make_face(bd.Polyline(*corners, close=True)), z[1] - z[0])
    hub = bd.Pos(P.MOTOR_X, P.SHAFT_Y, 0) * bd.Cylinder(P.MOTOR_HUB_R, BIG)
    return plate - hub


def horns():
    x = [P.HORN_X[1] - P.HORN_W, P.HORN_X[0] + P.HORN_W]
    base = block(x, (P.HORN_Y[0], P.HORN_Y[1] + 2 * P.CORNER_R), (P.Z1, P.Z1 + P.HORN_BASE))
    y0, y1 = P.HORN_Y
    for hx in P.HORN_X:
        base += prism([(y0, P.Z1), (y1, P.Z1), ((y0 + y1) / 2 + 1, P.HORN_Z), (y0, P.HORN_Z)], hx - P.HORN_W / 2, hx + P.HORN_W / 2)
    return base


def _foot(root_x, root_y, tip, z0, sole=None, block_w=None, blade_w=P.FOOT_W, h=P.FOOT_H):
    """Straight root on its seat (z0, `sole` thick), then a full-height taper to the point that touches the floor."""
    w, t = blade_w, P.FOOT_TIP_W
    half = (block_w or w) / 2
    root = block((root_x - half, root_x + half), root_y, (z0, z0 + (sole or h)))
    back = bd.Plane.XZ.offset(-root_y[1]) * bd.Pos(root_x, z0 + h / 2) * bd.Rectangle(w, h)
    point = bd.Plane.XZ.offset(-tip[1]) * bd.Pos(tip[0], t / 4) * bd.Rectangle(t, t / 2)
    return root + bd.loft([back, point])


def foot_r():
    return _foot(P.MOTOR_X, P.FOOT_R_Y, P.FOOT_R_TIP, P.FLOOR_Z - P.FOOT_R_T, P.FOOT_R_T, P.FOOT_R_ROOT, P.FOOT_R_W, h=P.FOOT_R_T)


def foot_l():
    return _foot(P.X_L + P.ARM_L_T + P.FOOT_W / 2, P.FOOT_L_Y, P.FOOT_L_TIP, P.Z0, h=P.FOOT_L_H)


PARTS = {f.__name__: f for f in (arm_r, rear_plate, floor, horns, foot_r, foot_l)}
