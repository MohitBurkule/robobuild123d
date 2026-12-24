"""Trappist 1 parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import functools
import math

import build123d as bd
import numpy as np
import trimesh

from robot import geom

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


def concave(solid, eps=0.02):
    """Inside edges that are straight: the solid fills 270 degrees round them. Upright ones first."""
    owner, out = {}, []
    for f in solid.faces():
        for e in f.edges().filter_by(bd.GeomType.LINE):
            key = tuple(round(c, 3) for c in (*(e @ 0.5), e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) == 2 and all(f.bounding_box().size.Z > P.BLEND_LOW or abs(f.normal_at().Z) > 0.5 for f in faces):
            p = e @ 0.5                                 # (the soft step of a thin pad is left alone)
            n1, n2 = (f.normal_at(p) for f in faces)
            if abs(n1.dot(n2)) < math.cos(math.radians(P.WEDGE_SLOPE)) and solid.is_inside(p + n1 * eps - n2 * (n1.dot(n2) + 1 / 3) * eps):
                out.append(e)
    return [e for e in out if upright(e)], [e for e in out if not upright(e)]


def upright(e):
    return abs(e.tangent_at(0.5).Z) > 1 - P.FIT


def closed(solid):
    """True when the solid is valid and its triangles close up."""
    if not solid.is_valid:
        return False
    mesh = trimesh.Trimesh(*geom.tessellate(solid, geom.FAST), process=False)
    mesh.merge_vertices()
    return bool(mesh.is_watertight)


@functools.lru_cache(maxsize=4)
def straight_edges(solid):
    """Straight edges of a solid and their midpoints."""
    pool = solid.edges().filter_by(bd.GeomType.LINE)
    return pool, np.array([tuple(e @ 0.5) for e in pool])


def chains(edges, reach=2.5):
    """Groups of edges whose ends lie within `reach`: they meet in one corner, so they are rounded together."""
    left, out = list(edges), []
    while left:
        group, grown = [left.pop()], True
        while grown:
            near = [e for e in left if any(((e @ i) - (g @ j)).length < reach for g in group for i in (0, 1) for j in (0, 1))]
            left = [e for e in left if not any(e is n for n in near)]
            group, grown = group + near, bool(near)
        out.append(group)
    return out


def rounded(solid, edges, radii):
    """Fillet `edges` in one go; where the kernel refuses or leaves a leak, try smaller radii, then halve the group."""
    pool, mids = straight_edges(solid)
    now = []
    for e in edges:
        i = int(((mids - tuple(e @ 0.5)) ** 2).sum(axis=1).argmin())
        if ((pool[i] @ 0.5) - (e @ 0.5)).length < P.WALL and abs(pool[i].tangent_at(0.5).dot(e.tangent_at(0.5))) > 1 - P.FIT:
            now.append(pool[i])
    for radius in radii if now else ():
        try:
            new = solid.fillet(radius, now).solids()[0]
            if new.volume > solid.volume and closed(new):      # (rounding an inside edge only ever adds material)
                return new
        except Exception:  # noqa: BLE001 - the kernel refuses this group
            continue
    if len(edges) > 1:
        half = len(edges) // 2
        return rounded(rounded(solid, edges[:half], radii), edges[half:], radii)
    return solid


def blend(part, everywhere=False):
    """Round the sharp inside corners: upright ones, and with `everywhere` also those along floors and ceilings."""
    solid = one(part)
    solid = rounded(solid, concave(solid)[0], (P.BLEND_UP,))
    for radius in (P.BLEND, P.BLEND_LOW) if everywhere else ():
        for group in chains(concave(solid)[1]):
            solid = rounded(solid, group, (radius,))
    return solid


def soft(cutter):
    """Cutter with all edges above its base rounded, so the pocket it leaves has no sharp corner."""
    base = cutter.bounding_box().min.Z
    return cutter.solids()[0].fillet(P.BLEND, [e for e in cutter.edges() if e.center().Z > base + P.FIT])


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
        body -= both(rod_y(P.RUN, P.PANEL_Y - P.EPS, P.REAR_Y + P.EPS, x, P.PANEL_SCREW_Z + P.PANEL_T))
    csk = 6.0 / 2                                       # head of an M3 countersunk screw
    csk += P.FIT                                        # the head sinks just below the carbon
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
    if y_front <= knee:
        return span(x0, x1, y0, y_front, z0, top)
    return side_profile([(y0, z0), (y0, top), (knee, top), (y_front, top - (y_front - knee) * P.TAN), (y_front, z0)], x0, x1)


def side_wall():
    """Right red wall: full length, its front end tucked under the wedge."""
    wall = under_wedge(P.LIP_Y, P.WALL_IN, P.WALL_OUT, y0=P.PANEL_Y)
    rear = [e for e in wall.edges().filter_by(X) if abs(e.center().Y - P.PANEL_Y) < P.FIT]
    return wall.solids()[0].fillet(P.WALL, rear)


def floor():
    """Floor plate: between the wheels full width, a lip under the front bar, open at the wheels."""
    body = span(-P.WALL_IN, P.WALL_IN, P.REAR_Y, P.LIP_Y, P.BELLY_Z, P.DECK_Z)
    for y in (P.AXLE_Y, -P.AXLE_Y):
        y0 = y - P.WELL_Y if y > 0 else P.REAR_Y - P.EPS
        body -= both(span(P.BULK_X1, P.WALL_IN, y0, y + P.WELL_Y, 0, P.TOP_Z))
    return body


def motor_pocket(front):
    """Right-hand pocket: gearbox bulkhead with a shaft slot, inboard rib, end stop."""
    s = 1 if front else -1
    end = P.RED_Y1 if front else P.END_Y + P.SKIN
    out = post(P.BULK_X0, P.BULK_X1, s * (P.AXLE_Y - P.WELL_Y), s * end, P.REST_Z)
    out += post(P.MOTOR_X, P.BULK_X1, s * (P.AXLE_Y - P.WELL_Y), s * P.RIB_Y, P.REST_Z)
    # stop under the motor's terminals, run into the switch cradle in front and into the panel post behind
    inner, half = (P.SW_L / 2 + P.POCKET, P.SW_W / 2 + P.POCKET) if front else (P.PANEL_POST[0] - P.EPS, P.REAR_Y + P.PANEL_POST[1] + P.AXLE_Y)
    return out + post(inner, P.MOTOR_X - P.CAN_END - P.POCKET, s * P.AXLE_Y - half, s * P.AXLE_Y + half, P.DECK_Z + P.STOP_H)


def shaft_slot(y):
    cut = span(P.BULK_X0 - P.EPS, P.BULK_X1 + P.EPS, y - P.SHAFT_SLOT / 2, y + P.SHAFT_SLOT / 2, P.AXLE_Z, P.PLATE_Z0 + P.EPS)
    return cut + rod_x(P.SHAFT_SLOT / 2, P.BULK_X0 - P.EPS, P.BULK_X1 + P.EPS, y, P.AXLE_Z)


def screw_columns():
    """Three square columns on the right for the plate screws, run into the nearest wall or rib."""
    xi, yi = P.SCREW_IN
    out = post(xi - P.POST_R, P.BULK_X1, yi - P.POST_R, P.RIB_Y, P.REST_Z)
    side, ahead = P.ESC_X + P.ESC_W / 2 + P.POCKET, P.ESC_Y + P.ESC_L / 2 + P.POCKET + P.SKIN
    for y0, y1 in ((P.SCREW_F[1] - P.POST_R, ahead), (P.BAY_Y0, P.SCREW_R[1] + P.POST_R)):      # they also hold battery and ESC sideways
        out += post(side, P.WALL_IN + P.EPS, y0, y1, P.REST_Z)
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
    out = bd.Part()                                     # (motor rib and screw column stop the pack at its ends)
    for y in (P.BAT_Y - P.BAT_L / 4, P.BAT_Y + P.BAT_L / 4):
        out += post(bx, bx + P.SKIN, y - P.STOP_W, y + P.STOP_W, P.BAT_Z)
    ex0, ex1 = P.ESC_X - P.ESC_W / 2 - P.POCKET, P.ESC_X + P.ESC_W / 2 + P.POCKET
    ey1 = P.ESC_Y + P.ESC_L / 2 + P.POCKET
    clip = P.ESC_Z + P.ESC_H / 2
    out += post(ex0 - P.SKIN, ex0, P.ESC_Y, P.ESC_Y + P.ESC_L / 2 + P.WALL, clip)
    out += post(ex1 - P.WALL, ex1 + P.EPS, ey1, ey1 + P.SKIN, P.REST_Z)     # full height: shades the board from the wheel notch
    out += post(P.POST_X0, P.POST_X1 - P.FIT, P.PIVOT_Y - P.POST_HY, P.PIVOT_Y + P.POST_HY, P.REST_Z)
    sy = P.SW_W / 2 + P.POCKET                          # (the front motors' stops close the switch cradle left and right)
    for s in (1, -1):
        out += post(P.SW_X - P.SKIN, P.SW_X + P.SKIN, P.SW_Y + s * sy, P.SW_Y + s * (sy + P.SKIN), P.SW_Z)
    out += post(ex1 - P.WALL, ex1 + P.EPS, P.BAY_Y0, P.BAY_Y0 + P.SKIN, P.REST_Z)          # and the same behind it
    # sills between the rear motors' ribs and the rear columns: no way in for a tooth from the wheel wells
    out += both(span(P.BULK_X1 - P.EPS, ex1 + P.EPS, P.BAY_Y0 - P.FLOOR_T, P.BAY_Y0, P.BELLY_Z, P.DECK_Z + P.WALL))
    return out


def pads():
    """Low pads that carry motors, battery, ESC and switch clear of the floor's rounded corners."""
    z = P.DECK_Z + P.LIFT
    out = both(sum((post(P.MOTOR_X, P.BULK_X0 - P.WALL, y - P.STOP_W, y + P.STOP_W, z - P.FIT / 3) for y in (P.AXLE_Y, -P.AXLE_Y)), bd.Part()))
    for y in (P.BAT_Y - P.BAT_L / 4, P.BAT_Y + P.BAT_L / 4):
        out += post(P.BAT_X - P.STOP_H, P.BAT_X + P.STOP_H, y - P.SKIN, y + P.SKIN, z)
    out += post(P.ESC_X - P.STOP_H, P.ESC_X + P.STOP_H, P.ESC_Y - P.STOP_H, P.ESC_Y + P.STOP_H, z)
    return out + post(P.SW_X - P.SW_L / 2 + P.FIT, P.SW_X - P.SW_L / 2 + P.RUN, P.SW_Y - P.RUN, P.SW_Y + P.RUN, z)


