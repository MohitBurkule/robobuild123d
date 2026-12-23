"""Vampire parts, one function per made part."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_z(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def one(shape):
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def mirrored_outline(right):
    """Closed outline from its right half, listed front to rear or rear to front."""
    return right + [(-x, y) for x, y in reversed(right) if abs(x) > 1e-9]


def sheet(points, z0, t, r=P.CUT_R):
    """Cut plate: outline with every corner rounded to `r`."""
    face = bd.make_face(bd.Polyline(*points, close=True))
    face = bd.fillet(face.vertices(), r) if r else face
    return bd.Pos(0, 0, z0) * bd.extrude(face, t, dir=(0, 0, 1))


def cross(p, u, q, v):
    """Point where the lines p + s u and q + t v meet."""
    d = u[0] * v[1] - u[1] * v[0]
    s = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / d
    return (p[0] + s * u[0], p[1] + s * u[1])


def inset(d):
    """Right half of the wall outline moved inward by d: [T, A, B, C, rear centre]."""
    pts = [P.T, P.A, P.B, P.C, (0.0, P.C[1])]
    lines = []
    for p, q in zip(pts, pts[1:]):
        n = P.inward(p, q)
        lines.append(((p[0] + n[0] * d, p[1] + n[1] * d), P.unit(p, q)))
    out = [lines[0][0]]
    out += [cross(*lines[i], *lines[i + 1]) for i in range(len(lines) - 1)]
    return out + [(0.0, P.C[1] + d)]


# ------------------------------------------------------------------------------------------------ sheet parts
def facet_frame(p, q, s):
    """Frame on the outer face of facet p -> q, `s` along it: x along the facet, y inward, z up from the wall's foot."""
    u, n = P.unit(p, q), P.inward(p, q)
    o = (p[0] + u[0] * s, p[1] + u[1] * s, P.WALL_Z0)
    return bd.Plane(origin=o, x_dir=(u[0], u[1], 0), z_dir=(0, 0, 1)), n


def foot(p, q, at):
    """(tab folded in under the carbon, slot cleared for it) for the screw at `at`."""
    u, n = P.unit(p, q), P.inward(p, q)
    s = (at[0] - p[0]) * u[0] + (at[1] - p[1]) * u[1]
    depth = (at[0] - p[0]) * n[0] + (at[1] - p[1]) * n[1]
    pl, _ = facet_frame(p, q, s)
    sy = 1 if pl.y_dir.X * n[0] + pl.y_dir.Y * n[1] > 0 else -1
    t, ro, h = P.WALL_T, P.WALL_R + P.WALL_T, P.TAB_HALF
    bend = rod_x(ro, -h, h, sy * ro, ro) - rod_x(P.WALL_R, -h - 1, h + 1, sy * ro, ro)
    bend &= span(-h, h, 0, sy * ro, 0, ro)
    lap = span(-h, h, sy * ro, sy * (depth + P.TAB_EDGE), 0, t)
    tab = bend + lap - rod_z(P.HOLES[at] / 2, -1, t + 1, 0, sy * depth)
    slot = span(-h - t, h + t, -sy, sy * (t + 0.01), -1, ro)
    keep = span(-h, h, 0, sy * t, ro - 0.01, ro + 0.5)
    return pl * tab, pl * slot, pl * keep


def wall():
    """Folded aluminium wall: six creases, front facets cut down to the tips, four feet under the carbon."""
    out, inn = inset(0.0), inset(P.WALL_T)
    face = bd.make_face(bd.Polyline(*(mirrored_outline(out) + list(reversed(mirrored_outline(inn)))), close=True))
    band = bd.extrude(face, P.WALL_H, dir=(0, 0, 1))
    band = one(bd.Pos(0, 0, P.WALL_Z0) * band)
    for pts, r in ((inn, P.WALL_R), (out, P.WALL_R + P.WALL_T)):
        ends = [(s * x, y) for x, y in pts[1:4] for s in (1, -1)]
        es = [e for e in band.edges().filter_by(bd.Axis.Z) if any(math.dist((e.center().X, e.center().Y), v) < 0.01 for v in ends)]
        band = band.fillet(r, es)
    # front facets slope from the crease to the tip
    pl, _ = facet_frame(P.A, P.T, 0)
    ln = math.dist(P.A, P.T)
    prof = bd.make_face(bd.Polyline((P.CREASE_FLAT, P.WALL_H), (ln + 1, P.TIP_H), (ln + 1, P.WALL_H + 1), (P.CREASE_FLAT, P.WALL_H + 1), close=True))
    side = bd.Plane(origin=pl.origin, x_dir=pl.x_dir, z_dir=pl.x_dir.cross(bd.Vector(0, 0, 1)))
    band -= both(bd.extrude(side * prof, 4, both=True))
    for p, q, at in ((P.A, P.T, P.FRONT_NUT), (P.B, P.C, P.STANDOFF)):
        tab, slot, _k = foot(p, q, at)
        band = band - both(slot) + both(tab)
    return one(band)


