"""Trappist 1 parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from . import params as P

Z, X = bd.Axis.Z, bd.Axis.X


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_y(r, y0, y1, x=0.0, z=0.0):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, abs(y1 - y0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def outline(points, z0, z1):
    """Extrude an (x, y) outline from z0 to z1."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def mirrored(part):
    return bd.mirror(part, bd.Plane.YZ)


def both(part):
    """The part and its mirror image left / right."""
    return part + mirrored(part)


def flip(points):
    """Right-hand outline (from the front centre round to the rear centre) closed by its mirror image."""
    return list(points) + [(-x, y) for x, y in reversed(points)]


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def concave_upright(solid, eps=0.02):
    """Upright inside edges: the solid fills 270 degrees round them."""
    owner, out = {}, []
    for f in solid.faces():
        for e in f.edges().filter_by(Z):
            key = tuple(round(c, 3) for c in (*(e @ 0.5), e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) == 2:
            p = e @ 0.5
            n1, n2 = (f.normal_at(p) for f in faces)
            if abs(n1.dot(n2)) < 0.5 and solid.is_inside(p + n1 * eps - n2 * eps / 3):
                out.append(e)
    return out


def blend(part, r=P.BLEND):
    """Round every sharp upright inside corner; a corner too tight for `r` gets half of it."""
    solid = one(part)
    for e in concave_upright(solid):
        for radius in (r, r / 2):
            try:
                near = min(solid.edges().filter_by(Z), key=lambda k: ((k @ 0.5) - (e @ 0.5)).length)
                solid = one(solid.fillet(radius, [near]))
                break
            except Exception:  # noqa: BLE001 - kernel refuses a fillet wider than its faces
                continue
    return solid


# ------------------------------------------------------------------------------------------------ carbon plates
def plate_screws():
    return [(s * x, y) for s in (1, -1) for x, y in (P.SCREW_IN, P.SCREW_F, P.SCREW_R)]


def top_plate():
    """U-shaped carbon plate: rear band, two wings with wheel notches, centre cut-out with 45 deg flares."""
    flare = P.CUT_HW + P.HORN_FRONT - P.CUT_F
    right = [(P.CUT_HW, P.CUT_R), (P.CUT_HW, P.CUT_F), (flare, P.HORN_FRONT), (P.PLATE_IN, P.HORN_FRONT), (P.PLATE_IN, P.WING_F),
             (P.PLATE_HW, P.WING_F), (P.PLATE_HW, P.WING_R), (P.PLATE_IN, P.WING_R), (P.PLATE_IN, P.PANEL_Y)]
    body = blend(outline(flip(right), P.PLATE_Z0, P.TOP_Z))
    for x, y in plate_screws():
        body -= rod_z(P.M3_CLEAR / 2, P.PLATE_Z0 - P.EPS, P.TOP_Z + P.EPS, x, y)
    return one(body)


def rear_panel():
    """Upright carbon strip across the back, two countersunk screws, four small open holes."""
    body = span(-P.PLATE_IN, P.PLATE_IN, P.PANEL_Y, P.REAR_Y, P.DECK_Z, P.PLATE_Z0 - P.FIT)
    for x in P.PANEL_HOLES:
        body -= both(rod_y(P.RUN, P.PANEL_Y - P.EPS, P.REAR_Y + P.EPS, x, P.PANEL_SCREW_Z + P.WALL))
    csk = 6.0 / 2                                       # head of an M3 countersunk screw
    cone = bd.Pos(P.PANEL_SCREW_X, P.PANEL_Y, P.PANEL_SCREW_Z) * bd.Rot(-90, 0, 0) * bd.Cone(csk, 0, csk, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    hole = rod_y(P.M3_CLEAR / 2, P.PANEL_Y - P.EPS, P.REAR_Y + P.EPS, P.PANEL_SCREW_X, P.PANEL_SCREW_Z)
    return one(body - both(cone + hole))


# ------------------------------------------------------------------------------------------------ tub
def post(x0, x1, y0, y1, z1):
    """Column standing on the tub floor; limits in any order."""
    return span(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), P.DECK_Z - P.EPS, z1)


def under_wedge(y_front, x0, x1, z0=P.BELLY_Z, y0=0.0, drop=0.0):
    """Side outline kept behind and below the wedge sheet, cut off at y_front."""
    top = P.TOP_Z - drop
    knee = P.SLOPE_Y - P.FIT / P.TAN
    return side_profile([(y0, z0), (y0, top), (knee, top), (y_front, top - (y_front - knee) * P.TAN), (y_front, z0)], x0, x1)


def side_wall():
    """Right red wall: full length, its front end tucked under the wedge."""
    wall = under_wedge(P.LIP_Y, P.WALL_IN, P.WALL_OUT, y0=P.PANEL_Y)
    rear = [e for e in wall.edges().filter_by(X) if abs(e.center().Y - P.PANEL_Y) < P.FIT]
    return wall.solids()[0].fillet(P.WALL, rear)


def floor():
    """Floor plate: between the wheels full width, a lip under the front bar, open at the wheels."""
    body = span(-P.WALL_OUT + P.EPS, P.WALL_OUT - P.EPS, P.REAR_Y, P.LIP_Y, P.BELLY_Z, P.DECK_Z)
    for y in (P.AXLE_Y, -P.AXLE_Y):
        y0 = y - P.WELL_Y if y > 0 else P.REAR_Y - P.EPS
        body -= both(span(P.BULK_X1, P.WALL_IN, y0, y + P.WELL_Y, 0, P.TOP_Z))
    return body


def motor_pocket(front):
    """Right-hand pocket: gearbox bulkhead with a shaft slot, inboard rib, end stop, pads."""
    s = 1 if front else -1
    x0 = P.MOTOR_X
    out = post(P.BULK_X0, P.BULK_X1, s * (P.RIB_Y - P.SKIN), s * (P.END_Y + P.SKIN), P.PLATE_Z0 - P.FIT)
    out += post(x0, P.BULK_X1, s * (P.RIB_Y - P.SKIN), s * P.RIB_Y, P.PLATE_Z0 - P.FIT)
    x1 = P.MOTOR_BACK - P.POCKET + P.FIT
    out += post(x1 - P.SKIN, x1, s * P.AXLE_Y - P.STOP_W / 2, s * P.AXLE_Y + P.STOP_W / 2, P.DECK_Z + P.STOP_H)
    out += post(x0, P.BULK_X0 - P.WALL, s * P.AXLE_Y - P.STOP_W, s * P.AXLE_Y + P.STOP_W, P.DECK_Z + P.LIFT - P.FIT / 2)
    return out


def shaft_slot(y):
    cut = span(P.BULK_X0 - P.EPS, P.BULK_X1 + P.EPS, y - P.SHAFT_SLOT / 2, y + P.SHAFT_SLOT / 2, P.AXLE_Z, P.PLATE_Z0 + P.EPS)
    return cut + rod_x(P.SHAFT_SLOT / 2, P.BULK_X0 - P.EPS, P.BULK_X1 + P.EPS, y, P.AXLE_Z)


def screw_columns():
    """Three columns on the right for the plate screws, tied to the nearest wall or rib."""
    (xi, yi), (xf, yf), (xr, yr) = P.SCREW_IN, P.SCREW_F, P.SCREW_R
    top = P.PLATE_Z0 - P.FIT / 3
    out = rod_z(P.POST_R, P.DECK_Z - P.EPS, top, xi, yi) + post(xi - P.POST_R, xi + P.POST_R, yi, P.RIB_Y, P.PLATE_Z0 - P.FIT)
    for x, y in ((xf, yf), (xr, yr)):
        out += rod_z(P.POST_R, P.DECK_Z - P.EPS, top, x, y) + post(x, P.WALL_IN + P.EPS, y - P.SKIN, y + P.SKIN, top)
    return out


def servo_seat():
    """Rails under the servo case and a slotted post at each ear."""
    out = post(P.SERVO_X - P.HORN_R, P.SERVO_X + P.HORN_R, P.SERVO_Y - P.HORN_R, P.SERVO_Y + P.HORN_R, P.SERVO_BOTTOM)
    a, b = P.EAR_X - P.SERVO_EAR_T / 2 - P.POCKET, P.EAR_X + P.SERVO_EAR_T / 2 + P.POCKET
    for s in (1, -1):
        y0, y1 = P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.CASE_GAP), P.SERVO_Y + s * (P.SERVO_L / 2 + P.CASE_GAP / 2)
        out += post(a - P.EAR_POST, a, y0, y1, P.SERVO_Z + P.STOP_W) + post(b, b + P.EAR_POST, y0, y1, P.SERVO_Z + P.STOP_W)
        out += post(a - P.EPS, b + P.EPS, y0, y1, P.SERVO_BOTTOM - P.FIT)
    return out


