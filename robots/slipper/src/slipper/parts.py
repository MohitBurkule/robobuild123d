"""Slipper parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from robot import shapes, xform
from robot.catalog import find

from . import params as P

FLAP_PLANE = bd.Plane(origin=(0, *P.on_flap(0)), x_dir=(1, 0, 0),
                      z_dir=(0, math.sin(math.radians(P.SLOPE)), math.cos(math.radians(P.SLOPE))))


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits, in any order."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def rod_z(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[(round(v.volume, 2), v.center()) for v in s]}"
    return s[0]


def flap_box(x0, x1, u0, u1, n0, n1):
    """Box in the flap's own frame: across, along, above its top face."""
    return FLAP_PLANE * span(x0, x1, u0, u1, n0, n1)


def flap_rod(r, n0, n1, x, u):
    return FLAP_PLANE * rod_z(r, n0, n1, x, u)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def plan_profile(points, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def concave(part, shortest=P.BLEND, eps=0.02):
    """Straight inside edges: where the solid fills more than half the space round the edge."""
    solid, owner, out = part.solids()[0], {}, []
    for f in solid.faces():
        for e in f.edges():
            key = tuple(round(c, 3) for c in (*(e @ 0.5), *e.bounding_box().size, e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) != 2 or e.length < shortest or (shortest and e.geom_type != bd.GeomType.LINE):
            continue
        p = e @ 0.5
        n1, n2 = (f.normal_at(p) for f in faces)
        if abs(n1.dot(n2)) < math.cos(math.radians(P.SLOPE)) and solid.is_inside(p + n1 * eps - n2 * eps / 3):
            out.append(e)
    return out


def round_off(solid, edges, r):
    """Fillet `edges`; where the kernel cannot do them all in one run, halve the set and keep what works."""
    if not edges:
        return solid
    try:
        out = solid.fillet(r, edges)
        if out.is_valid and len(out.solids()) == 1:
            return out.solids()[0]
    except (ValueError, RuntimeError):
        pass
    if len(edges) == 1:
        return solid
    half = len(edges) // 2
    late = [e @ 0.5 for e in edges[half:]]
    solid = round_off(solid, edges[:half], r)
    now = {tuple(round(c, 3) for c in e @ 0.5): e for e in solid.edges()}
    found = (now.get(tuple(round(c, 3) for c in m)) for m in late)
    return round_off(solid, [e for e in found if e], r)


def chains(edges):
    """Group edges that touch end to end: one chain runs round the foot of one wall."""
    groups = []
    for e in edges:
        ends = {tuple(round(c, 2) for c in e @ t) for t in (0, 1)}
        near = [g for g in groups if g[0] & ends]
        groups = [g for g in groups if not g[0] & ends]
        groups.append((ends.union(*(g[0] for g in near)), [e, *(x for g in near for x in g[1])]))
    return [g[1] for g in groups]


def blend(part, r=P.BLEND):
    """Fillet the sharp inside edges: upright ones first and a little wider, then the feet of the walls chain by chain."""
    solid = one(part)
    inside = concave(solid, 0.0)
    bent = {tuple(round(c, 2) for c in e @ t) for e in inside if e.geom_type != bd.GeomType.LINE for t in (0, 1)}
    upright = [e for e in inside if e.length >= P.BASE_T / 2 and abs(e.tangent_at(0.5).Z) > 1 - P.FIT / 2]
    # an upright edge that runs on into a curve is rounded with that curve
    upright = [e for e in upright if not any(tuple(round(c, 2) for c in e @ t) in bent for t in (0, 1))]
    solid = round_off(solid, upright, r * P.BLEND)
    for middles in [[e @ 0.5 for e in c] for c in chains(concave(solid, 0.0))]:
        now = {tuple(round(c, 2) for c in e @ 0.5): e for e in solid.edges()}
        found = (now.get(tuple(round(c, 2) for c in m)) for m in middles)
        solid = round_off(solid, [e for e in found if e], r)
    return solid


def placed(cid, at, rot):
    """A catalogue solid at a spec placement."""
    return shapes.place(shapes.to_solid(find(cid).shape), xform.pose(list(at), list(rot)))


# ------------------------------------------------------------------------------------------------ outer body
def section(y, inset):
    """Body cross-section at `y`: flat bottom, upright sides, rounded shoulders that shrink towards the toe."""
    hw, h = P.half_width(y) - inset, P.top(y) - inset / math.cos(math.radians(P.SLOPE))   # even wall square to the slope
    r = max(P.HEEL_R * P.top(y) / P.top(P.REAR_Y) - inset, P.EPS / 2)
    with bd.BuildSketch(bd.Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))) as s:
        bd.Rectangle(2 * hw, h, align=(bd.Align.CENTER, bd.Align.MIN))
        bd.fillet(s.vertices().group_by(bd.Axis.Y)[-1], r)
    return s.sketch


