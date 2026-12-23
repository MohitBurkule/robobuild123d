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
    """Right wedge prong: straight taper from root to tip; the belly is level along the plate, then drops to the floor."""
    def section(y, x, z1):
        pts = [(x[0], y, 0), (x[1], y, 0), (x[1], y, z1), (x[0], y, z1)]
        return bd.make_face(bd.Polyline(*pts, close=True))
    wedge = bd.loft([section(P.PRONG_Y0, P.PRONG_ROOT_X, P.PRONG_ROOT_Z), section(P.PRONG_Y1, P.PRONG_TIP_X, P.PRONG_TIP_Z)], ruled=True)
    under = [(P.PRONG_Y0, 0), (P.PRONG_Y1, 0), (P.PRONG_Y1, P.TIP_GAP), (P.PLATE_Y1, P.BELLY_Z), (P.PRONG_Y0, P.BELLY_Z)]
    return wedge - profile(under, 0, 2 * P.PLATE_HW)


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
    out = out.clean()
    corners = [(s * (P.BAT_L / 2 + P.RIB), P.WALL_Y1) for s in (1, -1)]
    seams = [e for e in out.edges().filter_by(bd.Axis.Z) if e.bounding_box().max.Z < P.BAT_ROOF + P.FIT
             and any(math.dist((e.center().X, e.center().Y), c) < P.FIT for c in corners)]
    out = out.solids()[0].fillet(P.BLEND, seams)
    y1 = P.BAT_Y1 + P.RIB
    steps = [e for e in along_x(out, P.POD_TOP) if min(abs(e.center().Y - y) for y in (P.WALL_Y1, y1)) < P.FIT]      # pod top to rear wall and bay
    steps += [e for e in out.edges().filter_by(bd.Axis.Y) if abs(e.center().Z - P.POD_TOP) < P.FIT and P.WALL_Y1 < e.center().Y < y1]
    steps += [e for e in along_x(out, P.PLATE_TOP) if abs(e.center().Y - P.POD_Y1) < P.FIT]            # plate to pod front
    steps += [e for e in out.edges().filter_by(bd.Axis.Z) if abs(e.center().Y - P.PLATE_Y0) < P.FIT and abs(abs(e.center().X) - P.POD_HW) < P.FIT]
    out = out.fillet(P.BLEND, steps)
    out += both(prong())
    for x in P.KNUCKLES:
        out += both(knuckle(x))
    out += cove(-P.PLATE_HW, P.PRONG_Y0, -1, -1, P.BELLY_Z, P.PLATE_TOP)
    return out


def hatch_box(gap, z0, z1, x_end):
    """Belly cover grown by `gap`: plate from side to side with an ear each side for the front screw, inside corners round."""
    y0, y1 = P.BAT_Y0 - P.HATCH_LIP - gap, P.HATCH_Y1 + gap
    ear = bd.Pos(0, P.EAR_Y1 + gap - P.EAR_HX) * bd.RectangleRounded(2 * (P.EAR_HX + gap), 2 * P.EAR_HX, 2 * P.BLEND)
    plan = bd.Pos(0, (y0 + y1) / 2) * bd.Rectangle(2 * x_end, y1 - y0)
    plan = (plan + [bd.Pos(s * P.EAR_AT) * ear for s in (1, -1)]).face()
    roots = [v for v in plan.vertices() if abs(v.Y - y1) < P.FIT / 2 and abs(v.X) < x_end - P.FIT]
    return bd.Pos(0, 0, z0) * bd.extrude(plan.fillet_2d(P.BLEND, roots), z1 - z0)


def top_rim(part, z, x_end):
    """Edges of the upper face, without the two ends at the pod sides."""
    return [e for e in part.edges() if abs(e.bounding_box().min.Z - z) < P.FIT / 2 and abs(e.center().X) < x_end - P.FIT]


def hatch_screws(r, z0, z1):
    out = bd.Part()
    for x, y in P.HATCH_SCREWS:
        out += rod_z(r, z0, z1, x, y)
    return both(out)


def along_x(part, z):
    """Edges parallel to X at height z."""
    return [e for e in part.edges().filter_by(bd.Axis.X) if abs(e.center().Z - z) < P.FIT / 2]