def bays():
    """Low walls round battery (left) and ESC (right), idler post for the right strip, switch cradle."""
    bx = P.BAT_X + P.BAT_W / 2 + P.POCKET
    y_end = P.BAT_Y + P.BAT_L / 2 + P.POCKET
    out = post(bx - P.BAT_W / 2, P.BAT_X - P.STOP_H, y_end, y_end + P.SKIN, P.BAT_Z)
    for y in (P.BAT_Y - P.BAT_L / 4, P.BAT_Y + P.BAT_L / 4):
        out += post(bx, bx + P.SKIN, y - P.STOP_W, y + P.STOP_W, P.BAT_Z)
        lx = P.BAT_X - P.BAT_W / 2 - P.POCKET
        out += post(lx - P.SKIN, lx, y - P.SKIN, y + P.SKIN, P.BAT_Z)
        out += post(P.BAT_X - P.STOP_H, P.BAT_X + P.STOP_H, y - P.SKIN, y + P.SKIN, P.DECK_Z + P.LIFT)
    ex0, ex1 = P.ESC_X - P.ESC_W / 2 - P.POCKET, P.ESC_X + P.ESC_W / 2 + P.POCKET
    ey0, ey1 = P.ESC_Y - P.ESC_L / 2 - P.POCKET, P.ESC_Y + P.ESC_L / 2 + P.POCKET
    clip = P.ESC_Z + P.ESC_H / 2
    out += post(ex0 - P.SKIN, ex0, P.ESC_Y - P.STOP_W, P.ESC_Y + P.STOP_W, clip) + post(ex1, ex1 + P.SKIN, P.ESC_Y - P.STOP_W, P.ESC_Y + P.STOP_W, clip)
    for y0, y1 in ((ey0 - P.SKIN, ey0), (ey1, ey1 + P.SKIN)):
        out += post(P.ESC_X - P.SKIN, P.ESC_X + P.SKIN, y0, y1, clip)
    out += post(P.ESC_X - P.STOP_H, P.ESC_X + P.STOP_H, P.ESC_Y - P.STOP_H, P.ESC_Y + P.STOP_H, P.DECK_Z + P.LIFT)
    out += post(P.POST_X0, P.POST_X1 - P.FIT, P.PIVOT_Y - P.POST_HY, P.PIVOT_Y + P.POST_HY, P.PLATE_Z0 - P.FIT)
    sx, sy = P.SW_L / 2 + P.FIT, P.SW_W / 2 + P.FIT
    for s in (1, -1):
        out += post(P.SW_X + s * sx, P.SW_X + s * (sx + P.SKIN), P.SW_Y - sy, P.SW_Y + sy, P.SW_Z)
        out += post(P.SW_X - P.SKIN, P.SW_X + P.SKIN, P.SW_Y + s * sy, P.SW_Y + s * (sy + P.SKIN), P.SW_Z)
    return out


