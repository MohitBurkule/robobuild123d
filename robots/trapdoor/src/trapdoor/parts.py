"""Trapdoor parts, one function per made part."""
import math

import build123d as bd

from robot.cad.parts_lib import BlindBore, Tyre, both, hull_yz, one, plan_profile, rod_x, rod_z, side_profile, span
from robot.cad.rounding import along, at_mid, ease_many, soften, soften_chains

from . import params as P

LID_INSERT = BlindBore(P.INSERT_R, P.LID_BORE, P.EPS)
TAPPED = BlindBore(P.TAP_R, P.SWITCH_SCREW_L, P.EPS)


def half_plan(pts, z0, z1):
    """Right-half (x, y) outline from rear to front, closed with its mirror image."""
    return plan_profile([*pts, *((-x, y) for x, y in reversed(pts))], z0, z1)


# ------------------------------------------------------------------------------------------------ tub
def outline(inset=0.0):
    cx, cy = P.CHAMFER
    k = inset * P.CORNER_INSET
    x, r = P.BODY_HW - inset, P.REAR_Y + inset
    return [(P.BODY_HW - cx - k, r), (x, P.REAR_Y + cy + k), (x, P.NOSE_Y - inset)]


def roof():
    """What the tub may fill: up to the lid, then below the sloped plate."""
    y1, top = P.NOSE_Y + P.OVER, P.LID_Z0
    slope = [(y, P.plate_under(y) - P.PLATE_GAP) for y in (P.BEND_Y + (P.PLATE_Z - P.PLATE_GAP - top) / P.TAN, y1)]
    return side_profile([(P.REAR_Y - P.OVER, P.BELLY), (P.REAR_Y - P.OVER, top), *slope, (y1, P.BELLY)], -P.FAR, P.FAR)


def wall(x0, x1, y0, y1, z1=P.LID_Z0):
    return span(x0, x1, y0, y1, 0, z1)


def tower(rear):
    """Ear on the right side wall of the centre bay that carries the hinge pin; its foot reaches back to y = `rear`."""
    y, z, x0, x1 = P.HINGE_Y, P.HINGE_Z, P.BAY_HW, P.BAY_HW + P.WALL
    top, tip, foot = P.LID_Z0, P.EPS, P.TOWER_FOOT - P.BLEND
    ear = hull_yz([(y, z, P.KNUCKLE_R), (max(y - foot, rear + tip), top - tip, tip), (y + foot, top - tip, tip)], x0, x1)
    strip = span(x0, x1, rear, y + P.TOWER_FOOT, top - P.OVER, top)
    return soften(one(ear + strip), P.BLEND, along("X"), upright=None)


def cradle():
    """Two notched stands under the right gearmotor and a stop behind it."""
    hw, z = P.MOTOR_W / 2 + P.SNUG, P.AXLE_Z - P.MOTOR_H / 2 - P.SNUG
    x = P.MOTOR_X - P.MOTOR_BACK - P.FIT
    out = wall(P.BAY_HW + P.EPS, x, *P.STOP_Y)
    for x in (P.MOTOR_X - P.STAND_REAR, P.WELL_X0 - P.STAND_FRONT):
        out += wall(x, x + P.STAND_T, -hw - P.WALL, hw + P.WALL, P.AXLE_Z + P.STAND_LIP)
    return out - span(P.MOTOR_X - P.MOTOR_BACK, P.WELL_X0, -hw, hw, z, P.FAR)


def servo_mount():
    """Socket for the front ear with a ledge over it, and a rest under the case."""
    half, top = P.SERVO_EAR_T / 2 + P.SNUG, P.SERVO_TOP + P.EPS
    e0, e1 = P.EAR_X - half, P.EAR_X + half
    case = P.SERVO_Y + P.SERVO_CASE / 2 + P.SNUG
    block = wall(e0 - P.WALL, e1 + P.WALL, case, P.BAY_FRONT + P.EPS, top + P.WALL)
    block -= span(e0, e1, case - P.OVER, P.SERVO_FRONT + P.SERVO_LIFT, 0, top)
    r0, r1 = (P.SERVO_X + x for x in P.REST)
    return block + wall(r0, r1, P.SERVO_Y - P.FOOT_W / 2, P.SERVO_Y + P.FOOT_W / 2, P.SERVO_Z - P.SERVO_W / 2 - P.TOUCH)