def body(y0, y1, inset=0.0):
    """Tapered body between two stations, `inset` inside the outer skin, with the rolled heel."""
    out = bd.loft([section(y0, inset), section(y1, inset)], ruled=True)
    a, r = math.radians(P.SLOPE), P.ROLL_HEEL - inset
    axis = bd.Vector(P.HEEL_CY, P.HEEL_CZ)
    crest, back = axis + bd.Vector(math.sin(a), math.cos(a)) * r, axis - bd.Vector(r, 0)
    middle = axis + bd.Vector(math.sin(a) - 1, math.cos(a)).normalized() * r
    high, low, far = P.LENGTH, -P.HEEL_R, P.REAR_Y - P.HEEL_R
    ring = bd.Polyline(back, (back.X, low), (far, low), (far, high), (crest.X, high), crest)
    waste = bd.make_face([bd.ThreePointArc(crest, middle, back), ring])
    return out - bd.Pos(-P.LENGTH, 0, 0) * bd.extrude(bd.Plane.YZ * waste, 2 * P.LENGTH)


def slot():
    """Opening in the shell round the flap, square to the flap."""
    y0 = P.on_flap(P.SLOT_BACK)[0]                    # upright behind, so the open flap lifts straight out
    # a hair wider than the box in front of it: the kernel drops a cut whose sides lie in one plane with the next one's
    plan = bd.RectangleRounded(2 * P.SLOT_HW + P.FIT / 5, abs(y0), P.SLOT_R)
    back = bd.Pos(0, y0 / 2, P.FLOOR_Z) * bd.extrude(plan, P.LENGTH)
    return back, flap_box(-P.SLOT_HW, P.SLOT_HW, P.FLAP_END / 3, P.LENGTH, -P.HEEL_R, P.HEEL_R)


def floor_screw(x, y, drill, depth):
    """Pilot in a column that stands on the floor plate."""
    return rod_z(drill, P.FLOOR_Z - P.EPS, P.FLOOR_Z + depth, x, y)


def shell_columns():
    """(x, y) of the shell's screws on the right-hand side: column on the rear wall, two in the arm beside the flap."""
    return [P.SHELL_REAR, (P.ARM_X, P.SHELL_MID_Y), (P.ARM_X, P.SHELL_FRONT_Y)]


def arm(x0):
    """Solid front end of a shell arm; its rear face leans 45 degrees, so it prints without support, heel down."""
    y0, wide = P.SHELL_MID_Y - P.COLUMN / 2 + P.SLOT_HW - x0, P.HEEL_HW - x0
    pts = [(x0, P.TOE_BACK), (x0, y0), (P.HEEL_HW, y0 - wide), (P.HEEL_HW, P.TOE_BACK)]
    return plan_profile(pts, 0, P.LENGTH)


def cavity():
    """Inside of the shell, its upright rear corners rounded."""
    room = one(body(P.REAR_Y - P.EPS, P.TOE_BACK + P.EPS, P.WALL))
    y0 = P.REAR_Y + P.WALL
    corners = [e for e in room.edges() if abs((e @ 0.5).Y - y0) < P.FIT and abs(e.tangent_at(0.5).Z) > 1 - P.FIT]
    return room.fillet(P.BLEND * P.BLEND, corners)


def shell():
    """Silver body: rounded cone sides, rolled heel, open below and under the flap."""
    room = cavity() - both(arm(P.SLOT_HW - P.RUN))        # the arms start inside the slot, which trims them
    x, y = P.SHELL_REAR
    h = P.COLUMN / 2
    column = span(x - h, x + h, P.REAR_Y, y + h, 0, P.COLUMN_TOP)
    # rib from the heel to the hinge pin
    lug = span(P.SLOT_HW, P.SLOT_HW + P.LUG_T, P.REAR_Y, P.PIN_Y + P.LUG_DROP, P.PIN_Z - P.LUG_DROP, P.LENGTH)
    room -= both(column + lug)
    out = one(body(P.REAR_Y, P.TOE_BACK) - room - span(-P.LENGTH, P.LENGTH, -P.LENGTH, P.LENGTH, -P.LENGTH, P.FLOOR_Z))
    out = blend(out)
    for cut in slot():
        out = one(out - cut)
    out -= rod_x(P.PIN_R + P.FIT / 2, -P.LENGTH, P.LENGTH, P.PIN_Y, P.PIN_Z)
    for x, y in shell_columns():
        out -= both(floor_screw(x, y, P.M2_TAP / 2, P.FLOOR_SCREW_L))
    return one(out)