def tub():
    """Red print: floor, side walls, motor pockets, screw columns, bays."""
    half = side_wall() + motor_pocket(True) + motor_pocket(False) + screw_columns()
    half += under_wedge(P.RED_Y1, P.BULK_X0, P.WALL_IN + P.EPS, y0=P.RED_Y)
    body = floor() + both(half) + servo_seat() + bays()
    fx, fy = P.FLOOR_SCREW
    body += both(post(fx - P.PAD_HW, fx + P.PAD_HW, P.END_Y, P.PAD_Y1, P.LIP_TOP))
    body += post(-P.BULK_X1, P.BULK_X1, P.END_Y, P.FRONT_Y, P.REST_Z - P.BLEND_UP)    # clear of the rounded corner under the deck
    body += post(-P.BULK_X1, P.BULK_X1, -P.END_Y, P.REAR_Y, P.REST_Z)
    hw, deep = P.PANEL_POST
    body += post(-hw, hw, P.REAR_Y, P.REAR_Y + deep, P.PLATE_Z0 - P.TONGUE_T - 2 * P.FIT)
    # the front bar's floor lip ends under the wedge
    body -= under_wedge_cut()
    body = blend(body, everywhere=True) + pads()
    for y in (P.AXLE_Y, -P.AXLE_Y):
        body -= both(shaft_slot(y))
    for x, y in plate_screws():
        body -= rod_z(P.M3_TAP / 2, P.PLATE_Z0 - P.PLATE_SCREW_L, P.PLATE_Z0 + P.EPS, x, y)
    body -= both(rod_y(P.M3_TAP / 2, P.PANEL_Y, P.PANEL_Y + P.PANEL_SCREW_L + P.EPS, P.PANEL_SCREW_X, P.PANEL_SCREW_Z))
    body -= both(rod_z(P.M25_CLEAR / 2, 0, P.LIP_TOP + P.EPS, fx, fy) + rod_z(P.CBORE_R, 0, P.FLOOR_SEAT, fx, fy))
    body -= rod_x(P.PIN_R, P.POST_X0 - P.EPS, P.POST_X1 + P.EPS, P.PIVOT_Y, P.SERVO_Z)
    # finger slot under the switch, shifted so that one corner of the body stays on the floor
    slot = bd.Pos(P.SW_X + P.SLOT_DX, P.SW_Y + P.SLOT_DY, 0) * bd.extrude(bd.SlotOverall(P.SLOT_L, P.SLOT_W), P.DECK_Z + P.LIFT + P.FIT)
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
    right = [(P.CUT_HW - g, P.CUT_R + P.TONGUE_FIT + P.SKIN), (P.CUT_HW - g, P.CUT_F + g / 2), (flare - g, P.HORN_FRONT + g), (P.DECK_HW, P.HORN_FRONT + g),
             (P.DECK_HW, P.END_Y - g), (P.BAR_HW, P.RED_Y - g), (P.BAR_HW, P.BAR_Y0 + 2 * P.SKIN)]
    body = outline(flip(right), P.PLATE_Z0 + P.FIT / 2, P.TOP_Z)
    body -= span(P.OPEN_X0, P.OPEN_X1, P.OPEN_Y0, P.OPEN_Y1, 0, P.TOP_Z + P.EPS)
    # strap over the rear of the servo, standing on the rear of the deck
    y0 = P.OPEN_Y0 - P.STRAP_T
    body += span(P.STRAP_X0, P.STRAP_X1, y0, P.STRAP_Y1, P.STRAP_Z, P.STRAP_Z + P.STRAP_T)
    body += span(P.STRAP_X0, P.STRAP_X1, y0, P.OPEN_Y0, P.PLATE_Z0 + P.FIT / 2, P.STRAP_Z + P.STRAP_T)
    # tongue under the carbon plate
    z1 = P.PLATE_Z0 - P.FIT
    body += span(-P.TONGUE_HW, P.TONGUE_HW, P.TONGUE_Y, P.CUT_R + P.WALL, z1 - P.TONGUE_T, z1)
    body += span(-P.TONGUE_HW, P.TONGUE_HW, P.CUT_R + P.TONGUE_FIT, P.CUT_R + P.WALL, z1 - P.TONGUE_T, P.TOP_Z)
    # front bar: hollow from below between the screw bosses
    z0 = P.DECK_Z + P.FIT / 3
    bar = under_wedge(P.BAR_NOSE, -P.BAR_HW, P.BAR_HW, z0=z0, y0=P.BAR_Y0)
    foot = [e for e in bar.edges() if (abs(e.center().Z - z0) < P.FIT or upright(e)) and e.center().Y < P.BAR_NOSE - P.FIT]
    bar = bar.solids()[0].chamfer(P.BLEND_UP, None, foot)   # clears the rounded corners of the tub
    fx, room = P.FLOOR_SCREW[0], P.BLEND_UP
    sink = span(fx - P.PAD_HW - room, fx + P.PAD_HW + room, P.FRONT_Y - P.WALL, P.PAD_Y1 + room, 0, P.LIP_TOP + P.DECK_FIT)
    y0, y1, y2 = P.BAR_Y0 + P.BLEND_UP + P.RUN, P.SLOPE_Y + P.BAR_SKIN / 2, P.BAR_NOSE - P.BAR_SKIN
    z1, z2 = (slope - P.BAR_SKIN / P.C for slope in (P.slope_z(y1), P.slope_z(y2)))
    cell = side_profile([(y0, 0), (y0, z1), (y1, z1), (y2, z2), (y2, 0)], P.BOSS_R, fx - P.BOSS_R)
    bar -= both(soft(sink) + soft(cell))
    body = blend(body + bar, everywhere=True)
    fr = wedge_frame()
    for x in (-P.WEDGE_SCREW_X, 0, P.WEDGE_SCREW_X):
        depth = P.WEDGE_SCREW_L - P.WEDGE_T + P.FIT
        body -= fr * bd.Pos(x, P.WEDGE_SCREW_S, -depth / 2) * bd.Cylinder(P.M3_TAP / 2, depth)
    body -= both(rod_z(P.M25_TAP / 2, 0, P.FLOOR_SEAT + P.FLOOR_SCREW_L + P.EPS, *P.FLOOR_SCREW))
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
    tri = bd.make_face(bd.Polyline((0, 0), *[(u * P.CHEEK_W, v * length) for u, v in P.CHEEK_SHAPE], (0, length), close=True))
    flange = bd.Pos(0, 0, -r) * bd.Rot(0, P.CHEEK_FOLD, 0) * bd.Pos(0, 0, r) * bd.extrude(tri, t)
    return body + flange


