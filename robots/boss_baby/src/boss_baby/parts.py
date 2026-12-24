"""Boss Baby parts, one function per made part. World coordinates at rest, except wheels (axle frame) and everything that
turns with the disc (disc frame: z = spin axis = world +X, x = world -Z)."""
import math

import build123d as bd

from robot.cad.rounding import soften_closed

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_y(r, y0, y1, x, z):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, abs(y1 - y0))


def rod_z(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def rod(r, a, b):
    """Round bar between two points."""
    a, b = bd.Vector(*a), bd.Vector(*b)
    return bd.extrude(bd.Plane(a, z_dir=b - a) * bd.Circle(r), (b - a).length)


def extrude_yz(points, x0, x1):
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def extrude_xy(points, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def flip(part):
    return bd.mirror(part, bd.Plane.YZ)


def one(shape):
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def pod_block(inset, z0, z1, big):
    """Right pod outline, `inset` inside the outer skin; `big` rounds the rear outer corner more."""
    x0, x1, y = P.POD_X0 + inset, P.POD_X1 - inset, P.POD_Y - inset
    block = span(x0, x1, -y, y, z0, z1)
    for side, r in ((1, P.CORNER_R), (-1, P.CORNER_R_BIG if big else P.CORNER_R)):
        edge = [e for e in block.edges().filter_by(bd.Axis.Z) if (e.center() - bd.Vector(x1, side * y, e.center().Z)).length < P.FIT]
        block = bd.fillet(edge, max(r - inset, P.SOFT_R * P.UPRIGHT))
    return block


# ------------------------------------------------------------------------------------------------ pods
def wheel_slot():
    slot = span(P.WHEEL_X - P.SLOT_W / 2, P.WHEEL_X + P.SLOT_W / 2, P.WHEEL_Y - P.SLOT_L / 2, P.WHEEL_Y + P.SLOT_L / 2, P.BELLY_Z - 1, P.TOP_Z + 1)
    return bd.fillet(slot.edges().filter_by(bd.Axis.Z), P.SLOT_R)


def motor_box(top):
    """Room for one gearmotor, open up to `top`, with the slots for its terminals and its shaft."""
    hx, hy = P.MOTOR_LEN / 2 + P.FIT, P.MOTOR_W / 2 + P.FIT
    x0, x1, y, t = P.MOTOR_X - hx, P.MOTOR_X + hx, P.WHEEL_Y, P.WALL + 1
    z0 = -P.MOTOR_H / 2 - P.FIT
    room = span(x0, x1, y - hy, y + hy, z0, top)
    for x in (x0 + P.DOG_IN, x1 - P.DOG_IN):
        for side in (-1, 1):
            room += rod_z(P.DOG_R, z0, top, x, y + side * (hy - P.DOG_IN))
    for a, b, half, low in ((x0 - t, x0 + 1, P.TERMINAL_W, P.TERMINAL_Z), (x1 - 1, x1 + t, P.SHAFT_GAP, -P.SHAFT_GAP)):
        way = span(a, b, y - half, y + half, low, top)
        room += bd.fillet(way.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0], P.SOFT_R)
    return room


def motor_cradle():
    """Block round the gearmotor, open at the top (`motor_box` is cut out of it)."""
    hx, hy = P.MOTOR_LEN / 2 + P.FIT + P.WALL, P.MOTOR_W / 2 + P.FIT + P.WALL
    return span(P.MOTOR_X - hx, P.MOTOR_X + hx, P.WHEEL_Y - hy, P.WHEEL_Y + hy, P.FLOOR_Z, P.LID_Z0)


def wheel_screens():
    """Two thin walls that close the electronics bay off from the open wheel well."""
    x, y, t, r, top = P.WELL_X, P.WELL_Y, P.WELL_T, P.SLOT_R, P.LID_Z0       # `r` over the slot: cutting it leaves a round corner
    return span(x - t, P.POD_X1 - P.WALL / 2, y - r, y + t, P.FLOOR_Z, top) + span(x - t, x + r, P.WELL_Y0, y + t, P.FLOOR_Z, top)


def board_stops():
    """Short stops on the floor round the receiver and the weapon ESC (right pod)."""
    (rx, ry), (wx, wy) = [(n[0] / 2 + P.STOP_GAP, n[1] / 2 + P.STOP_GAP) for n in (P.RX_SIZE, P.WESC_SIZE)]
    half, t = P.STOP_L / 2, P.STOP_T
    x, y = P.RX_X, P.RX_Y
    stops = [span(x - rx - t, x - rx, y - half, y + half, P.FLOOR_Z, P.STOP_TOP)]
    for side in (-1, 1):
        stops.append(span(x - half, x + half, *sorted((y + side * ry, y + side * (ry + t))), P.FLOOR_Z, P.STOP_TOP))
    stops.append(span(P.WESC_X + wx, P.WESC_X + wx + t, P.WESC_Y, P.WESC_Y + P.STOP_L, P.FLOOR_Z, P.STOP_TOP))
    for side in (-1, 1):
        stops.append(span(P.WESC_X - half, P.WESC_X + half, *sorted((P.WESC_Y + side * wy, P.WESC_Y + side * (wy + t))), P.FLOOR_Z, P.STOP_TOP))
    return stops


def board_pegs():
    """Pegs under the right lid that hold both boards down."""
    top = [(P.RX_X + k * P.PEG_SPLIT, P.RX_Y, P.RX_Z + P.RX_SIZE[2] / 2) for k in (-1, 1)]
    top += [(P.WESC_X, P.WESC_Y + k * P.PEG_SPLIT, P.WESC_Z + P.WESC_SIZE[2] / 2) for k in (-1, 1)]
    return [rod_z(P.PEG_R, z + P.LOOSE, P.LID_Z0 + 0.5, x, y) for x, y, z in top]


def screw_column(x, y):
    """Screw boss grown out of the nearest wall, its underside a 45 degree ramp so it prints without support."""
    r, z0, z1 = P.BOSS_R, P.LID_Z0 - P.BOSS_L, P.LID_Z0
    side = P.POD_X1 - x < P.POD_Y - abs(y)                     # the outer wall is the nearest one
    reach = (P.POD_X1 - x if side else P.POD_Y - abs(y))
    ramp = extrude_yz([(-r, z1), (reach, z1), (reach, z0 - reach - r), (-r, z0)], -r, r)
    return bd.Pos(x, y, 0) * bd.Rot(0, 0, -90 if side else (180 if y < 0 else 0)) * ramp


def cavity(big):
    """Inside of the pod, rounded before it is cut out: upright corners first, then the floor edge."""
    room = pod_block(P.WALL, P.FLOOR_Z, P.LID_Z0 + 1, big)
    inner = [e for e in room.edges().filter_by(bd.Axis.Z) if e.center().X < P.POD_X0 + 2]
    room = bd.fillet(inner, P.SOFT_R * P.UPRIGHT)
    return bd.fillet(room.edges().group_by(bd.Axis.Z)[0], P.SOFT_R)


def pod(big):
    """Right pod tub: skin, floor, motor cradle, screw bosses."""
    body = pod_block(0, P.BELLY_Z, P.LID_Z0, big) - cavity(big)
    body += span(P.POD_X0, P.POD_X0 + P.WALL, -P.POD_Y, P.POD_Y, P.LID_Z0 - 1, P.TOP_Z)
    inside = pod_block(P.WALL / 2, P.FLOOR_Z, P.LID_Z0, big)
    for x, y in P.LID_SCREWS:
        body += screw_column(x, y) & inside
    if not big:                                                # ledge under the cut-back front corner of the right lid
        low = P.LID_Z0 - P.WALL
        room = cavity(big) & span(0, P.THRU * 2, -P.THRU, P.THRU, P.BELLY_Z, low)
        room = bd.fillet(room.edges().group_by(bd.Axis.Z)[-1], P.SOFT_R)
        body += (lid_corner(P.WALL / 2, low - P.BEVEL, P.LID_Z0) & pod_block(P.WALL / 2, P.FLOOR_Z, P.TOP_Z, False)) - room
    body = soften_closed(one(body), P.SOFT_R, passes=3)
    body += (motor_cradle() - motor_box(P.TOP_Z)) + wheel_screens()
    for x in P.BR_SCREW_X:
        body += rod_y(P.BR_BOSS_R, P.POD_Y - P.BR_TAP_L - P.WALL / 2, P.POD_Y - P.WALL / 2, x, P.BR_SCREW_Z)
    return body


def pod_holes():
    """Everything drilled or cut after the corners are rounded."""
    cut = wheel_slot() + motor_box(P.TOP_Z)
    for x, y in P.LID_SCREWS:
        cut += rod_z(P.M2_TAP / 2, P.LID_Z0 - P.BOSS_L + P.BOSS_SKIN, P.TOP_Z, x, y)
    for x in P.BR_SCREW_X:
        cut += rod_y(P.M2_TAP / 2, P.POD_Y - P.BR_TAP_L, P.POD_Y + 1, x, P.BR_SCREW_Z)
    return cut


def battery_ribs():
    """One rib behind the battery, one in front, one at its outer end."""
    (lx, ly, _), t, f = P.BAT, P.RIB_T, P.FIT
    x0, y0, y1 = P.BAT_X - lx / 2, P.BAT_Y - ly / 2 - f, P.BAT_Y + ly / 2 + f
    back, front = P.RIB_BACK, P.RIB_FRONT
    return [span(x0 - f - t, x0 - f, y0 + P.RIB_END, y1 - P.RIB_END, P.FLOOR_Z, P.RIB_TOP),
            span(x0 + back[0], x0 + back[1], y0 - t, y0, P.FLOOR_Z, P.RIB_TOP),
            span(x0 + front[0], x0 + front[1], y1, y1 + t, P.FLOOR_Z, P.RIB_TOP)]


def duct(x, top):
    """Wire way through the rear beam, its long edges round."""
    y0, y1 = -P.POD_Y + P.WALL, P.BEAM_Y - P.WALL
    way = span(-x, x, y0 + P.WALL, y1, P.FLOOR_Z, top)                  # past the round corners of the pods
    room = span(-P.POD_X0, P.POD_X0, y0, y1, P.FLOOR_Z, top)
    room = bd.fillet(room.edges().filter_by(bd.Axis.Z), P.SOFT_R * P.UPRIGHT)
    room = bd.fillet(room.edges().group_by(bd.Axis.Z)[-1] + room.edges().group_by(bd.Axis.Z)[0], P.SOFT_R)
    return room + bd.fillet(way.edges().filter_by(bd.Axis.X), P.SOFT_R)


def chassis():
    right, left = pod(False), pod(True)
    wall = (P.POD_X0 - 1, P.POD_X0 + P.WALL + 1)
    right, left = soften_closed(one(right), P.SOFT_R, passes=3), flip(soften_closed(one(left), P.SOFT_R, passes=3))
    beam = span(-P.POD_X0 - P.WALL / 2, P.POD_X0 + P.WALL / 2, -P.POD_Y, P.BEAM_Y, P.BELLY_Z, P.TOP_Z)
    # wires run through the beam; the duct stays under the lids
    body = right + left + beam - duct(P.POD_X0 + P.WALL + P.WALL / 2, P.LID_Z0 - P.DUCT_DROP)
    corner = [e for e in body.edges().filter_by(bd.Axis.Z) if abs(abs(e.center().X) - P.POD_X0) < P.LOOSE and abs(e.center().Y - P.BEAM_Y) < P.LOOSE]
    body = bd.fillet(corner, P.SOFT_R)
    body -= pod_holes() + flip(pod_holes())
    for rib in battery_ribs() + board_stops():                  # square: the bought parts sit right against them
        body += rib
    # stator plate: bolted to the inner wall and the phase leads pass through it
    for y in P.PLATE_BOLT_Y:
        body -= rod_x(P.M2_CLEAR / 2, *wall, y, P.PLATE_BOLT_Z)
    body -= rod_x(P.PHASE_R, *wall, P.PHASE_Y, P.PHASE_Z)
    # left upright stands in a gap of the inner wall, bolted from below
    half = P.PLATE_HALF + P.LOOSE
    foot = span(P.POD_X0 - 1, P.POD_X0 + P.UPRIGHT_T + P.FIT, P.AXIS_Y - half, P.AXIS_Y + half, P.FLOOR_Z, P.TOP_Z + 1)
    foot = bd.fillet(foot.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0], P.FOOT_R - P.LOOSE)
    for y in P.FOOT_BOLT_Y:
        foot += rod_z(P.M2_CLEAR / 2, P.BELLY_Z - 1, P.FLOOR_Z + 1, P.POD_X0 + P.UPRIGHT_T / 2, y)
    lx, ly, lz = P.SW_POCKET
    body -= flip(foot) + span(P.SW_X - lx / 2, P.SW_X + lx / 2, -P.POD_Y - 1, P.SW_Y + ly / 2, P.SW_Z - lz / 2, P.SW_Z + lz / 2)
    return one(body)


