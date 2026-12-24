"""Trapdoor parts, one function per made part."""
import math

import build123d as bd

from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Press, Shell, Side, Stop
from robot.cad.parts_lib import BlindBore, Tyre, both, hull_yz, one, plan_profile, rod_x, rod_z, side_profile, span
from robot.cad.rounding import along, at_mid, ease_many, soften, soften_chains
from robot.shapes import pair

from . import params as P

LID_INSERT = BlindBore(P.INSERT_R, P.LID_BORE, P.EPS)
TAPPED = BlindBore(P.TAP_R, P.SWITCH_SCREW_L, P.EPS)


def half_plan(pts, z0, z1):
    """Right-half (x, y) outline from rear to front, closed with its mirror image."""
    return plan_profile([*pts, *((-x, y) for x, y in reversed(pts))], z0, z1)


# ------------------------------------------------------------------------------------------------ chassis: robot.cad.chassis with this robot's ribs, towers and servo socket
def _mirrored(spans):
    """Right-hand (x0, x1, y0, y1) rectangles and their mirror images."""
    return [*spans, *((-x1, -x0, y0, y1) for x0, x1, y0, y1 in spans)]


def _outline():
    """Right half of the tub from the rear to the front, notched for the wheel; the guard outside the wheel is added."""
    cx, cy, hw, y = P.CHAMFER_X, P.CHAMFER_Y, P.BODY_HW, P.WELL_R
    return Plan(((hw - cx, P.REAR_Y, 0), (hw, P.REAR_Y + cy, 0), (hw, -y, 0), (P.WELL_X1, -y, 0), (P.WELL_X1, y, 0), (hw, y, 0), (hw, P.NOSE_Y, 0)))


def _lid_outline():
    """T-shaped: full width over the electronics, narrow between the wheels, open over the arm."""
    f, cx, cy = P.FIT, P.CHAMFER_X, P.CHAMFER_Y
    side, slot, well, front = P.WELL_X1 - f, P.BAY_HW + P.WALL + f, -P.WELL_R - f, P.LID_FRONT + P.WALL
    return Plan(((P.BODY_HW - cx, P.REAR_Y, 0), (P.BODY_HW, P.REAR_Y + cy, 0), (P.BODY_HW, well, 0), (side, well, 0), (side, front, 0),
                 (slot, front, 0), (slot, P.LID_BACK, 0)))


def _profile():
    """The tub from the side: up to the lid, then below the sloped plate."""
    top = P.LID_Z0
    slope = [(y, P.plate_under(y) - P.PLATE_GAP) for y in (P.NOSE_Y, P.BEND_Y + (P.PLATE_Z - P.PLATE_GAP - top) / P.TAN)]
    return Side(((P.REAR_Y, P.BELLY), (P.NOSE_Y, P.BELLY), *slope, (P.REAR_Y, top)), P.NOSE_Y, top)


def _walls():
    """Rectangles that stay solid between the rooms."""
    w, b, x0, x1, front = P.WALL, P.BOSS_R, P.BAY_HW, P.BAY_HW + P.WALL, P.NOSE_Y
    xb, yb = P.LID_SCREWS[1]
    rib = (P.BAY_HW + P.BODY_HW) / 2
    right = [(x0, x1, P.BAY_REAR, front), (rib, rib + P.RIB, P.LID_FRONT, front),        # bay wall; it and a rib back the plate up
             (x0, P.WELL_X1, P.LID_FRONT, P.LID_FRONT + w),
             (xb - b, xb + b, yb, P.LID_FRONT + P.EPS)]      # the last joins the front screw post to its wall
    return (*_mirrored(right), (-x1, x1, P.BAY_FRONT, P.BAY_FRONT + w), (x0, x1, P.SCREEN_Y, P.BAY_REAR + P.EPS))       # the last screens the pack from the bay


