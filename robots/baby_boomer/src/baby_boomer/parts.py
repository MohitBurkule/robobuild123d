"""Baby Boomer parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from robot import shapes, xform
from robot.catalog import find

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def vertical(part, near, tol=0.3):
    """Vertical edges whose plan position is one of `near`."""
    return [e for e in part.edges().filter_by(bd.Axis.Z)
            if any(math.hypot(e.center().X - x, e.center().Y - y) < tol for x, y in near)]


def lid_screws():
    return [(s * P.SCREW_X, y) for s in (1, -1) for y in (P.SCREW_YF, P.SCREW_YR)]


def hinge_screws(front):
    return [(s * P.HINGE_SCREW_X, P.HINGE_SCREW_YF if front else P.HINGE_SCREW_YR) for s in (1, -1)]


def plan(z0, z1, inset=0.0):
    """Body outline with rounded corners."""
    w, l = 2 * (P.BODY_HW - inset), P.FRONT_Y - P.REAR_Y - 2 * inset
    return bd.Pos(0, (P.FRONT_Y + P.REAR_Y) / 2, z0) * bd.extrude(bd.RectangleRounded(w, l, P.CORNER_R - inset / 2), z1 - z0)


def placed(cid, at, rot):
    """A catalogue solid at a spec placement."""
    return shapes.place(shapes.to_solid(find(cid).shape), xform.pose(list(at), list(rot)))


# ------------------------------------------------------------------------------------------------ tub
def motor_cradles():
    """Ribs both sides of each right-hand motor and a post behind it."""
    out = None
    for y in (P.AXLE_F, P.AXLE_R):
        half = P.MOTOR_W / 2 + P.FIT
        for y0, y1 in ((y - half - P.RIB, y - half), (y + half, y + half + P.RIB)):
            if y0 > P.REAR_Y + P.WALL:
                rib = span(P.CRADLE_X0, P.INNER_HW + P.EPS, y0, y1, P.DECK_Z - P.EPS, P.CRADLE_TOP)
                out = rib if out is None else out + rib
        out += span(P.MOTOR_BACK - P.FIT - P.RIB, P.MOTOR_BACK - P.FIT, y - P.STOP_W / 2, y + P.STOP_W / 2,
                    P.DECK_Z - P.EPS, P.DECK_Z + P.STOP_H)
        # pads carry the motor clear of the floor
        out += span(P.CRADLE_X0, P.INNER_HW, y - half, y + half, P.DECK_Z - P.EPS, P.AXLE_Z - P.MOTOR_H / 2 - P.FIT / 2)
    return out


def screw_columns():
    """Lid screw columns against the right wall (front and rear)."""
    front = span(P.SCREW_X - P.BOSS_HX, P.INNER_HW + P.EPS, P.SCREW_YF - P.BOSS_HY, P.FRONT_Y - P.WALL + P.EPS,
                 P.DECK_Z - P.EPS, P.LID_Z0)
    rear = span(P.SCREW_X - P.BOSS_HX, P.INNER_HW + P.EPS, P.SCREW_YR - P.BOSS_HY, P.SCREW_YR + P.BOSS_HY,
                P.DECK_Z - P.EPS, P.LID_Z0)
    return front + rear


def servo_cradle():
    """Two posts, each with a slot that takes one servo ear from above."""
    x0, x1 = P.EAR_X - P.SERVO_EAR_T / 2 - P.EAR_POST_X, P.SERVO_FACE
    out = None
    for s in (1, -1):
        y_in, y_out = P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.FIT), P.SERVO_Y + s * (P.SERVO_L / 2 + P.FIT)
        y_wall = y_out + s * P.EAR_POST_Y / 2
        post = span(x0, x1, min(y_in, y_wall), max(y_in, y_wall), P.DECK_Z - P.EPS, P.SERVO_TOP)
        ear = span(P.EAR_X - P.SERVO_EAR_T / 2 - P.FIT, P.EAR_X + P.SERVO_EAR_T / 2 + P.FIT,
                   min(y_in - s * P.EPS, y_out), max(y_in - s * P.EPS, y_out), P.DECK_Z, P.SERVO_TOP + P.EPS)
        out = post - ear if out is None else out + (post - ear)
    return out


def battery_bay():
    """Horn guard and front stop; the rear lid column and the side wall close the other sides."""
    y0, y1 = P.BAT_Y - P.BAT_L / 2 - P.FIT, P.BAT_Y + P.BAT_L / 2 + P.FIT
    z0, z1 = P.DECK_Z - P.EPS, P.BAT_Z
    x_wall = P.BAT_X + P.BAT_W / 2 + P.FIT
    guard = span(P.GUARD_X, P.GUARD_X + P.GUARD_T, y0, y1 + P.RIB, z0, z1)
    front = span(P.GUARD_X, x_wall, y1, y1 + P.RIB, z0, z1)
    rear = span(P.GUARD_X, x_wall, y0 - P.RIB, y0, z0, z1)
    pads = [span(x_wall, P.INNER_HW + P.EPS, y - P.RIB, y + P.RIB, z0, z1) for y in (y0 + P.STOP_H, y1 - P.STOP_H)]
    return guard + front + rear + pads[0] + pads[1]


def esc_shelf():
    """Four corner posts carrying the ESC under the lid, each with a lip outside the board."""
    out = None
    for sy in (1, -1):
        for sx in (1, -1):
            x_e, y_e = P.ESC_X + sx * P.ESC_W / 2, P.ESC_Y + sy * (P.ESC_L / 2 + P.FIT)
            x_in = x_e - sx * 2 * P.SHELF_W
            post = span(min(x_in, x_e), max(x_in, x_e), min(y_e - sy * P.SHELF_W, y_e + sy * P.SHELF_W),
                        max(y_e - sy * P.SHELF_W, y_e + sy * P.SHELF_W), P.DECK_Z - P.EPS, P.ESC_Z)
            post -= span(min(x_in, x_e) - P.EPS, max(x_in, x_e) + P.EPS, P.ESC_Y - P.ESC_L / 2 - P.FIT,
                         P.ESC_Y + P.ESC_L / 2 + P.FIT, P.ESC_SHELF, P.ESC_Z + P.EPS)
            out = post if out is None else out + post
    # the front inner post also stops the board sliding toward the servo
    x_e, y_e = P.ESC_X + P.ESC_W / 2 + P.FIT, P.ESC_Y + P.ESC_L / 2
    return out + span(x_e, x_e + P.SHELF_W, y_e - P.SHELF_W, y_e + P.FIT + P.SHELF_W, P.DECK_Z - P.EPS, P.ESC_Z)


def side_housing():
    """Dark green switch housing between the right wheels, rooted in the tub wall: the switch goes in from below, lever recessed."""
    body = span(P.INNER_HW + P.EPS, P.SIDE_X1, P.SIDE_Y0, P.SIDE_Y1, P.SIDE_Z0, P.SIDE_TOP)
    outer = body.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.X)[-1]
    body = body.solids()[0].fillet(P.FILLET, outer)
    x0, x1 = P.SW_X - P.SW_W / 2 - P.FIT, P.SW_X + P.SW_W / 2 + P.FIT
    half_l, half_b = P.SW_L / 2 + P.FIT, P.SW_BODY_L / 2 + P.FIT
    body -= span(x0, x1, P.SW_Y - half_l, P.SW_Y + half_l, P.SIDE_Z0 - P.EPS, P.SW_SEAT)
    body -= span(x0, x1, P.SW_Y - half_b, P.SW_Y + half_b, P.SIDE_Z0, P.SW_Z + P.SW_PINS + P.GAP)
    body -= span(P.SW_X, P.SIDE_X1 + P.EPS, P.SW_Y - P.NAIL_HY, P.SW_Y + P.NAIL_HY, P.SIDE_Z0 - P.EPS, P.NAIL_Z)
    for s in (1, -1):
        body -= rod_z(P.INSERT_R, P.SW_SEAT - P.EPS, P.SW_SEAT + P.INSERT_L + P.RUN, P.SW_X, P.SW_Y + s * P.SW_HOLE)
    return one(body)


def tub_body():
    """Printed tub: floor, walls with U slots for the gearbox collars, cradles, lid screw columns, block tongues."""
    body = plan(P.BELLY_Z, P.LID_Z0) - plan(P.DECK_Z, P.LID_Z0 + P.EPS, P.WALL)
    body += both(motor_cradles())
    body += both(screw_columns())
    body += servo_cradle() + battery_bay() + esc_shelf()
    tongue = span(P.TONGUE_X0, P.TONGUE_X1, P.FRONT_Y - P.WALL, P.TONGUE_Y, P.BELLY_Z, P.BELLY_Z + P.TONGUE_T)
    tongue += span(P.TONGUE_X1 - P.EPS, P.FORK_X + P.FORK_T, P.FRONT_Y - P.WALL, P.FORK_TAIL[1],
                   P.BELLY_Z, P.BELLY_Z + P.TONGUE_T)
    for x in P.BLOCK_SCREWS:
        tongue -= rod_z(P.M2_CLEAR / 2, P.BELLY_Z - P.EPS, P.BELLY_Z + P.TONGUE_T + P.EPS, x, P.BLOCK_SCREW_Y)
    body += both(tongue)
    for y in (P.AXLE_F, P.AXLE_R):
        slot = span(P.INNER_HW - P.EPS, P.BODY_HW + P.EPS, y - P.SHAFT_SLOT / 2, y + P.SHAFT_SLOT / 2, P.AXLE_Z, P.LID_Z0 + P.EPS)
        slot += rod_x(P.SHAFT_SLOT / 2, P.INNER_HW - P.EPS, P.BODY_HW + P.EPS, y, P.AXLE_Z)
        body -= both(slot)
    for x, y in lid_screws():
        body -= rod_z(P.M3_TAP / 2, P.LID_Z0 - P.M3_LEN, P.LID_Z0 + P.EPS, x, y)
    half = P.MOTOR_W / 2 + P.FIT
    for y in (P.AXLE_F, P.AXLE_R):
        body -= both(span(P.MOTOR_BACK - P.FIT, P.INNER_HW, y - half, y + half, P.AXLE_Z - P.MOTOR_H / 2 - P.FIT / 2, P.LID_Z0 + P.EPS))
    body += side_housing()
    body -= span(P.INNER_HW - P.EPS, P.SW_X, P.SW_Y - P.WIRE_HY, P.SW_Y + P.WIRE_HY, P.WIRE_Z0, P.WIRE_Z1)
    return body


def side_zone(seam=0.0):
    return span(P.BODY_HW - seam, P.SIDE_X1 + P.EPS, P.SIDE_Y0 - P.EPS, P.SIDE_Y1 + P.EPS, 0, P.LID_Z0)


def tub():
    return one(tub_body() - side_zone())


def side_block():
    """Dark green switch housing, printed in one piece with the tub in a second colour."""
    return one(tub_body() & side_zone(P.SEAM))


# ------------------------------------------------------------------------------------------------ lid
def lid():
    """U-shaped top plate: slot for the flap, hinge insert seats, hold-down pads for battery and servo."""
    body = plan(P.LID_Z0, P.TOP_Z)
    seat_y0, seat_y1 = P.HINGE_SCREW_YR - P.INSERT_R - P.BOSS_WALL, P.SLOT_Y0
    seat_x = P.HINGE_SCREW_X + P.INSERT_R + P.BOSS_WALL
    body += span(-seat_x, seat_x, seat_y0, seat_y1, P.SEAT_Z0, P.TOP_Z - P.EPS)
    pad_x = P.BAT_X - P.BAT_W / 4
    for y in (P.BAT_Y - P.BAT_L / 4, P.BAT_Y + P.BAT_L / 4):
        body += span(pad_x, P.BAT_X + P.BAT_W / 4, y - P.RIB / 2, y + P.RIB / 2, P.BAT_TOP + P.FIT, P.TOP_Z - P.EPS)
    body -= span(-P.SLOT_HW, P.SLOT_HW, P.SLOT_Y0, P.FRONT_Y + P.EPS, P.SEAT_Z0 - P.EPS, P.TOP_Z + P.EPS)
    body = body.solids()[0].fillet(P.FILLET, vertical(body, [(s * P.SLOT_HW, P.SLOT_Y0) for s in (1, -1)]))
    for x, y in lid_screws():
        body -= rod_z(P.M3_CLEAR / 2, P.LID_Z0 - P.EPS, P.TOP_Z + P.EPS, x, y)
    for x, y in hinge_screws(front=False):
        body -= rod_z(P.INSERT_R, P.SEAT_Z0 - P.EPS, P.TOP_Z + P.EPS, x, y)
    return one(body)


# ------------------------------------------------------------------------------------------------ hinge
def leaf(front):
    """One hinge leaf: 0.5 mm steel strip, folded round the pin and back down onto itself. One knuckle per leaf."""
    c, ro, ri = bd.Vector(0, P.KNUCKLE_RO), P.KNUCKLE_RO, P.KNUCKLE_RI
    length = P.LEAF_F - P.HINGE_Y if front else P.HINGE_Y - P.LEAF_R
    outer = bd.CenterArc(c, ro, -90, P.CURL)
    inner = bd.CenterArc(c, ri, -90, P.CURL)
    back = outer % 1 * P.CURL_END
    ends = [outer @ 1, outer @ 1 + back, inner @ 1 + back, inner @ 1]
    start = [inner @ 0, bd.Vector(-length, P.LEAF_T), bd.Vector(-length, 0), outer @ 0]
    face = bd.make_face([outer, bd.Polyline(*ends), inner, bd.Polyline(*start)])
    strip = bd.Pos(-P.HINGE_HW, 0, 0) * bd.extrude(bd.Plane.YZ * face, 2 * P.HINGE_HW)
    # the other leaf's knuckle sits in the other half
    clear = ro + P.KNUCKLE_GAP
    strip -= span(-P.HINGE_HW - P.EPS, P.KNUCKLE_GAP / 2, -clear - P.CURL_END, clear, P.LEAF_T, 2 * ro + P.EPS)
    strip -= span(-P.HINGE_HW - P.EPS, P.KNUCKLE_GAP / 2, -clear, clear, -P.EPS, 2 * ro + P.EPS)
    if front:
        strip = bd.Rot(0, 0, 180) * strip
    strip = bd.Pos(0, P.HINGE_Y, P.TOP_Z) * strip
    for x, y in hinge_screws(front):
        strip -= rod_z(P.M2_CLEAR / 2, P.TOP_Z - P.EPS, P.TOP_Z + P.LEAF_T + P.EPS, x, y)
    return one(strip)


def hinge_pin():
    return one(rod_x(P.PIN_R, -P.HINGE_HW, P.HINGE_HW, P.HINGE_Y, P.HINGE_Z))


# ------------------------------------------------------------------------------------------------ flap
def ramp_line():
    """Outer (y, z) line of the flap's front: step, concave radius, ramp."""
    start, corner, tip = bd.Vector(P.FLAP_FRONT, P.TOP_Z), bd.Vector(P.FLAP_FRONT, P.STEP_Z), \
        bd.Vector(P.RAMP_TIP, P.RAMP_Z0 + P.RAMP_LIP)
    u, v = (start - corner).normalized(), (tip - corner).normalized()
    t = P.STEP_R / math.tan(math.acos(u.dot(v)) / 2)
    return start, corner + u * t, corner + v * t, tip


