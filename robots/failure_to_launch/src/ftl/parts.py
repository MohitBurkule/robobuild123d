"""Failure to Launch parts, one function per made part (frames: see build_failure_to_launch.py)."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def about(at, half):
    """Box round a centre from its half sizes."""
    return bd.Pos(*at) * bd.Box(*(2 * h for h in half))


def soft(box, r=P.BLEND, axis=None):
    """Box with rounded edges (all, or those along one axis): a pocket cut with it has no sharp inside corner."""
    return box.solids()[0].fillet(r, box.edges().filter_by(axis) if axis else box.edges())


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[(round(v.volume, 2), v.bounding_box()) for v in s]}"
    return s[0]


def tangent_lug(r, base):
    """(y, z) outline points of a lug: hull of a circle round the origin and the `base` points below it."""
    ring = [P.polar(0, 0, r, a) for a in range(0, 360, 10)]
    return bd.make_hull(bd.Polyline(*ring, close=True).edges() + bd.Polyline(*base).edges())


# ------------------------------------------------------------------------------------------------ chassis
def prong():
    """Right wedge prong: straight taper from the root section to the tip section."""
    def section(y, x, z0, z1):
        pts = [(x[0], y, z0), (x[1], y, z0), (x[1], y, z1), (x[0], y, z1)]
        return bd.make_face(bd.Polyline(*pts, close=True))
    return bd.loft([section(P.PRONG_Y0, P.PRONG_ROOT_X, P.BELLY_Z, P.PRONG_ROOT_Z),
                    section(P.PRONG_Y1, P.PRONG_TIP_X, P.TIP_GAP, P.PRONG_TIP_Z)], ruled=True)


def knuckle(x):
    """Hinge lug on the rear wall: from the full wall thickness up and forward to the bolt."""
    y0, y1, z = P.POD_Y0 - P.HINGE_Y, P.WALL_Y1 - P.HINGE_Y, P.WALL_TOP - P.EPS - P.HINGE_Z
    face = bd.make_face(tangent_lug(P.LUG_R, [(y0, z), (y1, z)]))
    return bd.Pos(x - P.KNUCKLE_W / 2, P.HINGE_Y, P.HINGE_Z) * bd.extrude(bd.Plane.YZ * face, P.KNUCKLE_W)


def body():
    out = span(-P.POD_HW, P.POD_HW, P.POD_Y0, P.POD_Y1, P.BELLY_Z, P.POD_TOP)
    out += span(-P.POD_HW, P.POD_HW, P.POD_Y0, P.WALL_Y1, P.BELLY_Z, P.WALL_TOP)
    out += span(-P.POD_HW, P.POD_HW, P.POD_Y1 - P.EPS, P.PLATE_Y1, P.BELLY_Z, P.PLATE_TOP)
    out += span(-P.PLATE_HW, P.PLATE_HW, P.PLATE_Y0, P.PLATE_Y1, P.BELLY_Z, P.PLATE_TOP)
    out += span(-P.BAT_L / 2 - P.RIB, P.BAT_L / 2 + P.RIB, P.POD_Y0, P.BAT_Y1 + P.RIB, P.POD_TOP - P.EPS, P.BAT_ROOF)
    out += both(prong())
    for x in P.KNUCKLES:
        out += both(knuckle(x))
    return out


def hatch_plan(gap, z0, z1):
    """Outline of the belly hatch, grown by `gap`."""
    face = bd.RectangleRounded(2 * (P.HATCH_HX + gap), P.BAT_Y1 - P.BAT_Y0 + 2 * (P.HATCH_LIP + gap), P.BLEND)
    return bd.Pos(0, P.BAT_Y, z0) * bd.extrude(face, z1 - z0)


def hatch_screws(r, z0, z1):
    return both(rod_z(r, z0, z1, P.HATCH_SCREW_X, P.BAT_Y))


def battery_cut():
    """Bay for the pack standing on edge behind the motors, loaded from below; hole in its roof for the leads."""
    hx = P.BAT_L / 2 + P.FIT
    cut = soft(span(-hx, hx, P.BAT_Y0, P.BAT_Y1, 0, P.BAT_Z1), P.POCKET, bd.Axis.Z)
    cut += hatch_plan(P.FIT, 0, P.BAT_Z0)
    cut += hatch_screws(P.M2_TAP / 2, 0, P.BELLY_Z + P.HATCH_SCREW_L + P.RUN)
    lead = span(-P.LEAD_HX, P.LEAD_HX, P.BAT_Y0 + P.HATCH_T, P.BAT_Y1 - P.RIB, P.BAT_Z, P.BAT_ROOF + P.EPS)
    return cut + soft(lead, P.BLEND, bd.Axis.Z)


def hatch():
    """Belly hatch under the battery, two counterbored screws."""
    out = hatch_plan(0, P.BELLY_Z, P.BAT_Z0)
    out -= hatch_screws(P.M2_CLEAR / 2, 0, P.BAT_Z0 + P.EPS) + hatch_screws(P.M2_CBORE_R, 0, P.BELLY_Z + P.M2_CBORE)
    return one(out)


def esc_tray():
    """Shallow tray for the board on the left half of the pod top; both ends stay open for the wires."""
    x0, x1 = P.ESC_X - P.ESC_L / 2 - P.FIT, P.ESC_X + P.ESC_L / 2 + P.EPS
    y0, y1 = P.ESC_Y - P.ESC_W / 2 - P.FIT, P.ESC_Y + P.ESC_W / 2 + P.FIT
    z0, z1 = P.POD_TOP - P.EPS, P.ESC_Z
    ribs = span(P.ESC_X - P.ESC_L / 4, P.ESC_X + P.ESC_L / 4, y1, P.POD_Y1, z0, z1) + span(x0 - P.RIB, x0, P.ESC_Y - P.RIB, P.ESC_Y + P.RIB, z0, z1)
    return ribs, soft(span(x0, x1, y0, y1, P.ESC_TRAY, z1 + P.ESC_H), P.POCKET, bd.Axis.Z)


def motor_cut():
    """Right motor pocket, open at the pod side: the gearmotor slides in along X."""
    x0 = P.MOTOR_BACK - P.POCKET
    half = (0, P.MOTOR_W / 2 + P.FIT, P.MOTOR_H / 2 + P.FIT)
    box = span(x0, P.PLATE_HW + P.RUN, P.AXLE_Y - half[1], P.AXLE_Y + half[1], P.AXLE_Z - half[2], P.AXLE_Z + half[2])
    return soft(box, P.POCKET, bd.Axis.X)


def wire_well():
    """Shaft between the two motors, open to the pod top and forward into the bay."""
    hx = P.MOTOR_BACK
    y0, y1 = P.AXLE_Y - P.MOTOR_W / 2, P.AXLE_Y + P.MOTOR_W / 2
    cut = soft(span(-hx, hx, y0, y1, P.AXLE_Z - P.MOTOR_H / 2, P.POD_TOP + P.RUN * 9), P.BLEND, bd.Axis.Z)
    return cut + span(0, hx, y1 - P.EPS * 4, P.POD_Y1 + P.EPS, P.AXLE_Z, P.POD_TOP + P.EPS)


def servo_cut():
    """Case pocket through the plate to the deck, slots for both ears, room for the horn."""
    c, z1 = (P.SERVO_X, P.SERVO_Y), P.SERVO_Z + P.SERVO_W / 2 + P.POCKET
    case = span(c[0] - P.SERVO_H / 2 - P.FIT, c[0] + P.SERVO_H / 2 + P.POCKET, c[1] - P.SERVO_CASE / 2 - P.POCKET,
                c[1] + P.SERVO_CASE / 2 + P.POCKET, P.DECK_Z, z1)
    hx, hy = P.SERVO_EAR_T / 2 + P.FIT, P.SERVO_L / 2 + P.FIT
    ears = span(P.EAR_X - hx, P.EAR_X + hx, c[1] - hy, c[1] + hy, P.DECK_Z, P.POD_TOP + P.EPS)
    r = P.HORN_R + P.ROLL_R + P.RUN
    horn = span(P.HORN_X0 - P.RUN, P.HORN_X1 + P.FIT, P.SERVO_OUT_Y - P.HORN_HUB_R - P.RUN, P.SERVO_OUT_Y + r, P.DECK_Z, z1)
    return case + ears + horn


def lead_cut():
    """Way for the servo lead round the right front corner of its case, into the prong root."""
    x0, y1 = P.SERVO_X + P.SERVO_H / 2, P.SERVO_Y + P.SERVO_CASE / 2
    return soft(span(x0 - P.RIB, x0 + P.LEAD_W, y1 - 2 * P.LEAD_W, y1 + P.LEAD_W, P.PLATE_TOP + P.GAP, P.SERVO_Z + P.SERVO_W / 2 + P.RUN), P.BLEND, bd.Axis.Z)


def ear_post():
    """Post each side of the front ear, standing on the plate."""
    hx, y0 = P.SERVO_EAR_T / 2 + P.FIT, P.SERVO_Y + P.SERVO_CASE / 2 + P.POCKET
    block = span(P.EAR_X - hx - 2 * P.RIB, P.EAR_X + hx + 2 * P.RIB, y0, P.SERVO_Y + P.SERVO_L / 2 + 2 * P.RIB,
                 P.PLATE_TOP - P.EPS, P.SERVO_Z + P.SERVO_W / 4)
    return block


def switch_housing():
    return span(P.SW_X - P.SW_HX, P.SW_X + P.SW_HX, P.POD_Y1 - P.EPS, P.PRONG_Y0 + P.EPS, P.BELLY_Z, P.SW_TOP)


def switch_cut():
    """From below: room for flange and lever; above: pocket for the case, open at the top for the leads; finger notch."""
    mid = (P.SW_X, P.SW_Y)
    lx, ly = P.SW_W + 4 * P.POCKET, P.SW_L + 4 * P.POCKET
    cut = bd.Pos(*mid, 0) * bd.extrude(bd.RectangleRounded(lx, ly, P.BLEND), P.SW_SEAT)
    cx, cy = P.SW_W + 2 * P.POCKET, P.SW_BODY_L + 2 * P.POCKET
    cut += bd.Pos(*mid, 0) * bd.extrude(bd.RectangleRounded(cx, cy, P.BLEND), P.SW_TOP + P.EPS)
    nail = bd.Plane.YZ * bd.RectangleRounded(2 * P.NAIL_HY, 2 * (P.PLATE_TOP - P.BELLY_Z), P.BLEND)
    cut += bd.Pos(P.SW_X, P.SW_Y, P.PLATE_TOP - 2 * (P.PLATE_TOP - P.BELLY_Z) + P.EPS) * bd.extrude(nail, P.PLATE_HW - P.SW_X + P.EPS)
    for s in (1, -1):
        cut += rod_z(P.M2_TAP / 2, P.SW_SEAT - P.EPS, P.SW_TOP + P.EPS, P.SW_X, P.SW_Y + s * P.SW_HOLE)
    return cut


def chassis():
    """One yellow print: motor block, rear hinge wall, front plate, two wedge prongs."""
    ribs, tray = esc_tray()
    out = body() + ribs + ear_post() + switch_housing()
    out -= tray
    out -= battery_cut()
    out -= both(motor_cut())
    out -= wire_well()
    out -= servo_cut() + lead_cut()
    out -= switch_cut()
    out -= rod_x(P.BORE_R, -P.POD_HW, P.POD_HW, P.HINGE_Y, P.HINGE_Z)
    return one(out)


# ------------------------------------------------------------------------------------------------ flipper (hinge frame)
def cam_fin():
    """Fin under the stem whose flat lower face rides on the horn's roller."""
    ry, rz = P.polar(P.SERVO_OUT_Y, P.SERVO_Z, P.HORN_R, P.HORN_REST)
    a = math.radians(P.CAM_SLOPE)
    ry, rz = ry - math.sin(a) * (P.ROLL_R + P.CAM_GAP), rz + math.cos(a) * (P.ROLL_R + P.CAM_GAP)
    ends = [(ry + d * math.cos(a), rz + d * math.sin(a)) for d in (-P.CAM_BACK, P.CAM_FRONT)]
    low = [P.to_flipper(*e) for e in ends]
    top = P.STEM_LOW + P.EPS
    return profile([low[0], low[1], (low[1][0], top), (low[0][0], top)], P.HORN_X0 - P.FIT, P.HORN_X1 + P.FIT)