def _motor():
    """Two notched stands under the right gearmotor and a stop behind it that reaches back to the bay wall."""
    m, behind = P.MOT, P.MOT.tail - P.MOT.back + P.FIT
    stop = Stop(-1, P.STOP_HALF, P.LEAD_ROOM, P.LID_Z0 - P.AXLE_Z + m.height / 2, behind, P.STOP_OFF)
    stands = tuple((x, x + P.STAND_T) for x in (P.MOTOR_X - P.STAND_REAR, P.WELL_X0 - P.STAND_FRONT))
    return MotorSeat("motor", m, P.MOTOR_X, 0.0, P.AXLE_Z, stands, P.WALL, P.SNUG, P.MOTOR_SLIP, stop, P.SHAFT_ROOM,
                     grip=m.height / 2 + P.STAND_LIP, under=P.SNUG, way=0.0)


def _tray(name, body, up):
    """Stops round a box: one on each short side, off its middle to stay clear of the screw post, and two on each long one."""
    half, off = P.TRAY_RUN / 2, (body.size[0] / 2 + P.SNUG) / 2
    ends = [Stop(e, half, P.RIB, up, P.SNUG, P.TRAY_OFF) for e in (1, -1)]
    return Cradle(name, body, (), gap=P.SNUG, stops=(*ends, *(Stop(e, half, P.RIB, up, P.SNUG, x, axis=1) for e in (1, -1) for x in (off, -off))))


def _servo_boxes():
    """Case and rear ear; the front ear slides into its socket, which has a roof."""
    case, rear, _ = P.SERVO.at(P.SERVO_X, P.SERVO_Y, P.SERVO_Z).values()
    return ("servo", case), ("servo rear ear", rear)


CHASSIS = Chassis(
    Shell(_outline(), P.WALL, P.BELLY, P.DECK, P.LID_Z0, tuple(Post(s * x, y, P.BOSS_R, min_gap=P.POST_GAP) for x, y in P.LID_SCREWS for s in (1, -1)), _walls(),
          corner_r=P.ROOM_R, notch_r=0, side=_profile()),
    Lid(_lid_outline(), P.LID_Z0, P.LID_Z1),
    motors=(_motor(),),
    bays=(_tray("battery", P.BAT_BOX, P.BAT_UP), _tray("receiver", P.ESC_BOX, P.ESC_UP)),
    presses=(Press("battery", P.BAT_BOX, P.RIB, P.HOLD_L, P.FIT),),
    loose=_servo_boxes())


# ------------------------------------------------------------------------------------------------ tub
def wall(x0, x1, y0, y1, z1=P.LID_Z0):
    return span(x0, x1, y0, y1, P.DECK - P.EPS, z1)


def tower(rear):
    """Ear on the right side wall of the centre bay that carries the hinge pin; its foot reaches back to y = `rear`."""
    y, z, x0, x1 = P.HINGE_Y, P.HINGE_Z, P.BAY_HW, P.BAY_HW + P.WALL
    top, tip, foot = P.LID_Z0, P.EPS, P.TOWER_FOOT - P.BLEND
    ear = hull_yz([(y, z, P.KNUCKLE_R), (max(y - foot, rear + tip), top - tip, tip), (y + foot, top - tip, tip)], x0, x1)
    strip = span(x0, x1, rear, y + P.TOWER_FOOT, top - P.OVER, top)
    return soften(one(ear + strip), P.BLEND, along("X"), upright=None)


def servo_mount():
    """Socket for the front ear with a ledge over it, and a rest under the case."""
    half, top = P.SERVO_EAR_T / 2 + P.SNUG, P.SERVO_TOP + P.EPS
    e0, e1 = P.EAR_X - half, P.EAR_X + half
    case = P.SERVO_Y + P.SERVO_CASE / 2 + P.SNUG
    block = wall(e0 - P.WALL, e1 + P.WALL, case, P.BAY_FRONT + P.EPS, top + P.WALL)
    block -= span(e0, e1, case - P.OVER, P.SERVO_FRONT + P.SERVO_LIFT, 0, top)
    r0, r1 = (P.SERVO_X + x for x in P.REST)
    return block + wall(r0, r1, P.SERVO_Y - P.FOOT_W / 2, P.SERVO_Y + P.FOOT_W / 2, P.SERVO_Z - P.SERVO_W / 2 - P.TOUCH)