def tub():
    """Red print: floor, side walls, motor pockets, screw columns, bays."""
    wall_z = P.PLATE_Z0 - P.FIT
    half = side_wall() + motor_pocket(True) + motor_pocket(False) + screw_columns()
    half += under_wedge(P.RED_Y + 2 * P.SKIN, P.BULK_X1, P.WALL_IN + P.EPS, y0=P.RED_Y)
    body = floor() + both(half) + servo_seat() + bays()
    body += post(-P.BULK_X1, P.BULK_X1, P.END_Y, P.FRONT_Y, wall_z)
    body += post(-P.BULK_X1, P.BULK_X1, -P.END_Y, P.REAR_Y, wall_z)
    hw, deep = P.PANEL_POST
    body += post(-hw, hw, P.REAR_Y, P.REAR_Y + deep, P.PLATE_Z0 - P.TONGUE_T - 2 * P.FIT)
    # the front bar's floor lip ends under the wedge
    body -= under_wedge_cut()
    body = blend(body)
    for y in (P.AXLE_Y, -P.AXLE_Y):
        body -= both(shaft_slot(y))
    for x, y in plate_screws():
        body -= rod_z(P.M3_TAP / 2, P.PLATE_Z0 - P.PLATE_SCREW_L, P.PLATE_Z0 + P.EPS, x, y)
    body -= both(rod_y(P.M3_TAP / 2, P.PANEL_Y, P.PANEL_Y + P.PANEL_SCREW_L + P.EPS, P.PANEL_SCREW_X, P.PANEL_SCREW_Z))
    fx, fy = P.FLOOR_SCREW
    body -= both(rod_z(P.M25_CLEAR / 2, 0, P.DECK_Z + P.EPS, fx, fy))
    body -= rod_x(P.PIN_R, P.POST_X0 - P.EPS, P.POST_X1 + P.EPS, P.PIVOT_Y, P.SERVO_Z)
    slot = bd.Pos(P.SW_X, P.SW_Y, 0) * bd.extrude(bd.SlotOverall(P.SLOT_L, P.SLOT_W), P.DECK_Z + P.EPS)
    return one(body - slot)


