"""Vanquish parts, one function per made part. Halves and lids are drawn outboard = +X and mirrored for the left side."""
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


def columns(key):
    """Lid screw bosses: front, rear ear, inboard."""
    fx, fy = P.LID_FRONT[key]
    low = P.LID_Z0 - P.INSERT_L - P.WALL
    front = rod_z(P.BOSS, P.DECK_Z if key == "r" else low, P.LID_Z0, fx, fy)
    front += span(fx - P.BOSS, fx + P.BOSS, fy, P.FRONT_Y - P.WALL / 2, low, P.LID_Z0) if key == "l" else span(fx, P.FORK_FACE, fy - P.BOSS, fy, P.DECK_Z, P.LID_Z0)
    rx, ry = P.LID_REAR
    rear = rod_z(P.BOSS, P.BELLY_Z, P.LID_Z0, rx, ry) + span(rx - P.BOSS, rx + P.BOSS, ry, P.REAR_Y + P.WALL / 2, P.BELLY_Z, P.LID_Z0)
    ix, iy = P.LID_IN
    return front + rear + rod_z(P.BOSS, P.DECK_Z, P.LID_Z0, ix, iy) + span(ix - P.BOSS, ix + P.BOSS, P.REAR_Y + P.WALL / 2, iy, P.DECK_Z, P.LID_Z0)


def cradle():
    """Motor: pads under it, a front rib, a stop behind it."""
    z = P.AXLE_Z - P.MOTOR_HH - P.FIT
    x0, x1 = P.MOTOR_BACK, P.WHEEL_FACE - P.WALL
    front = P.AXLE_Y + P.MOTOR_HW + P.FIT
    pads = span(x1 - 6 * P.WALL, x1 - 3 * P.WALL, P.REAR_Y + P.WALL, front, P.DECK_Z, z) + \
        span(x0 + 2 * P.WALL, x0 + 5 * P.WALL, P.REAR_Y + P.WALL, front, P.DECK_Z, z)
    rib = span(x0 + 2 * P.WALL, x1, front, front + 1.0, P.DECK_Z, P.AXLE_Z + 1.0)
    stop = span(x0 - P.FIT - 2 * P.WALL, x0 - P.FIT, P.REAR_Y + P.WALL, P.AXLE_Y - 1.0, P.DECK_Z, P.AXLE_Z + 2.0)
    return pads + rib + stop


def half(key):
    x0 = P.X0_R if key == "r" else P.X0_L
    head = x0 + P.HEAD_R_T if key == "r" else P.HEAD_L_OUT
    shell = plan(outline(), P.BELLY_Z, P.LID_Z0) + gusset(P.BELLY_Z, P.LID_Z0)
    room = plan(outline(P.WALL), P.DECK_Z, P.TOP_Z) + gusset(P.DECK_Z, P.LID_Z0 + P.EPS / 5, P.WALL)
    body = shell - room
    body += columns(key) + cradle()
    body += span(P.FORK_FACE - P.EPS, P.FIN_X, P.FIN_Y1, P.FIN_Y0, P.BELLY_Z, P.LID_Z0)
    body += span(P.X0_R, P.STRIP_X, P.REAR_Y, P.UP_KNEE[0] - P.RAIL_T, P.LID_Z0, P.TOP_Z)
    body += rail() + upright(P.X0_R, P.STRIP_X, head) + lugs()
    body += fork_boss()
    body -= bore(key, head)
    # wheel shaft drops in from the top
    body -= rod_x(P.SLOT_HW, P.WHEEL_FACE - 2 * P.WALL, P.WHEEL_FACE + P.EPS, P.AXLE_Y, P.AXLE_Z)
    body -= span(P.WHEEL_FACE - 2 * P.WALL, P.WHEEL_FACE + P.EPS, P.AXLE_Y - P.SLOT_HW, P.AXLE_Y + P.SLOT_HW, P.AXLE_Z, P.TOP_Z + P.EPS)
    for y, z in P.FORK_SCREWS:
        body -= rod_x(P.INSERT_R, P.FORK_FACE - P.FORK_SCREW_L, P.FORK_FACE + P.EPS, y, z)
    for x, y in (P.LID_FRONT[key], P.LID_REAR, P.LID_IN):
        body -= rod_z(P.INSERT_R, P.LID_Z0 - P.LID_SCREW_L, P.LID_Z0 + P.EPS, x, y)
    for x in P.LUG_X:
        body -= rod_x(P.LUG_HOLE, x - P.LUG_T, x + P.LUG_T, P.LUG_Y, P.LUG_Z)
    body -= rod_x(P.PIN_R, 0, 2 * P.STRIP_X, *P.EAR)
    body -= span(0, P.X0_R + 2 * P.WALL, P.CHAN_Y0, P.CHAN_Y1, P.DECK_Z, P.CHAN_Z1)         # wires to the beam
    if key == "l":
        body -= span(0, x0, -2 * P.FORK_TIP_Y, 2 * P.FORK_TIP_Y, 0, 2 * P.AXIS_Z)
        body = switch_seat(body)
    else:
        body -= rod_x(P.PHASE_R, 0, 2 * P.STRIP_X, *P.PHASE_HOLE)
    return beam(body, key, x0)