def tray(x, y, lx, ly, box_z0, z1):
    """Stops round a box, one on every side near its corners and ends, and two bars under it for the foam."""
    hx, hy, t, half, far = lx / 2 + P.SNUG, ly / 2 + P.SNUG, P.RIB, P.TRAY_RUN / 2, P.FAR
    ring = span(x - hx - t, x + hx + t, y - hy - t, y + hy + t, 0, z1) - span(x - hx, x + hx, y - hy, y + hy, 0, far)
    keep = span(x - far, x + far, y - half, y + half, 0, z1)
    bars = None
    for cx in (x - hx / 2, x + hx / 2):
        keep += span(cx - half, cx + half, y - far, y + far, 0, z1)
        bar = span(cx - P.FOOT_W / 2, cx + P.FOOT_W / 2, y - hy / 2, y + hy / 2, 0, box_z0 - P.TOUCH)
        bars = bar if bars is None else bars + bar
    return (ring & keep) + bars


def nose_ribs():
    """Ribs under the plate: they back it up when it is hit from the front or from above."""
    x, y0 = P.BAY_HW, P.LID_FRONT + P.EPS
    out = wall(x, x + P.WALL, y0, P.NOSE_Y - P.EPS)
    x = (P.BAY_HW + P.BODY_HW) / 2
    return out + wall(x, x + P.RIB, y0, P.NOSE_Y - P.EPS)


def tub():
    body = half_plan(outline(), 0, P.LID_Z0) - half_plan(outline(P.WALL), P.DECK, P.FAR)
    hw, w = P.BODY_HW - P.EPS, P.WALL
    y0, y1 = P.WELL_R, P.WELL_R + w
    right = wall(P.BAY_HW, P.BAY_HW + w, P.BAY_REAR, P.BAY_FRONT + w) + cradle() + nose_ribs()
    right += wall(P.WELL_X0, P.WELL_X1, -y1, y1) + wall(P.WELL_X0, hw, y0, y1) + wall(P.WELL_X0, hw, -y1, -y0)     # wheel well
    right += wall(P.BAY_HW, P.WELL_X1, P.LID_FRONT, P.LID_FRONT + w)
    right += span(0, P.BAY_HW + w, P.BAY_FRONT, P.BAY_FRONT + w, 0, P.LID_Z0)
    (xa, ya), (xb, yb) = P.LID_SCREWS
    b = P.BOSS_R
    right += rod_z(b, 0, P.LID_Z0, xa, ya) + wall(xa, hw, ya - b + P.EPS, ya) + wall(xa - b, hw, ya, -y0 - P.EPS)
    right += rod_z(b, 0, P.LID_Z0, xb, yb) + wall(xb - b, xb + b, yb, P.LID_FRONT + P.EPS)
    body += both(right) + servo_mount()
    body += tray(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, P.BAT_Z - P.BAT_H / 2, P.BAT_Z)
    body += tray(P.ESC_X, P.ESC_Y, P.ESC_L, P.ESC_W, P.ESC_Z - P.ESC_H / 2, P.ESC_Z + P.OVER)
    body += wall(P.BAY_HW, P.BAY_HW + w, P.LID_BACK, P.BAY_REAR + P.EPS)                                            # screens the pack from the bay
    toe, front = P.NOSE_Y - P.TOE_L, P.NOSE_Y - P.EPS
    body += side_profile([(toe - P.TAN * P.plate_under(toe), 0), (toe + P.TAN * P.FAR, P.plate_under(toe) + P.FAR), (P.FAR, 0)], -hw, hw) & span(-hw, hw, 0, front, 0, P.FAR)     # solid toe, its back square to the slope
    body = body & half_plan(outline(), 0, P.LID_Z0) & roof()
    body -= both(span(P.WELL_X1, P.GUARD_X0, -P.WELL_R, P.WELL_R, -1, P.FAR))
    inside = at_mid(lambda p: p.Z > P.BELLY + P.FIT)
    body = soften_chains(one(body), P.BLEND, inside)
    body = ease_many(body, (P.BLEND_MIN,), inside)
    body = body + tower(P.LID_BACK) + bd.mirror(tower(P.BAY_REAR), bd.Plane.YZ)
    cut = rod_x(P.SHAFT_SLOT / 2, P.WELL_X0 - 1, P.WELL_X1 + 1, 0, P.AXLE_Z) + span(P.WELL_X0 - 1, P.WELL_X1 + 1, -P.SHAFT_SLOT / 2, P.SHAFT_SLOT / 2, P.AXLE_Z, P.FAR)
    for x, y in P.LID_SCREWS:
        cut += LID_INSERT.at((x, y, P.LID_Z0), (0, 0, -1))
    body -= both(cut)
    body -= rod_x(P.PIN_R - 0.03, -P.FAR, P.FAR, P.HINGE_Y, P.HINGE_Z)
    return one(body)


