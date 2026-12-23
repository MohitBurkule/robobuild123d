"""Stronghold made parts, each in world coordinates at rest: build(part="chassis"). Dimensions live in sh_params.py."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import build123d as b  # noqa: E402

import sh_params as P  # noqa: E402

BIG = 200.0
EPS = 0.01


# ---------------------------------------------------------------- helpers
def bx(x0, x1, y0, y1, z0, z1):
    """Box from its extents."""
    return b.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * b.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def prism(pts, x0, x1):
    """Side profile [(y, z), ...] extruded from x0 to x1."""
    face = b.make_face(b.Polyline(*[(x0, y, z) for y, z in pts], close=True))
    return b.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def cyl(p, d, r, length):
    """Cylinder of radius r from point p along direction d."""
    return b.extrude(b.Plane(origin=p, z_dir=d) * b.Circle(r), amount=length)


def cylx(x0, x1, y, z, r):
    return cyl((min(x0, x1), y, z), (1, 0, 0), r, abs(x1 - x0))


def both(shape):
    """The shape and its mirror image across x = 0."""
    return shape + shape.mirror(b.Plane.YZ)


def plate_pt(x, s, out=0.0):
    return (x, *P.on_plate(s, out))


def solid(part):
    s = part.solids()
    return s[0] if len(s) == 1 else part


# ---------------------------------------------------------------- outlines
def body_profile():
    """Side outline of the panels: plate slope in front, flat deck, open wheel bay behind."""
    foot, head = P.on_plate(P.BASE_S), P.on_plate(P.PLATE_LEN)
    return [foot, head, (head[0], P.DECK_Z), (P.PANEL_Y1, P.DECK_Z), (P.PANEL_Y1, P.BASE_Z1)]


def back_of_plate(depth):
    """Half space behind the plane `depth` behind the plate's front face, as a big prism."""
    lo, hi = P.on_plate(-BIG, -depth), P.on_plate(BIG, -depth)
    return prism([lo, hi, (-BIG * 2, hi[1]), (-BIG * 2, lo[1])], -BIG, BIG)


# ---------------------------------------------------------------- parts
def plate():
    w = P.PLATE_W / 2
    body = prism([P.on_plate(0), P.on_plate(P.PLATE_LEN), P.on_plate(P.PLATE_LEN, -P.PLATE_T), P.on_plate(0, -P.PLATE_T)], -w, w)
    for x in (-P.FORK_X, P.FORK_X):
        h = P.SLOT_W / 2
        pl = b.Plane(origin=plate_pt(x, 0), x_dir=(-1, 0, 0), z_dir=P.PLATE_N)
        sk = b.Pos(0, P.SLOT_S / 2) * b.RectangleRounded(P.SLOT_W, P.SLOT_S, P.SLOT_R) + b.Rectangle(2 * h, P.SLOT_S)
        body -= b.extrude(pl * sk, amount=2 * P.PLATE_T, both=True)
    for x, s in P.plate_holes():
        body -= cyl(plate_pt(x, s, P.PLATE_T), [-c for c in P.PLATE_N], P.M2_CLEAR / 2, P.PLATE_T * 3)
    return body


def fork(side=1):
    r = P.FORK_TAB
    by, bz = P.FORK_BOLT
    ty, tz = P.FORK_TIP
    rest = P.BASE_Z1 + P.EASE
    pts = [(ty, tz), (ty, tz + P.FORK_BLUNT), P.FORK_BARB, P.FORK_NOTCH, P.FORK_BEND, P.on_plate(P.SLOT_S - P.PLATE_T * 1.5), (by, bz + r), (by - r, bz + r),
           (by - r, rest), (by + r, rest), P.FORK_HEEL, P.FORK_BELLY]
    x = side * P.FORK_X
    body = prism(pts, x - P.FORK_T / 2, x + P.FORK_T / 2)
    sharp = [e for e in body.edges().filter_by(b.Axis.X) if min(abs(e.center().Y - q[0]) + abs(e.center().Z - q[1])
                                                           for q in (P.FORK_NOTCH, P.FORK_BEND)) < EPS]
    body = b.fillet(sharp, P.PLATE_T / 2)
    return body - cylx(x - P.FORK_T, x + P.FORK_T, by, bz, P.M2_CLEAR / 2)


