"""The white body and its orange end plate: robot.cad.chassis with GYROniNO's own outside.

The box is printed on its left side and loaded from the right, so it is a tub that lies on its side: in the generator's frame
(`LAID`) the floor is the left side of the robot, up is world X and the lid is the end plate. GYROniNO's own: the cut rear
corner, the slot for the bar, the step for the floor plate, the left arm, and screw bosses that hang where no post can stand.
"""
import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Lid, Plan, Shell

from . import joints, params as P
from .frame import arm_outline, arm_window
from .solids import BIG, block, post, prism, rod

LAID = bd.Plane(origin=(0, P.DEPTH / 2, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location     # generator frame -> world
PLAN = Plan.rect(P.DEPTH / 2, P.Z0, P.Z1)


def _laid(solid):
    """A solid of the robot's frame in the generator's."""
    return LAID.inverse() * solid


def _laid_box(b):
    """A bought part's box in the generator's frame."""
    turn = lambda p: (p[1] - P.DEPTH / 2, p[2], p[0])  # noqa: E731
    return Box3(turn(b.lo), turn(b.hi))


CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.X_L, P.X_L + P.WALL, P.X_R, corner_r=0.0, notch_r=0.0),       # build() rounds the finished body
    Lid(PLAN, P.X_R, P.X_R + P.END_T),
    loose=tuple((name, _laid_box(b)) for name, b in (("battery", P.BATTERY_BOX), ("esc", P.ESC_BOX), ("receiver", P.RX_BOX))),
)


def _profile(inset=0.0):
    """Side outline of the box with its cut rear top corner; `inset` is the wall."""
    pts = [(0, P.Z0), (P.DEPTH, P.Z0), (P.DEPTH, P.Z1), (P.CHAMFER_Y, P.Z1), (0, P.CHAMFER_Z)]
    sk = bd.Sketch() + bd.make_face(bd.Polyline(*pts, close=True))
    return bd.offset(sk, -inset, kind=bd.Kind.INTERSECTION) if inset else sk


def _slot(extra=0.0):
    """Room of the bar in the front of the box."""
    x0, x1 = P.SLOT_X
    return block((x0 - extra, x1 + extra), (P.SLOT_Y - extra, BIG), (0, BIG))


def _bosses():
    """Insert posts and thread posts on the inside of the body for every screw that ends in it."""
    deep = P.INSERT_L + 1.0
    out = []
    for s in joints.all_screws():
        if s.into != "body":
            continue
        if s.clamps in WALLED:
            out.append(_walled_boss(s, deep))
        elif s.clamps == "horns":  # two screws, one block
            x, y, z = s.face
            r, mid = P.INSERT_BOSS_R, sum(P.HORN_Y) / 2
            out.append(block((x - r, x + r), (min(y - r, mid), max(y + r, mid)), (z - deep, z)))
        elif s.clamps == "switch":
            out.append(post(P.SWITCH_POST_R, s.face, s.axis, float(s.size.split("x")[1])))
        elif s.insert:
            out.append(post(P.INSERT_BOSS_R, s.face, s.axis, deep))
    return out


WALLED = ("end_plate", "arm_r")


def _walled_boss(s, deep):
    """Boss near a corner of the box: a block that runs into the floor or roof and the wall beside it. A round post there
    leaves gaps too narrow to print or to round."""
    x, y, z = s.face
    r = P.INSERT_BOSS_R
    high = z > (P.Z0 + P.Z1) / 2
    height = (z - r, BIG) if high else (0, z + r)
    if s.clamps == "arm_r":
        return block((x - r, x + r), (y - deep, y), height)
    rear = high and y + 2 * r < P.DEPTH
    return block((x - deep, x), (-BIG, y + r) if rear else (y - r, BIG), height)


def _outside():
    """The box with its cut rear corner, less the bar's slot, the step for the floor plate and the bevel under the right arm."""
    x0, x1 = P.FLOOR_X
    gap, e = P.FLOOR_GAP, 1.4 * P.CORNER_R              # e: under the rounded inside corner of the right arm
    step = block((x0 - gap, x1 + gap), (P.FLOOR_Y[0] - gap, BIG), (0, P.FLOOR_Z + P.FLOOR_T))
    bevel = prism([(P.DEPTH - e, P.Z1), (P.DEPTH, P.Z1 - e), (BIG, P.Z1 - e), (BIG, BIG), (P.DEPTH - e, BIG)], P.X_L, P.X_R)
    return prism(_profile(), P.X_L, P.X_R) - _slot() - step - bevel


def _room():
    """What bounds the hollow: a wall along the cut corner and round the slot, a roof over the step."""
    y0 = P.FLOOR_Y[0] - P.FLOOR_GAP - P.WALL
    roof = block((P.SLOT_X[1], P.FLOOR_X[1] + P.FLOOR_GAP + P.WALL), (y0, P.DEPTH), (P.Z0, P.FLOOR_Z + P.FLOOR_T + P.WALL))
    return prism(_profile(P.WALL), P.X_L + P.WALL, BIG) - _slot(P.WALL) - roof


def _arm():
    """Left arm, flush with the side of the box, with the pad that the left foot is screwed to and the seat of the shaft."""
    outline, x = arm_outline((P.Z0, P.Z1)), (P.X_L, P.X_L + P.ARM_L_T)
    y0, y1, top = P.DEPTH - P.WALL, P.FOOT_L_Y[1], P.Z0 + P.FOOT_L_H
    pad = prism([(y0, P.Z0), (y1, P.Z0), (y1, top), (y0, top + 6)], *x)
    return [prism(outline - arm_window(outline, 5.0), *x), pad, rod(P.CAP_R, P.X_L, P.ARM_L_X, P.SHAFT_Y, P.SHAFT_Z)]


def body():
    outside = _outside()
    skids = [block((x - P.SKID / 2, x + P.SKID / 2), (0, P.SKID), (0, P.Z0)) for x in P.SKID_X]
    (sx, sy), (w, d) = P.SWITCH_AT, P.SWITCH_BODY
    switch = block((sx - w / 2, sx + w / 2), (sy - d / 2, sy + d / 2), (P.Z1 - P.SWITCH_DEPTH, BIG))
    leads = block(P.LEADS_X, (P.DEPTH - P.WALL - 1, P.DEPTH + 1), P.LEADS_Z)
    adds = [*skids, *(b & outside for b in _bosses()), *_arm()]
    return LAID * CHASSIS.tub([_laid(a) for a in adds], [_laid(c) for c in (switch, leads)], _laid(outside), _laid(_room()))


def end_plate():
    corner = prism([(0, P.CHAMFER_Z), (P.CHAMFER_Y, P.Z1), (0, P.Z1)], P.X_R, P.X_R + P.END_T)
    return LAID * CHASSIS.lid(cuts=[_laid(corner)])


PARTS = {f.__name__: f for f in (body, end_plate)}