def flipper_body():
    top, low = P.FLIP_TOP, P.STEM_LOW
    plan = bd.make_face(bd.Polyline((-P.BAR_HW, P.BAR_U0), (P.BAR_HW, P.BAR_U0), (P.BAR_HW, P.BAR_U1), (P.STEM_ROOT_HW, P.BAR_U1),
                                    (P.STEM_TIP_HW, P.STEM_U1), (-P.STEM_TIP_HW, P.STEM_U1), (-P.STEM_ROOT_HW, P.BAR_U1),
                                    (-P.BAR_HW, P.BAR_U1), close=True))
    out = bd.Pos(0, 0, low) * bd.extrude(plan, P.FLIP_T)
    out += rod_x(P.BARREL_R, -P.BARREL_HW, P.BARREL_HW)
    out += span(-P.BARREL_HW, P.BARREL_HW, 0, P.BAR_U0 + P.EPS, 0, top)
    out += cam_fin()
    out -= both(rod_z(P.EYE_PEG_R, 0, top + P.EPS, P.EYE_X, P.EYE_U))
    return out - rod_x(P.BORE_R, -P.BARREL_HW - P.EPS, P.BARREL_HW + P.EPS)


def tip_zone(seam=0.0):
    return span(-P.BAR_HW, P.BAR_HW, P.TAPE_U - seam, P.STEM_U1 + P.EPS, -P.FLIP_TOP, 2 * P.FLIP_TOP)