def toe():
    """Separate toe: two arms beside the flap and the front edge that slides on the arena floor."""
    out = body(P.TOE_BACK + P.FIT, P.TOE_Y)
    out -= span(-P.LENGTH, P.LENGTH, 0, P.FLOOR_END_Y + P.FIT, -P.EPS, P.FLOOR_Z)
    out -= span(-P.LENGTH, P.LENGTH, 0, P.LENGTH, -P.EPS, P.LIP)
    # room for the strip under the flap, open to the inside of the robot
    y1 = P.on_flap(P.STRIP_U[1])[0] + P.STRIP_ROOM - P.FIT
    out -= bd.fillet(span(-P.SLOT_HW, P.SLOT_HW, 0, y1, -P.EPS, P.LENGTH).edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1], P.BLEND)
    out -= flap_box(-P.SLOT_HW, P.SLOT_HW, 0, P.FLAP_END + P.STRIP_ROOM, -P.FLAP_T - P.FIT, P.HEEL_R)
    x, y = P.TOE_SCREWS
    return one(out - both(rod_z(P.M2_TAP / 2, 0, P.FLOOR_Z + P.FLOOR_SCREW_L - P.FLOOR_T + P.EPS, x, y)))


# ------------------------------------------------------------------------------------------------ plates
def floor_screws():
    rear, *sides = shell_columns()
    right = [rear, *sides, P.TOE_SCREWS]
    return [(s * x, y) for x, y in right for s in (1, -1)] + list(P.TRAY_SCREWS)


def floor_plate():
    """1.5 mm aluminium floor: wheel slots, switch window, countersunk screws and the round holes seen in aws63."""
    pts = [(s * P.half_width(y), y) for s, y in ((1, P.REAR_Y), (1, P.FLOOR_END_Y), (-1, P.FLOOR_END_Y), (-1, P.REAR_Y))]
    out = plan_profile(pts, P.FLOOR_Z0, P.FLOOR_Z)
    keep = []                                             # (x, y, half x, half y) of everything the holes must miss
    reach = P.WHEEL_D / 2
    for s in (1, -1):
        w = P.WHEEL_W + 2 * P.WHEEL_GAP
        out -= bd.Pos(s * P.WHEEL_X, P.AXLE_Y, 0) * bd.extrude(bd.RectangleRounded(w, 2 * reach, P.RUN), P.WHEEL_D)
        keep.append((s * P.WHEEL_X, P.AXLE_Y, w / 2, reach))
    sl, sw = P.SW_L + 2 * P.SW_CLEAR, P.SW_W + 2 * P.SW_CLEAR
    out -= bd.Pos(P.SW_X, P.SW_Y, 0) * bd.extrude(bd.RectangleRounded(sl, sw, P.RUN), P.WHEEL_D)
    keep.append((P.SW_X, P.SW_Y, sl / 2, sw / 2))
    for x, y in floor_screws():
        out -= rod_z(P.M2_CLEAR / 2, 0, P.WHEEL_D, x, y)
        out -= bd.Pos(x, y, P.FLOOR_Z0 + (P.CSK_R - P.M2_CLEAR / 2) / 2) * bd.Cone(P.CSK_R, P.M2_CLEAR / 2, P.CSK_R - P.M2_CLEAR / 2)
        keep.append((x, y, P.CSK_R, P.CSK_R))
    m = P.PERF_R + P.FLOOR_T
    n = int(P.LENGTH / P.PERF_PITCH / 2)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = i * P.PERF_PITCH, j * P.PERF_PITCH
            inside = abs(x) + m + P.WALL < P.half_width(y + m) and P.REAR_Y + m + P.WALL < y < P.FLOOR_END_Y - m
            if inside and all(abs(x - kx) > hx + m or abs(y - ky) > hy + m for kx, ky, hx, hy in keep):
                out -= rod_z(P.PERF_R, 0, P.WHEEL_D, x, y)
    return one(out)


