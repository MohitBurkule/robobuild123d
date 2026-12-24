"""Every made part of Pingu as a build123d solid in robot coordinates (the wheel in its own axle frame).

Tub and lid come from robot.cad.chassis; side plates, leaning front wall, struts and hinge knuckles are this robot's own."""
from dataclasses import replace
from types import SimpleNamespace

import build123d as bd

from robot.cad.chassis import Chassis, Clamp, Lid, MotorSeat, Plan, Post, Press, Rails, Shell, Stop
from robot.cad.clamshell import BASE, CLEAR_D, Box, Motor, d_wheel, insert_bore, screw_line, soften_near
from robot.cad.parts_lib import both, rod_along, span
from robot.shapes import prism_x, rod_x, rod_z

from .params import *  # noqa: F401,F403

# ------------------------------------------------------------------------------------------------ tub and lid
PLAN = Plan.rect(SIDE_X, REAR_Y, FRONT_Y)
BAY = Plan.rect(IN_X, REAR_Y + WALL, FRONT_Y - WALL, 1.5 * ROUND)
STANDING = replace(ESC, size=(ESC.size[0], ESC.size[2], ESC.size[1]))      # `Pack` lies flat or turns, but does not stand up
BATTERY_BOX = BATTERY.at(0, BATTERY_Y, IN_Z)
ESC_BOX = STANDING.at(0, ESC_Y, IN_Z)
SWITCH_BOX = SWITCH.at(*SWITCH_AT, LID_Z - FIT - SWITCH.size[2])


class SunkLid(Lid):
    """A lid whose seat between the walls has a rounded foot; the lid is bevelled there."""

    def recess(self, top):
        seat = super().recess(top).solid()
        return seat.fillet(ROUND, seat.edges().group_by(bd.Axis.Z)[0])

    def bevels(self):
        plate, reach = self.plate().solid(), POST_R + 2 * ROUND
        rim = plate - plate.chamfer(ROUND, None, plate.edges().group_by(bd.Axis.Z)[0])
        return [rim & span(x - reach, x + reach, y - reach, y + reach, self.bottom, self.top) for x, y in LID_SCREWS]


def motor_seat(tag, y):
    """Two saddles between long cheeks, and a stop behind the can between its solder tabs."""
    stop = replace(Stop.behind(MOTOR, RIB, MOTOR_GRIP - MOTOR.height / 2, 0.0), half=MOTOR.tab_gap / 2 - FIT)
    tail, face = MOTOR_X + MOTOR.tail, MOTOR_X + MOTOR.face
    mid = (tail + face) / 2
    ribs = ((tail - RIB, tail - RIB + SADDLE), (mid, mid + SADDLE))
    return MotorSeat(f"motor_{tag}", MOTOR, MOTOR_X, y, 0.0, ribs, RIB, FIT, stop=stop, slot_gap=SLOT_GAP, grip=MOTOR_GRIP,
                     walls=(tail - RIB, face))


CHASSIS = Chassis(
    Shell(PLAN, WALL, Z0, IN_Z, Z1, tuple(Post(x, y, POST_R, square=True) for x, y in LID_SCREWS), corner_r=ROUND, notch_r=ROUND, floor_r=ROUND),
    SunkLid(BAY, LID_Z, Z1, SLIDE),
    motors=tuple(motor_seat(tag, y) for tag, y in zip("fr", AXLES)),
    bays=(Rails("battery", BATTERY_BOX, RIB, FENCE_UP, 2 * FIT, share=(0.9, 0.5)), Rails("esc", ESC_BOX, RIB, FENCE_UP, 2 * FIT, lap="ring")),
    presses=(Press("battery", BATTERY_BOX, PRESS_T, PRESS_L["battery"], FIT), Press("esc", ESC_BOX, PRESS_T, PRESS_L["esc"], FIT)),
    clamp=Clamp(0, PRESS_T / 2, over=TONGUE_GAP),
    loose=(("switch", SWITCH_BOX.grown(FIT)),),
)