def under_wedge_cut():
    """Everything ahead of the wedge's underside."""
    y1 = P.SLOPE_Y - P.FIT / P.TAN
    far = P.LIP_Y + P.TOP_Z
    return side_profile([(y1, P.TOP_Z), (far, P.TOP_Z), (far, P.TOP_Z - (far - y1) * P.TAN)], -P.WALL_OUT, P.WALL_OUT)


# ------------------------------------------------------------------------------------------------ black deck
def wedge_frame():
    """Plane on the wedge's underside: origin at the middle of the top edge, x robot right, y down the slope, z outward."""
    return bd.Plane((0, P.SLOPE_Y, P.TOP_Z), x_dir=(1, 0, 0), z_dir=(0, P.S, P.C))


def deck():
    """Black print: front bar behind the wedge, infill of the plate's cut-out round the servo, strap over the servo."""
    g = P.DECK_FIT
    flare = P.CUT_HW + P.HORN_FRONT + g - P.CUT_F
    right = [(P.CUT_HW - g, P.CUT_R + g), (P.CUT_HW - g, P.CUT_F + g / 2), (flare - g, P.HORN_FRONT + g), (P.BAR_HW, P.HORN_FRONT + g),
             (P.BAR_HW, P.BAR_Y0 + P.WALL)]
    body = outline(flip(right), P.PLATE_Z0 + P.FIT / 2, P.TOP_Z)
    body -= span(P.OPEN_X0, P.OPEN_X1, P.OPEN_Y0, P.OPEN_Y1, 0, P.TOP_Z + P.EPS)
    # strap over the rear of the servo, standing on the rear of the deck
    y0 = P.OPEN_Y0 - P.STRAP_T
    body += span(P.STRAP_X0, P.STRAP_X1, y0, P.STRAP_Y1, P.STRAP_Z, P.STRAP_Z + P.STRAP_T)
    body += span(P.STRAP_X0, P.STRAP_X1, y0, P.OPEN_Y0, P.PLATE_Z0 + P.FIT / 2, P.STRAP_Z + P.STRAP_T)
    # tongue under the carbon plate
    z1 = P.PLATE_Z0 - P.FIT
    body += span(-P.TONGUE_HW, P.TONGUE_HW, P.TONGUE_Y, P.CUT_R + P.WALL, z1 - P.TONGUE_T, z1)
    body += span(-P.TONGUE_HW, P.TONGUE_HW, P.CUT_R + g, P.CUT_R + P.WALL, z1 - P.TONGUE_T, P.TOP_Z)
    # front bar: hollow from below between the screw bosses
    bar = under_wedge(P.BAR_NOSE, -P.BAR_HW, P.BAR_HW, z0=P.DECK_Z + P.FIT / 3, y0=P.BAR_Y0)
    fx = P.FLOOR_SCREW[0]
    cell = under_wedge(P.BAR_NOSE - P.BAR_SKIN, P.BOSS_R, fx - P.BOSS_R, z0=0, y0=P.BAR_Y0 + P.BAR_SKIN, drop=P.BAR_SKIN / P.C)
    body = blend(body + (bar - both(cell)))
    fr = wedge_frame()
    for x in (-P.WEDGE_SCREW_X, 0, P.WEDGE_SCREW_X):
        depth = P.WEDGE_SCREW_L - P.WEDGE_T + P.EPS
        body -= fr * bd.Pos(x, P.WEDGE_SCREW_S, -depth / 2) * bd.Cylinder(P.M3_TAP / 2, depth)
    body -= both(rod_z(P.M25_TAP / 2, 0, P.BELLY_Z + P.FLOOR_SCREW_L + P.EPS, *P.FLOOR_SCREW))
    return one(body)


