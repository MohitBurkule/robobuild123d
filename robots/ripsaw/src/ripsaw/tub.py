"""Ripsaw tub and panels on the shared generator (robot.cad.chassis): `CHASSIS` is the wall ring, open below, with the
front-wall pads, the walls round both N10s, the battery strap posts and the panel screw blocks. The rear shelf, the ribs over
the motors, the stop between them and the ESC ledge are the robot's own solids. Print orientation: +Z.

The battery lies on the rear shelf between the wheel wells with the rx board on top (one strap over both through
the printed posts); the weapon ESC sits on a printed ledge against the left wall; the weapon plates bolt to the
front-wall pads (M2 from inside, tapped into the plate heels); the panels screw to the side-wall blocks."""
import math

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Bracket, Chassis, Cradle, Gearmotor, Lid, Pack, Plan, Rails, Shell, Stop
from robot.shapes import pair

from . import params as P
from . import drive, weapon_mount

PLAN = Plan.rect(P.TUB_W / 2, P.TUB_Y0, P.TUB_Y1, P.CORNER_R)
MOTOR = Gearmotor.of(P.DRIVE_MOTOR)


def _lying(cid, at, yaw=0):
    """Box of a catalogue part whose middle is at `at`."""
    pack = Pack.of(cid, yaw)
    return pack.at(at[0], at[1], at[2] - pack.size[2] / 2)


def _motor_rails(side):
    """Walls round one N10: the long ones run on to the wheel well, the one ahead of the gearbox is the axial stop. The
    motor goes in from below; its tail is held by the stop between the two cans."""
    x, half_w, half_h = drive.motor_at(1).position.X, MOTOR.width / 2, MOTOR.height / 2
    room = Box3((x + MOTOR.back, P.WHEEL_Y - half_w, P.WHEEL_Z - half_h), (x + MOTOR.face, P.WHEEL_Y + half_w, P.WHEEL_Z + half_h))
    long_walls = (P.WELL_X_IN - room.center[0]) / (room.size[0] / 2 + P.MOTOR_STOP_GAP)
    if side < 0:
        room = Box3((-room.hi[0], *room.lo[1:]), (-room.lo[0], *room.hi[1:]))
    return Rails("motor right" if side > 0 else "motor left", room, P.CRADLE_WALL_T, P.CRADLE_TOP_Z - P.TUB_FLOOR_Z, P.MOTOR_STOP_GAP,
                 share=(1.0, long_walls), skip=("-x" if side > 0 else "+x",), lifts=False)


def _battery_posts():
    """Four posts the battery strap loops through, at the pack's long edges."""
    pack = _lying(P.BATTERY, P.BAT_AT)
    stops = [Stop(end, P.STRAP_POST_W / 2, P.STRAP_POST_T, P.STRAP_POST_H, play, sx * P.STRAP_POST_X, axis=1)
             for end, play in ((-1, P.STRAP_POST_GAP), (1, P.CRADLE_Y0 - P.STRAP_POST_T - pack.hi[1])) for sx in (1, -1)]
    return Cradle("battery", pack, (), stops=tuple(stops))


def _pads():
    """Front-wall pads where the weapon plates bolt on, as (x0, x1, y0, y1): the M2 screws come from inside, through the pad,
    into tapped holes in the plate heels."""
    return tuple((x0 - P.PAD_SIDE, x1 + P.PAD_SIDE, P.TUB_Y1 - P.PAD_T, P.TUB_Y1) for x0, x1 in (P.RAIL_L_X, P.RAIL_R_X))


def _screw_blocks(bottom):
    """Right-hand blocks on the side wall for the panel screws' heat-set inserts: a band round each insert, not the full height."""
    x, half = P.TUB_W / 2 - P.WALL, P.INSERT_D / 2 + P.WALL
    return tuple(Bracket((x - P.PANEL_BOSS_T, x, y - half, y + half), bottom) for y in P.PANEL_SCREW_Y)