def bore(key, head):
    y, z = P.AXIS_Y, P.AXIS_Z
    if key == "r":
        cut = rod_x(P.SHAFT_R, 0, head + P.EPS, y, z)
        for by, bz in base_holes():
            cut += rod_x(P.M2_CLEAR / 2, 0, head + P.EPS, by, bz)
            cut += rod_x(P.M2_CLEAR - P.FIT, head - 2.0, head + P.EPS, by, bz)
        return cut
    return (rod_x(P.FLANGE_R + P.FLANGE_ROOM, 0, P.BODY_HALF + P.FLANGE_T + P.GAP, y, z) + rod_x(P.LIP_R, 0, P.HEAD_L_OUT, y, z)
            + rod_x(P.BEARING_R, P.BEAR_IN, P.HEAD_L_OUT + P.EPS, y, z) + rod_x(P.NUT_ROOM_R, P.BEAR_OUT, P.HEAD_L_OUT + P.EPS, y, z))


def base_holes():
    """Motor base screws, motor rolled so its leads leave downwards: the 12 mm pair stands upright, the 16 mm pair lies level."""
    a, b = (d / 2 for d in P.BASE_PCD)
    return [(P.AXIS_Y, P.AXIS_Z + a), (P.AXIS_Y, P.AXIS_Z - a), (P.AXIS_Y + b, P.AXIS_Z), (P.AXIS_Y - b, P.AXIS_Z)]


def switch_seat(body):
    """Pocket open through the belly: the flange screws up against its roof, the lever hangs inside it."""
    hx, hy = P.SW_W / 2 + P.GAP, P.SW_L / 2 + P.GAP
    x, y = P.SW_X, P.SW_Y
    roof = P.SW_SEAT + 2 * P.WALL
    body += span(x - hx - P.WALL, x + hx + P.WALL, y - hy - P.WALL, y + hy + P.WALL, P.BELLY_Z, roof)
    body -= span(x - hx, x + hx, y - hy, y + hy, 0, P.SW_SEAT)
    body -= span(x - hx, x + hx, y - P.SW_BODY_L / 2 - P.GAP, y + P.SW_BODY_L / 2 + P.GAP, 0, P.LID_Z0)
    for s in (1, -1):
        body -= rod_z(P.M2_TAP / 2, 0, roof + P.EPS, x, y + s * P.SW_HOLE)
    return body


def beam(body, key, x0):
    """Rear lap joint: the left half carries the lower layer, the right half the upper one, wires run between them."""
    end = -(P.X0_L if key == "r" else P.X0_R) + P.FIT
    if key == "l":
        low = span(end, x0 + P.EPS, P.REAR_Y, P.BEAM_Y1, P.BELLY_Z, P.LAP_Z)
        low -= span(end - P.EPS, x0 + P.WALL, P.CHAN_Y0, P.CHAN_Y1, P.DECK_Z, P.LAP_Z + P.EPS)
        for s in (1, -1):
            low -= rod_z(P.M25_TAP / 2, P.BELLY_Z + P.WALL / 2, P.LAP_Z + P.EPS, s * P.BEAM_SCREW_X, P.BEAM_SCREW_Y)
        return one(body + low)
    top = span(end, x0 + P.EPS, P.REAR_Y, P.BEAM_Y1, P.LAP_Z + P.FIT / 3, P.LID_Z0)
    top -= span(end - P.EPS, x0 + P.WALL, P.CHAN_Y0, P.CHAN_Y1, P.LAP_Z, P.CHAN_Z1)
    for s in (1, -1):
        top -= rod_z(P.M25_CLEAR / 2, P.LAP_Z, P.TOP_Z, s * P.BEAM_SCREW_X, P.BEAM_SCREW_Y)
    return one(body + top)