def bought():
    """Where the bought parts are, as `clamshell.records` asks for it."""
    def box(b, part_id, **how):
        return Box(part_id, *b.center[:2], **how)
    return SimpleNamespace(
        lid_screws=LID_SCREWS, front_screws=(), lid_z=LID_Z, z1=Z1, lid_t=LID_T, motors=[Motor(tag, y, IN_X, MOTOR_ID) for tag, y in zip("fr", AXLES)],
        battery=box(BATTERY_BOX, BATTERY_ID), esc=box(ESC_BOX, ESC_ID, standing=True), switch=box(SWITCH_BOX, SWITCH_ID, turned=True),
        switch_z=SWITCH_BOX.center[2], standing_z=lambda b: IN_Z + b.size[2] / 2)


def _switch_posts():
    """Two posts under the ends of the switch; the chassis cuts its room out of them, its tags hang free between them."""
    (x0, y0, z0), (x1, y1, _) = SWITCH_BOX.lo, SWITCH_BOX.hi
    g = FIT + RIB
    rear, front = y0 - FIT, y1 + FIT                      # the rear one runs into the screw post behind it
    return [span(x0 - g, x1 + g, a, b, IN_Z - FIT, LID_Z) for a, b in ((rear - RIB - ROUND, rear + RIB), (front - RIB, front + RIB))]


def _side_plate():
    plate = prism_x(PLATE_SIDE, PLATE_IN, PLATE_X)
    (y0, z0), (y1, z1) = BEVEL
    a, b, tip = bd.Vector(PLATE_X, y0, z0), bd.Vector(PLATE_X, y1, z1), bd.Vector(TIP_X, TIP_Y, PLATE_Z0)
    out = (b - a).cross(tip - a).normalized()
    size = 4 * TIP_Y
    return plate - bd.Plane(origin=a, z_dir=out if out.X > 0 else out * -1) * bd.Box(size, size, size, align=BASE)


def _front_wall():
    """Leaning wall between the side plates, its foot and a floor strip back to the tub."""
    (y0, z0), (y1, z1) = WALL_TOP, WALL_FOOT
    lean = (y1 - y0) / (z0 - z1)
    back = FRONT_T * (1 + lean ** 2) ** 0.5
    outline = [(y0 - back, z0), (y0, z0), (y1, z1), (y1, Z0), (y0 - back, Z0), (y0 - back, IN_Z), (y1 - FRONT_T, IN_Z), (y1 - FRONT_T, z1)]
    return prism_x(outline, -PLATE_IN, PLATE_IN)


def fork_x(i):
    return (i - (FORKS - 1) / 2) * PITCH


def _knuckles():
    """Cheeks beside every fork; the outer two reach the side plates."""
    y, z = HINGE
    ends = [fork_x(0) - PITCH / 2 - KNUCKLE_W / 2, *(fork_x(i) + PITCH / 2 - KNUCKLE_W / 2 for i in range(FORKS - 1))]
    out = []
    for i, x in enumerate([*ends, fork_x(FORKS - 1) + PITCH / 2 - KNUCKLE_W / 2]):
        x0, x1 = (-PLATE_IN if i == 0 else x), (PLATE_IN if i == FORKS else x + KNUCKLE_W)
        out.append(span(x0, x1, WALL_FOOT[0] - FRONT_T / 2, y, z - KNUCKLE_R, z + KNUCKLE_R) +
                   rod_x(KNUCKLE_R, x0, x1, y, z))
    return out


def _loaded(solid):
    """Square inside corners rounded round the lid screws and where the tub's sides run into the leaning wall."""
    seam = [(s * SIDE_X, WALL_TOP[0] - FRONT_T, Z1 - h) for s in (-1, 1) for h in range(int(LID_T + Z1))]
    return soften_near(solid, [*seam, *(p for x, y in LID_SCREWS for p in screw_line((x, y, Z1), (0, 0, -1)))])


