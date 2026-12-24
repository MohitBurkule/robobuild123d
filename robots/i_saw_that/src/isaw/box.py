"""The blue printed box and its lid: robot.cad.chassis with this robot's servo posts, jaw bosses and lattice."""

from __future__ import annotations

import math


from robot.cad.bay import Box3
from robot.cad.chassis import Bracket, Chassis, Lid, MotorSeat, Plan, Post, Shell, Stop, Strap
from robot.cad.rounding import at_mid, soften
from robot.shapes import pair

from . import params as P
from .shapes import rod_x, slab_x, slab_z, slot_y, solid, span

SIDES = (-1, 1)


def _servo_posts():
    """Two posts behind the servo ears; the ear screws pull it back against them."""
    x1 = P.SERVO_X + P.SERVO_EAR_Z0
    x = (x1 - P.SERVO_POST_L, x1)
    top = P.PIVOT_Z + P.SERVO_HALF_T
    rear = (P.SERVO_Y - P.SERVO_EAR, P.SERVO_Y - P.SERVO_HALF_L - P.FIT)
    front = (P.SERVO_Y + P.SERVO_HALF_L + P.FIT, P.IN_FRONT)
    return span(x, rear, (P.Z_FLOOR, top)) + span(x, front, (P.Z_FLOOR, top))


def _boards():
    """Battery between the front wall and a fence, receiver and speed controller, each under a cable tie."""
    fence = Stop(-1, P.BATTERY_PACK.size[0] / 2, P.WALL, P.BATTERY_PACK.size[2] / 2, P.FIT, axis=1)
    rows = (("battery", P.BATTERY_BOX, (fence,)), ("receiver", P.RX_BOX, ()), ("speed controller", P.ESC_BOX, ()))
    return tuple(Strap(name, body, P.TIE_HALF, P.TIE_T, P.TIE_OUT, P.FIT, stops) for name, body, stops in rows)


SERVO = Box3(*(tuple(c + s * h for c, h in zip((P.SERVO_X, P.SERVO_Y, P.PIVOT_Z), (P.SERVO_HALF_H, P.SERVO_HALF_L, P.SERVO_HALF_T))) for s in SIDES))
OUTSIDE = Plan.rect(P.HALF_W, P.Y_REAR, 0)
CHASSIS = Chassis(
    # `soften` rounds the inside corners all together, so the plan leaves them square
    Shell(OUTSIDE, P.WALL, P.Z_BELLY, P.Z_FLOOR, P.Z_RIM, tuple(Post(x, y, P.BOSS_HALF, square=True) for x, y in P.LID_SCREWS[2:]),
          corner_r=0.0, notch_r=0.0),
    Lid(OUTSIDE, P.Z_RIM, P.Z_LID),
    motors=(MotorSeat("motor", P.MOT, P.MOTOR_X, P.AXLE_Y, P.WHEEL_R, P.MOTOR_RIBS, P.MOTOR_RIB_T, P.FIT, P.SEAT,
                      Stop.behind(P.MOT, P.MOTOR_TAIL_T, 0.0, P.FIT), P.SHAFT_GAP, way=0.0),),
    bays=_boards(),
    loose=(("servo", SERVO),),
    # column for a lid screw and the upper jaw screw; it leaves the floor free for the receiver
    brackets=(Bracket((P.CORNER_X, P.HALF_W, P.CORNER_Y, 0.0), P.CORNER_Z - P.CORNER_Y, "+y"),),
)


def _front_corners():
    """Right half: boss for the lower jaw screw, and the foot under the front corner."""
    jx, low = P.JAW_SCREWS[1][0], P.Z_FLOOR - P.EMBED
    boss = span((jx - P.BOSS_HALF, jx + P.BOSS_HALF), (P.LOW_BOSS_Y, -P.EMBED), (low, P.LOW_BOSS_Z))
    foot = [(0, P.FOOT_Z), (0, P.Z_FLOOR), (-P.FOOT_L, P.Z_FLOOR), (-P.FOOT_L, P.Z_BELLY), (-P.FOOT_FLAT, P.FOOT_Z)]
    return boss + slab_x(foot, P.HALF_W - P.FOOT_W, P.HALF_W)