def base():
    """Carbon base plate with the bat-wing front."""
    edge = inset(P.WALL_T + P.BASE_GAP)
    x0, r = P.WHEEL_X0 - 2.0, P.WHEEL_D / 2 + 1.5
    slot = [(edge[1][0], P.AXLE_Y + r), (x0, P.AXLE_Y + r), (x0, P.AXLE_Y - r), (edge[2][0], P.AXLE_Y - r)]
    front = list(reversed(P.BASE_FRONT))
    right = [*front, edge[0], *slot, edge[2], edge[3]]
    if P.AXLE_Y + r < edge[1][1]:
        right.insert(len(front) + 1, edge[1])
    p = sheet(mirrored_outline(right), P.BASE_Z0, P.BASE_T)
    z = (P.BASE_Z0 - 1, P.BASE_Z1 + 1)
    for (x, y), d in P.HOLES.items():
        p -= both(rod_z(d / 2, *z, x, y))
    for sy in (1, -1):
        p -= both(rod_z(P.M2_CLEAR / 2, *z, P.EAR_X, P.AXLE_Y + sy * P.EAR_PITCH / 2))
        p -= both(rod_z(P.M3_CLEAR / 2, *z, P.WMOTOR_HOLE, P.MOTOR_Y + sy * P.WMOTOR_HOLE))
        p -= rod_z(P.M2_CLEAR / 2, *z, P.SW_X, P.SW_Y + sy * P.SW_HOLE)
    p -= rod_z(P.WMOTOR_SHAFT_R + 0.5, *z, 0, P.MOTOR_Y)
    lever = bd.Pos(P.SW_X, P.SW_Y, z[0]) * bd.extrude(bd.RectangleRounded(P.LEVER[1], P.LEVER[0], P.CUT_R), z[1] - z[0])
    return one(p - lever)


def plate():
    """Clear polycarbonate top with its two legs folded down beside the motor."""
    e = inset(P.WALL_T + P.PLATE_GAP)
    right = [P.MOTOR_EDGE, (P.LEG_X0, P.LEG_Y), (P.LEG_X1, P.LEG_Y), (P.LEG_X1, P.BLOCK_Y), (P.NOTCH_X, P.BLOCK_Y),
             (P.NOTCH_X, P.NOTCH_Y0), (e[2][0], P.NOTCH_Y0), e[2], e[3]]
    face = bd.make_face(bd.Polyline(*mirrored_outline(right), close=True))
    keep = [v for v in face.vertices() if abs(v.Y - P.LEG_Y) > 0.01]
    face = bd.fillet(keep, P.CUT_R)
    p = bd.Pos(0, 0, P.PLATE_Z0) * bd.extrude(face, P.PLATE_T, dir=(0, 0, 1))
    p -= both(rod_z(P.M3_CLEAR / 2, P.PLATE_Z0 - 1, P.PLATE_Z1 + 1, *P.STANDOFF))
    # leg: bend about an axis along X under the plate's edge, then straight down at LEG_DEG
    t, ri = P.PLATE_T, P.PLATE_R
    cz = P.PLATE_Z0 - ri
    a = math.radians(P.LEG_DEG)
    ring = rod_x(ri + t, P.LEG_X0, P.LEG_X1, P.LEG_Y, cz) - rod_x(ri, P.LEG_X0 - 1, P.LEG_X1 + 1, P.LEG_Y, cz)
    wedge = bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(
        (P.LEG_Y, cz), (P.LEG_Y, cz + 9), (P.LEG_Y + 9 * math.tan(a / 2), cz + 9),
        (P.LEG_Y + 9 * math.sin(a), cz + 9 * math.cos(a)), close=True)), 60)
    start = cz + ri * math.cos(a)
    length = (start - P.LEG_END_Z) / math.sin(a)
    strip = span(P.LEG_X0, P.LEG_X1, 0, length, ri, ri + t)
    strip = bd.Pos(0, P.LEG_Y, cz) * bd.Rot(-P.LEG_DEG, 0, 0) * strip
    return one(p + both((ring & wedge) + strip))