def window_grid():
    """(x, u) of the 20 windows."""
    last = P.FLAP_END - P.WIN_FIRST
    return [(s * x, last - i * P.WIN_PITCH) for i in range(P.WIN_ROWS) for x in P.WIN_X for s in (1, -1)]


def flap():
    """1 mm aluminium flap, 4 x 5 windows, held to the hinge bar and to the white strip."""
    size = 2 * P.FLAP_HW, P.FLAP_END - P.FLAP_START
    sheet = bd.Pos(0, (P.FLAP_END + P.FLAP_START) / 2) * bd.RectangleRounded(*size, P.RUN)
    for x, u in window_grid():
        sheet -= bd.Pos(x, u) * bd.RectangleRounded(P.WIN_W, P.WIN_L, P.WIN_R)
    out = FLAP_PLANE * bd.Pos(0, 0, -P.FLAP_T) * bd.extrude(sheet, P.FLAP_T)
    for x, u, head, clear in flap_screws():
        r = (P.M3_SHEET if clear == P.M3_CLEAR / 2 else P.M2_SHEET) / 2
        out -= FLAP_PLANE * bd.Pos(x, u, -(head - r) / 2) * bd.Cone(r, head, head - r) + flap_rod(r, -P.HEEL_R, 0, x, u)
    return one(out)


def flap_screws():
    """(x, u, head radius, clearance radius) of the screws through the flap."""
    m2, m3 = (P.CSK_R, P.M2_CLEAR / 2), (P.M3_CSK_R, P.M3_CLEAR / 2)
    rows = [(P.HINGE_SCREW_X, P.HINGE_SCREW_U, *m2), (P.SMALL_X, P.FLAP_END - P.SMALL_U, *m2), (P.BIG_X, P.FLAP_END - P.BIG_U, *m3)]
    return [(s * x, *rest) for x, *rest in rows for s in (1, -1)]


def pilot(x, u, head):
    """Thread-forming pilot under a countersunk hole of the flap, with the end of the cone."""
    r = P.M2_TAP / 2
    return flap_rod(r, -P.HEEL_R, 0, x, u) + FLAP_PLANE * bd.Pos(x, u, -(head - r) / 2) * bd.Cone(r, head, head - r)


def flap_screw_holes(screws):
    """Countersunk clearance holes through whatever lies under the flap."""
    out = None
    for x, u, head, clear in screws:
        cone = FLAP_PLANE * bd.Pos(x, u, -(head - clear) / 2) * bd.Cone(clear, head, head - clear)
        hole = cone + flap_rod(clear, -P.HEEL_R, 0, x, u)
        out = hole if out is None else out + hole
    return out


# ------------------------------------------------------------------------------------------------ parts on the flap
def hinge_bar():
    """White bar under the rear of the flap that turns on the hinge pin."""
    hw = P.SLOT_HW - P.EPS
    u0, u1 = P.HINGE_BLOCK
    out = flap_box(-hw, hw, u0, u1, -P.FLAP_T - P.HINGE_BLOCK_T, -P.FLAP_T)
    r = -P.FLAP_T - P.PIN_N
    out &= flap_box(-hw, hw, 0, u1, -P.HEEL_R, 0) + rod_x(r, -hw, hw, P.PIN_Y, P.PIN_Z) + flap_box(-hw, hw, -r, 0, P.PIN_N, 0)
    out -= rod_x(P.PIN_R + P.FIT, -P.LENGTH, P.LENGTH, P.PIN_Y, P.PIN_Z)
    for s in (1, -1):
        x = s * P.HINGE_SCREW_X
        out -= pilot(x, P.HINGE_SCREW_U, P.CSK_R)
    return one(out)