def flap_section(inset, rear):
    """Closed (y, z) face of the flap's front wedge, `inset` inside the outer skin."""
    a, b, c, d = ramp_line()
    edges = [bd.Line(a, b), bd.TangentArc(b, c, tangent=b - a), bd.Line(c, d)]
    end = bd.Vector(P.RAMP_TIP, P.RAMP_Z0)
    back = [bd.Vector(rear, P.RAMP_Z0), bd.Vector(rear, P.TOP_Z)]
    edges += [bd.Line(d, end), bd.Line(end, back[0]), bd.Line(back[0], back[1]), bd.Line(back[1], a)]
    face = bd.make_face(edges)
    return bd.offset(face, -inset, kind=bd.Kind.INTERSECTION) if inset else face


def wedge(rear, x0, x1, inset=0.0):
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * flap_section(inset, rear), x1 - x0)


def flap_body():
    rear = P.FRONT_Y + P.GAP
    hollow = wedge(rear - P.STOP_H, -P.FLAP_HW + P.FLAP_WALL, P.FLAP_HW - P.FLAP_WALL, P.FLAP_WALL)
    hollow += bd.Pos(0, 0, -P.STOP_H) * hollow
    hollow &= span(-P.FLAP_HW, P.FLAP_HW, rear - P.EPS, P.RAMP_TIP, -P.STOP_H, P.LID_Z0)
    body = wedge(rear, -P.FLAP_HW, P.FLAP_HW)
    body -= hollow - span(-P.FLAP_WALL / 2, P.FLAP_WALL / 2, rear - P.EPS, P.RAMP_TIP, -P.STOP_H, P.LID_Z0)
    body += span(-P.FLAP_HW, P.FLAP_HW, P.FLAP_REAR, rear + P.EPS, P.LID_Z0 + P.FIT, P.TOP_Z)
    seat = P.HINGE_SCREW_X + P.INSERT_R + P.BOSS_WALL
    body += span(-seat, seat, P.FLAP_REAR, P.HINGE_SCREW_YF + P.INSERT_R + P.BOSS_WALL, P.SEAT_Z0, P.TOP_Z - P.EPS)
    body += both(span(P.FLAP_RIB_X, P.FLAP_RIB_X + P.FLAP_RIB_T, P.FLAP_RIB_Y0, P.FLAP_RIB_Y1, P.FLAP_RIB_Z0, P.TOP_Z - P.EPS))
    for x, y in hinge_screws(front=True):
        body -= rod_z(P.INSERT_R, P.SEAT_Z0 - P.EPS, P.TOP_Z + P.EPS, x, y)
    body -= rod_z(P.M2_CLEAR / 2, P.LID_Z0 - P.EPS, P.TOP_Z + P.EPS, 0, P.FLAP_SCREW_Y)
    return body