# ------------------------------------------------------------------------------------------------ wedge
def cheek():
    """Folded corner in the fold-line frame: bend about y, flange running out along x."""
    t, r, length = P.WEDGE_T, P.WEDGE_T, P.WEDGE_L
    fold = bd.Plane.XZ * bd.make_face([
        bd.CenterArc((0, -r), r + t, 90 - P.CHEEK_FOLD, P.CHEEK_FOLD), bd.CenterArc((0, -r), r, 90 - P.CHEEK_FOLD, P.CHEEK_FOLD),
        bd.Line((0, 0), (0, t)),
        bd.Line(*(bd.Vector(0, -r) + bd.Vector(R, 0).rotate(bd.Axis.Z, 90 - P.CHEEK_FOLD) for R in (r, r + t)))])
    body = bd.extrude(fold, length, both=False)
    if body.bounding_box().max.Y < P.EPS:
        body = bd.Pos(0, length, 0) * body
    tri = bd.make_face(bd.Polyline((0, 0), (P.CHEEK_W * 0.45, 0), (P.CHEEK_W, length * 0.45), (P.CHEEK_W * 0.9, length * 0.62), (0, length), close=True))
    flange = bd.Pos(0, 0, -r) * bd.Rot(0, P.CHEEK_FOLD, 0) * bd.Pos(0, 0, r) * bd.extrude(tri, t)
    return body + flange


def wedge():
    """Stainless strip across the whole front, screwed to the bar, both corners folded back."""
    top, low, length, t = P.WEDGE_TOP_HW, P.WEDGE_LOW_HW, P.WEDGE_L, P.WEDGE_T
    sheet = bd.extrude(bd.make_face(bd.Polyline((-top, 0), (top, 0), (low, length), (-low, length), close=True)), t)
    lean = math.degrees(math.atan2(top - low, length))
    side = bd.Pos(top, 0, 0) * bd.Rot(0, 0, lean) * cheek()
    body = sheet + both(side)
    body -= span(-2 * top, 2 * top, length, 2 * length, -length, length) + span(-2 * top, 2 * top, -length, 0, -length, length)
    for x in (-P.WEDGE_SCREW_X, 0, P.WEDGE_SCREW_X):
        body -= bd.Pos(x, P.WEDGE_SCREW_S, 0) * bd.Cylinder(P.M3_CLEAR / 2, 4 * t)
    under = span(-2 * top, 2 * top, 0, 2 * P.BAR_NOSE, -length, P.FLOOR_GAP)
    return one(wedge_frame() * body - under)


# ------------------------------------------------------------------------------------------------ arm (built upright from the pivot, then leaned)
def lean(part):
    return bd.Pos(0, P.PIVOT_Y, P.SERVO_Z) * bd.Rot(-P.ARM_LEAN, 0, 0) * part


def strip(x, pivot_r, screws):
    """Flat carbon strip with a round lower end; `screws`: (s, hole radius)."""
    x0, x1 = x - P.STRIP_T / 2, x + P.STRIP_T / 2
    w = P.STRIP_W / 2
    body = rod_x(P.STRIP_END_R, x0, x1) + span(x0, x1, -w, w, 0, P.ARM_LEN)
    ends = [e for e in body.edges().filter_by(X) if abs(e.center().Z - P.ARM_LEN) < P.FIT]
    body = body.solids()[0].fillet(w * 0.8, ends)
    if pivot_r:
        body -= rod_x(pivot_r, x0 - 1, x1 + 1)
    for s, r in [*screws, (P.BOLT_S, P.M3_CLEAR / 2), (P.BLOB_S, P.KEY_R)]:
        body -= rod_x(r, x0 - 1, x1 + 1, 0, s)
    return one(body)


