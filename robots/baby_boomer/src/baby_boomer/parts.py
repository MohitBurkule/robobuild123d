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


def rounded(r, z0, z1, x, y):
    """Upright rod with rounded ends (a rounded hole bottom when cut)."""
    rod = rod_z(r, z0, z1, x, y)
    return rod.solids()[0].fillet(P.BLEND, rod.edges().filter_by(bd.GeomType.CIRCLE))


def pad(x0, x1, y0, y1, z0, z1):
    """Raised pad with soft sides, `x` and `y` limits at the raised face z1."""
    face = bd.Plane((( x0 + x1) / 2, (y0 + y1) / 2, z1), z_dir=(0, 0, math.copysign(1, z0 - z1))) * bd.Rectangle(x1 - x0, y1 - y0)
    return bd.extrude(face, abs(z1 - z0), taper=-P.PAD_TAPER)


def concave(part, eps=0.02):
    """Inside edges: straight ones where the solid fills 270 degrees round the edge."""
    solid, out = part.solids()[0], []
    owner = {}
    for f in solid.faces():
        for e in f.edges():
            key = tuple(round(c, 3) for c in (*(e @ 0.5), *e.bounding_box().size, e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) != 2:
            continue
        p = e @ 0.5
        n1, n2 = (f.normal_at(p) for f in faces)
        if abs(n1.dot(n2)) < math.cos(math.radians(P.PAD_TAPER)) and solid.is_inside(p + n1 * eps - n2 * eps / 3):
            out.append(e)
    return out


def blend(part):
    """Fillet every sharp inside edge: upright ones first and a little wider, so the floor fillet can run round them."""
    solid = part.clean().solids()[0]
    upright = [e for e in concave(solid) if abs(e.tangent_at(0.5).Z) > 1 - P.FIT]
    if upright:
        solid = solid.fillet(P.BLEND_UP, upright)
    return solid.fillet(P.BLEND, concave(solid))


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
def motor_pocket(y):
    """(y0, y1) of the pocket round a gearbox."""
    half = P.MOTOR_W / 2 + P.POCKET
    return y - half, y + half


def post(x0, x1, y0, y1, z1):
    """Column standing on the tub floor; limits in any order."""
    return span(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), P.DECK_Z - P.EPS, z1)


def motor_cradles():
    """Right-hand side: lid screw columns that double as motor walls, one more wall behind the front motor, end stops."""
    x0, wall = P.SCREW_X - P.BOSS_HX, P.INNER_HW + P.EPS
    front, rear = motor_pocket(P.AXLE_F), motor_pocket(P.AXLE_R)
    out = post(x0, wall, front[1], P.FRONT_Y - P.WALL + P.EPS, P.LID_Z0)
    out += post(x0, wall, rear[1], P.SCREW_YR + P.BOSS_HY, P.LID_Z0)
    out += post(x0, wall, front[0] - P.RIB, front[0], P.ESC_SHELF - P.FIT)
    for y in (P.AXLE_F, P.AXLE_R):
        x1 = P.MOTOR_BACK - P.POCKET
        out += post(x1 - P.WALL, x1, y - P.STOP_W / 2, y + P.STOP_W / 2, P.DECK_Z + P.STOP_H)
        out += pad(x0, P.INNER_HW - P.STOP_W, y - P.STOP_W / 2, y + P.STOP_W / 2, P.DECK_Z - P.FIT, P.AXLE_Z - P.MOTOR_H / 2 - P.FIT / 2)
    return out


def middle(c, size):
    """(low, high) of the middle half of a part, where ribs bear on it."""
    return c - size / 4, c + size / 4


def servo_cradle():
    """A post on each side of each servo ear; the servo drops in from above."""
    ear0, ear1 = P.EAR_X - P.SERVO_EAR_T / 2 - P.POCKET, P.EAR_X + P.SERVO_EAR_T / 2 + P.POCKET
    out = pad(P.SERVO_X - P.STOP_W, P.SERVO_X, P.SERVO_Y - P.STOP_W, P.SERVO_Y + P.STOP_W, P.DECK_Z - P.FIT, P.DECK_Z + P.LIFT)
    for s in (1, -1):
        y0, y1 = P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.CASE_GAP), P.SERVO_Y + s * (P.SERVO_L / 2 + P.EAR_POST_Y)
        out += post(ear0 - P.EAR_POST_X, ear0, y0, y1, P.SERVO_TOP) + post(ear1, ear1 + P.EAR_POST_X, y0, y1, P.SERVO_TOP)
    return out