def tip_zone(seam=0.0):
    return span(-P.BODY_HW, P.BODY_HW, P.CLEAR_TIP_Y - seam, P.FORK_TIP, -P.STOP_H, P.TOP_Z)


def flap():
    """Yellow flap: thin plate between the lid strips, front step and hollow ramp."""
    return one(flap_body() - tip_zone())


def ramp_tip():
    """Translucent end of the ramp, printed in one piece with the flap."""
    return one(flap_body() & tip_zone(P.SEAM))


def striker():
    """Block under the flap, held by the single centre screw: keyed between the ribs, with the arm the servo pushes."""
    top = P.LID_Z0 + P.FIT
    key = P.FLAP_RIB_X - P.FIT
    y0 = P.SERVO_Y + P.SERVO_L / 2 + P.FIT + P.EAR_POST_Y
    body = span(-key, key, y0, P.STRIKER_Y1, P.FLAP_RIB_Z0, top)
    # sliding face: parallel to the horn at rest, just above the roller
    a = math.radians(P.HORN_REST)
    n = (-math.sin(a), math.cos(a))
    lift = P.ROLL_R + P.STRIKER_GAP
    py, pz = P.ROLL_Y + n[0] * lift, P.ROLL_Z + n[1] * lift
    front = (py + P.ROLL_R * math.cos(a), pz + P.ROLL_R * math.sin(a))
    back = (py - P.STRIKER_BACK * math.cos(a), pz - P.STRIKER_BACK * math.sin(a))
    arm = side_profile([front, back, (back[0], top), (front[0], top)], P.HORN_X0, P.HORN_X1)
    body += arm
    body += span(-key, P.HORN_X1, y0, front[0], top - P.FLAP_WALL, top)
    body -= rod_z(P.INSERT_R, P.FLAP_RIB_Z0 - P.EPS, top + P.EPS, 0, P.FLAP_SCREW_Y)
    return one(body)