def lid_corner(grow, z0, z1):
    """Front inner corner the right lid leaves open (photo: the edge runs back from the front to the motor)."""
    pts = [(P.POD_X0 + x + grow, P.POD_Y + y - (grow if y else 0)) for x, y in P.CORNER]
    return extrude_xy([(P.POD_X0, P.POD_Y), *pts, (P.POD_X0, pts[-1][1])], z0, z1)


def lid(big):
    """Right top plate with two rails that hold the gearmotor down."""
    plate = pod_block(0, P.LID_Z0, P.TOP_Z, big) & span(P.POD_X0 + P.WALL + P.LOOSE, P.POD_X1, -P.POD_Y, P.POD_Y, P.LID_Z0, P.TOP_Z)
    for side in (-1, 1):
        plate += rail(P.MOTOR_X, P.WHEEL_Y + side * P.RAIL_Y, P.RAIL_L, P.RAIL_T, P.MOTOR_H / 2 + P.FIT)
    # the tub's inner wall is rounded into its rim, so the lid's lower inner edge is bevelled
    inner = [e for e in plate.edges().filter_by(bd.Axis.Y) if e.center().X < P.POD_X0 + 2 and abs(e.center().Z - P.LID_Z0) < P.LOOSE]
    return bd.chamfer(inner, P.SOFT_R * P.BEVEL)


