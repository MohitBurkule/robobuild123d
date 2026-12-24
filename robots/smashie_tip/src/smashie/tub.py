"""The purple-blue tub and the orange top plate: robot.cad.chassis with this robot's skids, guard, disc slot and switch frame."""
import build123d as bd

from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Pack, Plan, Post, Shell, Stop
from robot.cad.parts_lib import extrude_z as slab, rect

from . import params as P
from .shapes import box, ease, mirror_x, prism_x, rod_z, round_notches, touches

PLAN = Plan.tee(P.HALF_WR, P.HALF_W, P.REAR_Y, P.STEP_Y, P.FRONT_Y, P.REAR_CORNER_R, P.CORNER_R, P.BLEND)    # the wheels sit in the notches
SLOT = (P.SLOT_XL, P.SLOT_XR, P.SLOT_Y, P.FRONT_Y + P.CORNER_R)      # runs out through the front wall
CHEEKS = (P.SLOT_XL - P.RIB, P.SLOT_XR + P.RIB, P.SLOT_Y - P.RIB, SLOT[3])
LUG_FILL = (P.LUG_X - P.BOSS_R, P.SLOT_XL, P.SLOT_Y - P.RIB, P.LUG_Y)     # joins the lug's post to the slot's cheek
SCREWS = [P.CORNER_SCREW, P.STEP_SCREW, *((-x, y) for x, y in (P.CORNER_SCREW, P.STEP_SCREW)), P.REAR_SCREW, P.DECK_SCREW,
          (P.PILLAR_X, P.PILLAR_Y), (P.LUG_X, P.LUG_Y), *P.BLOCK_SCREWS]

BATTERY = Pack.of(P.BATTERY, P.BAT_YAW)
PACK, BOARD = BATTERY.at(P.BAT_X, P.BAT_Y, P.BAT_Z0), Pack.of(P.RX).at(P.RX_X, P.RX_Y, P.RX_Z)
GRIP = P.AXLE_Z - P.PAD_TOP
ENDS = (Stop(-1, 2 * P.RIB, P.CHEEK, GRIP, P.SNUG), Stop(1, P.RIB, P.BAT_GAP, GRIP, P.SNUG))

CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.CLEAR_Z, P.FLOOR_TOP, P.TUB_TOP, tuple(Post(x, y, P.BOSS_R) for x, y in SCREWS), (CHEEKS, LUG_FILL),
          corner_r=P.PLAN_R, notch_r=P.BLEND, floor_r=P.FLOOR_R),
    Lid(PLAN, P.TUB_TOP, P.PLATE_TOP),
    motors=(MotorSeat("drive", P.MOT, P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z, P.MOTOR_RIBS, P.CHEEK, P.SNUG,
                      stop=Stop.behind(P.MOT, P.CHEEK, P.POST, P.SNUG), slot_gap=P.SHAFT_ROOM),),
    bays=(Cradle("battery", PACK, P.BAT_RIBS, P.CHEEK, GRIP, P.SNUG, stops=ENDS),
          Cradle("receiver", BOARD, tuple((x, x + P.RIB) for x in (P.RX_X - P.RX_L / 4, P.RX_X + P.RX_L / 4)))),
    loose=BATTERY.leads("battery", PACK),
)


def feet():
    root = P.FRONT_Y - P.WALL
    pts = [(root, P.CLEAR_Z), (root, P.AXLE_Z - P.BLEND), (P.FRONT_Y, P.AXLE_Z - P.BLEND),
           (P.FOOT_TIP_Y, P.SKID_Z + P.TOE_T), (P.FOOT_TIP_Y, P.SKID_Z), (P.FOOT_TIP_Y - P.FOOT_W, P.SKID_Z), (P.FRONT_Y, P.CLEAR_Z)]
    f = prism_x(pts, P.FOOT_X - P.FOOT_W / 2, P.FOOT_X + P.FOOT_W / 2)
    return f + mirror_x(f)