def strip():
    """White strip under the front of the flap, flat below, with sloped seats for the nuts of the two big screws."""
    out = flap_box(-P.STRIP_HW, P.STRIP_HW, *P.STRIP_U, -P.HEEL_R, -P.FLAP_T)
    out &= span(-P.STRIP_HW, P.STRIP_HW, 0, P.LENGTH, P.STRIP_Z, P.LENGTH)
    big = flap_screws()[-2:]
    out -= flap_screw_holes(big)
    for x, u, head, _ in flap_screws()[2:4]:
        out -= pilot(x, u, head)
    bottom = -P.FLAP_T - P.STRIP_T
    for x, u, _, clear in big:
        af, m = NUT[clear]
        # sloped seat, open to the front, wide enough that the round at its foot stays clear of the nut
        side, rear = af / 2 + P.NUT_ROOM, af / math.sqrt(3) + P.NUT_ROOM
        front = P.STRIP_U[1] - u + P.HEEL_R
        seat = bd.Pos(0, (front - rear) / 2) * bd.RectangleRounded(2 * side, front + rear, P.BLEND + P.FIT)
        nut = bd.extrude(seat, m + P.HEEL_R)
        nut = nut.fillet(P.BLEND, nut.edges().group_by(bd.Axis.Z)[-1])
        out -= FLAP_PLANE * bd.Pos(x, u, bottom - P.HEEL_R) * nut
    return one(out)


NUT = {P.M3_CLEAR / 2: (5.5, 1.8)}


def pin():
    return one(rod_x(P.PIN_R, -P.PIN_HW, P.PIN_HW, P.PIN_Y, P.PIN_Z))


def foam():
    """Black foam bar glued over the heel behind the hinge: round top, upright sides down to the shoulders."""
    r, z = P.FOAM_R, P.HEEL_CZ + P.ROLL_HEEL + P.FOAM_RISE
    bar = rod_x(r, -P.FOAM_HW, P.FOAM_HW, P.FOAM_Y, z) + span(-P.FOAM_HW, P.FOAM_HW, P.FOAM_Y - r, P.FOAM_Y + r, z - P.HEEL_R, z)
    return one(bar - body(P.REAR_Y, P.TOE_BACK, -P.FIT / 3)
               - span(-P.LENGTH, P.LENGTH, -P.LENGTH, P.LENGTH, -P.LENGTH, P.FOAM_BOTTOM))


# ------------------------------------------------------------------------------------------------ tray and strap
def post(x, y, z1, w=P.POST, d=P.POST):
    return span(x - w / 2, x + w / 2, y - d / 2, y + d / 2, P.FLOOR_Z, z1)


def wall(x0, x1, y0, y1, z1):
    return span(x0, x1, y0, y1, P.FLOOR_Z, z1)


def pad(x, y, w, d):
    """Low pad on the tray base that keeps a part off the fillets round its bay; its top is w by d."""
    slope = 2 * P.SLOPE
    return bd.Pos(x, y, P.BASE_Z + P.LIFT) * bd.Rot(180, 0, 0) * bd.extrude(bd.Rectangle(w, d), P.LIFT + P.FIT, taper=-slope)


def servo_box(grow, ears):
    """Clearance box of the servo in the flap frame: its case, or its ear line."""
    half = (P.SERVO_L if ears else P.SERVO_CASE) / 2 + grow
    w = P.SERVO_W / 2 + grow
    x0, x1 = (P.EAR_X0, P.HORN_X0) if ears else (-P.LENGTH, P.HORN_X0)
    return flap_box(x0, x1, P.SERVO_U - half, P.SERVO_U + half, P.AXIS_N - w, P.HEEL_R)


def servo_posts():
    """Two posts and the web between them; the servo's ears are screwed to their right-hand faces."""
    x0, x1 = P.EAR_X0 - P.EAR_POST_T, P.EAR_X0
    web = None
    for u in (-P.SERVO_HOLE, P.SERVO_HOLE):
        y, z = P.on_flap(P.SERVO_U + u, P.AXIS_N)
        p = span(x0, x1, max(y - P.POST / 2, P.MOTOR_FRONT), y + P.POST / 2, P.FLOOR_Z, z + P.POST / 2 - P.EPS)     # clear of the hinge bar
        web = p if web is None else web + p
    y0, y1 = (P.on_flap(P.SERVO_U + s * P.SERVO_HOLE, P.AXIS_N)[0] for s in (-1, 1))
    web += span(x0, x0 + 2 * P.RIB, y0, y1 - P.POST / 2, P.FLOOR_Z, P.SERVO_Z)
    return web - servo_box(P.POCKET, False)


def servo_screws():
    return [P.on_flap(P.SERVO_U + s * P.SERVO_HOLE, P.AXIS_N) for s in (-1, 1)]


def switch_half():
    """Half length and width of the switch block."""
    return P.SW_L / 2 + P.SW_CLEAR + P.WALL, P.SW_W / 2 + P.SW_CLEAR + P.WALL


def switch_block():
    """Block over the switch: the flange seats inside it from below, the leads leave at the top."""
    hx, hy = switch_half()
    return span(P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy, P.FLOOR_Z, P.SW_BLOCK_Z)


