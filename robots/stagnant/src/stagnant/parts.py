"""Every made part of Stagnant as a build123d solid in robot coordinates (the wheel in its own axle frame)."""
import build123d as bd

from robot.cad.chassis import Chassis, Clamp, Cradle, Lid, MotorSeat, Plan, Post, Press, Rails, Shell, Stop
from robot.cad.clamshell import CLEAR_D, CLEAR_D3, TAP_R, Motor, d_wheel, insert_bore, screw_line, soften_near
from robot.cad.parts_lib import both, extrude_z, front_profile, rect, rod_along, span

from .params import *  # noqa: F401,F403


def _mirrored(spans):
    x0, x1, *ys = spans
    return spans, (-x1, -x0, *ys)


def _switch_seat():
    """A corner post under each end of the switch, closed on three sides; its tags hang free between them."""
    b, wide = SWITCH_BOX, SWITCH.size[1] / 2 + FIT + RIB
    ends = (b.lo[0] - FIT - RIB, b.lo[0] + RIB), (b.hi[0] - RIB, b.hi[0] + FIT + RIB)
    return Cradle("switch", b, ends, RIB, SWITCH.size[2], FIT, stops=tuple(Stop(s, wide, RIB, SWITCH.size[2], FIT) for s in (-1, 1)))


def _motor(name, y):
    grip = MOTOR.height / 2 + MOTOR_GRIP
    stop = Stop.behind(MOTOR, RIB, MOTOR_GRIP, FIT / 2)
    return MotorSeat(f"motor {name}", MOTOR, MOTOR_X, y, 0.0, SADDLES, RIB, FIT, stop=stop, slot_gap=SLIDE, grip=grip,
                     walls=(MOTOR_X + MOTOR.tail - RIB, SIDE_X - WALL / 2))


CHASSIS = Chassis(
    Shell(Plan.rect(SIDE_X, REAR_Y, FRONT_Y), WALL, Z0, IN_Z, Z1, tuple(Post(*s, POST_R, square=True) for s in LID_SCREWS),
          (*_mirrored(BLOCK_SPAN), *_mirrored(PAD_SPAN)), corner_r=BAY_R, notch_r=BAY_R, floor_r=ROUND),
    Lid(Plan(ROOM), LID_Z, Z1, SLIDE),
    motors=tuple(_motor(*axle) for axle in AXLES.items()),
    bays=(Rails("battery", BATTERY_BOX, RAIL, RAIL_H, SLIDE, lap=RAIL_LAP), Rails("board", ESC_BOX, RAIL, RAIL_H, SLIDE, lap=RAIL_LAP), _switch_seat()),
    presses=tuple(Press(n, b, RAIL, PRESS_L, PRESS_SLIP) for n, b in (("battery", BATTERY_BOX), ("board", ESC_BOX))),
    clamp=Clamp(0, CLAMP_HALF, over=TAB_OVER))


def _horn_slot():
    """Slot for the blade, its bottom a full round."""
    half = HORN_T / 2 + HORN_FIT
    return span(HORN_X - half, HORN_X + half, 0, FRONT_Y + 1, SLOT_Z, BLOCK_TOP + 1) + \
        rod_along((HORN_X, 0, SLOT_Z), (0, 1, 0), half, FRONT_Y + 1)


def _bolt_holes(half):
    return [rod_along((HORN_X - half, y, BOLT_Z), (1, 0, 0), CLEAR_D / 2, 2 * half) for y in BOLT_YS]


def _load_spots():
    """Points down every screw that goes into the tub."""
    lid = [p for x, y in LID_SCREWS for p in screw_line((x, y, Z1), (0, 0, -1))]
    front = [p for x, z in FRONT_SCREWS for p in screw_line((x, FRONT_Y + 2, z), (0, -1, 0))]
    return lid + front + [p for s in (-1, 1) for p in screw_line((s * ARM_ROOT, ARM_Y, ARM_Z), (-s, 0, 0))]


def _ledge():
    """Round between the top of the rear screw post, where the sunk lid rests, and the wall behind it."""
    seat, half = CHASSIS.lid_plate.recess(Z1).solid(), POST_R + 2 * ROUND
    ring = seat - seat.fillet(ROUND, seat.edges().group_by(bd.Axis.Z)[0])
    return (ring & span(-half, half, ROOM_Y0 - 1, ROOM_Y0 + ROUND, LID_Z, Z1)) - CHASSIS.shell.hollows(Z1)


def _finished(body):
    return soften_near(body + _ledge(), _load_spots())


def tub():
    """The chassis tub with the horn blocks on its front corners."""
    plan = rect(*BLOCK_SPAN)
    block = extrude_z(bd.fillet(plan.vertices().group_by(bd.Axis.Y)[0], BAY_R), Z0 + WALL, BLOCK_TOP)
    bores = [insert_bore((x, y, LID_Z), (0, 0, -1)) for x, y in LID_SCREWS]
    bores += [insert_bore((x, FRONT_Y, z), (0, -1, 0), depth=FRONT_THREAD, r=TAP_R) for x, z in FRONT_SCREWS]
    bores.append(both(insert_bore((ARM_ROOT, ARM_Y, ARM_Z), (-1, 0, 0), depth=ARM_BORE)))
    horns = [both(_horn_slot()), *map(both, _bolt_holes(BLOCK_HALF + 1))]
    return CHASSIS.tub([both(block)], [*bores, both(_arm_block(ARM_FIT)), *horns], finish=_finished)


