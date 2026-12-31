"""Printed tray and the lid that clamps motors, battery and receiver.

Tray, motor saddles, pockets, screw columns and lid ribs come from robot.cad.chassis; the ribbed nose, the posts under the
shell and the switch boss are this robot's own."""

from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Press, Rails, Shell
from robot.cad.parts_lib import extrude_z
from robot.shapes import box as bx, one as solid, pair as both, rod_z

from . import fasteners as F
from . import params as P
from .shell import under

ease = partial(rounding.ease, upright=rounding.AXIS_R, passes=2, checks=(rounding.no_new_slivers,))     # neighbours change after each fillet: look again

AXLES = (-P.AXLE_Y, P.AXLE_Y)
CRADLE_HY = P.MOT.width / 2 + P.GAP + P.CHEEK


PLAN = Plan(((P.TRAY_HX, -P.TRAY_HY, P.CORNER_R), (P.TRAY_HX, P.TRAY_HY, 0.0)))  # the nose grows out of the square front
BAYS = (("battery", P.BAT_BOX), ("receiver", P.ESC_BOX))
CHASSIS = Chassis(
    # the finished parts are rounded all together, so the rooms leave their corners square
    Shell(
        Plan.rect(P.TRAY_HX, -P.TRAY_HY, P.TRAY_HY), P.WALL, P.FLOOR_Z0, P.FLOOR_Z, P.LID_Z0, corner_r=P.SOFT_R, notch_r=0.0,
        posts=tuple(Post(x, y, r, square=True) for spots, r in ((P.LID_SCREWS, P.COL / 2), (P.TOP_SCREWS, P.POST_FOOT)) for x, y in spots),
    ),
    Lid(PLAN, P.LID_Z0, P.LID_TOP),
    motors=tuple(MotorSeat(f"{n} motor", P.MOT, P.MOT_X, y, P.WHEEL_R, P.SADDLES, P.CHEEK, P.GAP, P.SLIP, way=0.0) for n, y in zip(("rear", "front"), AXLES)),
    bays=tuple(Rails(n, b, P.RAIL_T, P.RAIL_H, P.SLIP) for n, b in BAYS),
    presses=tuple(Press(n, b, P.RAIL_T, P.PRESS_L, P.SLIP / 2, P.PRESS_X / b.size[0]) for n, b in BAYS),
)


def _end_room(y):
    """Room beside a motor up to the end wall, with a round corner: no cheek stands between the two."""
    s = 1 if y > 0 else -1
    room = bx(P.TAIL_X, P.IN_X, y, s * P.IN_Y, P.WHEEL_R - P.MOT.height / 2 - P.SLIP, P.LID_TOP)
    corner = room.edges().filter_by(bd.Axis.Z).sort_by(lambda e: e.center().X + s * e.center().Y)[-1]
    return bd.fillet(corner, P.SOFT_R)


def _nose():
    """Floor, rim and ribs in front of the tray; tops trimmed to the underside of shell and lip."""
    y0, y1, y2 = P.TRAY_HY, P.slope(P.NOSE_TIP_S)[0], P.slope(P.NOSE_SOLID_S)[0]
    z0, z1, w = P.FLOOR_Z0, P.NOSE_TOP, P.WALL
    neck = bx(-P.TRAY_HX, P.TRAY_HX, y0 - w, P.NOSE_Y0 + w, z0, z1)
    box = neck + bx(-P.NOSE_HX, P.NOSE_HX, P.NOSE_Y0, y1, z0, z1)
    box = bd.fillet(box.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1], P.CORNER_R)
    room = bx(-P.IN_X, P.IN_X, y0, P.NOSE_Y0 + 2 * w, P.FLOOR_Z, z1 + P.EPS)
    room += bx(w - P.NOSE_HX, P.NOSE_HX - w, P.NOSE_Y0 + w, y1, P.FLOOR_Z, z1 + P.EPS)
    nose = box - (bd.fillet(room.edges().filter_by(bd.Axis.Z), P.SOFT_R) - _tip())
    ribs = []
    for x in P.NOSE_RIB_X:
        rib = bx(x - P.NOSE_RIB_T / 2, x + P.NOSE_RIB_T / 2, y0 - w, y2 + w, z0, z1)
        ribs += both(rib) if x else [rib]
    for s in F.screws():
        if s.id.startswith("f_plate"):
            ribs.append(_nose_boss(s))
    return (nose + ribs) & under()