# ------------------------------------------------------------------------------------------------ lid
def lid():
    """T-shaped: full width over the electronics, narrow between the wheels, open over the arm."""
    f = P.FIT
    cx, cy = P.CHAMFER
    side = P.WELL_X1 - f
    pts = [(P.BODY_HW - cx, P.REAR_Y), (P.BODY_HW, P.REAR_Y + cy), (P.BODY_HW, -P.WELL_R - f), (side, -P.WELL_R - f), (side, P.LID_FRONT + P.WALL)]
    body = half_plan(pts, P.LID_Z0, P.LID_Z1)
    slot = P.BAY_HW + P.WALL + f
    back = P.LID_BACK
    body -= span(-slot, slot, back, P.FAR, 0, P.FAR)
    low = P.LID_Z0 + P.EPS
    # finger behind the servo: stops it sliding back and keeps its rear end down
    x0 = P.EAR_X + P.SERVO_EAR_T / 2 + P.SNUG
    fx0, fx1 = P.SERVO_X - P.FINGER_HW, x0 + P.WALL
    foot, y0 = P.SERVO_TOP + P.SNUG + P.TOUCH, back - P.FINGER_T
    body += span(fx0, fx1, y0, back, P.SERVO_Z, low) + span(fx0, fx1, y0, P.SERVO_BACK + P.FINGER_LAP, foot, foot + 2)
    body += span(x0, x0 + P.WALL, y0, P.SERVO_BACK + P.FINGER_LAP, P.SERVO_Z, foot + 2)           # cheek beside the rear ear
    # ribs that hold the pack in its tray
    for s in (P.HALF, -P.HALF):
        y = P.BAT_Y + s * P.BAT_W / 2
        body += span(P.BAT_X - P.HOLD_HW, P.BAT_X + P.HOLD_HW, y - P.RIB / 2, y + P.RIB / 2, P.BAT_Z + P.BAT_H / 2 + P.FIT, low)
    x, y = P.SWITCH_X, P.SWITCH_Y
    for s in (1, -1):
        body += rod_z(P.TAP_R + P.WALL, P.LID_Z1 - P.SWITCH_SCREW_L - P.WALL, low, x + s * P.SW_HOLE, y)
    body = soften(one(body), P.BLEND, at_mid(lambda p: p.Z < P.LID_Z1 - P.FIT), passes=2)
    bx, by = (v / 2 + P.WINDOW for v in P.SW_BODY)
    window = span(x - bx, x + bx, y - by, y + by, 0, P.FAR)
    body -= bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND)
    for s in (1, -1):
        body -= TAPPED.at((x + s * P.SW_HOLE, y, P.LID_Z1), (0, 0, -1))
    for sx, sy in P.LID_SCREWS:
        body -= both(rod_z(P.M2_CLEAR / 2, 0, P.FAR, sx, sy))
    return one(body)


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
    bore = rod_x(P.SHAFT["dia"] / 2 + P.BORE_FIT, -half - 1, half + 1) & span(-P.FAR, P.FAR, -P.FAR, P.FAR, -P.FAR, P.FLAT_Z)
    return one(body - bore)


def tyre():
    return Tyre(P.WHEEL_D / 2, P.WHEEL_W, P.HUB_R, rib_h=P.RIB_H, ribs=P.RIB_N).build()


PARTS = {f.__name__: f for f in (tub, lid, plate, block, horn, hinge_pin, hub, tyre)}
PARTS["hub_r"] = hub
PARTS["hub_l"] = lambda: one(bd.mirror(hub(), bd.Plane.YZ))