def battery_cut():
    """Bay for the pack standing on edge behind the motors, loaded from below; hole in its roof for the leads."""
    hx = P.BAT_L / 2 + P.BAT_ROOM
    cut = soft(span(-hx, hx, P.BAT_Y0, P.BAT_Y1, 0, P.BAT_Z1), P.BLEND, bd.Axis.Z)
    lead = span(-P.LEAD_HX, P.LEAD_HX, P.BAT_Y0 + P.HATCH_T, P.BAT_Y1 - P.RIB, P.BAT_Z, P.BAT_ROOF + P.EPS)
    return cut + soft(lead, P.BLEND, bd.Axis.Z)


def cover_cut():
    """Seat of the belly cover with a round inner edge, and its screw pilots."""
    x_end = P.POD_HW + P.RUN
    seat = hatch_box(P.FIT, -P.BELLY_Z, P.BAT_Z0, x_end).solids()[0]
    seat = seat.fillet(P.BLEND, top_rim(seat, P.BAT_Z0, x_end))
    return seat + hatch_screws(P.M2_TAP / 2, 0, P.BELLY_Z + P.HATCH_SCREW_L + P.RUN)


def hatch():
    """Belly cover: closes the battery bay and presses the gearmotors into their seats. Four countersunk screws."""
    plate = hatch_box(0, P.BELLY_Z, P.BAT_Z0, P.POD_HW).solids()[0]
    out = plate.chamfer(P.BLEND + P.FIT, None, top_rim(plate, P.BAT_Z0, P.POD_HW))
    pad = span(P.MOTOR_BACK + P.RIB, P.POD_HW, P.AXLE_Y - P.PAD_HY, P.AXLE_Y + P.PAD_HY, P.BAT_Z0 - P.EPS, P.AXLE_Z - P.MOTOR_H / 2 + P.SQUEEZE)
    out = (out + both(pad)).clean().solids()[0]
    feet = [e for e in out.edges() if abs(e.center().Z - P.BAT_Z0) < P.FIT / 2 and abs(e.center().Y - P.AXLE_Y) < P.PAD_HY + P.FIT
            and abs(e.center().X) < P.POD_HW - P.FIT]
    out = out.fillet(P.BLEND, feet)
    out -= hatch_screws(P.M2_CLEAR / 2, 0, P.BAT_Z0 + P.EPS)
    for x, y in P.HATCH_SCREWS:
        cone = bd.Pos(x, y, P.BELLY_Z + P.M2_CSK / 2) * bd.Cone(P.M2_CSK_R, P.M2_CSK_R - P.M2_CSK, P.M2_CSK)
        out -= both(cone)
    return one(out)


def esc_rail():
    """Rib at the outer end of the board on the left half of the pod top; the battery bay is behind it."""
    x0 = P.ESC_X - P.ESC_L / 2 - P.FIT
    return span(x0 - P.RIB, x0, P.ESC_Y - P.RIB, P.ESC_Y + P.RIB, P.POD_TOP - P.EPS, P.ESC_Z)


def motor_cut():
    """Tunnel across the pod for both gearmotors, open to the belly cover: they go in from below, shafts through the open sides."""
    hy = P.MOTOR_W / 2 + P.FIT
    box = span(-P.PLATE_HW - P.RUN, P.PLATE_HW + P.RUN, P.AXLE_Y - hy, P.AXLE_Y + hy, 0, P.AXLE_Z + P.MOTOR_H / 2)
    return box.solids()[0].fillet(P.POCKET, along_x(box, P.AXLE_Z + P.MOTOR_H / 2))


def wire_well():
    """Hole from the gap between the motors up to the pod top."""
    hx, hy = P.MOTOR_BACK, P.MOTOR_W / 2 - P.EPS
    return soft(span(-hx, hx, P.AXLE_Y - hy, P.AXLE_Y + hy, P.AXLE_Z, P.POD_TOP + P.RUN), P.BLEND, bd.Axis.Z)