def foam_bars(box):
    """Two bars across under a box; the foam that it lies on is stuck to them."""
    (x, y, _), (lx, ly, _) = box.center, box.size
    dx, hy, half = (lx / 2 + P.SNUG) / 2, (ly / 2 + P.SNUG) / 2, P.FOOT_W / 2
    return [wall(cx - half, cx + half, y - hy, y + hy, box.lo[2] - P.TOUCH) for cx in (x - dx, x + dx)]


def toe():
    """Solid toe under the plate's lip, its back square to the slope."""
    y, hw = P.NOSE_Y - P.TOE_L, P.BODY_HW
    z, far = P.plate_under(y), P.FAR
    return CHASSIS.shell.within(side_profile([(y - P.TAN * z, 0), (y + P.TAN * far, z + far), (far, 0)], -hw, hw))


def guard():
    """Outer side of the right wheel well."""
    y = P.WELL_R + P.EPS
    return span(P.GUARD_X0, P.BODY_HW, -y, y, P.BELLY, P.LID_Z0)


def finish_tub(body):
    """Rounds the inside corners, then stands the hinge towers on the walls."""
    inside = at_mid(lambda p: p.Z > P.BELLY + P.FIT)
    body = ease_many(soften_chains(one(body), P.BLEND, inside), (P.BLEND_MIN,), inside)
    return body + tower(P.SCREEN_Y) + bd.mirror(tower(P.BAY_REAR), bd.Plane.YZ)


def tub():
    adds = [*pair(guard()), servo_mount(), *foam_bars(P.BAT_BOX), *foam_bars(P.ESC_BOX), toe()]
    bores = [s for x, y in P.LID_SCREWS for s in pair(LID_INSERT.at((x, y, P.LID_Z0), (0, 0, -1)))]
    pin = rod_x(P.PIN_R - 0.03, -P.FAR, P.FAR, P.HINGE_Y, P.HINGE_Z)
    return CHASSIS.tub(adds, [*bores, pin], finish=finish_tub)


# ------------------------------------------------------------------------------------------------ lid
def servo_finger():
    """Finger behind the servo that stops it sliding back, a lap over its rear ear and a cheek beside it."""
    back, low = P.LID_BACK, P.LID_Z0 + P.EPS
    x0 = P.EAR_X + P.SERVO_EAR_T / 2 + P.SNUG
    fx0, fx1 = P.SERVO_X - P.FINGER_HW, x0 + P.WALL
    foot, y0, y1 = P.SERVO_TOP + P.SNUG + P.TOUCH, back - P.FINGER_T, P.SERVO_BACK + P.FINGER_LAP
    return [span(fx0, fx1, y0, back, P.SERVO_Z, low), span(fx0, fx1, y0, y1, foot, foot + 2), span(x0, fx1, y0, y1, P.SERVO_Z, foot + 2)]


def lid():
    x, y = P.SWITCH_X, P.SWITCH_Y
    holes = [(x + s * P.SW_HOLE, y) for s in (1, -1)]
    bosses = [rod_z(P.TAP_R + P.WALL, P.LID_Z1 - P.SWITCH_SCREW_L - P.WALL, P.LID_Z0 + P.EPS, *at) for at in holes]
    bx, by = (v / 2 + P.WINDOW for v in P.SW_BODY)
    window = span(x - bx, x + bx, y - by, y + by, 0, P.FAR)
    cuts = [bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND), *(TAPPED.at((*at, P.LID_Z1), (0, 0, -1)) for at in holes)]
    cuts += [s for at in P.LID_SCREWS for s in pair(rod_z(P.M2_CLEAR / 2, 0, P.FAR, *at))]
    return CHASSIS.lid([*servo_finger(), *bosses], cuts,
                       finish=lambda body: soften(one(body), P.BLEND, at_mid(lambda p: p.Z < P.LID_Z1 - P.FIT), passes=2))