def horn():
    """Servo horn with a rounded roller end that slides on the striker."""
    hub = rod_x(P.HORN_HUB_R, P.HORN_X0, P.HORN_X1, P.SERVO_OUT_Y, P.SERVO_Z)
    end = rod_x(P.ROLL_R, P.HORN_X0, P.HORN_X1, P.ROLL_Y, P.ROLL_Z)
    a = math.radians(P.HORN_REST)
    n = (-math.sin(a) * P.ROLL_R, math.cos(a) * P.ROLL_R)
    c0, c1 = (P.SERVO_OUT_Y, P.SERVO_Z), (P.ROLL_Y, P.ROLL_Z)
    pts = [(c0[0] + n[0], c0[1] + n[1]), (c1[0] + n[0], c1[1] + n[1]), (c1[0] - n[0], c1[1] - n[1]), (c0[0] - n[0], c0[1] - n[1])]
    return one(hub + end + side_profile(pts, P.HORN_X0, P.HORN_X1))


# ------------------------------------------------------------------------------------------------ front blocks and forks
def block_profile(inset=0.0):
    """Side view (y, z): upright top lip, crease, lower half sloping out to the nose."""
    waist_y, waist_z = P.BLOCK_WAIST
    y0 = P.FRONT_Y - (P.EPS if inset else 0.0)
    top = P.TOP_Z - inset
    low = P.BLOCK_Z0 - (P.EPS if inset else 0.0)
    return side_profile([(y0, low), (y0, top), (P.BLOCK_LIP_Y - inset, top), (waist_y - inset, waist_z),
                         (P.BLOCK_NOSE - inset, P.BLOCK_NOSE_Z), (P.BLOCK_NOSE - inset, low)], P.BLOCK_IN, P.BLOCK_OUT)


