"""The tipping plate, the servo horn under it and the wheels."""
import math

import build123d as bd

from smashie.shapes import box, mirror_x, rod_x

from . import params as P

SPOKES, SPOKE_W, WEB_T, HUB_BOSS_R = 5, 2.4, 1.2, 3.0


def plate():
    """Drawn lying flat with the hinge at the origin, then tipped up as in the photos."""
    w, top, back = P.PLATE_W2, P.BARREL_R, -P.PLATE_L + P.BARREL_R
    p = box(-w, w, back, 0, top - P.PLATE_T, top)
    p = p - box(-w + P.RIM, w - P.RIM, back + P.RIM, -P.BARREL_R - P.RIM, -P.PLATE_T, top - P.SKIN)
    p = p - box(-w - 1, w + 1, P.BAT_Y - P.BAT_W / 2 - P.HINGE_Y, P.BAT_Y + P.BAT_W / 2 + P.RIB - P.HINGE_Y, -P.PLATE_T, top - P.SKIN)   # room over the battery
    mid = w - P.BARREL_L                                             # the front edge runs on between the barrels, hollow behind
    p = p + (rod_x(P.BARREL_R, -mid, mid, 0, 0) & box(-mid, mid, -P.RIM, P.BARREL_R, top - P.PLATE_T, top))
    p = p - box(-mid + P.RIM, mid - P.RIM, -P.BARREL_R - 2 * P.RIM, top - P.RIM, -P.PLATE_T, top - P.SKIN)
    b = rod_x(P.BARREL_R, w - P.BARREL_L, w, 0, 0)
    p = p + b + mirror_x(b)
    p = p - rod_x(P.PIN_R + P.EASY, -w - 1, -w + P.PIN_IN, 0, 0) - rod_x(P.PIN_R + P.EASY, w - P.PIN_IN, w + 1, 0, 0)
    return bd.Pos(0, P.HINGE_Y, P.HINGE_Z) * bd.Rot(-P.ANGLE, 0, 0) * p


def hinge_right():
    """M2 screw from the outside of the cheek; its end is the axle of the plate."""
    tip = P.PLATE_W2 - P.PIN_IN + P.RUN / 2
    head = rod_x(P.PIN_HEAD_R, P.HALF_W, P.HALF_W + P.PIN_HEAD_T, P.HINGE_Y, P.HINGE_Z)
    return rod_x(P.PIN_R, tip, P.HALF_W + P.PIN_HEAD_T / 2, P.HINGE_Y, P.HINGE_Z) + head


def hinge_left():
    return mirror_x(hinge_right())


def horn():
    """Drawn with the plate at rest, the pose the servo leaves it in."""
    a = math.radians(180 - P.arm_angle(P.ANGLE_REST) + P.HORN_IDLE)
    ax = (P.HORN_X, P.SERVO_Z)
    tip = (ax[0] + P.HORN_L * math.cos(a), ax[1] + P.HORN_L * math.sin(a))
    arm = bd.make_hull((bd.Pos(*ax) * bd.Circle(P.HORN_R)).edges() + (bd.Pos(*tip) * bd.Circle(P.HORN_TIP_R)).edges())
    y = P.SERVO_FRONT
    return bd.extrude(bd.Plane(origin=(0, y + P.HORN_T, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * arm, P.HORN_T)


def _tube(r0, r1, x0, x1):
    return rod_x(r1, x0, x1, P.HOUSE_Y, P.AXLE_Z) - rod_x(r0, x0 - 1, x1 + 1, P.HOUSE_Y, P.AXLE_Z)


def hub_right():
    rim_r = P.WHEEL_R - P.TYRE_T
    h = _tube(rim_r - P.RIB, rim_r, P.WHEEL_X0, P.WHEEL_X1) + rod_x(HUB_BOSS_R, P.HUB_X0, P.WHEEL_X1, P.HOUSE_Y, P.AXLE_Z)
    spoke = box(P.WHEEL_X1 - WEB_T, P.WHEEL_X1, -SPOKE_W / 2, SPOKE_W / 2, 0, rim_r - P.RIB / 2)
    for i in range(SPOKES):
        h = h + bd.Pos(0, P.HOUSE_Y, P.AXLE_Z) * bd.Rot(360 / SPOKES * i, 0, 0) * spoke
    bore = rod_x(P.SHAFT_R, 0, P.HALF_W, P.HOUSE_Y, P.AXLE_Z)
    flat = box(0, P.WHEEL_X1, P.HOUSE_Y - P.SHAFT_R, P.HOUSE_Y + P.SHAFT_R, P.AXLE_Z + P.SHAFT_FLAT, P.AXLE_Z + P.WHEEL_R)
    return h - (bore - flat)


def tyre_right():
    return _tube(P.WHEEL_R - P.TYRE_T, P.WHEEL_R, P.WHEEL_X0, P.WHEEL_X1)


def hub_left():
    return mirror_x(hub_right())


def tyre_left():
    return mirror_x(tyre_right())


def foam_block():
    """Presses the receiver board on the floor, stands under the two gearmotors."""
    x, half = P.RX_L / 4, P.MOTOR_W / 3
    return box(-x, x, P.HOUSE_Y - half, P.HOUSE_Y + half, P.RX_Z + P.RX_H / 2, P.AXLE_Z - P.MOTOR_H / 2)