def foot(side=1):
    root, top = P.on_plate(0), P.on_plate(P.FOOT_S)
    lift = P.on_plate(P.FOOT_S, P.FOOT_PAD_T)
    wedge = prism([(root[0], P.FOOT_TIP_Z), root, top, lift, (P.FOOT_TIP_Y, P.FOOT_TIP_Z + P.FOOT_BLUNT), (P.FOOT_TIP_Y, P.FOOT_TIP_Z)], P.FOOT_X0, P.FOOT_X1)
    s0, s1 = P.FOOT_SCREWS[0][1] - P.FOOT_RIM, P.FOOT_SCREWS[1][1] + P.FOOT_RIM
    pad = prism([P.on_plate(s0), P.on_plate(s1), P.on_plate(s1, P.FOOT_PAD_T), P.on_plate(s0, P.FOOT_PAD_T)],
                P.FOOT_PAD_X, P.FOOT_X0 + 1)
    body = wedge + pad
    for x, s in P.FOOT_SCREWS:
        body -= cyl(plate_pt(x, s, P.FOOT_PAD_T * 2), [-c for c in P.PLATE_N], P.M2_CLEAR / 2, P.FOOT_S)
        body -= cyl(plate_pt(x, s, P.FOOT_PAD_T), P.PLATE_N, P.HEAD_D / 2, P.FOOT_S)
    return body if side > 0 else body.mirror(b.Plane.YZ)


def arms():
    """Both hooks, their crossbar and the shaft roots: one print."""
    h, r, sy, sz = P.ARM_H / 2, P.ELBOW_R, P.SHAFT_Y, P.SHAFT_Z
    ey, x0, x1 = P.ELBOW_Y, P.ARM_X - P.ARM_W / 2, P.ARM_X + P.ARM_W / 2
    cz = sz - r
    bend = (cylx(x0, x1, ey, cz, r + h) - cylx(x0 - 1, x1 + 1, ey, cz, r - h)) & bx(x0, x1, ey, ey + BIG, cz, cz + BIG)
    leg = bx(x0, x1, ey + r - h, ey + r + h, P.TIP_Z + h, cz) + cylx(x0, x1, ey + r, P.TIP_Z + h, h)
    hook = bx(x0, x1, sy, ey, sz - h, sz + h) + bend + leg + cylx(x0, x1, sy, sz, P.ROOT_R)
    top = sz + h - P.GAP
    bar = bx(-x0 - 1, x0 + 1, P.XBAR_Y - P.XBAR_L / 2, P.XBAR_Y + P.XBAR_L / 2, top - P.XBAR_T, top)
    return both(hook) + bar - cylx(-P.SIDE_X, P.SIDE_X, sy, sz, P.SHAFT_D / 2)


def shaft():
    return cylx(P.SHAFT_X0, P.SHAFT_X1, P.SHAFT_Y, P.SHAFT_Z, P.SHAFT_D / 2)


def gear_solid(n, x0, x1, y, z, bore, phase=0.0):
    """Straight-sided spur gear about x."""
    from math import cos, pi, sin
    m = P.GEAR_M
    rp, ro, rf = m * n / 2, m * n / 2 + m * P.GEAR_ADD, m * n / 2 - m * P.GEAR_DED
    pts, p = [], 2 * pi / n
    for i in range(n):
        for f, r in ((-P.TOOTH_ROOT, rf), (-P.TOOTH_TIP, ro), (P.TOOTH_TIP, ro), (P.TOOTH_ROOT, rf)):
            t = (i + f) * p + phase
            pts.append((y + r * cos(t), z + r * sin(t)))
    assert rp > bore
    blank = prism(pts, x0, x1)
    roots = [e for e in blank.edges().filter_by(b.Axis.X) if abs(((e.center().Y - y)**2 + (e.center().Z - z)**2)**0.5 - rf) < EPS]
    return b.fillet(roots, P.GEAR_FILLET) - cylx(x0 - 1, x1 + 1, y, z, bore)


def gear():
    return gear_solid(P.GEAR_N, P.GEAR_X0, P.GEAR_X0 + P.GEAR_T, P.SHAFT_Y, P.SHAFT_Z, P.SHAFT_D / 2, P.gear_phase())


def pinion():
    body = gear_solid(P.PINION_N, P.GEAR_X0, P.GEAR_X0 + P.GEAR_T, P.ARM_MOTOR_Y, P.ARM_MOTOR_Z, P.N10_SHAFT_D / 2, P.pinion_phase())
    return body