def block_front():
    """Front view (x, z): square inner corner, quarter-ellipse shoulder down to the outer edge ahead of the wheel."""
    x0, x1, xs = P.BLOCK_IN, P.BLOCK_OUT, P.BLOCK_SHOULDER
    arc = bd.EllipticalCenterArc((xs, P.BLOCK_SIDE_Z), x1 - xs, P.TOP_Z - P.BLOCK_SIDE_Z, start_angle=0, arc_size=90)
    pts = [arc @ 1, (x0, P.TOP_Z), (x0, P.BLOCK_Z0), (x1 - P.BLOCK_BEVEL, P.BLOCK_Z0), (x1, P.BLOCK_Z0 + P.BLOCK_BEVEL), arc @ 0]
    face = bd.make_face([arc, bd.Polyline(*pts)])
    return bd.Pos(0, P.BLOCK_NOSE, 0) * bd.extrude(bd.Plane.XZ * face, P.BLOCK_NOSE - P.FRONT_Y)


def fork_slot():
    """Room for the fork: tail pocket open downward, neck slot through the front skin."""
    half = P.FORK_T / 2 + P.FORK_FIT
    x0, x1 = P.FORK_X - half, P.FORK_X + half
    y0, y1 = P.FORK_TAIL
    tail = span(x0, x1, y0 - P.FORK_FIT, y1 + P.FORK_FIT, P.BLOCK_Z0 - P.EPS, P.FORK_Z + P.FORK_TAIL_H + P.FORK_FIT)
    neck = span(x0, x1, y1, P.BLOCK_NOSE + P.EPS, P.BLOCK_Z0 - P.EPS, P.FORK_Z + P.FORK_NECK_H + P.FORK_FIT)
    return tail + neck