def lid():
    """The chassis lid, sunk between the walls: a neck in each shaft slot joins its tab to the plate."""
    half = MOTOR.collar_r + SLIDE - FIT
    necks = [both(span(ROOM_X - 2 * RAIL, SIDE_X - FIT, y - half, y + half, LID_Z, Z1)) for y in AXLES.values()]
    (x0, x1), (y0, y1) = SWITCH_OPEN
    x, y, _ = SWITCH_BOX.center
    cuts = [span(x + x0, x + x1, y + y0, y + y1, LID_Z - 1, Z1 + 1)]
    cuts += [rod_along((x, y, LID_Z - 1), (0, 0, 1), CLEAR_D / 2, LID_T + 2) for x, y in LID_SCREWS]
    # the rear edge clears the round between the rear screw post and the wall
    foot, reach = bd.Pos(0, ROOM_Y0 + SLIDE, LID_Z) * bd.Rot(45, 0, 0), ROUND * 2 ** 0.5
    cuts.append(foot * bd.Box(2 * (POST_R + 2 * ROUND), reach, reach))
    return CHASSIS.lid(necks, cuts)


def front_plate():
    """Sheet bent round the vertical edges: its plan extruded upwards, then cut to the arched top edge."""
    y = FRONT_Y + PLATE_T
    line = bd.FilletPolyline((PLATE_X, GUARD_Y), (PLATE_X, y), (-PLATE_X, y), (-PLATE_X, GUARD_Y), radius=BEND_R + PLATE_T)
    plan = max((bd.make_face(bd.offset(line, PLATE_T, side=s)) for s in (bd.Side.LEFT, bd.Side.RIGHT)), key=lambda f: -f.area)
    plate = extrude_z(plan, PLATE_Z0, PLATE_TOP)
    side = PLATE_X + 1
    plate -= both(front_profile([(TOP_X, PLATE_TOP), (PLATE_X - BEND_R - PLATE_T, GUARD_TOP), (side, GUARD_TOP), (side, PLATE_TOP + 1), (TOP_X, PLATE_TOP + 1)],
                                GUARD_Y - 1, y + 1))
    plate -= both(span(HORN_X - NOTCH_W / 2, HORN_X + NOTCH_W / 2, FRONT_Y - 1, y + 1, SLOT_Z, PLATE_TOP + 1))
    for x, z in FRONT_SCREWS:
        plate -= rod_along((x, FRONT_Y - 1, z), (0, 1, 0), CLEAR_D3 / 2, PLATE_T + 2)
    return plate - both(rod_along((ARM_X - 1, ARM_Y, ARM_Z), (1, 0, 0), CLEAR_D / 2, PLATE_T + 2))


def _arm_block(grow=0.0):
    """The arm, or its pocket when grown: root edges rounded in the pocket, bevelled on the arm."""
    h = ARM_HALF + grow
    section = bd.Plane(origin=(ARM_ROOT, ARM_Y, ARM_Z), z_dir=(1, 0, 0)) * bd.RectangleRounded(2 * h, 2 * h, ARM_R)
    block = bd.extrude(section, ARM_X + grow - ARM_ROOT, dir=(1, 0, 0)).solid()
    root = block.edges().group_by(bd.Axis.X)[0]
    return block.fillet(ROUND, root) if grow else block.chamfer(ROUND, None, root)


def arm():
    """Right-hand spacer between tub and side guard."""
    return _arm_block() - rod_along((ARM_ROOT - 1, ARM_Y, ARM_Z), (1, 0, 0), CLEAR_D / 2, ARM_X - ARM_ROOT + 2)


def horn():
    """Right-hand horn blade, a flat plate in the (y, z) plane."""
    edge = bd.Polyline(HORN_HOLLOW[-1], HORN_FOOT, *HORN_BACK, *HORN_TIP)
    face = bd.make_face([edge, bd.Spline(HORN_TIP[-1], *HORN_HOLLOW, tangents=[(-2, -1), (0, -1)])])      # runs smoothly into the foot
    corners = [v for v in face.vertices() if (bd.Vector(v.X, v.Y) - bd.Vector(*HORN_HOLLOW[-1])).length > HORN_R]
    face = bd.fillet(corners, HORN_R)
    plate = bd.Pos(HORN_X - HORN_T / 2, 0, 0) * bd.extrude(bd.Plane.YZ * face, HORN_T, dir=(1, 0, 0))
    for h in _bolt_holes(BLOCK_HALF):
        plate -= h
    return plate


PARTS = {"tub": tub, "lid": lid, "front_plate": front_plate, "horn_r": horn, "horn_l": lambda: bd.mirror(horn(), bd.Plane.YZ),
         "arm_r": arm, "arm_l": lambda: bd.mirror(arm(), bd.Plane.YZ),
         "wheel": lambda: d_wheel(Motor("f", 0.0, SIDE_X - WALL, MOTOR_ID), WHEEL_X, WHEEL_R, WHEEL_W, tread=TREAD)}