def _tip():
    """Everything in front of a plane square to the slope: the nose tip stays solid, with no feather edge."""
    s0, s1, n = -P.NOSE_SOLID_S, P.NOSE_SOLID_S, P.TOP
    prof = bd.Polyline(P.slope(s0, n), P.slope(s1, n), P.slope(s1, -n), P.slope(s0, -n), close=True)
    return bd.extrude(bd.Plane.YZ * bd.make_face(prof), P.FLAP_HX, both=True)


def _nose_boss(s):
    """Upright post under a plate screw, tied to the nearest side wall."""
    x, y, _ = s.insert_centre(P.INSERT_L)
    (h, fore, aft), side = P.NOSE_BOSS, 1 if x > 0 else -1
    return bx(x - side * h, side * (P.NOSE_HX - P.WALL / 2), y - aft, y + fore, P.FLOOR_Z, P.NOSE_TOP)


def _switch():
    """(boss on the rear wall, cutters for the switch body): no bridge over the body."""
    ear, back = P.SW_BOSS_L - P.TRAY_HY, -P.TRAY_HY
    boss = bx(-P.SW_BOSS_X, P.SW_BOSS_X, back + P.EPS, ear, P.FLOOR_Z, P.SW_Z + P.SW_BOSS_HZ)
    hx, hz = P.SW_BODY[0] / 2 + P.SW_GAP[0], P.SW_BODY[1] / 2 + P.SW_GAP[1]
    window = bx(-hx, hx, back - P.EPS, ear + P.EPS, P.SW_Z - hz, P.SW_Z + hz)
    window = bd.fillet(window.edges().filter_by(bd.Axis.Y), P.SOFT_R)
    return boss, [window, bx(-hx, hx, -P.IN_Y, ear + P.EPS, P.SW_Z, P.LID_TOP)]


def build_tray():
    boss, window = _switch()
    posts = [rod_z(P.POST_R, P.FLOOR_Z, P.TOP - P.SHELL_T, x, y) for x, y in P.TOP_SCREWS]
    cuts = [c for y in AXLES for c in both(_end_room(y))] + window
    t = CHASSIS.tub([boss, *posts, _nose()], cuts, extrude_z(PLAN.sketch(), P.FLOOR_Z0, P.LID_Z0))
    return solid(F.cut("tray", ease(t, P.EASE, rounding.at_mid(lambda at: not _seat(at)))))


def _seat(at):
    """Edges the square motors, battery and receiver sit in stay sharp."""
    if at.Z < P.FLOOR_Z + P.RAIL_H + P.SLIP and abs(at.X) < P.ESC_BOX.hi[0] + 2 * P.RAIL_T and abs(at.Y) < P.AXLE_Y:
        return True
    near = abs(abs(at.Y) - P.AXLE_Y) < CRADLE_HY and at.Z > P.WHEEL_R - P.MOT.height
    return near and abs(at.X) > P.TAIL_X - P.EPS


def _facing_motor(at):
    return abs(at.X) > P.TAIL_X - 2 * P.SLIP and abs(abs(at.Y) - P.AXLE_Y) < CRADLE_HY


def _motor_stop(y):
    """Finger behind the motor tail; it stands between the terminals."""
    x1 = P.TAIL_X - P.SLIP
    return bx(x1 - P.STOP_T, x1, y - P.STOP_HY, y + P.STOP_HY, P.WHEEL_R, CHASSIS.lid_plate.root)


def build_lid():
    notches = []
    for x, y in P.TOP_SCREWS:  # the shell posts stand through the lid
        r, s, z = P.POST_FOOT, 1 if x > 0 else -1, (P.LID_Z0 - P.EPS, P.LID_TOP + P.EPS)
        notches += [rod_z(r, *z, x, y), bx(x, s * (P.TRAY_HX + P.EPS), y - r, y + r, *z)]
    p = CHASSIS.lid([f for y in AXLES for f in both(_motor_stop(y))], notches)
    p = rounding.soften_chains(p, P.EASE[0], rounding.at_mid(lambda at: not _facing_motor(at)), checks=(rounding.watertight,))
    return solid(F.cut("lid", p))