def servo_cut():
    """Case pocket through the plate to the deck, slots for both ears, room for the horn."""
    c, z0, z1 = (P.SERVO_X, P.SERVO_Y), P.DECK_Z - P.BED, P.SERVO_Z + P.SERVO_W / 2 + P.POCKET

    def pocket(box, r):
        box = soft(box, r, bd.Axis.Z)
        return box.fillet(P.BLEND, box.edges().group_by(bd.Axis.Z)[0])
    dx, dy = P.SERVO_H / 2 + P.ROOM, P.SERVO_CASE / 2 + P.ROOM
    case = pocket(span(c[0] - dx, c[0] + dx, c[1] - dy, c[1] + dy, z0, z1), P.SLOT_R)
    hx, hy = P.SERVO_EAR_T / 2 + P.FIT, P.SERVO_L / 2 + P.SLOT_EASE
    ears = pocket(span(P.EAR_X - hx, P.EAR_X + hx, c[1] - hy, c[1] + hy, z0, P.POD_TOP + P.EPS), P.SLOT_R)
    r = P.HORN_R + P.ROLL_R + P.RUN
    horn = pocket(span(P.HORN_X0 - P.RUN, P.SERVO_X, P.SERVO_OUT_Y - P.HORN_HUB_R - P.RUN, P.SERVO_OUT_Y + r, z0, z1), P.SLOT_R)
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


def cove(x, y, sx, sy, z0, z1):
    """Fillet for the vertical inside corner at (x, y) whose open quarter lies towards (sx, sy)."""
    r = P.BLEND
    return span(x - sx * P.EPS, x + sx * r, y - sy * P.EPS, y + sy * r, z0, z1) - rod_z(r, z0 - P.EPS, z1 + P.EPS, x + sx * r, y + sy * r)


def switch_housing():
    """Block on the plate between pod, servo and right prong, stepped back beside the wheel; its outside steps are round."""
    x0, x1, x2, z = P.HOUSE_X, P.SW_X + P.SW_HX, P.PLATE_HW, (P.BELLY_Z, P.SW_TOP)
    out = span(x0, x1, P.POD_Y1, P.PRONG_Y0 + P.EPS, *z) + span(x0, x2, P.PLATE_Y0, P.PRONG_Y0 + P.EPS, *z)
    for x, y in ((P.POD_HW, P.POD_Y1), (x1, P.PLATE_Y0), (x2, P.PRONG_Y0)):
        out += cove(x, y, 1, -1, *z)
    r, y, top = P.BLEND, P.POD_Y1, P.SW_TOP                                       # round step from its roof up to the pod front
    out += span(P.EAR_X, x0 + P.EPS, y - P.EPS, y + 2 * r, *z)                    # wall behind the servo: its pocket cuts it to size
    return out + (span(P.EAR_X, P.POD_HW, y - P.EPS, y + r, top - P.EPS, top + r) - rod_x(r, P.EAR_X - P.EPS, P.POD_HW + P.EPS, y + r, top + r))


def switch_cut():
    """From below: room for flange and lever; above: pocket for the case, open at the top for the leads; finger notch."""
    mid = (P.SW_X, P.SW_Y)
    lx, ly = P.SW_W + 2 * P.BLEND, P.SW_L + 2 * P.BLEND
    room = bd.Pos(*mid, 0) * bd.extrude(bd.RectangleRounded(lx, ly, P.SLOT_R), P.SW_SEAT)
    cut = room.solids()[0].fillet(P.BLEND, room.edges().group_by(bd.Axis.Z)[-1])
    cx, cy = P.SW_W + 2 * P.POCKET, P.SW_BODY_L + 2 * P.POCKET
    cut += bd.Pos(*mid, 0) * bd.extrude(bd.RectangleRounded(cx, cy, P.BLEND), P.SW_TOP + P.EPS)
    nail = bd.Plane.YZ * bd.RectangleRounded(2 * P.NAIL_HY, 2 * (P.PLATE_TOP - P.BELLY_Z), P.BLEND)
    cut += bd.Pos(P.SW_X, P.SW_Y, P.PLATE_TOP - 2 * (P.PLATE_TOP - P.BELLY_Z) + P.EPS) * bd.extrude(nail, P.PLATE_HW - P.SW_X + P.EPS)
    for s in (1, -1):
        cut += rod_z(P.M2_TAP / 2, P.SW_SEAT - P.EPS, P.SW_TOP + P.EPS, P.SW_X, P.SW_Y + s * P.SW_HOLE)
    return cut


def chassis():
    """One yellow print: motor block, rear hinge wall, front plate, two wedge prongs."""
    out = body() + esc_rail() + ear_post() + switch_housing()
    out -= battery_cut() + cover_cut()
    out -= motor_cut()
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
    out += profile([(0, top), (0, -P.BARREL_R), (2 * P.BAR_U0, low), (2 * P.BAR_U0, top)], -P.BARREL_HW, P.BARREL_HW)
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
