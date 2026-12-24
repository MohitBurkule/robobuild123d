"""Push Comes to Shove parts, one function per made part."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_z(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def one(shape):
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def left(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


def notches(body):
    """Edges where the material folds inward by a right angle or so."""
    faces = {}
    for f in body.faces():
        for e in f.edges():
            faces.setdefault(e, []).append(f)
    out = []
    for e, fs in faces.items():
        if len(fs) != 2:
            continue
        p = e.position_at(0.5)
        n1, n2 = (f.normal_at(p) for f in fs)
        if n1.get_angle(n2) < P.NOTCH_TURN:
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not fs[0].is_inside(p + u * P.EPS, P.EPS / 10):
            u = u * -1
        if u.dot(n2) > P.EPS:
            out.append(e)
    return out


def soften(body, r=P.SOFT_R):
    """Round every inside corner of a print in one kernel call, leaving out the few edges it refuses together."""
    def rounded(group):
        try:
            new = body.fillet(r, group)
        except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
            return None
        return new if new.is_valid and len(new.solids()) == 1 else None

    best, taken, queue = body, [], [notches(body)]
    while queue:
        group = queue.pop(0)
        new = rounded(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
    return best


# ------------------------------------------------------------------------------------------------ sheet parts
def side():
    """Right side plate: a parallelogram with six screw holes."""
    pts = [P.slope(0), P.slope(P.SLOPE), P.turned(P.slope(0)), P.turned(P.slope(P.SLOPE))]
    face = bd.fillet(bd.make_face(bd.Polyline(*pts, close=True)).vertices(), P.SIDE_T)
    p = bd.Pos(P.HALF_W - P.SIDE_T, 0, 0) * bd.extrude(bd.Plane.YZ * face, P.SIDE_T)
    for y, z in side_holes().values():
        p -= rod_x(P.M2_CLEAR / 2, 0, 2 * P.HALF_W, y, z)
    return one(p)


def side_holes():
    """(y, z) of the six screws of a side: two each in the front plate, the rear plate and the middle tabs."""
    h = {}
    for i, s in enumerate(P.EAR_HOLES):
        h[f"front{i}"] = P.slope(s, P.EAR_N)
        h[f"rear{i}"] = P.turned(h[f"front{i}"])
    for k in ("top", "floor"):
        h[k] = (P.TAB_Y[k], P.TAB_Z[k])
    return h


def folded_cross(t, tongue_y, tab_y, tab_z, z_out, up):
    """Cross-shaped sheet with a tab folded at each wing tip. `z_out` is the outer face, `up` the way the tabs point."""
    ri, ro = t, 2 * t
    flat_x = P.INNER_X - ro
    w0, w1 = P.WING_Y
    right = [(P.TONGUE_W2, tongue_y[1]), (P.TONGUE_W2, w1), (P.INNER_X, w1), (P.INNER_X, w0), (P.TONGUE_W2, w0), (P.TONGUE_W2, tongue_y[0])]
    face = bd.make_face(bd.Polyline(*(right + [(-x, y) for x, y in reversed(right)]), close=True))
    p = bd.extrude(bd.fillet(face.vertices(), P.CUT_R), t, dir=(0, 0, 1))
    y0, y1 = tab_y - P.TAB_W2, tab_y + P.TAB_W2
    p -= both(span(flat_x, 2 * P.HALF_W, y0 - t, y1 + t, -1, t + 1))
    ring = bd.Pos(flat_x, 0, ro) * bd.Rot(90, 0, 0) * (bd.Cylinder(ro, 2 * P.HALF_W) - bd.Cylinder(ri, 4 * P.HALF_W))
    bend = ring & span(flat_x, 2 * P.HALF_W, y0, y1, 0, ro)
    reach = abs(tab_z - z_out)
    flap = span(P.INNER_X - t, P.INNER_X, y0, y1, ro, reach + P.TAB_EDGE)
    corners = [e for e in flap.edges().filter_by(bd.Axis.X) if e.center().Z > ro + P.EPS]
    flap = flap.fillet(2 * t, corners) - rod_x(P.M2_CLEAR / 2, 0, 2 * P.HALF_W, tab_y, reach)
    p = p + both(bend + flap)
    return bd.Pos(0, 0, z_out) * (p if up else bd.mirror(p, bd.Plane.XY))


def cross_lines(z, t):
    """Tongue ends at height z..z+t, just inside the front and rear plates."""
    ends = [P.slope((h - P.Z0) / P.S_DIR[1])[0] for h in (z, z + t)]
    front = min(ends) - 2 * P.FIT
    back = max(P.turned(P.slope((2 * P.MID[1] - h - P.Z0) / P.S_DIR[1]))[0] for h in (z, z + t)) + 2 * P.FIT
    return back, front


def floor():
    p = folded_cross(P.FLOOR_T, cross_lines(P.Z0, P.FLOOR_T), P.TAB_Y["floor"], P.TAB_Z["floor"], P.Z0, True)
    z = (P.Z0 - 1, P.FLOOR_Z + 1)
    for x, y in floor_screws():
        p -= rod_z(P.M2_CLEAR / 2, *z, x, y)
    return one(p - switch_slot())


def switch_slot():
    """Opening for the switch lever through the floor and the pad on it."""
    return bd.Pos(P.SW_X, P.SW_Y, 0) * bd.extrude(bd.RectangleRounded(P.LEVER[1], P.LEVER[0], P.SOFT_R), 2 * P.FLOOR_Z)


def floor_screws():
    """(x, y) of every screw through the floor plate."""
    out = [(s * P.EAR_X, y + v * P.EAR_OFF) for s in (1, -1) for y in P.WHEEL_Y.values() for v in (1, -1)]
    return out + [(P.CR_EAR_X, P.BAY_Y)] + [(P.SW_X, P.SW_Y + v * P.SW_HOLE) for v in (1, -1)]


def top():
    return one(folded_cross(P.TOP_T, cross_lines(P.Z1 - P.TOP_T, P.TOP_T), P.TAB_Y["top"], P.TAB_Z["top"], P.Z1, False))


def wedge():
    """Front plate in the slope's frame (x, s, n), an ear folded back at each side, then set on the side plates' front edges."""
    t, ri, ro = P.WEDGE_T, P.WEDGE_T, 2 * P.WEDGE_T
    s0, s1 = P.EAR_S
    flat_x = P.INNER_X - ro
    p = span(-P.WEDGE_W2, P.WEDGE_W2, P.WEDGE_S0, P.WEDGE_S1, -t, 0)
    p = p.fillet(P.CUT_R, p.edges().filter_by(bd.Axis.Z))
    p -= both(span(flat_x, 2 * P.HALF_W, s0 - t, s1 + t, -2 * t, t))
    ring = bd.Pos(flat_x, 0, ri) * bd.Rot(90, 0, 0) * (bd.Cylinder(ro, 4 * P.SLOPE) - bd.Cylinder(ri, 5 * P.SLOPE))
    ear = span(P.INNER_X - t, P.INNER_X, s0, s1, ri, P.EAR_N + P.EAR_EDGE)
    ear = ear.fillet(ro, [e for e in ear.edges().filter_by(bd.Axis.X) if e.center().Z > ro])
    for s in P.EAR_HOLES:
        ear -= rod_x(P.M2_CLEAR / 2, 0, 2 * P.HALF_W, s, P.EAR_N)
    p += both((ring & span(flat_x, 2 * P.HALF_W, s0, s1, -t, ri)) + ear)
    frame = bd.Plane(origin=(0, P.FRONT_Y, P.Z0), x_dir=(1, 0, 0), z_dir=(0, *P.N_DIR))
    # x to the right and n into the robot leave s pointing down the slope: turn the drawing over
    if frame.y_dir.Z < 0:
        p = bd.mirror(p, bd.Plane.XZ)
    return one(frame * p)


def rear():
    """The front plate again, turned half round about the robot's middle."""
    at = bd.Pos(0, *P.MID)
    return one(at * bd.Rot(180, 0, 0) * bd.Pos(0, -P.MID[0], -P.MID[1]) * wedge())


