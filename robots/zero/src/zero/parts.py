"""Every made part of Zero as a build123d solid in robot coordinates (the wheel in its own axle frame)."""
import build123d as bd

from robot.cad.chassis import Chassis, Clamp, Cradle, Lid, MotorSeat, Plan, Post, Press, Rails, Shell, Stop
from robot.cad.clamshell import BOSS_R, CLEAR_D, ROUND, d_wheel, insert_bore, screw_line, soften_near
from robot.cad.parts_lib import both, extrude_z, front_profile, rod_along, span

from .params import *  # noqa: F401,F403


class SunkLid(Lid):
    """Lid whose lower edge is bevelled, and its seat rounded there."""

    def plate(self):
        plate = super().plate().solid()
        return plate.chamfer(SEAT_R, None, plate.edges().group_by(bd.Axis.Z)[0])

    def recess(self, top):
        seat = super().recess(top).solid()
        return seat.fillet(SEAT_R, seat.edges().group_by(bd.Axis.Z)[0])


def _seat():
    """Motor in a cradle: a long cheek on each side, three saddles, a post between the solder tabs."""
    back, face = DRIVE.x + MOT.tail, DRIVE.face_x
    saddles = tuple((x, x + SADDLE) for x in (back - RIB, (back + face - SADDLE) / 2, face - SADDLE))
    return MotorSeat("motor", MOT, DRIVE.x, AXLE_Y, 0, saddles, RIB, FIT, stop=Stop.behind(MOT, RIB, CRADLE_UP, 0), slot_gap=SHAFT_PLAY,
                     grip=MOT.height / 2 + CRADLE_UP, walls=(back - RIB, face))


def _switch_posts():
    """Two posts carry the ends of the switch and grip them; its tags hang free between them."""
    (x0, y0, _), (x1, y1, _), up = SWITCH_BOX.lo, SWITCH_BOX.hi, LID_Z - SWITCH_BOX.lo[2]
    ends = tuple(Stop(s, (y1 - y0) / 2 + FIT + RIB, RIB, up, FIT) for s in (-1, 1))
    return Cradle("switch", SWITCH_BOX, ((x0 - FIT, x0 + RIB), (x1 - RIB, x1 + FIT)), RIB, up, FIT, stops=ends)


def _chassis():
    packs, shape = {"battery": BATTERY_BOX, "receiver": ESC_BOX}, plan(0)
    room = Plan(tuple((x, y, BAY_R) for x, y, _ in shape.corners(WALL)[:len(shape.half)]))
    return Chassis(
        Shell(shape, WALL, Z0, FLOOR_Z, Z1, tuple(Post(x, y, BOSS_R, square=True, min_gap=POST_GAP) for x, y in LID_SCREWS),
              corner_r=BAY_R, notch_r=ROUND, floor_r=ROUND),
        SunkLid(room, LID_Z, Z1, LID_PLAY),
        motors=(_seat(),),
        bays=(*(Rails(n, b, FENCE_T, FENCE_UP, 2 * FIT, lap=FENCE_LAP) for n, b in packs.items()), _switch_posts()),
        presses=tuple(Press(n, b, PRESS_T, PRESS_L, FIT) for n, b in packs.items()),
        clamp=Clamp(0, CLAMP_HALF, over=SHAFT_PLAY))


CHASSIS = _chassis()
SCREW_LOADS = [p for x, y in LID_SCREWS for p in screw_line((x, y, Z1), (0, 0, -1))]
FRONT_LOADS = [p for x, z in FRONT_SCREWS for p in screw_line((x, FRONT_Y, z), (0, -1, 0))]