def block_r():
    """Right front block: hollow behind, screwed up through the tub tongue, traps the fork's hook."""
    body = block_profile() & block_front()
    hollow = block_profile(P.BLOCK_SKIN) & span(P.BLOCK_IN + P.BLOCK_SKIN, P.FORK_X - P.FORK_T - P.BLOCK_SKIN,
                                                P.FRONT_Y - P.EPS, P.BLOCK_NOSE, P.BLOCK_Z0 - P.EPS, P.TOP_Z - P.BLOCK_SKIN)
    seat_top = P.BELLY_Z + P.BLOCK_SCREW_L + P.GAP
    seats = None
    for x in P.BLOCK_SCREWS:
        r = P.INSERT_R + P.BOSS_WALL
        s = span(x - r, x + r, P.FRONT_Y, P.BLOCK_NOSE - P.BLOCK_SKIN + P.EPS, P.BELLY_Z + P.TONGUE_T, seat_top)
        seats = s if seats is None else seats + s
    body = body - hollow + seats
    body -= span(P.TONGUE_X0 - P.FIT, P.TONGUE_X1 + P.FIT, P.FRONT_Y - P.EPS, P.TONGUE_Y + P.FIT,
                 P.BLOCK_Z0 - P.EPS, P.BELLY_Z + P.TONGUE_T)
    body -= span(P.TONGUE_X1, P.FORK_X + P.FORK_T + P.FIT, P.FRONT_Y - P.EPS, P.FORK_TAIL[1] + P.FIT,
                 P.BLOCK_Z0 - P.EPS, P.BELLY_Z + P.TONGUE_T)
    for x in P.BLOCK_SCREWS:
        body -= rod_z(P.M2_TAP / 2, P.BELLY_Z, seat_top + P.EPS, x, P.BLOCK_SCREW_Y)
    return one(body - fork_slot())