# ------------------------------------------------------------------------------------------------ drive
def block():
    """White motor block of the front right wheel at y = 0: closed top, cheek for the gearbox face, a screw ear each side."""
    w, z0, z1 = P.BLOCK_W2, P.FLOOR_Z, P.BLOCK_TOP
    b = span(P.BLOCK_X0, P.BLOCK_X1, -w, w, z0, z1)
    b = b.fillet(P.CUT_R, b.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1])
    for s in (1, -1):
        e = s * P.EAR_OFF
        b += rod_z(P.EAR_R, z0, z0 + P.EAR_T, P.EAR_X, e) + span(P.EAR_X - P.EAR_R, P.EAR_X + P.EAR_R, 0, e, z0, z0 + P.EAR_T)
    gx1, half = P.MOTOR_X + P.GB_FACE + P.EPS, P.GB_W / 2 + P.BLOCK_AIR
    b -= span(P.BLOCK_X0 - 1, gx1, -half, half, z0 - 1, z1 - P.BLOCK_WALL)
    b = soften(one(b))
    b -= rod_x(P.BUSH_R + 2 * P.FIT, gx1 - 1, P.BLOCK_X1 + 1, 0, P.AXLE_Z)
    for s in (1, -1):
        b -= rod_x(P.FACE_CLEAR / 2, gx1 - 1, P.BLOCK_X1 + 1, s * P.FACE_SCREW, P.AXLE_Z)
        d = P.FACE_CSK_DEPTH
        b -= bd.Pos(P.BLOCK_X1 - d / 2, s * P.FACE_SCREW, P.AXLE_Z) * bd.Rot(0, 90, 0) * bd.Cone(P.FACE_CSK_D / 2 - d, P.FACE_CSK_D / 2, d)
        b -= rod_z(P.M2_CLEAR / 2, z0 - 1, z0 + P.EAR_T + 1, P.EAR_X, s * P.EAR_OFF)
    return one(b)


def block_at(end):
    return lambda: one(bd.Pos(0, P.WHEEL_Y[end], 0) * block())