def battery_bay():
    """Free-standing walls that do not meet at the corners; the rear lid column closes the back."""
    y0, y1 = P.BAT_Y - P.BAT_L / 2, P.BAT_Y + P.BAT_L / 2 + P.POCKET
    x_wall = P.BAT_X + P.BAT_W / 2 + P.POCKET
    out = post(P.GUARD_X, P.GUARD_X + P.GUARD_T, y0, y1, P.BAT_Z)
    out += post(*middle(P.BAT_X, P.BAT_W), y1, y1 + P.RIB, P.BAT_Z)
    for y in middle(P.BAT_Y, P.BAT_L):
        out += post(x_wall, P.INNER_HW + P.EPS, y - P.RIB, y + P.RIB, P.BAT_Z)
        out += pad(P.BAT_X - P.STOP_W, P.BAT_X + P.STOP_W, y - P.RIB, y + P.RIB, P.DECK_Z - P.FIT, P.DECK_Z + P.LIFT)
    return out


def esc_shelf():
    """A post at the middle of the ESC's front and rear edge, each with a shelf and a lip; wires leave on both sides."""
    x0, x1, shelf = P.ESC_X - P.ESC_POST / 2, P.ESC_X + P.ESC_POST / 2, P.ESC_SHELF - P.FIT
    right = P.ESC_X + P.ESC_W / 2 + P.POCKET
    out = post(right, right + P.SHELF_W, *P.ESC_STOP_Y, P.ESC_Z)
    lips = (1, motor_pocket(P.AXLE_F)[0]), (-1, P.ESC_Y - P.ESC_L / 2 - P.CASE_GAP - P.SHELF_W)
    for s, outer in lips:
        edge = P.ESC_Y + s * P.ESC_L / 2
        out += post(x0, x1, edge - s * P.SHELF_W, outer, shelf) + post(x0, x1, edge + s * P.CASE_GAP, outer, P.LID_Z0 - P.GAP)
    return out


def housing_box():
    body = span(P.INNER_HW + P.EPS, P.SIDE_X1, P.SIDE_Y0, P.SIDE_Y1, P.SIDE_Z0, P.SIDE_TOP)
    return body.solids()[0].fillet(P.FILLET, body.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.X)[-1])


def switch_pocket():
    """Cut for the switch: room for flange and lever from below, narrower pocket for its case, window for the leads."""
    cx, cy = P.SW_W + 2 * P.POCKET, P.SW_BODY_L + 2 * P.POCKET
    lx, ly = cx + 2 * P.BLEND, P.SW_L + 2 * P.BLEND
    middle = (P.SW_X, P.SW_Y)
    cut = bd.Pos(*middle, P.SIDE_Z0 - P.EPS) * bd.extrude(bd.RectangleRounded(lx, ly, P.BLEND_UP), P.SW_SEAT - P.SIDE_Z0 + P.EPS)
    cut = cut.solids()[0].fillet(P.BLEND, cut.faces().sort_by(bd.Axis.Z)[-1].edges())
    case = bd.Pos(*middle, P.SW_SEAT - P.EPS) * bd.extrude(bd.RectangleRounded(cx, cy, P.BLEND_UP), P.SW_TOP - P.SW_SEAT + P.EPS)
    cut += case.solids()[0].fillet(P.BLEND, case.faces().sort_by(bd.Axis.Z)[-1].edges())
    zm, h = (P.WIRE_Z0 + P.WIRE_Z1) / 2, P.WIRE_Z1 - P.WIRE_Z0
    window = bd.Plane.YZ * bd.RectangleRounded(2 * P.WIRE_HY, h, P.BLEND)
    cut += bd.Pos(P.INNER_HW - P.EPS, P.SW_Y, zm) * bd.extrude(window, P.SW_X - P.INNER_HW)
    nail_h = 2 * (P.NAIL_Z - P.SIDE_Z0)
    nail = bd.Plane.YZ * bd.RectangleRounded(2 * P.NAIL_HY, nail_h, P.BLEND)
    cut += bd.Pos(P.SW_X, P.SW_Y, P.SIDE_Z0) * bd.extrude(nail, P.SIDE_X1 - P.SW_X + P.EPS)
    for s in (1, -1):
        end, y = P.SW_SEAT + P.SWITCH_SCREW_L, P.SW_Y + s * P.SW_HOLE
        cut += rod_z(P.M2_TAP / 2, P.SW_SEAT - P.EPS, end + P.RUN, P.SW_X, y)
        cut += rounded(P.CHAMBER_R, end, end + P.CHAMBER_H, P.SW_X, y + s * P.FIT)
    return cut