def wedge():
    """Stainless strip across the whole front, screwed to the bar, both corners folded back."""
    top, low, length, t = P.WEDGE_TOP_HW, P.WEDGE_LOW_HW, P.WEDGE_L, P.WEDGE_T
    sheet = bd.extrude(bd.make_face(bd.Polyline((-top, 0), (top, 0), (low, length), (-low, length), close=True)), t)
    lean = math.degrees(math.atan2(top - low, length))
    side = bd.Pos(top, 0, 0) * bd.Rot(0, 0, lean) * cheek()
    body = sheet + both(side)
    body = body & span(-2 * top, 2 * top, 0, length, -length, length)
    for x in (-P.WEDGE_SCREW_X, 0, P.WEDGE_SCREW_X):
        body -= bd.Pos(x, P.WEDGE_SCREW_S, 0) * bd.Cylinder(P.M3_CLEAR / 2, P.WALL)
    under = span(-2 * top, 2 * top, 0, 2 * P.BAR_NOSE, -length, P.FLOOR_GAP)
    return one(wedge_frame() * body - under)


# ------------------------------------------------------------------------------------------------ arm (built upright from the pivot, then leaned)
def lean(part):
    return bd.Pos(0, P.PIVOT_Y, P.SERVO_Z) * bd.Rot(-P.ARM_LEAN, 0, 0) * part