# ------------------------------------------------------------------------------------------------ weapon
def bar():
    """Asymmetric bar in its own frame: +X the long arm, balanced by the short paddle."""
    top = [(P.ARM_L, P.FLARE_W2), (P.FLARE_U, P.ARM_W2), (-P.PAD_U0, P.ARM_W2), (-P.PAD_U0, P.SHOULDER_W2),
           (-P.PAD_U1, P.PAD_W2), (-P.PAD_U2, P.PAD_W2), (-P.PAD_L, P.PAD_END_W2)]
    b = sheet(top + [(x, -y) for x, y in reversed(top)], 0, P.BAR_T)
    z = (-1, P.BAR_T + 1)
    b -= rod_z(P.STUB_R + P.EPS, *z)
    for s in (1, -1):
        b -= rod_z(P.LOCATE_R, *z, s * P.LOCATE_U)
        for v in (1, -1):
            b -= rod_z(P.M2_CLEAR / 2, *z, s * P.BAR_SCREW, v * P.BAR_SCREW)
    return one(b)


def shim():
    s = rod_z(P.SHIM_R, 0, P.SHIM_T) - rod_z(P.STUB_R + P.EPS, -1, 1)
    for u in (1, -1):
        for v in (1, -1):
            s -= rod_z(P.M2_CLEAR / 2, -1, 1, u * P.BAR_SCREW, v * P.BAR_SCREW)
    return one(s)


def shaft():
    """The motor's own hollow shaft, its end turned down and cut flush with the bar as in the photos."""
    z0, z1 = P.BASE_Z1 + 0.3 - P.BAR_Z, -P.SHIM_T
    return one(rod_z(P.WMOTOR_SHAFT_R, z0, z1) + rod_z(P.STUB_R, z0 + 4, P.BAR_T) - rod_z(P.SHAFT_ID / 2, z0 - 1, z1 - 2))


# ------------------------------------------------------------------------------------------------ drive
def bracket():
    """Moulded gearmotor bracket: arch over the gearbox, its face screwed to the outboard cheek, two ears."""
    w = P.GB_W / 2 + P.GAP + P.BR_WALL
    z0, z1 = P.BASE_Z1, P.BASE_Z1 + P.BR_H
    y = P.AXLE_Y
    b = span(P.BR_X0, P.BR_X1, y - w, y + w, z0, z1)
    b = one(b).fillet(P.CUT_R, one(b).edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1])
    for s in (1, -1):
        ey = y + s * P.EAR_PITCH / 2
        b += rod_z(P.EAR_R, z0, z0 + P.EAR_T, P.EAR_X, ey) + span(P.EAR_X - P.EAR_R, P.EAR_X + P.EAR_R, y, ey, z0, z0 + P.EAR_T)
    gx1 = P.MOTOR_X + P.GB_FACE + P.EPS
    half, top = P.GB_W / 2 + P.GAP, P.AXLE_Z + P.GB_H / 2 + P.GAP
    b -= span(P.BR_X0 - 1, gx1, y - half, y + half, z0 - 1, top)
    b -= rod_x(P.BUSH_R + P.FIT, gx1 - 1, P.BR_X1 + 1, y, P.AXLE_Z)
    for s in (1, -1):
        b -= rod_x(P.FACE_CLEAR / 2, gx1 - 1, P.BR_X1 + 1, y + s * P.FACE_SCREW, P.AXLE_Z)
    for s in (1, -1):
        b -= rod_z(P.M2_CLEAR / 2, z0 - 1, z0 + P.EAR_T + 1, P.EAR_X, y + s * P.EAR_PITCH / 2)
    return one(b)


