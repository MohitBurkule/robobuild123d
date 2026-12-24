"""Black printed tub, its lid and the switch pad: robot.cad.chassis with this robot's plough joint and switch."""

import build123d as bd

from robot.cad.chassis import Chassis, Clamp, Cradle, Lid, MotorSeat, Pack, Plan, Post, Press, Rails, Shell
from robot.shapes import box as bx, one as solid, pair as both, rod_z

from . import fasteners as F, params as P

AXLES = (("rear", P.REAR_Y, P.REAR_R), ("front", P.FRONT_Y, P.FRONT_R))
BATTERY = Pack.of(P.BATTERY)
PACK = BATTERY.at(0, P.BAT_Y, P.FLOOR_Z + P.SLIP / 2)
BOARD = Pack.of(P.ESC_ID).at(0, P.ESC_Y, P.ESC_Z + P.ESC_SLIP)
BARS = tuple((s * P.ESC_BAR_X - P.ESC_BAR_T / 2, s * P.ESC_BAR_X + P.ESC_BAR_T / 2) for s in (-1, 1))

CHASSIS = Chassis(
    Shell(Plan.rect(P.BODY_HX, P.BODY_Y0, P.BODY_Y1, P.CORNER_R), P.WALL, P.BODY_Z0, P.FLOOR_Z, P.BODY_Z1,
          tuple(Post(x, y, P.COL_R, square=True) for x, y in P.LID_SCREWS), corner_r=P.SOFT_R, notch_r=P.SOFT_R),
    Lid(Plan.rect(P.LID_HX, P.BODY_Y0, P.LID_Y1, P.CORNER_R), P.BODY_Z1, P.LID_TOP),
    motors=tuple(MotorSeat(f"{n} motor", P.MOT, P.MOT_X, y, z, P.CRADLE_RIBS, P.CRADLE_CHEEK, P.GAP, P.SLIP) for n, y, z in AXLES),
    bays=(Rails("battery", PACK, P.RAIL_T, P.RAIL_H, P.SLIP),
          Cradle("receiver", BOARD, BARS, P.RAIL_T, P.ESC[2], P.SLIP, P.ESC_SLIP)),
    presses=(Press("battery", PACK, P.RAIL_T, P.BAT[1] * 0.75, P.SLIP),),
    clamp=Clamp(P.STOP_T, P.STOP_HY),
    loose=BATTERY.leads("battery", PACK),
)


def _plough_joint():
    """Post behind the front wall for the plough's face screws, and the two tongues it stands on."""
    r, y1 = P.PL_BOSS_HX, P.BODY_Y1
    post = bx(-r, r, P.TUB_BOSS_Y0, y1 - P.WALL, P.PL_SCREW_Z[0] - r, P.BODY_Z1)
    tongue = bx(P.TONGUE_X - P.TONGUE_HX, P.TONGUE_X + P.TONGUE_HX, y1 - P.WALL, y1 + P.TONGUE_L, P.BODY_Z0, P.BODY_Z0 + P.TONGUE_T)
    return [post, *both(tongue)]


def build_tub():
    return solid(F.cut("tub", CHASSIS.tub(_plough_joint())))


def build_lid():
    x, y = P.SW_XY
    tip = P.SW_Z + P.SW_FLANGE_Z + P.SW_FLANGE_T - P.SW_SCREW_L
    bosses = both(rod_z(P.SW_BOSS_R, tip, P.BODY_Z1, x + P.SW_EAR_X, y))
    return solid(F.cut("lid", CHASSIS.lid(bosses, [_switch_window(P.FLOOR_Z, P.LID_TOP + P.EPS)])))


def _switch_window(z0, z1):
    hx, hy = P.SW_BODY[0] / 2 + P.SW_GAP[0], P.SW_BODY[1] / 2 + P.SW_GAP[1]
    x, y = P.SW_XY
    w = bx(x - hx, x + hx, y - hy, y + hy, z0, z1)
    return bd.fillet(w.edges().filter_by(bd.Axis.Z), P.SW_CORNER_R)


def build_pad():
    x, y = P.SW_XY
    top = P.LID_TOP + P.PAD[2]
    pad = bx(x - P.PAD[0] / 2, x + P.PAD[0] / 2, y - P.PAD[1] / 2, y + P.PAD[1] / 2, P.LID_TOP, top)
    pad = bd.fillet(pad.edges().filter_by(bd.Axis.Z), P.CORNER_R)
    return solid(F.cut("switch_pad", pad - _switch_window(P.LID_TOP - P.EPS, top + P.EPS)))