def rail(x, y, lx, ly, z0):
    """Rib under a lid, down to `z0`."""
    return span(x - lx / 2, x + lx / 2, y - ly / 2, y + ly / 2, z0, P.LID_Z0 + 0.5)


def lid_holes():
    """Wheel slot and lid screws with their counterbores."""
    cut = wheel_slot()
    for x, y in P.LID_SCREWS:
        cut += rod_z(P.M2_CLEAR / 2, P.LID_Z0 - 1, P.TOP_Z + 1, x, y) + rod_z(P.LID_HEAD_R, P.TOP_Z - P.LID_HEAD_D, P.TOP_Z + 1, x, y)
    return cut


def lid_r():
    plate = lid(False) - lid_corner(0, P.LID_Z0 - 1, P.TOP_Z + 1)
    for peg in board_pegs():
        plate += peg
    plate = soften_closed(one(plate), P.SOFT_R, passes=3)
    return one(plate - lid_holes() - rod_z(P.LEAD_R + P.LOOSE, P.LID_Z0 - 1, P.TOP_Z + 1, P.LEAD_X, P.LEAD_Y))


def lid_l():
    half = P.PLATE_HALF + 2 * P.FIT
    y0, y1 = P.BAT_Y - P.BAT_RAIL_L / 2, P.BAT_Y + P.BAT_RAIL_L / 2
    plate = flip(lid(True) - span(P.POD_X0, P.POD_X0 + P.UPRIGHT_T + P.FIT, P.AXIS_Y - half, P.AXIS_Y + half, P.LID_Z0 - 1, P.TOP_Z + 1))
    for side in (-1, 1):
        plate += rail(P.BAT_X + side * P.BAT_RAIL_X, P.BAT_Y, P.RAIL_T, P.BAT_RAIL_L, P.BAT_Z + P.BAT[2] / 2 + P.FIT)
    edge = -P.POD_X0 - P.UPRIGHT_T - P.BAT_STOP                 # rib that keeps the battery off the motor shaft
    plate += span(edge, edge + P.RIB_T, y0, y1, P.BAT_Z, P.LID_Z0 + 0.5)
    return one(soften_closed(one(plate), P.SOFT_R, passes=3) - flip(lid_holes()))