def hub():
    """Printed wheel hub, axle frame: rim, web and a boss with a D bore."""
    h = P.WHEEL_W / 2
    ring = rod_x(P.HUB_R, -h, h) - rod_x(P.HUB_R - P.RIM_T, -h - 1, h + 1)
    body = ring + rod_x(P.HUB_R - P.RIM_T / 2, h - P.WEB_T, h) + rod_x(P.BOSS_R, -h, h)
    r = P.SHAFT_R + P.BORE_FIT
    bore = rod_x(r, -h - 1, h + 1) & span(-h - 1, h + 1, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(body - bore)


def tyre():
    """Fine-ribbed rubber tyre."""
    r1, h = P.WHEEL_D / 2, P.WHEEL_W / 2
    band = rod_x(r1 - P.RIB_H, -h, h)
    width = math.pi * r1 / P.RIB_N
    rib = span(-h, h, -width / 2, width / 2, r1 - 2 * P.RIB_H, r1) & rod_x(r1, -h, h)
    for k in range(P.RIB_N):
        band += bd.Rot(360 * k / P.RIB_N, 0, 0) * rib
    return one(band - rod_x(P.HUB_R, -h - 1, h + 1))


# ------------------------------------------------------------------------------------------------ inside
def standoff():
    z = (P.BASE_Z1, P.PLATE_Z0)
    return one(rod_z(P.STANDOFF_R, *z, *P.STANDOFF) - rod_z(P.M3_TAP / 2, z[0] - 1, z[1] + 1, *P.STANDOFF))


def corners(cx, cy, size, legs, hold, skip=()):
    """Four L posts from the deck to the carbon round a box part, and `hold` = [(x, y)] pads that press on its top."""
    hx, hy, t = size[0] / 2 + P.GAP, size[1] / 2 + P.GAP, P.POST_T
    z = (P.BASE_Z1 + 0.05, P.DECK_Z1)
    posts = None
    for sx in (1, -1):
        for sy in (1, -1):
            if (sx, sy) in skip:
                continue
            p = span(cx + sx * hx, cx + sx * (hx + t), cy + sy * (hy + t), cy + sy * (hy - legs), *z)
            p += span(cx + sx * (hx - legs), cx + sx * (hx + t), cy + sy * hy, cy + sy * (hy + t), *z)
            posts = p if posts is None else posts + p
    for x, y in hold:
        posts += rod_z(P.POST_T, P.BASE_Z1 + size[2] + P.GAP, P.DECK_Z1, x, y)
    return posts


def frame(x0, x1, y0, y1, w=P.RAIL_W):
    z = (P.DECK_Z0, P.DECK_Z1)
    return span(x0, x1, y0, y1, *z) - span(x0 + w, x1 - w, y0 + w, y1 - w, z[0] - 1, z[1] + 1)


def cradle():
    """Printed cradle: a flat frame against the clear plate, corner posts and pads round battery, receiver and ESC."""
    t = P.POST_T + P.GAP
    bx, by = P.BAT[0] / 2 + t, P.BAT[1] / 2 + t
    c = frame(-bx, bx, P.BAT_Y - by, P.BAT_Y + by)
    ry0 = P.BAT_Y + by - P.RAIL_W
    ry1 = P.RX_Y + P.RX[1] / 2 + t
    c += frame(P.RX_X - P.RX[0] / 2 - t, P.ESC_X + P.ESC[0] / 2 + t, ry0, ry1)
    rail = P.RAIL_W / 2
    mid = (P.RX_X + P.RX[0] / 2 + P.ESC_X - P.ESC[0] / 2) / 2
    c += span(mid - 2 * rail, mid + 2 * rail, ry0, ry1, P.DECK_Z0, P.DECK_Z1)
    e = P.POST_T
    c += corners(0, P.BAT_Y, P.BAT, P.POST_LEG, [(s * (P.BAT[0] / 2 - e), P.BAT_Y + v * (P.BAT[1] / 2 - e)) for s in (1, -1) for v in (1, -1)])
    c += corners(P.RX_X, P.RX_Y, P.RX, P.POST_LEG / 2, [(P.RX_X + s * (P.RX[0] / 2 - e), P.RX_Y + P.RX[1] / 2 - e) for s in (1, -1)]
                 + [(P.RX_X + P.RX[0] / 2 - e, P.RX_Y - P.RX[1] / 2 + e)])
    c += corners(P.ESC_X, P.ESC_Y, P.ESC, P.POST_LEG / 2, [(P.ESC_X + s * (P.ESC[0] / 2 - e), P.ESC_Y + P.ESC[1] / 2 - e)  for s in (1, -1)], skip=((1, -1),))
    stop = P.ESC_X + P.ESC[0] / 2 + P.GAP
    c += span(stop, stop + e, P.ESC_Y - e, P.ESC_Y + e, P.BASE_Z1 + 0.05, P.DECK_Z1)   # stop between the ESC's bat and signal leads
    # collars on the two standoffs locate it
    x, y = P.STANDOFF
    r = P.STANDOFF_R + P.GAP
    arm = span(0, x, y - rail, y + rail, P.DECK_Z0, P.DECK_Z1) - span(0, bx - P.RAIL_W, y - 9, y + 9, 0, 99)
    collar = rod_z(r + P.COLLAR_W, P.DECK_Z1 - 3, P.DECK_Z1, x, y)
    c += both(arm + collar)
    c -= both(rod_z(r, 0, 99, x, y))
    return one(c)


def left(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {"base": base, "wall": wall, "plate": plate, "bar": bar, "shim": shim, "shaft": shaft, "bracket_r": bracket, "bracket_l": left(bracket),
         "hub_r": hub, "hub_l": left(hub), "tyre": tyre, "standoff_r": standoff, "standoff_l": left(standoff), "cradle": cradle}