def tongues():
    """Floor tongue under each front block; its outer half stops short to leave the fork's hook room."""
    y0 = P.FRONT_Y - P.WALL
    out = span(P.TONGUE_X0, P.TONGUE_X1, y0, P.TONGUE_Y, P.BELLY_Z, P.BELLY_Z + P.TONGUE_T)
    out += span(P.TONGUE_X1 - P.EPS, P.TONGUE_X2, y0, P.FORK_TAIL[1], P.BELLY_Z, P.BELLY_Z + P.TONGUE_T)
    return both(out)


def tub_body():
    """Printed tub: floor, walls with U slots for the gearbox collars, cradles, lid screw columns, block tongues."""
    body = plan(P.BELLY_Z, P.LID_Z0) - plan(P.DECK_Z, P.LID_Z0 + P.EPS, P.WALL)
    body += both(motor_cradles()) + servo_cradle() + battery_bay() + esc_shelf() + tongues() + housing_box()
    body = blend(body)
    for x in P.BLOCK_SCREWS:
        body -= both(rod_z(P.M25_CLEAR / 2, P.BELLY_Z - P.EPS, P.BELLY_Z + P.TONGUE_T + P.EPS, x, P.BLOCK_SCREW_Y))
    for y in (P.AXLE_F, P.AXLE_R):
        slot = span(P.INNER_HW - P.EPS, P.BODY_HW + P.EPS, y - P.SHAFT_SLOT / 2, y + P.SHAFT_SLOT / 2, P.AXLE_Z, P.LID_Z0 + P.EPS)
        slot += rod_x(P.SHAFT_SLOT / 2, P.INNER_HW - P.EPS, P.BODY_HW + P.EPS, y, P.AXLE_Z)
        body -= both(slot)
    for x, y in lid_screws():
        body -= rounded(P.M3_TAP / 2, P.LID_Z0 - P.M3_LEN, P.LID_Z0 + P.BLEND, x, y)
    return body - switch_pocket()


def side_zone(seam=0.0):
    return span(P.SIDE_SEAM_X - seam, P.SIDE_X1 + P.EPS, P.SIDE_Y0 - P.EPS, P.SIDE_Y1 + P.EPS, 0, P.LID_Z0)


def tub():
    return one(tub_body() - side_zone())


def side_block():
    """Dark green switch housing, printed in one piece with the tub in a second colour."""
    return one(tub_body() & side_zone(P.SEAM))


# ------------------------------------------------------------------------------------------------ lid
def lid():
    """U-shaped top plate: slot for the flap, hinge insert seats, hold-down ribs for the battery."""
    body = plan(P.LID_Z0, P.TOP_Z)
    seat_x, seat_y = P.HINGE_SCREW_X + P.INSERT_R + P.BOSS_WALL, P.INSERT_R + P.BOSS_WALL
    body += pad(-seat_x, seat_x, P.HINGE_SCREW_YR - seat_y, P.SLOT_Y0 + seat_y, P.LID_Z0 + P.EPS, P.SEAT_Z0)
    for y in middle(P.BAT_Y, P.BAT_L):
        rib = span(*middle(P.BAT_X, P.BAT_W), y - P.RIB / 2, y + P.RIB / 2, P.BAT_TOP + P.FIT, P.LID_Z0 + P.EPS)
        body += rib
    slot = bd.Pos(0, P.SLOT_Y0, P.SEAT_Z0 - P.EPS) * bd.extrude(
        bd.RectangleRounded(2 * P.SLOT_HW, 2 * P.FRONT_Y, P.BLEND_UP, align=(bd.Align.CENTER, bd.Align.MIN)), P.TOP_Z)
    body = blend(body - slot)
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


def flap_section(inset, rear, floor):
    """Closed (y, z) face of the flap's front wedge down to `floor`, `inset` inside the outer skin."""
    a, b, c, d = ramp_line()
    edges = [bd.Line(a, b), bd.TangentArc(b, c, tangent=b - a), bd.Line(c, d)]
    end = bd.Vector(P.RAMP_TIP, floor)
    back = [bd.Vector(rear, floor), bd.Vector(rear, P.TOP_Z)]
    edges += [bd.Line(d, end), bd.Line(end, back[0]), bd.Line(back[0], back[1]), bd.Line(back[1], a)]
    face = bd.make_face(edges)
    return bd.offset(face, -inset, kind=bd.Kind.INTERSECTION) if inset else face