# ------------------------------------------------------------------------------------------------ arm
def plate():
    """One bent sheet: beam to the hinge, neck over the lid, full-width front down to the floor."""
    t = P.PLATE_T
    a = math.radians(P.PLATE_SLOPE)
    r, run = P.BEND_R, P.BEND_R * math.tan(a / 2)
    n, d = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))      # outward normal and direction of the slope
    cy, cz = P.BEND_Y - run, P.PLATE_Z - r                              # centre of the bend

    def arc(rad):
        return bd.ThreePointArc((cy, cz + rad), (cy + rad * math.sin(a / 2), cz + rad * math.cos(a / 2)), (cy + rad * n[0], cz + rad * n[1]))
    inner, outer = arc(r), arc(r + t)
    lip = (P.LIP_Y, P.LIP_Z)
    end = (lip[0] + t * n[0], lip[1] + t * n[1])
    face = bd.make_face([bd.Line((P.PLATE_REAR, P.PLATE_Z), inner @ 0), inner, bd.Line(inner @ 1, lip), bd.Line(lip, end), bd.Line(end, outer @ 1), outer,
                         bd.Line(outer @ 0, (P.PLATE_REAR, P.PLATE_Z + t)), bd.Line((P.PLATE_REAR, P.PLATE_Z + t), (P.PLATE_REAR, P.PLATE_Z))])
    sheet = bd.extrude(bd.Plane.YZ * face, P.PLATE_HW, both=True)
    # outline, cut square to each flat
    y1, join = P.LID_FRONT - 2, P.BEND_Y + P.JOIN
    flat = half_plan([(P.BEAM_HW, P.PLATE_REAR - 1), (P.BEAM_HW, P.NECK_Y), (P.NECK_HW, P.NECK_Y + P.NECK_HW - P.BEAM_HW), (P.NECK_HW, y1)], 0, P.FAR)
    frame = bd.Plane(origin=(0, P.BEND_Y, P.PLATE_Z), x_dir=(1, 0, 0), z_dir=(0, n[0], n[1]))
    length, wide = math.hypot(P.LIP_Y - P.BEND_Y, P.PLATE_Z - P.LIP_Z), (P.WIDE_Y - P.BEND_Y) / math.cos(a)
    front = bd.Rectangle(2 * P.PLATE_HW, length - wide, align=(bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((0, wide)))
    front += bd.Rectangle(2 * P.NECK_HW, wide + 1).moved(bd.Location((0, wide / 2 + 0.5)))
    corner = [v for v in front.vertices() if abs(v.X) > P.NECK_HW + 1]
    front = bd.fillet(corner, P.PLATE_CORNER)
    root = [v for v in front.vertices() if abs(abs(v.X) - P.NECK_HW) < P.TOUCH and v.Y > wide / 2]
    front = bd.fillet(root, P.PLATE_RELIEF)
    sloped = frame * bd.extrude(front, P.FAR / 2, both=True) & span(-P.FAR, P.FAR, join, P.FAR, -P.FAR, P.FAR)
    middle = span(-P.NECK_HW, P.NECK_HW, y1 - P.TOUCH, join, 0, P.FAR)
    sheet = one((sheet & (flat + middle + sloped)).clean())
    for x, y in P.ARM_SCREWS:
        sheet -= both(rod_z(P.M2_CLEAR / 2, 0, P.FAR, x, y))
    return one(sheet)


def leg(top, hw):
    """The slotted plate beside the horn: slot open at the rear, so the arm slides forward off the drive pin."""
    y, z, w, sr, zs = P.HINGE_Y, P.HINGE_Z, P.LEG_WALL, P.SLOT_R, P.SLOT_Z
    s0, s1 = P.SLOT_Y
    low, front, toe, heel = zs - sr - w, s1 + sr + w, P.LEG_TOE, s0 - P.LEG_TOE
    body = side_profile([(heel, low + P.EPS), (s0, low), (front - toe, low), (front, low + toe), (front, top), (y, top), (y, z), (heel, zs + sr + 2 * w)], P.LEG_X0, hw)
    over, ceiling = zs + sr + P.WEB, top - P.FLANGE - 2 * w
    window = side_profile([(y + P.KNUCKLE_R + P.WIND_GAP, ceiling), (s1, ceiling), (s1, over), (s0 + P.LEG_HEEL, over)], P.LEG_X0 - P.OVER, hw + P.OVER)
    slot = rod_x(sr, P.LEG_X0 - P.OVER, hw + P.OVER, s1, zs) + span(P.LEG_X0 - P.OVER, hw + P.OVER, s0 - P.LEG_HEEL, s1, zs - sr, zs + sr)
    return one(body - bd.fillet(window.edges().filter_by(bd.Axis.X), P.BLEND) - slot)


def block():
    """Printed block under the plate: hinge barrel, screw flange and the slotted leg that the servo drives."""
    top, hw = P.PLATE_Z - P.TOUCH, P.LEG_X1
    y, z, r = P.HINGE_Y, P.HINGE_Z, P.KNUCKLE_R
    y1 = P.ARM_SCREWS[-1][1] + P.BOSS_R + 2 * P.BLEND
    body = rod_x(r, -hw, hw, y, z) + span(-hw, hw, y - r, y + r, z, top) + span(-hw, hw, y, y1, top - P.FLANGE, top)
    (_, ya), (xb, yb) = P.ARM_SCREWS
    body += span(-hw, hw, y, ya + P.BOSS_R, top - P.FLANGE_T, top) + both(rod_z(P.BOSS_R, top - P.FLANGE_T, top, xb, yb))
    body += leg(top, hw)
    far, bend = P.FAR, P.BEND_Y - P.BEND_R
    body &= side_profile([(-far, -far), (-far, top), (bend, top), (P.BEND_Y, top - P.FIT), (far, P.plate_under(far) - P.FIT), (far, -far)], -far, far)
    body = ease_many(soften(one(body), P.BLEND, at_mid(lambda p: p.Z > P.SLOT_Z + P.LEG_HEEL), passes=2), (P.BLEND, P.BLEND_MIN))
    body -= rod_x(P.PIN_R + P.RUN_FIT, -far, far, y, z)
    for sx, sy in P.ARM_SCREWS:
        body -= both(rod_z(P.INSERT_R, top - P.FLANGE_T - P.OVER, far, sx, sy))        # the inserts bear on the plate
    return one(body)


def horn():
    """Horn milled in one piece with its drive pin; the servo's own splined hub is riveted in it."""
    py, pz = P.drive_pin(P.HORN_REST)
    body = hull_yz([(P.SERVO_OUT_Y, P.SERVO_Z, P.HORN_HUB_R), (py, pz, P.HORN_END_R)], P.HORN_X0, P.HORN_X1)
    return one(body + rod_x(P.DRIVE_PIN_R, P.HORN_X0, P.LEG_X1, py, pz))


def hinge_pin():
    x = P.BAY_HW + P.WALL
    return rod_x(P.PIN_R, -x, x, P.HINGE_Y, P.HINGE_Z)


# ------------------------------------------------------------------------------------------------ wheels, axle frame, right side
def hub():
    """Rim, web with windows and a boss with a D bore; shaft from -X."""
    half = P.WHEEL_W / 2
    web = -half + P.HUB_WEB
    body = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.HUB_RIM, web, half + 1) + rod_x(P.HUB_BOSS_R, -half, half)
    mid = (P.HUB_R - P.HUB_RIM + P.HUB_BOSS_R) / 2
    hole = (P.HUB_R - P.HUB_RIM - P.HUB_BOSS_R) / 2 - P.HUB_SPOKE
    body = soften(one(body), P.HUB_BLEND)
    for k in range(P.HUB_WINDOWS):
        body -= bd.Rot(360 * k / P.HUB_WINDOWS, 0, 0) * rod_x(hole, -half - 1, web + 1, mid, 0)
    bore = rod_x(P.MOT.shaft_r + P.BORE_FIT, -half - 1, half + 1) & span(-P.FAR, P.FAR, -P.FAR, P.FAR, -P.FAR, P.MOT.flat)
    return one(body - bore)


def tyre():
    return Tyre(P.WHEEL_D / 2, P.WHEEL_W, P.HUB_R, rib_h=P.RIB_H, ribs=P.RIB_N).build()


PARTS = {f.__name__: f for f in (tub, lid, plate, block, horn, hinge_pin, hub, tyre)}
PARTS["hub_r"] = hub
PARTS["hub_l"] = lambda: one(bd.mirror(hub(), bd.Plane.YZ))