# ------------------------------------------------------------------------------------------------ weapon supports
def upright_outline(z0, top_r):
    """(y, z) face: straight foot, round top about the weapon axis, ear round the lock pin."""
    foot = bd.Pos(P.AXIS_Y, (z0 + P.AXIS_Z) / 2) * bd.Rectangle(2 * P.PLATE_HALF, P.AXIS_Z - z0)
    ring = bd.Pos(P.AXIS_Y, P.AXIS_Z) * bd.Circle(top_r)
    ear = bd.make_hull((bd.Pos(P.PIN_Y, P.PIN_Z) * bd.Circle(P.PIN_R + P.EAR_R)).edges() + (bd.Pos(P.AXIS_Y, P.AXIS_Z) * bd.Circle(P.NECK_R)).edges())
    return bd.Plane.YZ * (foot + ring + ear)


def upright_r():
    x0, x1 = P.PLATE_X, P.POD_X0
    plate = bd.Pos(x0, 0, 0) * bd.extrude(upright_outline(P.BELLY_Z, P.CUP_R), x1 - x0)
    cut = (x0 - 1, x1 + 1)
    plate -= rod_x(P.STATOR_BORE, *cut, P.AXIS_Y, P.AXIS_Z) + rod_x(P.PIN_R + P.LOOSE, *cut, P.PIN_Y, P.PIN_Z)
    plate -= rod_x(P.PHASE_R, *cut, P.PHASE_Y, P.PHASE_Z)
    for a in P.STATOR_ANG:
        plate -= rod_x(P.M3_CLEAR / 2, *cut, *P.on_axis(P.BOLT_R, a))
    for y in P.PLATE_BOLT_Y:
        plate -= rod_x(P.INSERT_R, *cut, y, P.PLATE_BOLT_Z)
    return one(plate)


