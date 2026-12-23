"""Vanquish parts, one function per made part. Halves and lids are drawn outboard = +X and mirrored for the left side.
Rotor parts are drawn about the weapon axis, everything else in world coordinates."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side(points, x0, x1):
    """(y, z) outline extruded along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def plan(points, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def skin(*sections):
    """Ruled solid through (x, (y, z) outline) sections."""
    wires = [bd.Plane.YZ.offset(x) * bd.make_face(bd.Polyline(*pts, close=True)) for x, pts in sections]
    return bd.loft(wires, ruled=True)


def one(shape):
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def flip(shape):
    return bd.mirror(shape, bd.Plane.YZ)


# ------------------------------------------------------------------------------------------------ halves
def outline(inset=0.0):
    """Pod plan outside the gusset; `inset` moves every wall inwards."""
    i = inset
    x, y = P.CORNER
    k = i * math.tan(math.radians(22.5))
    return [(P.X0_R + i, P.FRONT_Y - i), (x - k, P.FRONT_Y - i), (P.FORK_FACE - i, y - k), (P.FORK_FACE - i, P.FIN_Y1 + i),
            (P.WHEEL_FACE - i, P.FIN_Y1 + i), (P.WHEEL_FACE - i, P.REAR_Y + i), (P.X0_R + i, P.REAR_Y + i)]


def gusset(z0, z1, inset=0.0):
    """Front wall sweeping forward to the foot of the upright, below the deck."""
    (ty, tz), (ky, kz) = P.UP_TOE, P.UP_KNEE
    lean = (ky - ty) / (kz - tz)
    a = [(ty + lean * (z0 - tz) - inset, z0), (ty + lean * (z1 - tz) - inset, z1), (-P.FRONT_Y, z1), (-P.FRONT_Y, z0)]
    b = [(P.FRONT_Y - inset, z0), (P.FRONT_Y - inset, z1), (-P.FRONT_Y, z1), (-P.FRONT_Y, z0)]
    return skin((P.X0_R + inset, a), (P.GUSSET_X, b))


def rail():
    """Swept rail from the head of the upright down to the front of the deck."""
    (ky, kz), (ny, nz), t = P.UP_KNEE, P.UP_NECK, P.RAIL_T
    mx, mz = P.RAIL_MID
    f = (mx - P.X0_R) / (P.GUSSET_X - P.X0_R)
    my = ky + (P.FRONT_Y - ky) * f
    lean = (ny - ky) / (nz - kz)
    top = P.TOP_Z
    return skin((P.X0_R, [(ky, kz), (ny, nz), (ny - t, nz), (ky - t, kz)]),
                (mx, [(my, kz), (my + lean * (mz - kz), mz), (my + lean * (mz - kz) - t, mz), (my - t, kz)]),
                (P.GUSSET_X, [(P.FRONT_Y, kz), (P.FRONT_Y, top), (P.FRONT_Y - t, top), (P.FRONT_Y - t, kz)]))


def upright(x0, web_out, head_out):
    pts = [P.UP_TOE, P.UP_KNEE, P.UP_NECK, (P.AXIS_Y, P.AXIS_Z), (P.AXIS_Y - P.HEAD_R / 2, P.AXIS_Z + P.HEAD_R * math.cos(math.radians(30))),
           P.UP_BACK, P.UP_HEEL, (P.UP_HEEL[0], P.UP_TOE[1])]
    web = side(pts, x0, web_out)
    ear_foot = side([(P.EAR[0], P.EAR[1] + P.EAR_R), (P.EAR[0] + P.HEAD_R, P.EAR[1] + P.EAR_R), P.UP_BACK, (P.EAR[0] - P.EAR_R, P.EAR[1])], x0, web_out)
    ear = rod_x(P.EAR_R, x0, web_out, *P.EAR)
    return web + ear_foot + ear + rod_x(P.HEAD_R, x0, head_out, P.AXIS_Y, P.AXIS_Z)


def lugs():
    body = None
    for x in P.LUG_X:
        a, b = x - P.LUG_T / 2, x + P.LUG_T / 2
        y0 = P.FRONT_Y + P.EPS
        t = side([(y0, P.LUG_Z - P.LUG_R + P.EPS), (P.LUG_Y, P.LUG_Z - P.LUG_R), (P.LUG_Y + P.LUG_R, P.LUG_Z), (P.LUG_Y, P.LUG_Z + P.LUG_R), (y0, P.LUG_Z + 2 * P.LUG_R)], a, b)
        t += rod_x(P.LUG_R, a, b, P.LUG_Y, P.LUG_Z)
        body = t if body is None else body + t
    return body


def fork_boss():
    y0 = min(y for y, _ in P.FORK_SCREWS) - P.BOSS
    y1 = max(y for y, _ in P.FORK_SCREWS) + P.BOSS
    return span(P.FORK_FACE - P.WALL - P.INSERT_L, P.FORK_FACE, y0, y1, P.DECK_Z, P.LID_Z0)


def lid_points(key):
    return P.LID_FRONT[key], P.LID_REAR, P.LID_IN


def columns(key):
    """Lid screw bosses: front corner, rear ear, inboard behind the front wall."""
    (fx, fy), (rx, ry), (ix, iy) = lid_points(key)
    b, low = P.BOSS, P.LID_Z0 - P.LID_SCREW_L - P.WALL
    if key == "r":
        front = rod_z(b, P.DECK_Z, P.LID_Z0, fx, fy) + span(fx, P.FORK_FACE, fy - b, fy, P.DECK_Z, P.LID_Z0)
    else:
        front = rod_z(b, low, P.LID_Z0, fx, fy) + span(fx - b, fx + b, fy, P.FRONT_Y - P.WALL / 2, low, P.LID_Z0)
    rear = rod_z(b, P.BELLY_Z, P.LID_Z0, rx, ry) + span(rx - b, rx + b, ry, P.REAR_Y + P.WALL / 2, P.BELLY_Z, P.LID_Z0)
    inner = rod_z(b, P.DECK_Z if key == "r" else low, P.LID_Z0, ix, iy)
    return front + rear + inner + span(P.FLAP_X1 - P.EPS, ix, iy - b / 2, iy + b / 2, low, P.LID_Z0)


def cradle():
    """Motor: pads under it, ribs before and behind it, a stop at its back that also ends the battery box."""
    z = P.AXLE_Z - P.MOTOR_HH - P.FIT
    x0, x1 = P.MOTOR_BACK, P.WHEEL_FACE - P.WALL
    front, rear = P.AXLE_Y + P.MOTOR_HW + P.FIT, P.AXLE_Y - P.MOTOR_HW - P.FIT
    pads = None
    for x in (x1 - 5 * P.WALL, x0 + 4 * P.WALL):
        pad = span(x - P.WALL, x + P.WALL, P.REAR_Y + P.WALL / 2, front + P.EPS, P.DECK_Z - P.EPS, z)
        pads = pad if pads is None else pads + pad
    ribs = span(x0 + 3 * P.WALL, x1 + P.EPS, front, front + P.WALL, P.DECK_Z - P.EPS, P.AXLE_Z + 1.0) + \
        span(x0 + 3 * P.WALL, x1 + P.EPS, P.REAR_Y + P.EPS, rear, P.DECK_Z - P.EPS, P.AXLE_Z + 1.0)
    stop = span(P.BAT_HX, x0 - P.FIT, P.AXLE_Y - P.MOTOR_HW, P.AXLE_Y + P.MOTOR_HW, P.BELLY_Z, P.STOP_TOP)
    return pads + ribs + stop


def lane_turn(z0, z1, wall=0.0):
    """Where the wire lane runs past the pack and opens into the pod behind the motor."""
    return span(P.BAT_HX - P.WALL, P.LANE_X1 + wall, P.BOX_Y0 + P.WALL - wall, P.REAR_Y + P.WALL + P.EPS, z0, z1)


def box_room(z0, z1):
    """Inside of the battery box and its wire lane."""
    room = span(-2 * P.BAT_HX, P.BAT_HX, P.BAT_Y1 - P.BAT_W - P.FIT, P.BAT_Y1 + P.FIT, z0, z1)
    return room + span(-2 * P.BAT_HX, P.BAT_HX, P.BOX_Y0 + P.WALL, P.BAT_Y, z0, z1)


def lane_ribs(z0, z1):
    """Stubs behind the pack; wires pass over or under them."""
    y1 = P.BAT_Y1 - P.BAT_W - P.FIT
    return [span(s * P.LANE_RIB_X - P.WALL / 2, s * P.LANE_RIB_X + P.WALL / 2, P.BOX_Y0 + P.WALL / 2, y1, z0, z1) for s in (1, -1)]


def box_part(lower, inner):
    """This half's layer of the battery box, reaching right through the other half (at negative x)."""
    z0, z1 = (P.BELLY_Z, P.LAP_Z - P.LAP_GAP / 2) if lower else (P.LAP_Z + P.LAP_GAP / 2, P.ROOF_Z1)
    r0, r1 = (P.DECK_Z, P.LAP_Z + P.EPS) if lower else (P.LAP_Z - P.EPS, P.ROOF_Z0)
    far = -(P.BAT_HX - P.FIT)
    body = span(far, inner, P.BOX_Y0, P.BOX_Y1, z0, z1) - box_room(r0, r1)
    rib_z = (P.DECK_Z - P.EPS, P.DECK_Z + P.LANE_T) if lower else (P.ROOF_Z0 - P.LANE_T / 2, P.ROOF_Z0 + P.EPS)
    for rib in lane_ribs(*rib_z):
        body += rib
    f0, f1 = (P.BELLY_Z, P.BELLY_Z + P.FLAP_T) if lower else (P.ROOF_Z0, P.ROOF_Z1)
    body += span(far, -P.FLAP_X0, P.BOX_Y1 - P.WALL / 2, P.FLAP_Y, f0, f1)
    for x, y in P.FLAP_SCREWS:
        body -= rod_z(P.M2_CLEAR / 2, f0 - P.EPS, f1 + P.EPS, -x, y)
        if lower:
            body -= rod_z(P.HEAD_ROOM_R, f0 - P.EPS, f0 + P.HEAD_ROOM_T, -x, y)
    return body - rod_x(P.SWEEP_R, -P.X0_R - P.RUN / 2, P.X0_R, P.AXIS_Y, P.AXIS_Z)


def box_gap(lower):
    """Room for the other half's layer, in this half's frame."""
    g = P.LAP_GAP / 2
    z0, z1 = (P.LAP_Z - g, P.TOP_Z + P.EPS) if lower else (0, P.LAP_Z + g)
    f0, f1 = (P.ROOF_Z0 - P.FIT / 3, P.TOP_Z + P.EPS) if lower else (0, P.BELLY_Z + P.FLAP_T + P.FIT / 3)
    return span(0, P.BAT_HX, P.BOX_Y0 - 1, P.BOX_Y1 + P.FIT, z0, z1) + span(P.FLAP_X0 - P.FIT, P.BAT_HX, P.BOX_Y1, P.FLAP_Y + P.FIT, f0, f1)


def flap_posts(lower):
    """Insert posts the other half's flange screws into: hung from the slot wall, faced by the flange."""
    z0, z1 = (P.ROOF_Z0 - P.FIT / 3 - P.LID_SCREW_L - P.WALL, P.ROOF_Z0 - P.FIT / 3) if lower else \
        (P.BELLY_Z + P.FLAP_T + P.FIT / 3, P.BELLY_Z + P.FLAP_T + P.LID_SCREW_L + P.WALL)
    y0, y1 = P.BOX_Y1 + P.FIT, P.FLAP_Y
    post = span(P.X0_R + P.EPS, P.FLAP_X1, y0, y1, z0, z1)
    for x, y in P.FLAP_SCREWS:
        post -= rod_z(P.INSERT_R, z0 + P.WALL if lower else z0 - P.EPS, z1 + P.EPS if lower else z1 - P.WALL, x, y)
    return post


def pod(key):
    """Closed walls and floor of one pod, with the roof strip beside the upright."""
    shell = plan(outline(), P.BELLY_Z, P.LID_Z0) + gusset(P.BELLY_Z, P.LID_Z0)
    shell -= plan(outline(P.WALL), P.DECK_Z, P.TOP_Z) + gusset(P.DECK_Z, P.LID_Z0 + P.EPS / 5, P.WALL)
    shell += lane_turn(P.BELLY_Z, P.ROOF_Z1, P.WALL)
    shell += columns(key) + cradle()
    shell += span(P.FORK_FACE - P.EPS, P.FIN_X, P.FIN_Y1, P.FIN_Y0, P.BELLY_Z, P.LID_Z0)
    shell += plan(lid_front(P.X0_R, P.BAT_HX, P.BOX_Y0, -P.RAIL_T / 2), P.ROOF_Z0, P.ROOF_Z1)
    return shell


def rail_back(x):
    """Rear face of the swept rail at outboard x."""
    return P.UP_KNEE[0] + (P.FRONT_Y - P.UP_KNEE[0]) * (x - P.X0_R) / (P.GUSSET_X - P.X0_R) - P.RAIL_T


def lid_front(x0, x1, y0, g=0.0):
    return [(x0, y0), (x0, rail_back(x0) - g), (x1, rail_back(x1) - g), (x1, y0)]


def half(key):
    lower = key == "l"
    x0 = P.X0_L if lower else P.X0_R
    head = P.HEAD_L_OUT if lower else x0 + P.HEAD_R_T
    body = pod(key) + rail() + upright(P.X0_R, P.STRIP_X, head) + lugs() + fork_boss()
    if key == "r":
        body = switch_seat(body) + esc_rack() - rod_x(P.PHASE_R, 0, 2 * P.STRIP_X, *P.PHASE_HOLE)
    body -= box_gap(lower) + box_room(P.DECK_Z, P.ROOF_Z0) + lane_turn(P.DECK_Z, P.ROOF_Z0)
    body += flap_posts(lower)
    body -= bore(key, head)
    # wheel shaft drops in from the top
    x_in, x_out = P.WHEEL_FACE - 2 * P.WALL, P.WHEEL_FACE + P.EPS
    body -= rod_x(P.SLOT_HW, x_in, x_out, P.AXLE_Y, P.AXLE_Z)
    body -= span(x_in, x_out, P.AXLE_Y - P.SLOT_HW, P.AXLE_Y + P.SLOT_HW, P.AXLE_Z, P.TOP_Z + P.EPS)
    for y, z in P.FORK_SCREWS:
        body -= rod_x(P.INSERT_R, P.FORK_FACE - P.INSERT_L - 1.0, P.FORK_FACE + P.EPS, y, z)
    for x, y in lid_points(key):
        body -= rod_z(P.INSERT_R, P.LID_Z0 - P.LID_SCREW_L, P.LID_Z0 + P.EPS, x, y)
    for x in P.LUG_X:
        body -= rod_x(P.LUG_HOLE, x - P.LUG_T, x + P.LUG_T, P.LUG_Y, P.LUG_Z)
    body -= rod_x(P.PIN_R, 0, 2 * P.STRIP_X, *P.EAR)
    if lower:
        body -= span(0, x0, -2 * P.FORK_TIP_Y, 2 * P.FORK_TIP_Y, 0, 2 * P.AXIS_Z)
    return one(body + box_part(lower, x0 + P.WALL if lower else P.BAT_HX))


def bore(key, head):
    y, z = P.AXIS_Y, P.AXIS_Z
    if key == "r":
        cut = rod_x(P.SHAFT_R, 0, head + P.EPS, y, z)
        for by, bz in base_holes():
            cut += rod_x(P.M2_CLEAR / 2, 0, head + P.EPS, by, bz) + rod_x(P.HEAD_ROOM_R, head - P.BASE_SINK, head + P.EPS, by, bz)
        return cut
    return (rod_x(P.LIP_R, 0, P.HEAD_L_OUT, y, z) + rod_x(P.BEARING_R, P.BEAR_IN, P.HEAD_L_OUT + P.EPS, y, z)
            + rod_x(P.NUT_ROOM_R, P.BEAR_OUT, P.HEAD_L_OUT + P.EPS, y, z))


def base_holes():
    """Motor base screws on the 12 mm circle; the motor is rolled so its leads leave downwards."""
    r = P.BASE_PCD / 2
    return [(P.AXIS_Y, P.AXIS_Z + r), (P.AXIS_Y, P.AXIS_Z - r)]


def switch_seat(body):
    """Pocket open through the belly: the flange screws up against its roof, the lever hangs inside it."""
    hx, hy, bx = P.SW_L / 2 + P.GAP, P.SW_W / 2 + P.GAP, P.SW_BODY_L / 2 + P.GAP
    x, y, w, roof = P.SW_X, P.SW_Y, P.WALL, P.SW_SEAT + 2 * P.WALL
    body += span(x - hx - w, x + hx + w, y - hy - w, y + hy + w, P.BELLY_Z, roof)
    body -= span(x - hx, x + hx, y - hy, y + hy, 0, P.SW_SEAT) + span(x - bx, x + bx, y - hy, y + hy, 0, roof + P.EPS)
    for s in (1, -1):
        body -= rod_z(P.M2_TAP / 2, 0, roof + P.EPS, x + s * P.SW_HOLE, y)
    return body


def esc_rack():
    """The weapon ESC stands on edge between the switch pocket and this rib, with a low stop at each end."""
    x0, x1 = P.ESC_X - P.ESC_L / 2 - P.FIT, P.ESC_X + P.ESC_L / 2 + P.FIT
    y0, y1 = P.SW_FRONT - P.EPS, P.ESC_Y + P.ESC_H / 2 + P.FIT
    rack = span(x0 + 2 * P.WALL, x1 - 2 * P.WALL, y1, y1 + P.WALL, P.DECK_Z - P.EPS, P.ESC_RIB_Z)
    for a, b in ((x0 - P.WALL, x0), (x1, x1 + P.WALL)):
        rack += span(a, b, y0, y1 + P.WALL, P.DECK_Z - P.EPS, P.DECK_Z + P.STOP_RISE)
    return rack


def lid_ribs(key):
    """Two ribs under the lid that hold the board of this pod down."""
    x, y, dx, dy, top = (P.ESC_X, P.ESC_Y, P.ESC_L / 4, P.ESC_H / 2, P.ESC_Z + P.ESC_W / 2) if key == "r" else \
        (P.RX_X, P.RX_Y - P.RX_W / 6, P.RX_L / 4, P.RX_W / 6, P.RX_Z + P.RX_H / 2)
    return [span(x + s * dx - P.WALL / 2, x + s * dx + P.WALL / 2, y - dy, y + dy, top + P.FIT, P.LID_Z0 + P.EPS) for s in (1, -1)]


def lid(key):
    x, y = P.CORNER
    a, b = P.BAT_HX + P.FIT, P.GUSSET_X + P.FIT
    bx, by = P.LANE_X1 + P.WALL + P.FIT, P.REAR_Y + P.WALL + P.EPS + P.FIT      # clears the roof of the wire lane
    pts = [(bx, P.REAR_Y), (bx, by), (a, by), *lid_front(a, b, P.REAR_Y, P.FIT)[1:3], (b, P.FRONT_Y), (x, P.FRONT_Y), (P.FORK_FACE, y), (P.FIN_X, P.FIN_Y0),
           (P.FIN_X, P.FIN_Y1), (P.WHEEL_FACE, P.FIN_Y1), (P.WHEEL_FACE, P.REAR_Y)]
    body = plan(pts, P.LID_Z0, P.TOP_Z)
    rx, ry = P.LID_REAR
    body += rod_z(P.BOSS, P.LID_Z0, P.TOP_Z, rx, ry) + span(rx - P.BOSS, rx + P.BOSS, ry, P.REAR_Y + P.EPS, P.LID_Z0, P.TOP_Z)
    for rib in lid_ribs(key):
        body += rib
    for sx, sy in lid_points(key):
        body -= rod_z(P.M2_CLEAR / 2, 0, P.TOP_Z + P.EPS, sx, sy)
    return one(body)


# ------------------------------------------------------------------------------------------------ weapon
def blade():
    """Steel plate: long hooked arm, heavy short lobe with the second hook, bored to press over the motor bell."""
    v = [[bd.Vector(y, z) for y, z in pts] for pts in (P.EDGE[1:], P.BELLY, P.HEEL, P.NAPE, P.TIP)]
    edges = [bd.Line(bd.Vector(*P.EDGE[0]), v[0][0])] + [bd.Spline(*pts) for pts in v]
    face = bd.make_face(edges)
    body = bd.Pos(P.BLADE_X0, 0, 0) * bd.extrude(bd.Plane.YZ * face, P.BLADE_T)
    return one(body - rod_x(P.BELL_R, P.BLADE_X0 - 1, P.BLADE_X1 + 1))


def prop_shaft():
    """The motor's shaft in one piece: 2 mm through the stator, shoulder on the bell face, hollow M5 thread outside."""
    x = -P.BODY_HALF
    body = rod_x(P.CORE_R, P.BODY_HALF, x) + rod_x(P.SHOULDER_R, x, x - P.SHOULDER_T) + rod_x(P.SHAFT_R, x - P.SHOULDER_T, -P.SHAFT_OUT)
    return one(body - rod_x(P.CORE_R, -P.BEAR_OUT, -P.SHAFT_OUT - P.EPS))


def bearing():
    y, z = P.AXIS_Y, P.AXIS_Z
    return one(rod_x(P.BEARING_R, -P.BEAR_IN, -P.BEAR_OUT, y, z) - rod_x(P.SHAFT_R, 0, -P.SHAFT_OUT, y, z))


def nut():
    hexa = bd.RegularPolygon(P.NUT_AF / math.sqrt(3), 6)
    return one(bd.Pos(-P.BEAR_OUT, 0, 0) * bd.Rot(0, -90, 0) * bd.extrude(hexa, P.NUT_H) - rod_x(P.SHAFT_R, 0, -P.SHAFT_OUT))


# ------------------------------------------------------------------------------------------------ forks and wheels
def fork():
    body = side(P.FORK_LINE, P.FORK_X - P.FORK_T / 2, P.FORK_X + P.FORK_T / 2)
    crook = [e for e in body.edges().filter_by(bd.Axis.X) if any(math.hypot(e.center().Y - y, e.center().Z - z) < P.FIT for y, z in (P.FORK_LINE[1], P.FORK_LINE[2], P.FORK_LINE[6], P.FORK_LINE[11]))]
    body = body.solids()[0].fillet(P.BLEND, crook)
    for y, z in P.FORK_SCREWS:
        body -= rod_x(P.M2_CLEAR / 2, P.FORK_FACE - 1, P.FORK_FACE + 2 * P.FORK_T, y, z)
    return one(body)


def hub():
    """White wheel core, bowl open outboard, D bore. Axle frame, outboard = +X."""
    h = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -h, h) - rod_x(P.BOWL_R, -h + P.HUB_WEB, h + P.EPS)
    r = P.DSHAFT_R - 0.02
    return one(body - (rod_x(r, -h - 1, h + 1) & span(-h - 1, h + 1, -r, r, -r, P.FLAT_Z - 0.02)))


def tyre():
    h = P.WHEEL_W / 2
    body = rod_x(P.WHEEL_R, -h, h)
    body = body.solids()[0].fillet(P.BLEND, body.edges().filter_by(bd.GeomType.CIRCLE))
    return one(body - rod_x(P.HUB_R, -h - 1, h + 1))


def mirrored(fn, *a):
    return lambda: one(flip(fn(*a)))


PARTS = {
    "half_r": lambda: half("r"), "half_l": mirrored(half, "l"), "lid_r": lambda: lid("r"), "lid_l": mirrored(lid, "l"),
    "blade": blade, "prop_shaft": prop_shaft, "bearing": bearing, "nut": nut,
    "fork_r": fork, "fork_l": mirrored(fork), "hub_r": hub, "hub_l": mirrored(hub), "tyre": tyre,
}