def tub():
    x0, x1 = SIDE_X - WALL / 2, PLATE_IN + WALL / 2
    strut = span(x0, x1, STRUT_Y - STRUT_W / 2, STRUT_Y + STRUT_W / 2, PLATE_TOP - STRUT_H, PLATE_TOP)
    foot = span(x0, x1, STRUT_Y - FOOT_W / 2, STRUT_Y + FOOT_W / 2, Z0, Z0 + FOOT_H)
    pin = rod_x(PIN_D / 2 - PIN_PRESS, -PLATE_X - 1, PLATE_X + 1, *HINGE)
    bores = [insert_bore((x, y, LID_Z), (0, 0, -1)) for x, y in LID_SCREWS]
    return CHASSIS.tub([both(_side_plate()), _front_wall(), both(strut), both(foot), *_knuckles(), *_switch_posts()], [pin, *bores], finish=_loaded)


def lid():
    """The chassis' lid, joined to the tongues in the shaft slots."""
    half = MOTOR.collar_r + SLOT_GAP - FIT
    bridges = [both(span(IN_X - SLIDE - RIB, SIDE_X - FIT, y - half, y + half, LID_Z, Z1)) for y in AXLES]
    slot = bd.Pos(*SWITCH_AT, 0) * span(*SWITCH_SLOT[0], *SWITCH_SLOT[1], LID_Z - 1, Z1 + 1)
    return CHASSIS.lid(bridges, [slot, *CHASSIS.lid_plate.bevels(), *(rod_z(CLEAR_D / 2, LID_Z - 1, Z1 + 1, x, y) for x, y in LID_SCREWS)])


def fork(i):
    """Fork i in place, lying on the floor: barrel, straight underside to the lip, and the photo's top edge."""
    (y, z), x, tip = HINGE, fork_x(i) - FORK_W / 2, LONG_TIP if i in LONG else SHORT_TIP
    top = LONG_TOP if i in LONG else SHORT_TOP
    body = prism_x([(y, z + BARREL_R), *top, (tip, FORK_Z0 + LIP), (tip, FORK_Z0), (y, z - BARREL_R)], x, x + FORK_W)
    body += rod_x(BARREL_R, x, x + FORK_W, y, z)
    if i not in LONG:
        (y1, z1), (width, length, depth, mid) = top[0], RECESS
        slope = bd.Vector(0, y1 - y, z1 - z - BARREL_R).normalized()
        at = bd.Vector(fork_x(i), mid, z + BARREL_R + (mid - y) * slope.Z / slope.Y)
        up = bd.Vector(1, 0, 0).cross(slope)
        seat = bd.Plane(origin=at - up * depth, x_dir=(1, 0, 0), z_dir=up)
        body -= bd.extrude(seat * bd.RectangleRounded(width, length, ROUND), 2 * depth, dir=tuple(up))
    return body - rod_x(PIN_D / 2 + PIN_PLAY, x - 1, x + FORK_W + 1, y, z)


def hinge_pin():
    return rod_x(PIN_D / 2, -PLATE_X, PLATE_X, *HINGE)


def wheel():
    w = d_wheel(bought().motors[0], WHEEL_X, WHEEL_R, WHEEL_W, tread=TREAD)
    x = WHEEL_W / 2 - HOLLOW
    ring = rod_along((x, 0, 0), (1, 0, 0), RIM_R, HOLLOW + 1) - rod_along((x - 1, 0, 0), (1, 0, 0), HUB_R, HOLLOW + 3)
    return w - ring.fillet(ROUND, ring.edges().group_by(bd.Axis.X)[0])


PARTS = {"tub": tub, "lid": lid, "wheel": wheel, "hinge_pin": hinge_pin, **{f"fork_{i}": (lambda i=i: fork(i)) for i in range(FORKS)}}