def wheel_ring(side, r0, r1, half):
    x = side * P.WHEEL_X
    return cylx(x - half, x + half, P.WHEEL_Y, P.AXLE_Z, r1) - cylx(x - half - 1, x + half + 1, P.WHEEL_Y, P.AXLE_Z, r0)


def tyre(side=1):
    return wheel_ring(side, P.WHEEL_R - P.TYRE_T, P.WHEEL_R, P.WHEEL_W / 2)


def hub(side=1):
    x, ro = side * P.WHEEL_X, P.WHEEL_R - P.TYRE_T
    half = P.WHEEL_W / 2
    body = wheel_ring(side, ro - P.WALL, ro, half) + cylx(x - half, x + half, P.WHEEL_Y, P.AXLE_Z, P.HUB_R)
    web = cylx(x - P.WALL / 2, x + P.WALL / 2, P.WHEEL_Y, P.AXLE_Z, ro - P.WALL / 2)
    r = (P.HUB_R + ro - P.WALL) / 2
    hole = (ro - P.WALL - P.HUB_R) / 2 - 1
    for loc in b.PolarLocations(r, P.SPOKES):
        web -= cylx(x - half, x + half, P.WHEEL_Y + loc.position.X, P.AXLE_Z + loc.position.Y, hole)
    return body + web - dbore(x - half - 1, x + half + 1, P.WHEEL_Y, P.AXLE_Z)


def dbore(x0, x1, y, z):
    """3 mm D bore (flat towards +z, like the catalogue shaft)."""
    r = P.N10_SHAFT_D / 2
    return cylx(x0, x1, y, z, r) - bx(x0, x1, y - r, y + r, z + P.D_FLAT, z + 2 * r)


def lid_outline(t=0.0):
    pts = list(P.LID_PROFILE)
    y0, y1 = P.LID_Y0, P.REAR_Y
    if not t:
        return [(y0, P.DECK_Z)] + pts + [(y1, P.DECK_Z)]
    return ([(y0 - t, P.DECK_Z - 1), (y0 - t, pts[0][1] - t / 2)] + [(y, z - t) for y, z in pts[1:-1]]
            + [(y1 + t, pts[-1][1] - t / 2), (y1 + t, P.DECK_Z - 1)])


def around(at, size, gap, z0, z1):
    """Box over a part footprint grown by `gap` per side."""
    return bx(at[0] - size[0] / 2 - gap, at[0] + size[0] / 2 + gap, at[1] - size[1] / 2 - gap, at[1] + size[1] / 2 + gap, z0, z1)


def lid():
    t = P.WALL
    body = prism(lid_outline(), -P.LID_X, P.LID_X)
    hollow = prism(lid_outline(t), -P.LID_X + t, P.LID_X - t)
    for x, y in P.lid_screws():
        hollow -= cyl((x, y, 0), (0, 0, 1), P.BOSS_D / 2, BIG)
    hollow -= around(P.SWITCH_AT, P.SWITCH, P.FIT + P.STOP_T, 0, BIG)
    body -= hollow + around(P.SWITCH_AT, P.SWITCH, P.FIT, 0, P.SWITCH_AT[2] + P.SWITCH[2] / 2 + P.EASE)
    sx, sy, sz = P.SWITCH_AT
    tabs = bx(sx - P.STOP_T, sx + P.STOP_T, sy - P.SWITCH[1], sy + P.SWITCH[1], sz, BIG)
    tabs -= bx(sx - P.POST, sx + P.POST, sy - P.SWITCH[1] / 2 + P.SWITCH_LIP, sy + P.SWITCH[1] / 2 - P.SWITCH_LIP, 0, BIG)
    body -= around(P.SWITCH_AT, P.SWITCH, P.EASE, 0, BIG) - tabs
    for x, y in P.lid_screws():
        body -= cyl((x, y, 0), (0, 0, 1), P.M2_CLEAR / 2, BIG)
        body -= cyl((x, y, P.DECK_Z + P.LID_SEAT), (0, 0, 1), P.HEAD_D / 2, BIG)
    return body


def wheel_well():
    r = P.WHEEL_R + P.WHEEL_GAP
    return bx(P.MOUNT_X, P.SIDE_X - P.PANEL_T, P.WHEEL_Y - r, P.WHEEL_Y + r, -1, P.DECK_Z * 2)