def fork_r():
    """Right fork, 2 mm steel on edge: hook, shank sloping to the floor, one barb, tapered tip."""
    y0, y1 = P.FORK_TAIL
    z, root = P.FORK_Z, y1 + P.FORK_FIT + P.FIT
    low = P.FORK_LOW - (P.FORK_LOW - P.FORK_TIP_Z) * (P.BARB_Y - root) / (P.FORK_TIP - root)
    pts = [(y0, z), (y0, z + P.FORK_TAIL_H), (y1, z + P.FORK_TAIL_H), (y1, z + P.FORK_NECK_H), (P.BLOCK_NOSE, z + P.FORK_NECK_H),
           (P.BARB_Y, low + P.FORK_SHANK_H), (P.BARB_Y, low + P.FORK_HEAD_H),
           (P.FORK_TIP, P.FORK_TIP_Z + P.FORK_BLUNT), (P.FORK_TIP, P.FORK_TIP_Z), (root, P.FORK_LOW), (root, z)]
    blade = side_profile(pts, P.FORK_X - P.FORK_T / 2, P.FORK_X + P.FORK_T / 2)
    inner = [e for e in blade.edges().filter_by(bd.Axis.X)
             if any(math.hypot(e.center().Y - y, e.center().Z - h) < P.FIT for y, h in ((y1, z + P.FORK_NECK_H), (P.BARB_Y, low + P.FORK_SHANK_H), (root, z)))]
    return one(blade.solids()[0].fillet(P.FORK_FIT * 2, inner))


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub_r():
    """Printed hub: rim, three spokes, boss with a blind D bore."""
    half = P.WHEEL_W / 2
    ring = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half - P.EPS, half + P.EPS)
    boss = rod_x(P.BOSS_R, -half, half)
    reach = P.HUB_R - P.RIM_T / 2
    spoke = span(-half + P.RUN, half - P.RUN, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, reach)
    body = ring + boss
    for k in range(P.SPOKES):
        body += bd.Rot(360 * k / P.SPOKES, 0, 0) * spoke
    r = P.SHAFT_R + P.BORE_FIT
    bore = rod_x(r, -half - P.EPS, P.BORE_END) & span(-half - P.EPS, P.BORE_END, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(body - bore)


def tyre():
    """Ribbed rubber band tyre."""
    r1, half = P.WHEEL_D / 2, P.WHEEL_W / 2
    band = rod_x(r1 - P.RIB_H, -half, half)
    width = math.pi * r1 / P.RIB_N
    rib = span(-half, half, -width / 2, width / 2, r1 - 2 * P.RIB_H, r1) & rod_x(r1, -half, half)
    for k in range(P.RIB_N):
        band += bd.Rot(360 * k / P.RIB_N, 0, 0) * rib
    return one(band - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {
    "tub": tub, "lid": lid, "leaf_rear": lambda: leaf(False), "leaf_front": lambda: leaf(True), "hinge_pin": hinge_pin,
    "flap": flap, "ramp_tip": ramp_tip, "striker": striker, "horn": horn, "side_block": side_block,
    "block_r": block_r, "block_l": mirrored(block_r), "fork_r": fork_r, "fork_l": mirrored(fork_r),
    "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
}