def lid(key):
    g = P.FIT
    mx, _ = P.RAIL_MID
    back = lambda x: P.UP_KNEE[0] + (P.FRONT_Y - P.UP_KNEE[0]) * (x - P.X0_R) / (P.GUSSET_X - P.X0_R) - P.RAIL_T - g  # noqa: E731
    x, y = P.CORNER
    pts = [(P.STRIP_X + g, P.REAR_Y), (P.STRIP_X + g, back(P.STRIP_X)), (P.GUSSET_X + g, back(P.GUSSET_X)), (P.GUSSET_X + g, P.FRONT_Y),
           (x, P.FRONT_Y), (P.FORK_FACE, y), (P.FIN_X, P.FIN_Y0), (P.FIN_X, P.FIN_Y1), (P.WHEEL_FACE, P.FIN_Y1), (P.WHEEL_FACE, P.REAR_Y)]
    body = plan(pts, P.LID_Z0, P.TOP_Z)
    rx, ry = P.LID_REAR
    body += rod_z(P.BOSS, P.LID_Z0, P.TOP_Z, rx, ry) + span(rx - P.BOSS, rx + P.BOSS, ry, P.REAR_Y + P.EPS, P.LID_Z0, P.TOP_Z)
    if key == "r":      # ribs hold the pack down
        for s in (1, -1):
            c = P.BAT_X + s * P.BAT_L / 4
            body += span(c - P.WALL / 2, c + P.WALL / 2, P.BAT_Y - P.BAT_W / 3, P.BAT_Y + P.BAT_W / 3, P.BAT_Z + P.BAT_H / 2 + P.FIT, P.LID_Z0)
    else:
        c = P.RX_X
        for s in (1, -1):
            body += span(c + s * P.RX_L / 4 - P.WALL / 2, c + s * P.RX_L / 4 + P.WALL / 2, P.RX_Y - P.RX_W / 3, P.RX_Y + P.RX_W / 6, P.RX_Z + P.RX_H / 2 + P.FIT, P.LID_Z0)
    for sx, sy in (P.LID_FRONT[key], P.LID_REAR, P.LID_IN):
        body -= rod_z(P.M2_CLEAR / 2, 0, P.TOP_Z + P.EPS, sx, sy)
    return one(body)


# ------------------------------------------------------------------------------------------------ weapon
def blade():
    """4 mm steel: long hooked arm, heavy short lobe with the second hook, bored to press over the motor bell."""
    v = [[bd.Vector(y, z) for y, z in pts] for pts in (P.EDGE[1:], P.BELLY, P.HEEL, P.NAPE, P.TIP)]
    edges = [bd.Line(bd.Vector(*P.EDGE[0]), v[0][0])] + [bd.Spline(*pts) for pts in v]
    face = bd.make_face(edges)
    body = bd.Pos(P.BLADE_X0, P.AXIS_Y, P.AXIS_Z) * bd.extrude(bd.Plane.YZ * face, P.BLADE_T)
    return one(body - rod_x(P.BELL_R, P.BLADE_X0 - 1, P.BLADE_X1 + 1, P.AXIS_Y, P.AXIS_Z))


def bell_holes():
    return [P.polar(P.BELL_PCD / 2, 45 + 90 * k) for k in range(4)]


def prop_shaft():
    """M5 prop shaft with a flange that bolts to the bell face."""
    y, z, x = P.AXIS_Y, P.AXIS_Z, -P.BODY_HALF
    body = rod_x(P.FLANGE_R, x, x - P.FLANGE_T, y, z) + rod_x(P.SHOULDER_R, x, x - P.FLANGE_T - P.SHOULDER_T, y, z)
    body += rod_x(P.SHAFT_R, x, -P.SHAFT_OUT, y, z)
    body -= rod_x(1.05, x + P.EPS, -P.SHAFT_OUT - P.EPS, y, z)
    for dy, dz in bell_holes():
        body -= rod_x(P.M2_CLEAR / 2, x + P.EPS, x - P.FLANGE_T - P.EPS, y + dy, z + dz)
        cone = bd.Pos(x - P.FLANGE_T + 0.55, y + dy, z + dz) * bd.Rot(0, 90, 0) * bd.Cone(2.05, 0.95, 1.1)
        body -= cone + rod_x(2.05, x - P.FLANGE_T, x - 2 * P.FLANGE_T - P.SHOULDER_T, y + dy, z + dz)
    return one(body)


def bearing():
    y, z = P.AXIS_Y, P.AXIS_Z
    return one(rod_x(P.BEARING_R, -P.BEAR_IN, -P.BEAR_OUT, y, z) - rod_x(P.SHAFT_R, 0, -P.SHAFT_OUT, y, z))


def nut():
    hexa = bd.RegularPolygon(P.NUT_AF / math.sqrt(3), 6)
    body = bd.Pos(-P.BEAR_OUT, P.AXIS_Y, P.AXIS_Z) * bd.Rot(0, -90, 0) * bd.extrude(hexa, P.NUT_H)
    return one(body - rod_x(P.SHAFT_R, 0, -P.SHAFT_OUT, P.AXIS_Y, P.AXIS_Z))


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