def esc_stops(gap=0.0):
    """Posts on the belly plate that box in the ESC board, grown by `gap` for the cut in the tub."""
    bxh, top = P.BAT[0] / 2 + P.EASE, P.ESC_AT[2] + P.ESC[2] / 2 + gap
    ex, ew = P.ESC[0] / 2 + P.EASE / 2, P.ESC[1] / 2 + P.EASE / 2
    y = P.ESC_AT[1]
    half = bx(ex - gap, ex + P.STOP_T + gap, y - P.POST / 2 - gap, y + P.POST / 2 + gap, P.BASE_Z0, top)
    for y0, y1 in ((y + ew, y + ew + P.STOP_T), (y - ew - P.STOP_T, y - ew)):
        half += bx(bxh - gap, bxh + P.POST + gap, y0 - gap, y1 + gap, P.BASE_Z0, top)
    return both(half)


def baseplate():
    """Belly plate with the posts that carry the battery, the ESC and the three motors."""
    x, z0, z1 = P.SIDE_X, P.BASE_Z0, P.BASE_Z1
    lip = P.PLATE_Z0 - P.PLATE_T * P.PLATE_N[-1] - P.EASE     # stays below the plate's lower back edge
    body = bx(-x, x, P.REAR_Y, -P.PLATE_T - P.EASE, z0, z1) + bx(-x, x, P.REAR_Y, 0, z0, lip) - both(wheel_well())
    bxh, byh = P.BAT[0] / 2 + P.EASE, P.BAT[1] / 2 + P.EASE
    esc_z = P.ESC_AT[2] - P.ESC[2] / 2 - P.EASE / 2
    ey = P.ESC[1] / 2 - P.POST
    for y in (P.ESC_AT[1] - ey, P.ESC_AT[1] + ey):
        body += both(bx(bxh, bxh + P.STOP_T, y - P.POST / 2, y + P.POST / 2, z0, esc_z))
    body += esc_stops()
    body += bx(-P.POST, P.POST, P.BAT_AT[1] - byh - P.STOP_T, P.BAT_AT[1] - byh, z0, z1 + P.POST)
    fy = P.BAT_AT[1] + byh
    body += bx(-P.POST, P.POST, fy, fy + P.STOP_T, z0, z1 + P.POST)
    under = P.AXLE_Z - P.N10_H / 2 - P.EASE
    for px in P.DRIVE_REST_X:
        body += both(bx(px - P.STOP_T / 2, px + P.STOP_T / 2, P.WHEEL_Y - P.POST, P.WHEEL_Y + P.POST, z0, under))
    gx = P.ARM_MOTOR_X + P.N10_FACE
    body += bx(gx - P.POST, gx - P.STOP_T, P.ARM_MOTOR_Y - P.POST, P.ARM_MOTOR_Y + P.POST, z0, P.ARM_MOTOR_Z - P.N10_H / 2 - P.EASE)
    body -= both(bx(P.FORK_X - P.SLOT_W / 2, P.FORK_X + P.SLOT_W / 2, P.FORK_HEEL_Y, 1, 0, z1 + 1))
    for px, py in P.base_screws():
        body -= cyl((px, py, 0), (0, 0, 1), P.M2_CLEAR / 2, z1 * 2)
        body -= b.Pos(px, py, z0 + P.CSK_K / 2) * b.Cone(P.CSK_D / 2, P.M2_CLEAR / 2, P.CSK_K)
    return body


def inward(x, s, r, depth, start):
    """Cylinder normal to the plate, from `start` to `depth` behind its front face."""
    return cyl(plate_pt(x, s, -start), [-c for c in P.PLATE_N], r, depth - start)


def drive_pocket():
    """Walls round one drive motor, hanging from the deck (left side is the mirror)."""
    t, w = P.POCKET_T, P.N10_W / 2 + P.EASE
    x0, x1 = P.MOTOR_X - P.N10_BACK - P.EASE, P.MOUNT_X - P.WALL
    y, top = P.WHEEL_Y, P.AXLE_Z + P.N10_H / 2 + P.EASE
    low = P.AXLE_Z - P.N10_H / 4
    walls = bx(x0 - t, x1, y - w - t, y + w + t, low, P.DECK_Z - P.SKIN) - bx(x0 - t - 1, x1, y - w, y + w, 0, top)
    walls -= bx(x0 - t - 1, x1, y - w, y + w, top + t, P.DECK_Z)
    end = bx(x0 - t, x0, y - w, y + w, P.ESC_AT[2], top + t)
    return walls + end - bx(x0 - t - 1, x0, y - P.POST, y + P.POST, 0, P.AXLE_Z + P.POST)