def _pin_post():
    return span(P.PIN_POST_X, (P.PIVOT_Y - P.PIN_POST_HALF, P.PIVOT_Y + P.PIN_POST_HALF), (P.Z_FLOOR - P.EMBED, P.PIVOT_Z + P.PIN_POST_HALF))


def build_tub():
    inside = at_mid(lambda p: p.Z > P.Z_BELLY - P.EMBED and p.Y < -P.EMBED)
    arm_slot = slot_y(P.SLOT_X, (P.IN_FRONT - P.ROOT_R, P.OVER), P.SLOT_Z - P.OVER, P.FAR, P.ROOT_R)
    pin = rod_x(P.PIN_R, P.PIN_POST_X[0] - P.OVER, P.PIN_POST_X[1] + P.OVER, P.PIVOT_Y, P.PIVOT_Z)
    return solid(CHASSIS.tub([*pair(_front_corners()), _servo_posts(), _pin_post()], [arm_slot, pin],
                             finish=lambda body: soften(solid(body), P.ROOT_R, inside, refind=True, passes=3)))


def _window_rows():
    keep = [(x, y, P.TRI_KEEP) for x, y in P.LID_SCREWS]
    keep += [(P.SWITCH_AT[0], P.SWITCH_AT[1] + d, P.TRI_KEEP + P.OVER) for d in (-P.SWITCH_EAR, 0, P.SWITCH_EAR)]
    for y, up in P.TRI_ROWS:
        for x in P.TRI_X:
            if all(math.hypot(x - a, y - b) > r for a, b, r in keep):
                yield x, y, up


def _clip():
    return span(P.CLIP_X, P.CLIP_Y, (P.Z_RIM + P.EMBED, P.Z_LID + P.CLIP_H))


def _switch_posts():
    x, y, z = P.SWITCH_AT
    return [span((x - P.SWITCH_HALF_W, x + P.SWITCH_HALF_W), [y + s * v for v in P.SWITCH_POST], (P.Z_RIM, z + P.SWITCH_UNDER)) for s in SIDES]


def _motor_pads():
    top = P.WHEEL_R + P.MOT.height / 2
    return pair(span(P.MOTOR_PAD_X, P.MOTOR_PAD_Y, (top + P.TOUCH, P.Z_RIM + P.EMBED)))


def _openings():
    """Slot and window for the arm, the hole for the switch and its pins, and the lattice."""
    z, r = (0, P.Z_LID + P.EMBED), P.ROOT_R
    (sx0, sx1), (wx0, wx1), (wy0, wy1) = P.LID_SLOT_X, P.WINDOW_X, P.WINDOW_Y
    yield slab_z([(sx0, P.OVER), (sx0, wy1), (wx0, wy1), (wx0, wy0), (wx1, wy0), (wx1, wy1), (sx1, wy1), (sx1, P.OVER)], *z, r, only=(3, 4))
    (x, y, _), h, w = P.SWITCH_AT, P.SWITCH_HOLE_HALF, P.SWITCH_POST[0]
    yield slab_z([(x - h, y - w), (x + h, y - w), (x + h, y + w), (x - h, y + w)], 0, P.FAR, r)
    w, h = P.TRI_W / 2, P.TRI_H / 2
    for tx, ty, up in _window_rows():
        yield slab_z([(tx - w, ty - up * h), (tx + w, ty - up * h), (tx, ty + up * h)], *z, P.TRI_R)


def _off_clip(p):
    """The clip carries no load and its foot runs into the windows, so it stays square."""
    return not all(lo - P.EMBED < v < hi + P.EMBED for v, (lo, hi) in ((p.X, P.CLIP_X), (p.Y, P.CLIP_Y)))


def build_lid():
    hole = rod_x(P.CLIP_HOLE, *P.CLIP_X, sum(P.CLIP_Y) / 2, P.Z_LID + P.CLIP_H / 2)
    return solid(CHASSIS.lid([_clip(), *_switch_posts(), *_motor_pads()], [hole, *_openings()],
                             finish=lambda body: soften(solid(body), P.ROOT_R, at_mid(_off_clip), passes=3)))