def strip(x, pivot_r, screws):
    """Flat carbon strip with a round lower end; `screws`: (s, hole radius)."""
    x0, x1 = x - P.STRIP_T / 2, x + P.STRIP_T / 2
    w = P.STRIP_W / 2                                   # the lower end is a half round about the pivot
    body = rod_x(w, x0, x1) + span(x0, x1, -w, w, 0, P.ARM_LEN)
    ends = [e for e in body.edges().filter_by(X) if abs(e.center().Z - P.ARM_LEN) < P.FIT]
    body = body.solids()[0].fillet(P.TIP_R, ends)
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
    w = P.HORN_W / 2
    x1 = P.HORN_X0 + P.HORN_ARM_T
    body = rod_x(P.HORN_R, P.HORN_X0, P.HORN_X1) + span(P.HORN_X0, x1, -w, w, 0, P.HORN_LEN)
    root = [e for e in body.edges() if x1 - P.FIT < e.center().X < x1 + P.FIT and P.HORN_R / 2 < e.center().Z <= P.HORN_R]
    body = one(body).fillet(P.BLEND, root)
    for s in P.HORN_BOLTS:
        body -= rod_x(P.M2_CLEAR / 2, P.HORN_X0 - 1, x1 + 1, 0, s)
    return one(lean(body))