def arm_pocket():
    t, w = P.POCKET_T, P.N10_W / 2 + P.EASE
    x0, x1 = P.ARM_MOTOR_X - P.N10_BACK - P.EASE, P.ARM_MOTOR_X + P.N10_FACE + P.EASE
    y, z = P.ARM_MOTOR_Y, P.ARM_MOTOR_Z
    low = P.ESC_AT[2] + P.ESC[2] / 2 + P.EASE
    body = bx(x0 - t, x1 + t, y - w - t, y + w + t, low, P.DECK_Z - P.SKIN) - bx(x0, x1, y - w, y + w, 0, P.DECK_Z)
    body -= bx(x1 - 1, x1 + t + 1, y - P.BUSH_R, y + P.BUSH_R, 0, z) + cylx(x1 - 1, x1 + t + 1, y, z, P.BUSH_R)
    return body - bx(x0 - t - 1, x0 + 1, y - P.POST, y + P.POST, 0, z + P.POST)


def bosses():
    """Two bearing bosses for the arm shaft on the deck."""
    inner = (P.GEAR_X0 + P.GEAR_T + P.GAP, -(P.ARM_X + P.ARM_W / 2 + P.GAP) - P.BOSS_L)
    body = b.Part()
    for x in inner:
        body += cylx(x, x + P.BOSS_L, P.SHAFT_Y, P.SHAFT_Z, P.BOSS_R)
        body += bx(x, x + P.BOSS_L, P.SHAFT_Y - P.BOSS_R, P.SHAFT_Y + P.BOSS_R, P.DECK_Z - P.SKIN, P.SHAFT_Z)
    return body


def insert_bosses():
    """Solid bosses for every heat-set insert, before their bores."""
    r, deep = P.BOSS_D / 2, P.M2_INSERT_L + P.INSERT_DEEP
    body = b.Part()
    for x, s in P.plate_holes():
        body += inward(x, s, r, P.PLATE_T + deep + 1, P.PLATE_T)
    for x, y in P.base_screws():
        body += cyl((x, y, P.BASE_Z1), (0, 0, 1), r, deep + 1)
        wall = P.SIDE_X - P.PANEL_T
        if abs(x) + r > wall - 1:
            sx = 1 if x > 0 else -1
            body += bx(x, sx * wall, y - r, y + r, P.BASE_Z1, P.BASE_Z1 + deep + 1)
        if y - r < P.REAR_Y + P.INSIDE:
            body += bx(x - r, x + r, P.REAR_Y + 1, y, P.BASE_Z1, P.BASE_Z1 + deep + 1)
    for x, y in P.lid_screws():
        body += cyl((x, y, P.DECK_Z - deep - 1), (0, 0, 1), r, deep + 1)
    by, bz = P.FORK_BOLT
    x1 = P.FORK_X - P.FORK_T / 2 - P.EASE
    rib = cylx(P.RIB_X0, x1, by, bz, r) + bx(P.RIB_X0, x1, by, 0, bz - r, bz + r)
    return body + both(rib)


def bores():
    ri, deep = P.M2_INSERT_D / 2, P.M2_INSERT_L + P.INSERT_DEEP
    cut = b.Part()
    for x, s in P.plate_holes():
        cut += inward(x, s, ri, P.PLATE_T + deep, P.PLATE_T - 1)
    for x, y in P.base_screws():
        cut += cyl((x, y, P.BASE_Z1 - 1), (0, 0, 1), ri, deep + 1)
    for x, y in P.lid_screws():
        cut += cyl((x, y, P.DECK_Z - deep), (0, 0, 1), ri, deep + 1)
    by, bz = P.FORK_BOLT
    cut += both(cylx(P.RIB_X0 - 1, P.FORK_X, by, bz, ri))
    cut += both(cylx(P.SIDE_X - P.PANEL_T - 1, P.SIDE_X + 1, by, bz, P.DRIVER_D / 2))
    return cut