def guard():
    """U loop round the bottom of the disc."""
    root = P.FRONT_Y - P.WALL
    lip = P.GUARD_TIP_Y - P.FOOT_W / 2
    top = P.AXLE_Z - P.BLEND
    pts = [(root, P.CLEAR_Z), (root, top), (P.FRONT_Y, top), (P.GUARD_IN_Y, P.PAD_TOP + P.BLEND), (lip, P.PAD_TOP),
           (P.GUARD_TIP_Y, P.GUARD_Z + P.TOE_T), (P.GUARD_TIP_Y, P.GUARD_Z), (P.GUARD_IN_Y, P.GUARD_Z), (P.FRONT_Y, P.CLEAR_Z)]
    g = prism_x(pts, P.GUARD_XL, P.GUARD_XR)
    return g - box(P.SLOT_XL, P.SLOT_XR, 0, P.GUARD_IN_Y, 0, P.TUB_TOP)


def block():
    """The outside: a solid block with the skids and the guard, their roots rounded into the front wall."""
    b = CHASSIS.shell.block() + feet() + guard()
    return ease(b, (P.BLEND,), pick=lambda e: not (e.position_at(0.5).Y < P.FRONT_Y - P.SNUG))


def switch_post():
    """Holds the switch up against the lid."""
    return box(P.SW_X - P.RIB, P.SW_X + P.RIB, P.SW_Y - P.SW_W / 2, P.SW_Y + P.SW_W / 2, P.FLOOR_TOP - P.SNUG, P.TUB_TOP - P.SW_H - P.SNUG / 2)


def slot_plan():
    return round_notches(rect(*SLOT), P.PLAN_R, notch=False)


def tub():
    """The disc runs in a scoop: closed below behind its axle, open to the floor in front of it as the photos show."""
    scoop = slab(slot_plan(), P.FLOOR_TOP, P.PLATE_TOP)
    scoop = scoop.fillet(P.FLOOR_R, scoop.edges().group_by(bd.Axis.Z)[0])
    front = round_notches(slot_plan() & rect(-P.HALF_W, P.HALF_W, P.AXIS_Y, P.AXIS_Y + P.HALF_W), P.PLAN_R, notch=False)
    return CHASSIS.tub([switch_post()], [scoop, slab(front, 0, P.PLATE_TOP)], block())


def _inside_frame(edge):
    return touches(edge, (P.SW_X, P.SW_Y, P.TUB_TOP), (P.SW_L, P.SW_W, P.SW_H), 2 * P.SNUG)


def top_plate():
    p = CHASSIS.lid_plate.plate()
    p = p - slab(slot_plan(), P.CLEAR_Z, P.AXIS_Z)
    hole = bd.Rectangle(P.SW_L + 2 * P.SNUG, P.SW_W + 2 * P.SNUG)
    window = hole - bd.Rectangle(P.SW_L + 2, P.SW_TAB_W) + bd.Rectangle(P.SW_L - 2 * P.SW_TAB_L, P.SW_W)
    p = p - bd.Pos(P.SW_X, P.SW_Y, P.PLATE_TOP) * bd.extrude(window, P.PLATE_T, both=True)
    grow = 2 * (P.SNUG + P.RIB)
    frame = bd.Rectangle(P.SW_L + grow, P.SW_W + grow) - hole
    p = p + bd.Pos(P.SW_X, P.SW_Y, P.TUB_TOP - P.SW_FRAME_H) * bd.extrude(frame, P.SW_FRAME_H + P.PLATE_T / 2)
    p = ease(p, (P.BLEND,), pick=lambda e: not (_inside_frame(e) or e.position_at(0.5).Z < P.TUB_TOP - P.SNUG))
    return p - rod_z(P.LEAD_HOLE_R, P.TUB_TOP - 1, P.PLATE_TOP + 1, P.LEAD_X, P.AXIS_Y)