def upright_l():
    x0, x1 = -P.POD_X0 - P.UPRIGHT_T, -P.POD_X0
    plate = bd.Pos(x0, 0, 0) * bd.extrude(upright_outline(P.FLOOR_Z, P.PLATE_HALF), x1 - x0)
    cut = (x0 - 1, x1 + 1)
    plate -= rod_x(P.BEAR_R, x1 - P.BEAR_T, x1 + 1, P.AXIS_Y, P.AXIS_Z) + rod_x(P.MSHAFT_R + P.SHOULDER, *cut, P.AXIS_Y, P.AXIS_Z)
    plate -= rod_x(P.PIN_R + P.LOOSE, *cut, P.PIN_Y, P.PIN_Z)
    for y in P.FOOT_BOLT_Y:
        plate -= rod_z(P.M2_TAP / 2, P.FLOOR_Z - 1, P.FLOOR_Z + P.FOOT_TAP_L, (x0 + x1) / 2, y)
    # hidden below the lid: only the two feet and a web between them carry load
    half, foot, r = P.WINDOW
    window = span(*cut, P.AXIS_Y - half, P.AXIS_Y + half, P.FLOOR_Z + foot, P.LID_Z0 - 1)
    plate -= bd.fillet(window.edges().filter_by(bd.Axis.X), r)
    plate = bd.fillet(plate.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0], P.FOOT_R)
    return one(plate)