def chassis():
    """Tub printed deck down: panels, sloped front wall, deck, motor pockets, guards. Open below (base plate)."""
    x, t = P.SIDE_X, P.WALL
    bay_y = P.WHEEL_Y + P.WHEEL_R + P.WHEEL_GAP
    outer = prism(body_profile(), -x, x) + bx(-P.MOUNT_X, P.MOUNT_X, P.REAR_Y, P.PANEL_Y1 + 1, P.BASE_Z1, P.DECK_Z)
    w = P.PLATE_W / 2 + P.EASE
    end = P.PLATE_LEN + P.EASE
    seat = [P.on_plate(-P.SLOT_W, 1), P.on_plate(end, 1), P.on_plate(end, -P.PLATE_T), P.on_plate(-P.SLOT_W, -P.PLATE_T)]
    outer -= prism(seat, -w, w)
    behind = back_of_plate(P.PLATE_T + P.FRONT_WALL)
    roof = P.DECK_Z - P.SKIN
    cav = both(bx(0, x - P.PANEL_T, bay_y + t, 0, -1, roof)) & behind
    cav += bx(-P.MOUNT_X + t, P.MOUNT_X - t, P.REAR_Y + t, bay_y + t + 1, -1, roof) & behind
    body = outer - cav - both(wheel_well())
    guard = bx(P.SIDE_X - P.PANEL_T, P.GUARD_X, P.REAR_Y - P.TAIL, P.PANEL_Y1 + 1, P.BASE_Z1, P.GUARD_Z)
    body += both(guard)
    body -= bx(-BIG, BIG, -BIG, BIG, -BIG, P.BASE_Z1)
    body -= bx(-w, w, -P.TOE, 1, 0, BIG) + bx(-x, x, -P.TOE / 2, 1, 0, BIG)
    body += both(drive_pocket()) + arm_pocket() + bosses() + (insert_bosses() & behind & bx(-BIG, BIG, -BIG, BIG, P.BASE_Z1, BIG))
    body -= bores()
    mx, mw = P.ARM_MOTOR_X, P.N10_W / 2 + P.EASE
    body -= bx(mx - P.N10_BACK - P.EASE, mx + P.N10_FACE + P.EASE, P.ARM_MOTOR_Y - mw, P.ARM_MOTOR_Y + mw, 0, roof)
    body -= both(bx(P.MOTOR_X - P.N10_BACK - P.EASE, P.MOTOR_X + P.N10_FACE, P.WHEEL_Y - mw, P.WHEEL_Y + mw, 0,
                    P.AXLE_Z + P.N10_H / 2 + P.EASE))
    body -= esc_stops(P.EASE)
    # openings: drive shafts, forks, gear slot, arm shaft, switch and its wires
    y, z, r = P.WHEEL_Y, P.AXLE_Z, P.BUSH_R
    body -= both(cylx(P.MOUNT_X - t - 1, P.MOUNT_X + 1, y, z, r) + bx(P.MOUNT_X - t - 1, P.MOUNT_X + 1, y - r, y + r, 0, z))
    fx, ft = P.FORK_X, P.FORK_T / 2 + P.EASE
    by, bz = P.FORK_BOLT
    body -= both(bx(fx - ft, fx + ft, by - P.FORK_TAB - 1, 1, 0, bz + P.FORK_TAB + P.EASE))
    rg = P.GEAR_M * P.GEAR_N / 2 + P.GEAR_M + P.GAP
    gx = (P.GEAR_X0 - P.GAP, P.GEAR_X0 + P.GEAR_T + P.GAP)
    body -= cylx(*gx, P.SHAFT_Y, P.SHAFT_Z, rg)
    body -= cylx(*gx, P.ARM_MOTOR_Y, P.ARM_MOTOR_Z, P.GEAR_M * P.PINION_N / 2 + P.GEAR_M + P.GAP)
    body -= cylx(-x, x, P.SHAFT_Y, P.SHAFT_Z, P.SHAFT_D / 2 + P.EASE)
    body -= around(P.SWITCH_AT, P.SWITCH, P.EASE, P.SWITCH_AT[2] - P.SWITCH[2] / 2, BIG)
    return body - around(P.SWITCH_AT, P.SWITCH, -P.SWITCH_LIP, roof - 1, BIG)


def build(part="chassis", side=1):
    made = {"plate": plate, "arms": arms, "shaft": shaft, "gear": gear, "pinion": pinion, "lid": lid,
            "baseplate": baseplate, "chassis": chassis}
    sided = {"fork": fork, "foot": foot, "hub": hub, "tyre": tyre}
    return solid(b.Part() + (sided[part](side) if part in sided else made[part]()))