def switch_pocket():
    lx, ly = P.SW_L + 2 * P.SW_CLEAR, P.SW_W + 2 * P.SW_CLEAR
    at = bd.Pos(P.SW_X, P.SW_Y, 0)
    seat = bd.extrude(bd.RectangleRounded(lx, ly, P.RUN * 2), P.SW_SEAT)
    cut = at * seat.fillet(P.BLEND, seat.edges().group_by(bd.Axis.Z)[-1])
    cut += at * bd.extrude(bd.RectangleRounded(P.SW_BODY_L + 2 * P.POCKET, P.SW_W + 2 * P.POCKET, P.BLEND), P.LENGTH)
    for s in (1, -1):
        cut += rod_z(P.M2_TAP / 2, 0, P.LENGTH, P.SW_X + s * P.SW_HOLE, P.SW_Y)
    return cut


def tray():
    """White block screwed to the floor: motor cradles, battery and ESC bays, servo posts, switch block."""
    x_side = P.WHEEL_IN - P.RUN                     # inner side of the wheels
    x_esc = P.ESC_X + P.ESC_H / 2
    x_bay = x_esc + P.POCKET + P.SIDE_RIB
    ye = P.ESC_Y + P.ESC_L / 2 + P.POCKET
    y_bay = P.BAT_Y + P.BAT_L / 2 + P.POCKET + P.RIB
    base = span(-x_side, x_side, P.MOTOR_REAR - P.RIB, P.MOTOR_FRONT + P.RIB, P.FLOOR_Z, P.BASE_Z)
    base += span(P.EAR_X0 - P.EAR_POST_T, x_side, P.MOTOR_FRONT, P.BAT_Y0, P.FLOOR_Z, P.BASE_Z)
    base += span(P.EAR_X0 - P.EAR_POST_T, P.ESC_X0, P.MOTOR_FRONT, y_bay, P.FLOOR_Z, P.BASE_Z)
    # beside the ESC the base narrows with the body; low enough to pass under the round of the wheel
    y_wheel, y_side = P.WHEEL_CLEAR_Y - P.RUN, P.ESC_Y + P.POCKET
    base += span(0, x_bay + P.TOE_ROOM, y_wheel, y_side + P.TOE_ROOM, P.FLOOR_Z, P.BASE_Z)
    base += span(0, x_esc, y_wheel, ye + P.RIB + P.TOE_ROOM, P.FLOOR_Z, P.BASE_Z)
    sx, sy = switch_half()
    hx = sx + P.TOE_ROOM
    base += span(P.SW_X - hx, P.SW_X + hx, y_bay - P.RIB, P.SW_Y + sy + P.TOE_ROOM, P.FLOOR_Z, P.BASE_Z)
    out = base + switch_block()
    # motor cradles: ribs before and behind, end walls with a slot for the gearbox collar, divider
    for y0, y1 in ((P.MOTOR_REAR - P.RIB, P.MOTOR_REAR), (P.MOTOR_FRONT, P.MOTOR_FRONT + P.RIB)):
        out += both(wall(x_side - P.MOTOR_LEN / 2, x_side, y0, y1, P.CRADLE_Z))
    # each stands free of the ribs: a rounded corner would foul the square gearbox
    end = wall(P.GEARBOX_FACE + P.FIT, x_side, P.MOTOR_REAR + P.TWO_FEET, P.MOTOR_FRONT - P.TWO_FEET, P.CRADLE_Z)
    end -= span(0, P.LENGTH, P.AXLE_Y - P.COLLAR_SLOT / 2, P.AXLE_Y + P.COLLAR_SLOT / 2, P.AXLE_Z, P.LENGTH)
    end -= rod_x(P.COLLAR_SLOT / 2, 0, P.LENGTH, P.AXLE_Y, P.AXLE_Z)
    out += both(end)
    out += wall(-P.DIVIDER / 2, P.DIVIDER / 2, P.MOTOR_REAR + P.RIB, P.AXLE_Y + P.RIB, P.AXLE_Z)
    for x, y in P.STRAP_SCREWS:
        out += post(x, y, P.STRAP_POST_Z)
        if y < P.AXLE_Y:
            out += wall(x - P.POST / 2, x + P.POST / 2, y, P.MOTOR_REAR, P.AXLE_Z)
    # bays: battery and ESC stand side by side behind one front stop
    xb = P.BAT_X0 - P.POCKET
    out += wall(xb - P.RIB, xb, P.BAT_Y0, P.BAT_Y - P.POCKET, P.BAT_Z)
    out += wall(P.SW_X - sx, P.SW_X + sx, y_bay - P.RIB, y_bay, P.BAT_Z)           # as wide as the switch block it joins
    rear = P.BAT_Y0 - P.POCKET
    out += wall(P.BAT_X0 + 2 * P.RIB, P.BAT_X - 2 * P.RIB, rear - P.RIB, rear, P.BAT_Z)
    out += wall(x_bay - P.SIDE_RIB, x_bay, P.BAT_Y0 + P.POST, y_side, P.BAT_TOP)
    out += wall(P.ESC_X0 - P.POCKET, x_esc, ye, ye + P.RIB, P.BASE_Z + P.ESC_STOP)
    back = P.BAT_Y0 - P.POCKET
    out += wall(P.ESC_X0, x_esc, back - P.RIB, back, P.BASE_Z + P.ESC_STOP)
    out += servo_posts()
    out -= servo_box(P.POCKET, False)
    for y in (P.BAT_Y0 + P.POST / 2, P.BAT_Y + P.BAT_L / 2 - P.POST / 2):
        out += pad(P.BAT_X, y, P.POST, P.RIB)
        out += pad(P.ESC_X, y, P.ESC_PAD, P.RIB) if y < P.ESC_Y else pad(P.ESC_X, P.ESC_Y + P.ESC_L / 2 - P.POST / 2, P.ESC_PAD, P.RIB)
    out = blend(one(out))
    out -= switch_pocket()
    for x, y in P.TRAY_SCREWS:
        out -= floor_screw(x, y, P.M2_TAP / 2, P.FLOOR_SCREW_L - P.FLOOR_T + P.EPS)
    for x, y in P.STRAP_SCREWS:
        out -= rod_z(P.M2_TAP / 2, P.STRAP_Z - P.STRAP_SCREW_L, P.LENGTH, x, y)
    for y, z in servo_screws():
        out -= rod_x(P.M2_TAP / 2, P.EAR_X0 - P.EAR_POST_T - P.EPS, P.EAR_X0 + P.EPS, y, z)
    return one(out)