BAND = P.INSERT_L + P.BOSS_BAND
CHASSIS = Chassis(
    # no floor: the printed base panel closes the ring from below, and the motors go in there
    Shell(PLAN, P.WALL, P.TUB_FLOOR_Z, P.TUB_FLOOR_Z, P.TUB_TOP_Z, keep=_pads(), corner_r=0.0, notch_r=0.0),
    Lid(PLAN, P.TUB_TOP_Z, P.TUB_TOP_Z + P.PANEL_T_TOP),
    bays=(_motor_rails(1), _motor_rails(-1), _battery_posts()),
    loose=(("rx board", _lying(P.DRIVE_ESC, P.DESC_AT)), ("weapon ESC", _lying(P.WEAPON_ESC, P.WESC_AT, yaw=90)),
           ("switch", _lying(P.SWITCH, P.SW_AT))),
    brackets=_screw_blocks(P.TUB_TOP_Z - BAND),
)
BASE = Lid(PLAN, P.TUB_FLOOR_Z - P.PANEL_T_BASE, P.TUB_FLOOR_Z)


def rear_shelf():
    """Shelf the battery / rx stack lies on and the motor cradle roots in. Main span between the wheel wells
    (the wells only cut |x| > WHEEL_X - W/2 - 1), plus rear wings out to the side walls behind the well band."""
    out = []
    x_in = P.WHEEL_X - P.WHEEL_W / 2 - 1.0          # well cut inner edge
    out.append(bd.Pos(0, (P.TUB_Y0 + P.WALL + P.SHELF_Y1) / 2, P.TUB_FLOOR_Z + P.SHELF_T / 2)
               * bd.Box(2 * x_in, P.SHELF_Y1 - (P.TUB_Y0 + P.WALL), P.SHELF_T))
    x_out = P.TUB_W / 2 - P.WALL + 0.8              # into the side wall
    y_back = P.WHEEL_Y - P.WHEEL_OD / 2 - P.WHEEL_GAP   # behind the well band
    for sx in (1, -1):
        out.append(bd.Pos(sx * (x_in + x_out) / 2, (P.TUB_Y0 + P.WALL + y_back) / 2, P.TUB_FLOOR_Z + P.SHELF_T / 2)
                   * bd.Box(x_out - x_in, y_back - (P.TUB_Y0 + P.WALL), P.SHELF_T))
    return out


def motor_holds():
    """Ribs over the motors (0.2 gap over the can) and the axial stop between the two can backs."""
    x_rib, half = P.WELL_X_IN - P.RIB_INSET, (P.CRADLE_Y1 - P.CRADLE_Y0) / 2
    out = [bd.Pos(x, P.WHEEL_Y, P.MOTOR_BRIDGE_Z0 + P.RIB_H / 2) * bd.Box(P.RIB_W, 2 * half, P.RIB_H) for x in (-x_rib, 0.0, x_rib)]
    z0, z1 = P.TUB_FLOOR_Z + P.SHELF_T, P.STOP_Z0 + P.STOP_H
    return out + [bd.Pos(0, P.WHEEL_Y, (z0 + z1) / 2) * bd.Box(P.CENTRAL_STOP_T, 2 * half, z1 - z0)]


def base_screw_blocks():
    """The same blocks at the lower edge, for the base panel's screws."""
    return [s for b in _screw_blocks(P.TUB_FLOOR_Z) for s in pair(b.solid(P.TUB_FLOOR_Z + BAND))]


def esc_ledge():
    """Printed ledge on the left wall the weapon ESC sits on (bottom-face contact for the velcro)."""
    return [bd.Pos((P.ESC_LEDGE_X0 + P.ESC_LEDGE_X1) / 2, (P.ESC_LEDGE_Y0 + P.ESC_LEDGE_Y1) / 2,
                   P.ESC_LEDGE_TOP_Z - P.ESC_LEDGE_Z / 2)
            * bd.Box(P.ESC_LEDGE_X1 - P.ESC_LEDGE_X0, P.ESC_LEDGE_Y1 - P.ESC_LEDGE_Y0, P.ESC_LEDGE_Z)]