def flipper():
    return one(flipper_body() - tip_zone())


def flip_tip():
    """Last part of the stem, wrapped in grey cloth tape on the real robot."""
    return one(flipper_body() & tip_zone(P.FIT))


def eye():
    """Clear-domed googly eye, its base on z = 0."""
    dome = bd.Pos(0, 0, 1) * (bd.Sphere(P.EYE_R) & bd.Pos(0, 0, P.EYE_R / 4) * bd.Box(4 * P.EYE_R, 4 * P.EYE_R, P.EYE_R / 2))
    return one(dome + rod_z(P.EYE_R, 0, 1, 0, 0) + rod_z(P.EYE_PEG_R + P.EYE_PEG_FIT, -P.FLIP_T, P.EPS, 0, 0))


def horn():
    """Servo horn with a round nose that slides on the cam fin (world frame, horn at rest)."""
    y, z = P.polar(P.SERVO_OUT_Y, P.SERVO_Z, P.HORN_R, P.HORN_REST)
    a = math.radians(P.HORN_REST)
    n = (-math.sin(a) * P.ROLL_R, math.cos(a) * P.ROLL_R)
    arm = profile([(P.SERVO_OUT_Y + n[0], P.SERVO_Z + n[1]), (y + n[0], z + n[1]), (y - n[0], z - n[1]),
                   (P.SERVO_OUT_Y - n[0], P.SERVO_Z - n[1])], P.HORN_X0, P.HORN_X1)
    return one(arm + rod_x(P.HORN_HUB_R, P.HORN_X0, P.HORN_X1, P.SERVO_OUT_Y, P.SERVO_Z) + rod_x(P.ROLL_R, P.HORN_X0, P.HORN_X1, y, z))


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub():
    """Printed wheel disc with three lightening holes and a D bore, pressed on the shaft."""
    half = P.WHEEL_W / 2
    out = rod_x(P.HUB_R, -half, half)
    for k in range(P.HOLES):
        y, z = P.polar(0, 0, P.HOLE_PCD_R, 90 + k * 360 / P.HOLES)
        out -= rod_x(P.HOLE_R, -half - P.EPS, half + P.EPS, y, z)
    r, x = P.SHAFT_R + P.BORE_FIT, half + P.EPS
    return one(out - (rod_x(r, -x, x) & span(-x, x, -r, r, -r, P.FLAT_Z + P.BORE_FIT)))


def tyre():
    """Black tyre with straight ribs across the tread."""
    r1, half = P.WHEEL_D / 2, P.WHEEL_W / 2
    band = rod_x(r1 - P.RIB_H, -half, half)
    width = math.pi * r1 / P.RIB_N
    rib = span(-half, half, -width / 2, width / 2, r1 - 2 * P.RIB_H, r1) & rod_x(r1, -half, half)
    for k in range(P.RIB_N):
        band += bd.Rot(360 * k / P.RIB_N, 0, 0) * rib
    return one(band - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def plug():
    """Red battery plug standing on the pod."""
    return one(bd.Box(*P.PLUG))


PARTS = {"chassis": chassis, "hatch": hatch, "flipper": flipper, "flip_tip": flip_tip, "eye": eye, "horn": horn, "hub": hub, "tyre": tyre, "plug": plug}