def arm_l():
    """Left strip, bolted to the servo horn with two countersunk M2 screws."""
    body = strip(P.ARM_L_X, 0, [(s, P.M2_CLEAR / 2) for s in P.HORN_BOLTS])
    r = 4.0 / 2                                         # head of an M2 countersunk screw
    for s in P.HORN_BOLTS:
        cone = bd.Cone(r, 0, r, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        body -= bd.Pos(P.ARM_L_X - P.STRIP_T / 2, 0, s) * bd.Rot(0, 90, 0) * cone
    return one(lean(body))


def arm_r():
    return one(lean(strip(P.ARM_R_X, P.PIN_R + 0.1, [])))


def horn():
    """White servo horn: hub on the servo output, flat arm along the left strip."""
    w = P.STRIP_W / 2
    x1 = P.HORN_X0 + P.HORN_ARM_T
    body = rod_x(P.HORN_R, P.HORN_X0, P.HORN_X1) + span(P.HORN_X0, x1, -w, w, 0, P.HORN_LEN)
    for s in P.HORN_BOLTS:
        body -= rod_x(P.M2_CLEAR / 2, P.HORN_X0 - 1, x1 + 1, 0, s)
    return one(lean(body))


def cross_bar():
    """Bent aluminium U between the strips, its web on the pivot side of the bolts."""
    x0, x1 = P.ARM_L_X + P.STRIP_T / 2, P.ARM_R_X - P.STRIP_T / 2
    s0, s1 = P.BOLT_S - P.BAR_DROP, P.BOLT_S + P.BAR_LEG
    w = P.STRIP_W / 2
    outer, inner = span(x0, x1, -w, w, s0, s1), span(x0 + P.BAR_T, x1 - P.BAR_T, -w - 1, w + 1, s0 + P.BAR_T, s1 + 1)
    low = lambda b: b.edges().filter_by(bd.Axis.Y).group_by(Z)[0]  # noqa: E731
    body = outer.solids()[0].fillet(P.BAR_R + P.BAR_T, low(outer)) - inner.solids()[0].fillet(P.BAR_R, low(inner))
    body -= rod_x(P.M3_CLEAR / 2, x0 - 1, x1 + 1, 0, P.BOLT_S)
    return one(lean(body))


def tip(x):
    """Clear blob cast round the strip's end and through its key hole."""
    a, b, c = P.BLOB
    blob = bd.Pos(x, 0, P.BLOB_S) * bd.scale(bd.Sphere(1), (a, b, c))
    keep = strip(x, 0, [])
    return one(lean(blob - keep))


def idler_pin():
    return one(rod_x(P.PIN_R, P.PIN_X0, P.POST_X1 - P.FIT, P.PIVOT_Y, P.SERVO_Z))


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub_r():
    """Printed hub with a D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    r = P.SHAFT_R + P.BORE_FIT
    bore = rod_x(r, -half - 1, half + 1) & span(-half - 1, half + 1, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(rod_x(P.HUB_R, -half, half) - bore)


def tyre():
    """Thick rubber sleeve with soft edges."""
    half = P.WHEEL_W / 2
    body = rod_x(P.WHEEL_D / 2, -half, half)
    body = body.solids()[0].fillet(P.BLEND, body.edges().filter_by(bd.GeomType.CIRCLE))
    return one(body - rod_x(P.HUB_R, -half - 1, half + 1))


PARTS = {
    "tub": tub, "top_plate": top_plate, "rear_panel": rear_panel, "deck": deck, "wedge": wedge, "arm_l": arm_l, "arm_r": arm_r,
    "horn": horn, "cross_bar": cross_bar, "tip_l": lambda: tip(P.ARM_L_X), "tip_r": lambda: tip(P.ARM_R_X),
    "idler_pin": idler_pin, "hub_r": hub_r, "hub_l": lambda: one(mirrored(hub_r())), "tyre": tyre,
}