def cover_profile():
    """(y, z) outline of the strap: flat over motors and battery, then sloping down just under the flap."""
    t, z0 = P.STRAP_T, P.STRAP_Z
    drop = P.COVER_N / math.cos(math.radians(P.SLOPE))        # upright distance under the flap's top face
    thick = t / math.cos(math.radians(P.SLOPE))
    slope = math.tan(math.radians(P.SLOPE))

    def bend(z, below):
        return P.TOE_Y - (z - P.TOE_Z - drop + below) / slope

    y0, y1 = bend(z0 + t, 0), bend(z0, thick)
    end = P.COVER_END_Y
    return [(P.STRAP_REAR, z0), (P.STRAP_REAR, z0 + t), (y0, z0 + t), (end, P.top(end) + drop), (end, P.top(end) + drop - thick), (y1, z0)]


def strap():
    """White cover over motors, battery, ESC and switch; prints standing on one side."""
    x_side, x_bay = P.WHEEL_IN - P.RUN, P.ESC_X + P.ESC_H / 2
    motors, ahead = P.MOTOR_FRONT - P.POCKET, P.ROLL_Y + P.ROLL_R + P.RUN
    out = side_profile(cover_profile(), -x_side, x_bay)
    low, high = P.STRAP_Z - P.HEEL_R, P.LENGTH
    out -= span(-x_side - P.EPS, P.HORN_X0 + P.HORN_T + P.RUN, motors, ahead, low, high)     # servo and horn
    out -= span(-x_side - P.EPS, P.WING_X, ahead - P.EPS, P.LENGTH, low, high)
    out -= span(x_side, P.LENGTH, P.STRAP_REAR - P.EPS, P.WHEEL_CLEAR_Y, low, high)           # wheel
    out -= span(P.ESC_X0, P.LENGTH, P.ESC_Y + P.ESC_L / 2 + P.RUN, P.LENGTH, low, high)
    x, y = P.SHELL_REAR                                                                       # the shell's screw columns lift out past it
    half = P.COLUMN / 2 + P.RUN
    out -= span(-x - half, x + half, P.STRAP_REAR - P.EPS, y + half, low, high)
    # clear of the leaning rear face of the shell's arm and the round at its root
    y0, wide = P.SHELL_MID_Y - P.COLUMN / 2 - 4 * P.RUN - 2 * P.BLEND, P.HEEL_HW - P.SLOT_HW
    edge = P.SLOT_HW - 2 * P.RUN                              # the cover stays whole over the switch
    beside = plan_profile([(edge, P.LENGTH), (edge, y0 + P.SLOT_HW - edge), (P.HEEL_HW, y0 - wide), (P.HEEL_HW, P.LENGTH)], 0, P.LENGTH)
    out -= beside.fillet(P.POST, beside.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.X)[0].sort_by(bd.Axis.Y)[:1])
    z1 = P.STRAP_Z + P.STRAP_T
    out += both(span(P.MOTOR_X - P.POST, P.MOTOR_X + P.POST, P.AXLE_Y - P.RIB / 2, P.AXLE_Y + P.RIB / 2, P.MOTOR_TOP + P.FIT, z1))
    y = P.BAT_Y
    out += span(P.BAT_X - P.POST, P.BAT_X + P.POST, y - P.RIB / 2, y + P.RIB / 2, P.BAT_TOP + P.FIT, z1)
    out -= span(-P.POST / 2, P.POST / 2, P.AXLE_Y - P.POST / 2, P.MOTOR_FRONT + P.EPS, 0, P.LENGTH)                 # motor leads
    out = blend(one(out))
    for x, y in P.STRAP_SCREWS:
        out -= rod_z(P.M2_CLEAR / 2, 0, P.LENGTH, x, y)
    return one(out)


