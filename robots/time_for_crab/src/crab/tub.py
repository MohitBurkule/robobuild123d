"""Red tub: rear bay with the drive motors, front bay between the arms, a floor lip under the floating gearbox and
the two lugs with the posts the arms turn on."""
import build123d as bd

from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Pack, Plan, Post, Shell, Stop
from robot.cad.parts_lib import extrude_z as slab, rect
from robot.shapes import rod_y

from . import params as P
from .shapes import box, mirror_x, rod_z, round_notches


def both(items):
    return items + [mirror_x(i) for i in items]


PLAN = Plan.tee(P.HALF_W, P.BAY_HALF, P.REAR_Y, P.STEP_Y, P.BAY_Y1, P.REAR_R, P.REAR_R, P.BLEND)
BATTERY = Pack.of(P.BATTERY, P.BAT_YAW)
PACK = BATTERY.at(0, P.BAT_Y, P.BAT_Z0)
BOARD = Pack.of(P.RX, P.BOARD_YAW).at(0, P.BOARD_Y, P.BOARD_Z0)


def _pair_of_ribs(x):
    """Two ribs from |x| outwards."""
    return (-x - P.CHEEK, -x), (x, x + P.CHEEK)


def _guides(up):
    return tuple(Stop(end, P.GUIDE_HALF, P.CHEEK, up, P.SNUG) for end in (-1, 1))


CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.BELLY_Z, P.FLOOR_TOP, P.SEAM_Z, tuple(Post(s * P.REAR_SCREW[0], P.REAR_SCREW[1], P.REAR_POST_R) for s in (-1, 1)),
          corner_r=P.BLEND, notch_r=P.BLEND, floor_r=P.FLOOR_R),
    Lid(PLAN, P.LID_TOP - P.LID_T, P.LID_TOP),
    motors=(MotorSeat("drive", P.MOT, P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z, P.CRADLE_RIBS, P.CHEEK, P.SNUG,
                      stop=Stop.behind(P.MOT, P.CHEEK, 0.0, P.TOUCH), slot_gap=P.SHAFT_ROOM),),
    bays=(Cradle("battery", PACK, _pair_of_ribs(P.BAT_RIB_X), P.CHEEK, P.BAT_STOP_UP, P.SNUG, stops=_guides(P.BAT_STOP_UP)),
          Cradle("receiver", BOARD, _pair_of_ribs(P.BOARD_RIB_X), P.CHEEK, P.GUIDE_UP, P.SNUG, stops=_guides(P.GUIDE_UP))),
    loose=BATTERY.leads("battery", PACK),
)


def lugs():
    """Foot under each arm boss, joined to the floor, the bay wall and the step wall."""
    px, py = P.PIVOT
    x0 = P.BAY_HALF - P.WALL
    foot = bd.Pos(px, py) * bd.Circle(P.ARM_BOSS_R - 1.0) + rect(x0, px, py - P.ARM_BOSS_R + 1.0, py + P.ARM_BOSS_R - 1.0) \
        + rect(px - P.ARM_BOSS_R, px + 2.0, P.STEP_Y - P.WALL, py)
    return round_notches(foot, P.BLEND)


def block():
    """The outside in three layers, each with its inside corners rounded in plan: floor lip, lugs, pad under the gearbox."""
    plan = PLAN.sketch()
    shelf = rect(-P.BAY_HALF, P.BAY_HALF, P.BAY_Y1 - P.WALL, P.SHELF_Y)
    shelf = bd.fillet([v for v in shelf.vertices() if v.Y > P.BAY_Y1], P.REAR_R)
    pad = rect(P.COVER_X0, P.MOTOR_BLOCK_X1, P.BAY_Y1 - P.WALL, P.SHELF_Y)
    feet = lugs() + bd.mirror(lugs(), bd.Plane.YZ)
    layers = ((feet, P.LUG_TOP), (feet + shelf, P.FLOOR_TOP), (pad, P.BOX_Z0 - P.FREE))
    body = CHASSIS.shell.block()
    for more, top in layers:
        body = body + slab(round_notches(plan + more, P.BLEND), P.BELLY_Z, top)
    return body


def tub():
    posts = both([rod_z(P.POST_R, P.LUG_TOP - 1, P.SEAM_Z, *P.PIVOT)])
    slot = box(*P.SWITCH_SLOT, P.REAR_Y - 1, P.REAR_Y + P.WALL + 0.1, P.SWITCH_Z - P.SWITCH_SLOT_H / 2, P.SWITCH_Z + P.SWITCH_SLOT_H / 2)
    wire = rod_y(P.CLAW_WIRE[1], P.BAY_Y1 - 2 * P.WALL, P.BAY_Y1 + 1, P.CLAW_WIRE[0], P.CLAW_MOTOR_Z)
    return CHASSIS.tub(posts, [slot.fillet(1.0, slot.edges().filter_by(bd.Axis.Y)), wire], block())