def cuts():
    """Disc slot, wheel wells, pedestal slots, plate-screw clearance, cable notch, panel insert bores."""
    out = []
    sweep_r = P.DISC_R + 1.0                       # weapon sweep + rub clearance at the wall band
    z_half = math.sqrt(sweep_r ** 2 - (P.Y_AX - P.TUB_Y1) ** 2)
    out.append(bd.Pos(0, P.TUB_Y1 - P.WALL / 2, P.Z_AX) *
               bd.Box(2 * P.DISC_SLOT_HALF, P.WALL + 1.4, 2 * z_half))   # disc slot through the front wall band
    out.extend(drive.wells())
    for side in (1, -1):           # one pedestal slot per motor: the base-panel pads rise through the shelf
        mx = side * (P.WHEEL_X - P.WHEEL_W / 2 - P.DM_L / 2)
        out.append(bd.Pos(mx - side * P.PED_SLOT_X_OFF, P.WHEEL_Y, P.PED_SLOT_Z) * bd.Box(P.PED_SLOT_L, P.PED_SLOT_W, P.PED_SLOT_T))
    out.append(bd.Pos(P.NOTCH_X, P.TUB_Y1 - P.PAD_T / 2, P.Z_AX + P.NOTCH_Z_OFF)
               * bd.Box(P.NOTCH_W, P.PAD_T + P.NOTCH_EXIT, P.NOTCH_H))   # phase-lead cable notch through the wall band
    for cx in ((P.RAIL_L_X[0] + P.RAIL_L_X[1]) / 2, (P.RAIL_R_X[0] + P.RAIL_R_X[1]) / 2):
        for z in P.PLATE_SCREW_Z:   # plate screw clearance: pad inner face through the wall band, out the far side
            out.append(bd.Pos(cx, P.TUB_Y1 - P.PAD_T / 2, z) * bd.Rot(90, 0, 0)
                       * bd.Cylinder(P.PLATE_SCREW_CLR / 2, P.PAD_T + P.PLATE_HOLE_EXIT))
    for sx in (1, -1):              # panel insert bores in the side-wall bosses (top and bottom)
        for sy in P.PANEL_SCREW_Y:
            for z0 in (P.TUB_FLOOR_Z, P.TUB_TOP_Z - P.INSERT_L):
                out.append(bd.Pos(sx * (P.TUB_W / 2 - P.WALL - P.PANEL_BOSS_T / 2), sy,
                                  z0 + P.INSERT_L / 2) * bd.Cylinder(P.INSERT_D / 2, P.INSERT_L))
    for sx in (1, -1):              # shaft channel through the outboard axial stops and on through the shelf edge:
        gb_face = (P.WHEEL_X - P.WHEEL_W / 2 - P.DM_L / 2) + P.GB_FACE_OFF   # open at the bottom, so the motor + wheel
        chan_top = P.WHEEL_Z + P.DM_SHAFT["dia"] / 2 + P.STOP_SHAFT_CLR      # drop out -Z as one unit (FS2 service)
        cx0, cx1 = gb_face - P.STOP_CHAN_BACK, P.WELL_X_IN + P.STOP_CHAN_PAST
        out.append(bd.Pos(sx * (cx0 + cx1) / 2, P.WHEEL_Y, (P.TUB_FLOOR_Z - 1.0 + chan_top) / 2)
                   * bd.Box(cx1 - cx0, 2 * (P.DM_SHAFT["dia"] / 2 + P.STOP_SHAFT_CLR),
                             chan_top - (P.TUB_FLOOR_Z - 1.0)))
    return out


def tub():
    s = CHASSIS.tub(rear_shelf() + motor_holds() + base_screw_blocks() + esc_ledge(), cuts())
    s.label = "tub"
    bd.RigidJoint("origin", s, bd.Location())
    bd.RigidJoint("motor", s, weapon_mount.motor_frame())
    bd.RevoluteJoint("axle", s, axis=bd.Axis((0, P.Y_AX, P.Z_AX), (1, 0, 0)))
    return s