def wbearing():
    x0, x1 = -P.POD_X0 - P.BEAR_T, -P.POD_X0
    return one(rod_x(P.BEAR_R, x0, x1, P.AXIS_Y, P.AXIS_Z) - rod_x(P.MSHAFT_R, x0 - 1, x1 + 1, P.AXIS_Y, P.AXIS_Z))


# ------------------------------------------------------------------------------------------------ rotor (disc frame)
def disc_xy(world_deg, r):
    """Disc-frame (x, y) of a point at `world_deg` from +Y towards +Z."""
    a = math.radians(world_deg)
    return -r * math.sin(a), r * math.cos(a)


def weapon():
    """Laser cut disc: two spiral flanks with a tooth step between them, two crescent windows."""
    n, edges = P.FLANK_PTS, []
    pts = lambda k: [bd.Vector(r * math.cos(a), r * math.sin(a)) for a, r in (  # noqa: E731
        (2 * math.pi / P.TEETH * (k + i / n), P.DISC_R - P.TOOTH * (1 - i / n)) for i in range(n + 1))]
    flanks = [pts(k) for k in range(P.TEETH)]
    for k, f in enumerate(flanks):
        edges += [bd.Spline(*f), bd.Line(f[-1], flanks[(k + 1) % P.TEETH][0])]
    face = bd.make_face(bd.Wire(edges))
    roots = [v for v in face.vertices() if abs(math.hypot(v.X, v.Y) - (P.DISC_R - P.TOOTH)) < P.LOOSE]
    face = bd.fillet(roots, P.TOOTH_R)
    web = math.degrees(math.atan2(*reversed(disc_xy(P.PIN_DEG, 1))))   # the web carries the lock pin hole
    for a in (web + 90, web - 90):
        s, m = P.WIN_HALF, math.radians(a)
        arc = lambda r, d0, d1: bd.CenterArc((0, 0), r, d0, d1 - d0)  # noqa: E731
        o, i = arc(P.WIN_R1, a - s, a + s), arc(P.WIN_R0, a - s, a + s)
        win = bd.make_face(bd.Wire([o, bd.Line(o @ 1, i @ 1), i, bd.Line(i @ 0, o @ 0)]))
        face -= bd.fillet(win.vertices(), P.WIN_BLEND)
    disc = bd.Pos(0, 0, -P.DISC_T / 2) * bd.extrude(face, P.DISC_T)
    disc -= rod_z(P.MSHAFT_R + P.SLIP, -P.THRU, P.THRU) + rod_z(P.PIN_R + P.LOOSE, -P.THRU, P.THRU, *disc_xy(P.PIN_DEG, P.PIN_OFF * math.sqrt(2)))
    for a in P.BELL_ANG:
        x, y = disc_xy(a, P.BOLT_R)
        disc -= rod_z(P.M3_CLEAR / 2, -P.THRU, P.THRU, x, y)
        disc -= bd.Pos(x, y, -P.DISC_T / 2 + (P.CSK_K + P.CSK_GAP) / 2) * bd.Cone(P.CSK_R + P.CSK_GAP, P.M3_CLEAR / 2, P.CSK_K + P.CSK_GAP)
    return one(disc)


def whub():
    """Black printed spacer between the bell and the disc."""
    z0, z1 = P.DISC_T / 2, P.DISC_T / 2 + P.HUB_T
    hub = rod_z(P.WHUB_R, z0, z1) - rod_z(P.MSHAFT_R + P.SLIP, 0, P.THRU)
    for a in P.BELL_ANG:
        hub -= rod_z(P.M3_CLEAR / 2, 0, P.THRU, *disc_xy(a, P.BOLT_R))
    return one(hub)


