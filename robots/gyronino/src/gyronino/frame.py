"""Printed frame: the white body (pods + left arm, printed on its left side), right arm, plates, floor, horns and feet."""
import build123d as bd

from . import joints, params as P
from .solids import block, post, prism, rod, rounded

BIG = 200.0


def _profile(inset=0.0):
    """Side outline of the box with its cut rear top corner; `inset` is the wall."""
    pts = [(0, P.Z0), (P.DEPTH, P.Z0), (P.DEPTH, P.Z1), (P.CHAMFER_Y, P.Z1), (0, P.CHAMFER_Z)]
    sk = bd.Sketch() + bd.make_face(bd.Polyline(*pts, close=True))
    return bd.offset(sk, -inset, kind=bd.Kind.INTERSECTION) if inset else sk


def _slot(extra=0.0):
    x0, x1 = P.SLOT_X
    return block((x0 - extra, x1 + extra), (P.SLOT_Y - extra, BIG), (0, BIG))


def _bosses(host):
    """Insert posts on the inside of `host` for every screw that ends in it."""
    out = []
    for s in joints.all_screws():
        if s.into == host and s.insert:
            corner = _corner_boss(s) if s.clamps == "end_plate" else None
            out.append(corner or post(P.INSERT_BOSS_R, s.face, s.axis, P.INSERT_L + 1.0))
    return out


def _corner_boss(s):
    """Boss of an end plate screw: a block that runs into the walls beside it, so no thin gap is left behind it."""
    x, y, z = s.face
    r = P.INSERT_BOSS_R
    front, top = y + 2 * r > P.DEPTH, z > (P.Z0 + P.Z1) / 2
    return block((x - P.INSERT_L - 1.0, x), (y - r, BIG if front else y + r), (z - r, BIG) if top else (0, z + r))


def _arm_outline(root):
    """Gusset from the box front (`root` = low and high z there) to the round tip on the shaft line."""
    tip = bd.Pos(P.SHAFT_Y, P.SHAFT_Z) * bd.Circle(P.ARM_TIP_R)
    heel = bd.Pos(P.DEPTH - P.WALL / 2, sum(root) / 2) * bd.Rectangle(P.WALL, root[1] - root[0])
    return bd.Sketch() + bd.make_hull((bd.Sketch() + tip + heel).edges())


def _arm_window(outline, rim):
    """Weight window: the gusset less a rim, kept clear of the tip."""
    keep = bd.Pos(P.SHAFT_Y, P.SHAFT_Z) * bd.Circle(P.ARM_TIP_R + rim)
    return rounded(bd.offset(outline, -rim) - keep, P.CORNER_R)


def body():
    outer = prism(_profile(), P.X_L, P.X_R) - _slot()
    cavity = prism(_profile(P.WALL), P.X_L + P.WALL, P.X_R) - _slot(P.WALL)
    x0, x1 = P.FLOOR_X
    y, z = (P.FLOOR_Y[0], P.DEPTH), P.FLOOR_Z + P.FLOOR_T
    step = block((x0 - P.SLIDE, x1 + P.SLIDE), (y[0] - P.SLIDE, BIG), (0, z))
    lid = block((x0 - P.WALL, x1 + P.WALL), (y[0] - P.WALL, y[1]), (P.Z0, z + P.WALL))
    skids = [block((x - P.SKID / 2, x + P.SKID / 2), (0, P.SKID), (0, P.Z0)) for x in P.SKID_X]
    shell = outer - (cavity - lid) - step + skids + [b & outer for b in _bosses("body")]
    outline = _arm_outline((P.Z0, P.Z1))
    foot_pad = [(P.DEPTH - P.WALL, P.Z0), (P.FOOT_L_Y[1], P.Z0), (P.FOOT_L_Y[1], P.Z0 + P.FOOT_L_H), (P.DEPTH - P.WALL, P.Z0 + P.FOOT_L_H + 6)]
    arm = prism(outline - _arm_window(outline, 5.0), P.X_L, P.X_L + P.ARM_L_T) + prism(foot_pad, P.X_L, P.X_L + P.ARM_L_T)
    tip = rod(P.CAP_R, P.X_L, P.ARM_L_X, P.SHAFT_Y, P.SHAFT_Z)
    shaft = rod(P.SHAFT_D / 2, P.SHAFT_X[0], 0, P.SHAFT_Y, P.SHAFT_Z)
    sx, sy = P.SWITCH_AT
    w, d = P.SWITCH_BODY
    switch = block((sx - w / 2, sx + w / 2), (sy - d / 2, sy + d / 2), (P.Z1 - P.SWITCH_DEPTH, BIG))
    leads = block(P.LEADS_X, (P.DEPTH - P.WALL - 1, P.DEPTH + 1), P.LEADS_Z)
    return shell + arm + tip - shaft - switch - leads


def arm_r():
    x0, x1 = P.ARM_R_X, P.ARM_R_X + P.ARM_T
    outline = _arm_outline((P.Z0 + 0.5, P.Z1))
    plate = prism(outline - _arm_window(outline, 5.0), x0, x1) - block((-BIG, BIG), (-BIG, P.DEPTH), (0, BIG))
    flange = block((x0, P.FLANGE_X1), (P.DEPTH, P.DEPTH + P.FLANGE_T), (P.Z0 + 0.5, P.Z1))
    lip = block((x0, P.FLANGE_X1), (P.DEPTH - P.LIP, P.DEPTH + P.FLANGE_T), (P.Z1, P.Z1 + P.LIP_T))
    toe_l, toe_h = P.ARM_TOE
    toe = prism([(P.DEPTH, P.Z0 + 0.5), (P.DEPTH + toe_l, P.Z0 + toe_h / 2), (P.DEPTH + toe_l, P.Z0 + toe_h), (P.DEPTH, P.Z0 + toe_h)], x0, x1)
    return plate + flange + toe + lip - rod(P.SHAFT_D / 2, -BIG, P.SHAFT_X[1], P.SHAFT_Y, P.SHAFT_Z)


def end_plate():
    return prism(_profile(), P.X_R, P.X_R + P.END_T)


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
    windows = [block(wx, wy, (0, BIG)) for wx, wy in P.FLOOR_WINDOWS]
    return plate - hub - windows


def horns():
    x = [P.HORN_X[1] - P.HORN_W, P.HORN_X[0] + P.HORN_W]
    base = block(x, P.HORN_Y, (P.Z1, P.Z1 + P.HORN_BASE))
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
    return _foot(P.MOTOR_X, P.FOOT_R_Y, P.FOOT_R_TIP, P.FLOOR_Z - P.FOOT_R_T, P.FOOT_R_T, P.FOOT_R_ROOT, P.FOOT_R_W)


def foot_l():
    return _foot(P.X_L + P.ARM_L_T + P.FOOT_W / 2, P.FOOT_L_Y, P.FOOT_L_TIP, P.Z0, h=P.FOOT_L_H)


PARTS = {f.__name__: f for f in (body, arm_r, end_plate, rear_plate, floor, horns, foot_r, foot_l)}