def tub():
    """The chassis tub, one block behind each pair of scoop screws and one over the tail skid."""
    inner, high = min(x for x, _ in FRONT_SCREWS if x > 0), max(z for _, z in FRONT_SCREWS)
    block = both(span(inner - BOSS_R, SIDE_X - WALL / 2, FRONT_Y - SCREW_DEPTH, FRONT_Y - WALL / 2, FLOOR_Z - FIT, high + BOSS_R))
    (x, y), up, top = SKID, (0, 0, 1), Z0 + SKID_IN
    hx, hy = SKID_X + SKID_GAP + SKID_WALL, SKID_Y + SKID_GAP + SKID_WALL
    post = span(x - hx, x + hx, y - hy, y + hy, FLOOR_Z - FIT, top + 2 * BOSS_R)
    pocket = _skid_box(SKID_GAP, Z0 - 1, top).solid()
    cuts = [pocket.fillet(ROUND, pocket.edges().group_by(bd.Axis.Z)[-1]), insert_bore((x, y, top), up)]
    cuts += [insert_bore((*at, LID_Z), (0, 0, -1)) for at in LID_SCREWS]
    cuts += [insert_bore((sx, FRONT_Y, sz), (0, -1, 0)) for sx, sz in FRONT_SCREWS]
    loads = [*SCREW_LOADS, *FRONT_LOADS, *screw_line((x, y, top), up)]
    return CHASSIS.tub([block, post], cuts, block=extrude_z(plan(PLAN_R).sketch(), Z0, Z1), finish=lambda t: soften_near(t, loads))


def _skid_box(grow, z0, z1):
    (x, y), hx, hy = SKID, SKID_X + grow, SKID_Y + grow
    return extrude_z(bd.Pos(x, y) * bd.RectangleRounded(2 * hx, 2 * hy, SKID_R), z0, z1)


def skid():
    x, y = SKID
    top = Z0 + SKID_IN
    block = _skid_box(0, SKID_Z, top).solid()
    block = block.chamfer(SKID_BEVEL, None, block.edges().group_by(bd.Axis.Z)[-1])     # clears the round of the pocket
    head = rod_along((x, y, top - SKID_WEB), (0, 0, -1), HEAD_R, 2 * SKID_IN)
    block -= head.fillet(ROUND, [head.edges().sort_by(bd.Axis.Z)[-1]])
    return block - rod_along((x, y, SKID_Z), (0, 0, 1), CLEAR_D / 2, 2 * SKID_IN)


def _tie(press):
    """Cross rib between a pair of lid ribs, over the middle of the part that they hold."""
    left, right = press.blocks(CHASSIS.lid_plate)
    y = left.center[1]
    return span(left.lo[0], right.hi[0], y - press.t / 2, y + press.t / 2, left.lo[2], left.hi[2])


def lid():
    """The chassis lid, joined to its tongues in the shaft slots, its ribs over pack and board tied in pairs."""
    (x0, x1, y0, y1), (x, y), half = SWITCH_SLOT, SWITCH_AT, CHASSIS.motors[0].slot_half - LID_PLAY
    root = both(span(DRIVE.face_x - LID_PLAY - TONGUE_T, SIDE_X - FIT, AXLE_Y - half, AXLE_Y + half, LID_Z, Z1))
    cuts = [span(x + x0, x + x1, y + y0, y + y1, LID_Z - 1, Z1 + 1)]
    cuts += [rod_along((*at, LID_Z - 1), (0, 0, 1), CLEAR_D / 2, LID_T + 2) for at in LID_SCREWS]
    return CHASSIS.lid([root, *map(_tie, CHASSIS.presses)], cuts, finish=lambda b: soften_near(b, SCREW_LOADS))


def scoop():
    """Upright band, wide bend and floor blade: a side profile extruded across the front."""
    face_y = FRONT_Y + PLATE_T
    line = bd.Plane.YZ * bd.FilletPolyline((face_y, TOP_Z), (face_y, CORNER_Z), TIP, radius=CURVE_R)
    faces = [bd.make_face(bd.offset(line, PLATE_T, side=s)) for s in (bd.Side.LEFT, bd.Side.RIGHT)]
    plate = bd.Pos(-HALF_W, 0, 0) * bd.extrude(min(faces, key=lambda f: f.center().Y), 2 * HALF_W, dir=(1, 0, 0))
    plate -= both(front_profile([(TOP_X, TOP_Z), (HALF_W, TOP_Z - TOP_CUT), (HALF_W + 1, TOP_Z - TOP_CUT), (HALF_W + 1, TOP_Z + 1), (TOP_X, TOP_Z + 1)],
                                FRONT_Y - 1, TIP[0] + 1))
    for x, z in FRONT_SCREWS:
        plate -= rod_along((x, FRONT_Y - 1, z), (0, 1, 0), CLEAR_D / 2, PLATE_T + 2)
    return plate


PARTS = {"tub": tub, "lid": lid, "scoop": scoop, "skid": skid,
         "wheel": lambda: d_wheel(DRIVE, WHEEL_X, WHEEL_R, WHEEL_W, dish=(RIM_R, RIM_DEPTH))}