# ------------------------------------------------------------------------------------------------ horn and wheels
def horn():
    """Servo horn; its round end rolls along the solid centre strip of the flap."""
    x0, x1 = P.HORN_X0, P.HORN_X0 + P.HORN_T
    d, big, small = math.dist((P.OUT_Y, P.OUT_Z), (P.ROLL_Y, P.ROLL_Z)), P.HORN_HUB_R, P.ROLL_R
    t = math.acos((big - small) / d)                  # both outer tangents touch at this angle
    pts = [(x + r * math.cos(t), s * r * math.sin(t)) for x, r, s in ((0, big, 1), (d, small, 1), (d, small, -1), (0, big, -1))]
    end, back = bd.ThreePointArc(pts[1], (d + small, 0), pts[2]), bd.ThreePointArc(pts[3], (-big, 0), pts[0])
    face = bd.make_face([bd.Line(pts[0], pts[1]), end, bd.Line(pts[2], pts[3]), back])
    a = math.degrees(math.atan2(P.ROLL_Z - P.OUT_Z, P.ROLL_Y - P.OUT_Y))
    bar = bd.extrude(bd.Plane.YZ * bd.Rot(0, 0, a) * face, x1 - x0)
    return one(bd.Pos(x0, P.OUT_Y, P.OUT_Z) * bar)


def hub():
    """Printed hub with a D bore, axle frame, outer face +x."""
    r, h = P.WHEEL_D / 2 - P.TYRE_T, P.WHEEL_W / 2
    out = rod_x(r, -h, h) - rod_x(r - P.RIM_T, -h - P.EPS, h + P.EPS) + rod_x(P.HUB_BOSS_R, -h, h)
    for i in range(P.SPOKES):
        arm = span(-h, h, P.HUB_BOSS_R - P.EPS, r - P.RIM_T + P.EPS, -P.SPOKE_W / 2, P.SPOKE_W / 2)
        out += bd.Rot(360 / P.SPOKES * i, 0, 0) * arm
    edges = [e for e in concave(one(out)) if abs(e.tangent_at(0.5).X) > 1 - P.FIT]
    out = one(out).fillet(P.BLEND, edges)
    c = P.SHAFT_R + P.BORE_FIT
    bore = rod_x(c, -P.LENGTH, P.LENGTH) & span(-P.LENGTH, P.LENGTH, -c, c, -c, P.FLAT_Z + P.BORE_FIT)
    return one(out - bore)


def tyre():
    r, h = P.WHEEL_D / 2, P.WHEEL_W / 2
    return one(rod_x(r, -h, h) - rod_x(r - P.TYRE_T, -h - P.EPS, h + P.EPS))


PARTS = {f.__name__: f for f in (shell, toe, floor_plate, flap, hinge_bar, strip, pin, foam, tray, strap, horn, hub, tyre)}