def hub():
    """Printed six-spoke wheel hub, axle frame: rim, web and a boss with a D bore."""
    h = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -h, h) - rod_x(P.HUB_R - P.RIM_T, -h - 1, h + 1)
    web = bd.Circle(P.HUB_R - P.RIM_T / 2)
    ring = bd.Circle(P.WINDOW_R1) - bd.Circle(P.WINDOW_R0)
    for k in range(P.WINDOW_N // 2):
        ring -= bd.Rot(0, 0, 360 * k / P.WINDOW_N) * bd.Rectangle(4 * P.HUB_R, P.SPOKE_W)
    web -= bd.fillet(ring.vertices(), 1.0)
    body += bd.Pos(h - P.WEB_T, 0, 0) * bd.extrude(bd.Plane.YZ * web, P.WEB_T) + rod_x(P.BOSS_R, -h, h)
    r = P.SHAFT_R + P.BORE_FIT
    bore = rod_x(r, -h - 1, h + 1) & span(-h - 1, h + 1, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(soften(one(body)) - bore)


def tyre():
    """Ribbed rubber tyre."""
    r1, h = P.WHEEL_D / 2, P.WHEEL_W / 2
    band = rod_x(r1 - P.RIB_H, -h, h)
    width = math.pi * r1 / P.RIB_N
    rib = span(-h, h, -width / 2, width / 2, r1 - 2 * P.RIB_H, r1) & rod_x(r1, -h, h)
    for k in range(P.RIB_N):
        band += bd.Rot(360 * k / P.RIB_N, 0, 0) * rib
    return one(band - rod_x(P.HUB_R, -h - 1, h + 1))


# ------------------------------------------------------------------------------------------------ inside
def cradle():
    """Printed cover that pins battery and receiver to the floor plate: a pocket for each, a screw ear on the left and
    the switch pad on the right."""
    z0 = P.FLOOR_Z + P.FOOT_GAP
    bat_top, rx_top = (P.FLOOR_Z + h + P.GAP for h in (P.BAT[2], P.RX[2]))
    g, w, y = P.GAP, P.CR_WALL, P.BAY_Y

    def pocket(x, size, top, grow=0.0):
        a, b = size[0] / 2 + g + grow, size[1] / 2 + g + grow
        return span(x - a, x + a, y - b, y + b, z0 - (0 if grow else 1), top + (P.CR_DECK if grow else 0))

    c = pocket(P.BAT_X, P.BAT, bat_top, w) + pocket(P.RX_X, P.RX, rx_top, w)
    ear = P.CR_EAR_X
    c += rod_z(P.EAR_R, z0, z0 + P.CR_EAR_T, ear, y) + span(ear, P.CR_X0, y - P.EAR_R, y + P.EAR_R, z0, z0 + P.CR_EAR_T)
    px, half, z1 = P.SW_X, P.SW_HOLE + P.M2_NUT_AF, P.FLOOR_Z + P.SW_PAD
    pad = span(P.CR_X1, px + P.SW_PAD_W2, P.SW_Y - half, P.SW_Y + half, z0, z1)
    c += pad.fillet(P.SW_PAD_W2 / 2, [e for e in pad.edges().filter_by(bd.Axis.Z) if e.center().X > px])
    c = soften(one(c))
    c -= switch_slot() + rod_z(P.M2_CLEAR / 2, z0 - 1, z1 + 1, px, P.SW_Y + P.SW_HOLE) + rod_z(P.M2_CLEAR / 2, z0 - 1, z1 + 1, px, P.SW_Y - P.SW_HOLE)
    c -= pocket(P.BAT_X, P.BAT, bat_top) + pocket(P.RX_X, P.RX, rx_top)
    for s in (1, -1):
        for v in (1, -1):
            cx, cy = P.BAT_X + s * (P.BAT[0] / 2 + g), y + v * (P.BAT[1] / 2 + g)
            c -= span(cx, cx + s * 2 * w, cy - v * P.CORNER, cy, z0 - 1, bat_top)
    # mouths: the battery plug at the front, the receiver's leads front and rear on both sides of a middle post
    b = P.BAT[1] / 2
    c -= span(P.BAT_X - P.BAT_PLUG_W / 2, P.BAT_X + P.BAT_PLUG_W / 2, y + b - 1, y + b + 2 * w, z0 - 1, bat_top)
    a, b = P.RX[0] / 2, P.RX[1] / 2
    for s in (1, -1):
        for v in (1, -1):
            c -= span(P.RX_X + s * P.RX_POST_W / 2, P.RX_X + s * (a + g), y + v * (b - 1), y + v * (b + 2 * w), z0 - 1, rx_top)
    return one(c - rod_z(P.M2_CLEAR / 2, z0 - 1, z0 + P.CR_EAR_T + 1, ear, y))


PARTS = {"floor": floor, "top": top, "side_r": side, "side_l": left(side), "wedge": wedge, "rear": rear, "cradle": cradle,
         "hub_r": hub, "hub_l": left(hub), "tyre": tyre}
for _e in P.WHEEL_Y:
    PARTS[f"block_{_e}r"] = block_at(_e)
    PARTS[f"block_{_e}l"] = left(block_at(_e))