# ------------------------------------------------------------------------------------------------ forks
def bracket_r():
    """Fork bracket: flange on the pod's front wall, two lugs outside the tines, a spacer between them; the tines' tongues
    sit in slots of the flange, so one cross bolt only has to hold them in."""
    y0, y1 = P.POD_Y, P.POD_Y + P.LUG_L
    part = span(P.BR_X0, P.BR_X1, y0, y0 + P.BR_T, P.BR_Z0, P.BR_Z1)
    part = bd.fillet(part.edges().filter_by(bd.Axis.Y), P.BR_CORNER_R)
    half = P.TINE_T / 2
    a, b = P.TINE_X[0] - half, P.TINE_X[1] + half
    for x0, x1 in ((a - P.LUG_T, a), (b, b + P.LUG_HEAD)):
        lug = span(x0, x1, y0, y1, P.LUG_Z0, P.LUG_Z1)
        part += bd.fillet([e for e in lug.edges().filter_by(bd.Axis.X) if e.center().Y > y0 + 1], P.LUG_CORNER_R)
    part += span(a, b, y0, y1, P.PIVOT_Z - P.SPACER_H / 2, P.PIVOT_Z + P.SPACER_H / 2)
    # the flange reaches down behind the lugs, so their roots are rounded all the way
    part += span(a - P.LUG_T - P.ROOT, b + P.LUG_HEAD + P.ROOT, y0, y0 + P.BR_T, P.LUG_Z0, P.BR_Z1 - P.BR_CORNER_R)
    part = soften_closed(one(part), P.SOFT_R, passes=3)
    for x in P.TINE_X:
        gap = half + P.TINE_FIT                                # tongue slot, open below, its end drilled round
        part -= span(x - gap, x + gap, y0 + P.BR_T, y1 + 1, P.LUG_Z0 - 1, P.BR_Z1)
        part -= span(x - gap, x + gap, y0 - 1, y0 + P.BR_T + 1, P.LUG_Z0 - 1, P.TONGUE_Z1 - half) + rod_y(P.SOFT_R, y0 - 1, y0 + P.BR_T + 1, x, P.TONGUE_Z1 - half)
    bolt = rod_x(P.M2_CLEAR / 2, a - P.LUG_T, b + P.LUG_HEAD, P.PIVOT_Y, P.PIVOT_Z)
    bolt += rod_x(P.INSERT_R, a - P.LUG_T - 1, a - P.LUG_T + P.INSERT_L, P.PIVOT_Y, P.PIVOT_Z)     # heat-set insert, bolt tension seats it
    cone = bd.Cone(P.INSERT_R, P.M2_CLEAR / 2, P.INSERT_CONE)
    bolt += bd.Pos(a - P.LUG_T + P.INSERT_L + P.INSERT_CONE / 2, P.PIVOT_Y, P.PIVOT_Z) * bd.Rot(0, 90, 0) * cone
    for x in P.BR_SCREW_X:
        bolt += rod_y(P.M2_CLEAR / 2, y0 - 1, y1, x, P.BR_SCREW_Z)
    return one(part - bolt)


def tine(x):
    """Laser cut steel tine: tongue into the bracket, deep root between the lugs, slim nose with the photo's step."""
    lerp = lambda t: P.TINE_ROOT_Y1 + t * (P.TIP_Y - P.TINE_ROOT_Y1)  # noqa: E731
    z_hi, z_lo = P.PIVOT_Z + P.TINE_HI, P.PIVOT_Z + P.TINE_LO
    top = lambda t: z_hi + t * (P.TIP_Z + P.NOSE_H + P.STEP_D - z_hi)  # noqa: E731
    s, e = P.STEP_AT, P.STEP_AT + P.STEP_L
    pts = [(P.TONGUE_Y, z_lo), (P.TINE_ROOT_Y1, z_lo), (lerp(1), P.TIP_Z), (lerp(1), top(1) - P.STEP_D),
           (lerp(e), top(e) - P.STEP_D), (lerp(s), top(s)), (P.TINE_ROOT_Y1, z_hi), (P.TINE_ROOT_Y0, z_hi), (P.TINE_ROOT_Y0, P.TONGUE_Z1), (P.TONGUE_Y, P.TONGUE_Z1)]
    part = extrude_yz(pts, x - P.TINE_T / 2, x + P.TINE_T / 2)
    inner = [k for k in part.edges().filter_by(bd.Axis.X)
             if min((k.center() - bd.Vector(x, *c)).length for c in ((lerp(e), top(e) - P.STEP_D), (P.TINE_ROOT_Y0, z_hi))) < P.LOOSE]
    return one(bd.fillet(inner, P.STEP_R) - rod_x(P.M2_BOLT / 2, x - P.TINE_T, x + P.TINE_T, P.PIVOT_Y, P.PIVOT_Z))