def wedge(rear, x0, x1, inset=0.0, floor=P.RAMP_Z0):
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * flap_section(inset, rear, floor), x1 - x0)


def flap_body():
    rear = P.FRONT_Y + P.GAP
    body = wedge(rear, -P.FLAP_HW, P.FLAP_HW)
    # open below and behind, split by a middle web
    cell = wedge(rear - P.STOP_H, P.FLAP_WALL / 2, P.FLAP_HW - P.FLAP_WALL, P.FLAP_WALL, -P.STOP_H)
    body -= both(cell & span(0, P.FLAP_HW, rear - P.EPS, P.RAMP_TIP, -P.STOP_H, P.LID_Z0))
    body += span(-P.FLAP_HW, P.FLAP_HW, P.FLAP_REAR, rear + P.EPS, P.LID_Z0 + P.FIT, P.TOP_Z)
    # full width, so only its front edge slopes back up to the plate
    seat_y = P.HINGE_SCREW_YF + P.INSERT_R + P.BOSS_WALL
    hinge_seat = pad(-P.BODY_HW, P.BODY_HW, P.FLAP_REAR - P.BODY_HW, seat_y, P.TOP_Z - P.LID_T / 2, P.SEAT_Z0)
    body += hinge_seat & span(-P.FLAP_HW, P.FLAP_HW, P.FLAP_REAR, rear, P.SEAT_Z0, P.TOP_Z)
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
def block_profile():
    """Side view (y, z): upright top lip, crease, lower half sloping out to the nose."""
    waist_y, waist_z = P.BLOCK_WAIST
    solid = side_profile([(P.FRONT_Y, P.BLOCK_Z0), (P.FRONT_Y, P.TOP_Z), (P.BLOCK_LIP_Y, P.TOP_Z), (waist_y, waist_z),
                         (P.BLOCK_NOSE, P.BLOCK_NOSE_Z), (P.BLOCK_NOSE, P.BLOCK_Z0)], P.BLOCK_IN, P.BLOCK_OUT)
    crease = [e for e in solid.edges().filter_by(bd.Axis.X) if abs(e.center().Z - waist_z) < P.FIT]
    return solid.solids()[0].fillet(P.CREASE_R, crease)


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
    """Right front block: drops over the tub's tongue, screwed up through it, traps the fork's hook."""
    # BLEND wider than the tongue all round, so its rounded ceiling edge stays clear and the block seats flat
    body = block_profile() & block_front()
    top = P.BELLY_Z + P.TONGUE_T
    pocket = span(P.TONGUE_X0 - P.BLEND, P.TONGUE_X1 + P.BLEND, P.FRONT_Y - P.EPS, P.TONGUE_Y + P.BLEND, P.BLOCK_Z0 - P.EPS, top)
    pocket += span(P.TONGUE_X1, P.TONGUE_X2 + P.WALL, P.FRONT_Y - P.EPS, P.FORK_TAIL[1] + P.BLEND, P.BLOCK_Z0 - P.EPS, top)
    body = blend(one(body - pocket))
    # clear the fillets at the root of the tongue
    root = [e for e in body.edges() if abs(e.center().Y - P.FRONT_Y) < P.FIT and e.center().Z <= top + P.FIT
            and P.TONGUE_X0 - P.WALL < e.center().X < P.TONGUE_X2 + P.WALL + P.RUN and e.length > P.RUN]
    body = body.chamfer(P.BLEND + P.FOOT_GAP, None, root)
    for x in P.BLOCK_SCREWS:
        body -= rod_z(P.M25_TAP / 2, top - P.EPS, P.BELLY_Z + P.BLOCK_SCREW_L + P.CHIP_ROOM, x, P.BLOCK_SCREW_Y)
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
    """Printed hub: rim, three spokes, boss with a D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    ring = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half - P.EPS, half + P.EPS)
    boss = rod_x(P.BOSS_R, -half, half)
    reach = P.HUB_R - P.RIM_T / 2
    spoke = span(-half + P.RUN, half - P.RUN, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, reach)
    body = ring + boss
    for k in range(P.SPOKES):
        body += bd.Rot(360 * k / P.SPOKES, 0, 0) * spoke
    r = P.SHAFT_R + P.BORE_FIT
    bore = rod_x(r, -half - P.EPS, half + P.EPS) & span(-half - P.EPS, half + P.EPS, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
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