def cross_bar():
    """Bent aluminium U between the strips, its web on the pivot side of the bolts."""
    x0, x1 = P.ARM_L_X + P.STRIP_T / 2, P.ARM_R_X - P.STRIP_T / 2
    s0, s1 = P.BOLT_S - P.BAR_DROP, P.BOLT_S + P.BAR_LEG
    w = P.BAR_W / 2
    outer, inner = span(x0, x1, -w, w, s0, s1), span(x0 + P.BAR_T, x1 - P.BAR_T, -w - 1, w + 1, s0 + P.BAR_T, s1 + 1)
    low = lambda b: b.edges().filter_by(bd.Axis.Y).group_by(Z)[0]  # noqa: E731
    body = outer.solids()[0].fillet(P.BAR_R + P.BAR_T, low(outer)) - inner.solids()[0].fillet(P.BAR_R, low(inner))
    body -= rod_x(P.M3_CLEAR / 2, x0 - 1, x1 + 1, 0, P.BOLT_S)
    return one(lean(body))


def tip(x):
    """Clear blob cast round the strip's end and through its key hole."""
    a, b, c = P.BLOB
    blob = bd.Pos(x, 0, P.BLOB_S) * bd.Box(2 * a, 2 * b, 2 * c)
    low = blob.edges().group_by(Z)[0]                   # square lower lip: no feather edge along the strip
    blob = blob.solids()[0].fillet(P.BLOB_R, [e for e in blob.edges() if e not in low])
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


def corner_pad():
    """Soft L-shaped pad over the pack's front corner, where the carbon's wheel notch would leave it open."""
    y1, z0 = P.BAT_Y + P.BAT_L / 2 + P.FIT, P.BAT_Z + P.BAT_H / 2 + P.FIT / 3
    top = span(P.PAD_X0, P.PAD_X1, P.WING_F + P.GAP, y1 + P.PAD_T, z0, z0 + P.PAD_T)
    body = one(top + span(P.PAD_X0, P.PAD_X1, y1, y1 + P.PAD_T, P.AXLE_Z, z0 + P.PAD_T))
    return one(body.fillet(P.BLEND_LOW, concave(body)[1]))


PARTS = {
    "corner_pad": corner_pad,
    "tub": tub, "top_plate": top_plate, "rear_panel": rear_panel, "deck": deck, "wedge": wedge, "arm_l": arm_l, "arm_r": arm_r,
    "horn": horn, "cross_bar": cross_bar, "tip_l": lambda: tip(P.ARM_L_X), "tip_r": lambda: tip(P.ARM_R_X),
    "idler_pin": idler_pin, "hub_r": hub_r, "hub_l": lambda: one(mirrored(hub_r())), "tyre": tyre,
}