# ------------------------------------------------------------------------------------------------ wheels, lead
def wheel():
    """22 mm wheel, ribbed tyre, printed hub with a D bore (axle frame, axis = X)."""
    w = P.WHEEL_W / 2
    bore = rod_x(P.SHAFT_R, -w - 1, w + 1) & span(-P.THRU, P.THRU, -2, 2, -P.SHAFT_R - P.BORE_SQUEEZE, P.SHAFT_FLAT)
    body = rod_x(P.WHEEL_R, -w, w)
    for side in (-1, 1):                                        # lightened: rim, 3 mm web, hub
        x0, x1 = sorted((side * P.WEB_T / 2, side * (w + 1)))
        body -= rod_x(P.RIM_R, x0, x1) - rod_x(P.HUB_R, x0, x1)
    for k in range(P.TREADS):
        body -= bd.Rot(360 / P.TREADS * k, 0, 0) * bd.Pos(0, 0, P.WHEEL_R) * bd.Box(P.THRU, P.TREAD_W, 2 * P.TREAD_D)
    return one(body - bore)


def lead_wire():
    """Lead pair with a knot (cable tie) under the lid, so a tug never reaches the solder joints."""
    x, y, z = P.LEAD_BASE
    knot, bend = P.LID_Z0 - P.LOOSE, z + P.LEAD_BEND
    wire = rod(P.LEAD_R, (x, y, knot - P.KNOT_L), (x, y, bend)) + rod(P.LEAD_R, (x, y, bend), P.SLEEVE_A)
    return one(wire + bd.Pos(x, y, bend) * bd.Sphere(P.LEAD_R) + rod_z(P.KNOT_R, knot - P.KNOT_L, knot, x, y))


def lead_sleeve():
    """Heat-shrink from the wires to the plug, hollow only where the drawn wire end reaches into it."""
    a = bd.Vector(*P.SLEEVE_A)
    wire = bd.Plane(a, z_dir=a - bd.Vector(P.LEAD_X, P.LEAD_Y, P.TOP_Z + P.LEAD_BEND)) * bd.Circle(P.LEAD_R)
    return one(rod(P.SLEEVE_R, P.SLEEVE_A, P.SLEEVE_B) - bd.extrude(wire, P.LEAD_BEND, both=True))


def lead_plug():
    a, b = bd.Vector(*P.SLEEVE_B), bd.Vector(*P.PLUG_B)
    return one(bd.extrude(bd.Plane(a, x_dir=(0, 1, 0), z_dir=b - a) * bd.Rectangle(P.PLUG_H, P.PLUG_W), (b - a).length))


PARTS = {"chassis": chassis, "lid_r": lid_r, "lid_l": lid_l, "upright_r": upright_r, "upright_l": upright_l, "wbearing": wbearing,
         "weapon": weapon, "whub": whub, "wheel": wheel,
         "bracket_r": bracket_r, "bracket_l": lambda: flip(bracket_r()),
         "tine_r0": lambda: tine(P.TINE_X[0]), "tine_r1": lambda: tine(P.TINE_X[1]),
         "tine_l0": lambda: tine(-P.TINE_X[0]), "tine_l1": lambda: tine(-P.TINE_X[1]),
         "lead_wire": lead_wire, "lead_sleeve": lead_sleeve, "lead_plug": lead_plug}
