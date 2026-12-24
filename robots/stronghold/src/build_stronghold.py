"""Stronghold made parts, each in world coordinates at rest: build(part="chassis"). Dimensions live in sh_params.py."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from math import radians, tan  # noqa: E402

import build123d as b  # noqa: E402

import sh_params as P  # noqa: E402
from robot.cad.parts_lib import span as bx  # noqa: E402

BIG = 200.0
EPS = 0.01


# ---------------------------------------------------------------- helpers
def prism(pts, x0, x1):
    """Side profile [(y, z), ...] extruded from x0 to x1."""
    face = b.make_face(b.Polyline(*[(x0, y, z) for y, z in pts], close=True))
    return b.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def cyl(p, d, r, length):
    """Cylinder of radius r from point p along direction d."""
    return b.extrude(b.Plane(origin=p, z_dir=d) * b.Circle(r), amount=length)


def cylx(x0, x1, y, z, r):
    return cyl((min(x0, x1), y, z), (1, 0, 0), r, abs(x1 - x0))


def bore(p, d, r, depth, lead=1.0):
    """Blind hole with a ball end, so its bottom has no notch; starts `lead` before p."""
    axis, p = b.Vector(*d).normalized(), b.Vector(*p)
    end = p + axis * (depth - r)
    return cyl(tuple(p - axis * lead), tuple(axis), r, depth - r + lead) + b.Pos(*end) * b.Sphere(r)


def sunk(p, d):
    """Countersunk seat for an M2 whose head top is flush at p, under a slightly drafted well; opens along d."""
    axis, p = b.Vector(*d).normalized(), b.Vector(*p)
    seat = b.Plane(origin=p - axis * P.CSK_K, z_dir=axis)
    r0, rise = P.CSK_D / 2, 2 * P.BOSS_D
    return (seat * b.Pos(0, 0, P.CSK_K / 2) * b.Cone(P.M2_CLEAR / 2, r0, P.CSK_K)
            + seat * b.Pos(0, 0, P.CSK_K + rise / 2) * b.Cone(r0, r0 + rise * tan(radians(P.CSK_DRAFT)), rise))


def both(shape):
    """The shape and its mirror image across x = 0."""
    return shape + shape.mirror(b.Plane.YZ)


def plate_pt(x, s, out=0.0):
    return (x, *P.on_plate(s, out))


def notches(body):
    """Concave edges: straight or curved inside corners sharper than NOTCH_TURN."""
    faces = {}
    for f in body.faces():
        for e in f.edges():
            faces.setdefault(hash(e), []).append((e, f))
    out = []
    for pair in faces.values():
        if len(pair) != 2:
            continue
        (e, f1), (_, f2) = pair
        p = e.position_at(0.5)
        n1, n2 = f1.normal_at(p), f2.normal_at(p)
        if n1.get_angle(n2) < P.NOTCH_TURN:
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not f1.is_inside(p + u * EPS, EPS / 10):
            u = u * -1
        if u.dot(n2) > EPS:
            out.append(e)
    return out


def soften(body):
    """Round every inside corner of a print in one kernel call, leaving out the few edges it refuses together."""
    def rounded(group):
        try:
            new = body.fillet(P.NOTCH_R, group)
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


def fork_profile():
    r, rest = P.FORK_TAB, P.BASE_Z1 + P.EASE
    (by, bz), (ty, tz) = P.FORK_BOLT, P.FORK_TIP
    top = [(ty, tz), (ty, tz + P.FORK_BLUNT), P.FORK_BARB, P.FORK_NOTCH, P.FORK_BEND, P.on_plate(P.SLOT_S - P.PLATE_T * 1.5),
           (by, bz + r), (by - r, bz + r)]
    return top, [(by - r, rest), (by + r, rest), P.FORK_HEEL, P.FORK_BELLY]


def fork(side=1):
    top, low = fork_profile()
    x = side * P.FORK_X
    body = prism(top + low, x - P.FORK_T / 2, x + P.FORK_T / 2)
    sharp = [e for e in body.edges().filter_by(b.Axis.X) if min(abs(e.center().Y - q[0]) + abs(e.center().Z - q[1])
                                                           for q in (P.FORK_NOTCH, P.FORK_BEND)) < EPS]
    body = b.fillet(sharp, P.PLATE_T / 2)
    return body - cylx(x - P.FORK_T, x + P.FORK_T, *P.FORK_BOLT, P.M2_CLEAR / 2)


def fork_slot():
    """Room for the forks to drop out of the belly: their top edge plus a slip fit, open below."""
    top = [(y, z + P.NOTCH_R + P.EASE) for y, z in fork_profile()[0][4:]]
    top[-1] = (top[-1][0] - P.NOTCH_R - P.EASE, top[-1][1])
    x, w = P.FORK_X, P.FORK_T / 2 + P.EASE
    slot = prism(top + [(top[-1][0], 0), (top[0][0], 0)], x - w, x + w)
    roof = [e for e in slot.edges() if e.center().Z > P.FORK_BOLT[1] - P.FORK_TAB and abs(abs(e.center().X - x) - w) < EPS
            and abs(e.tangent_at(0.5).Z) < 0.9]
    return both(b.fillet(roof, P.NOTCH_R))


def foot(side=1):
    top = P.on_plate(P.FOOT_S)
    lift = P.on_plate(P.FOOT_S, P.FOOT_PAD_T)
    heel = P.on_plate((P.FOOT_TIP_Z - P.PLATE_Z0) / P.PLATE_N[1])
    body = prism([heel, top, lift, P.foot_knee(), (P.FOOT_TIP_Y, P.FOOT_TIP_Z + P.FOOT_BLUNT), (P.FOOT_TIP_Y, P.FOOT_TIP_Z)],
                 P.FOOT_X0, P.FOOT_X1)
    for x, s in P.FOOT_SCREWS:
        body -= cyl(plate_pt(x, s, P.FOOT_PAD_T * 2), [-c for c in P.PLATE_N], P.M2_CLEAR / 2, P.FOOT_S)
        body -= sunk(plate_pt(x, s, P.FOOT_PAD_T), P.PLATE_N)
    return body if side > 0 else body.mirror(b.Plane.YZ)


def arms(aws72=False):
    """Both hooks, their crossbar and the shaft roots: one print. The aws72 frame has round hooks, closer together and off
    centre, with a web between them."""
    h, r, sy, sz = P.ARM_H / 2, P.ELBOW_R, P.SHAFT_Y, P.SHAFT_Z
    ey, x0, x1 = P.ELBOW_Y, P.ARM_X - P.ARM_W / 2, P.ARM_X + P.ARM_W / 2
    cz = sz - r
    bend = (cylx(x0, x1, ey, cz, r + h) - cylx(x0 - 1, x1 + 1, ey, cz, r - h)) & bx(x0, x1, ey, ey + BIG, cz, cz + BIG)
    leg = bx(x0, x1, ey + r - h, ey + r + h, P.TIP_Z + h, cz) + cylx(x0, x1, ey + r, P.TIP_Z + h, h)
    hook = bx(x0, x1, sy, ey, sz - h, sz + h) + bend + leg
    root = cylx(x0, x1, sy, sz, P.ROOT_R)
    bore = cylx(-P.SIDE_X, P.SIDE_X, sy, sz, P.SHAFT_D / 2)
    if aws72:
        hook = solid(hook.clean())
        rims = [e for e in hook.edges() if any(abs(e.center().X - x) < EPS and abs(e.bounding_box().size.X) < EPS for x in (x0, x1))
                and e.center().Y > sy + EPS]
        hook = b.fillet(rims, P.AWS72_ROUND) + root
        left, right = P.AWS72_ARM_X
        mid = sz - P.AWS72_WEB_T / 2
        web = bx(left, right, P.AWS72_WEB_Y, P.XBAR_Y, mid, mid + P.AWS72_WEB_T) + bx(left, right, P.XBAR_Y - P.XBAR_L / 2, P.XBAR_Y, mid, mid + P.XBAR_T)
        return b.Pos(left - P.ARM_X) * hook + b.Pos(right - P.ARM_X) * hook + web - bore
    hook += root
    top = sz + h - P.GAP
    bar = bx(-x0 - 1, x0 + 1, P.XBAR_Y - P.XBAR_L / 2, P.XBAR_Y + P.XBAR_L / 2, top - P.XBAR_T, top)
    return both(hook) + bar - bore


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
    """Pinion with a D bore; the flat faces up, like the catalogue shaft at rest."""
    y, z, x0, x1 = P.ARM_MOTOR_Y, P.ARM_MOTOR_Z, P.GEAR_X0, P.GEAR_X0 + P.GEAR_T
    r = P.N10_SHAFT_D / 2
    half = (r**2 - P.D_FLAT**2) ** 0.5
    body = gear_solid(P.PINION_N, x0, x1, y, z, r, P.pinion_phase()) + (cylx(x0, x1, y, z, r) - dbore(x0 - 1, x1 + 1, y, z))
    for side in (-1, 1):        # wire relief in the two corners of the D
        body -= cylx(x0 - 1, x1 + 1, y + side * half, z + P.D_FLAT, P.WIRE_RELIEF)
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
    hollow = prism(lid_outline(t), -P.LID_X + t, P.LID_X - t)
    for x, y in P.lid_screws():
        side = 1 if x > 0 else -1
        hollow -= bx(x - side * P.LUG, side * P.LID_X, P.REAR_Y, P.LID_Y0, 0, BIG)
    half = P.SWITCH[0] / 2 + P.FIT + P.STOP_T
    hollow -= bx(P.SWITCH_AT[0] - half, P.SWITCH_AT[0] + half, P.REAR_Y, P.LID_Y0, 0, BIG)
    body = soften(solid(prism(lid_outline(), -P.LID_X, P.LID_X) - hollow))
    body -= around(P.SWITCH_AT, P.SWITCH, P.FIT, 0, P.SWITCH_AT[2] + P.SWITCH[2] / 2 + P.EASE)
    sx, sy, sz = P.SWITCH_AT
    tabs = bx(sx - P.STOP_T, sx + P.STOP_T, sy - P.SWITCH[1], sy + P.SWITCH[1], sz, BIG)
    tabs -= bx(sx - P.POST, sx + P.POST, sy - P.SWITCH[1] / 2 + P.SWITCH_LIP, sy + P.SWITCH[1] / 2 - P.SWITCH_LIP, 0, BIG)
    body -= around(P.SWITCH_AT, P.SWITCH, P.EASE, 0, BIG) - tabs
    for x, y in P.lid_screws():
        body -= cyl((x, y, 0), (0, 0, 1), P.M2_CLEAR / 2, BIG)
        body -= sunk((x, y, P.DECK_Z + P.LID_SEAT + P.CSK_K), (0, 0, 1))
    return body


def wheel_well():
    r = P.WHEEL_R + P.WHEEL_GAP
    well = bx(P.MOUNT_X, P.SIDE_X - P.PANEL_T, P.WHEEL_Y - r, P.WHEEL_Y + r, -1, P.DECK_Z * 2)
    return b.fillet(well.edges().filter_by(b.Axis.Z).group_by(b.Axis.Y)[-1], P.NOTCH_R)


def esc_stops(gap=0.0):
    """Posts on the belly plate that box in the ESC board, grown by `gap` for the cut in the tub."""
    bxh, top = P.BAT[0] / 2 + P.EASE, P.ESC_AT[2] + P.ESC[2] / 2 + gap
    ex, ew = P.ESC[0] / 2 + P.EASE / 2, P.ESC[1] / 2 + P.EASE / 2
    y = P.ESC_AT[1]
    half = bx(ex - gap, ex + P.STOP_T + gap, y - P.POST / 2 - gap, y + P.POST / 2 + gap, P.BASE_Z0, top)
    for y0, y1 in ((y + ew, y + ew + P.STOP_T), (y - ew - P.STOP_T, y - ew)):
        half += bx(bxh - gap, bxh + P.POST + gap, y0 - gap, y1 + gap, P.BASE_Z0, top)
    return both(half)


def nose_bar(body):
    """The aws72 build carries a printed bar under the plate's lower edge, between the feet. Its lip stands up in front
    of the plate's lower edge, so a hit on the nose goes into the plate instead of bending the bar."""
    z0, back = P.BASE_Z0, -P.PLATE_T - P.EASE
    low = P.PLATE_Z0 - P.PLATE_T * P.PLATE_N[-1] - P.EASE     # just below the plate's lower back edge
    ramp = (P.BASE_Z1 - low) / tan(radians(P.NOSE_RAMP))
    clear = prism([(back - ramp, P.BASE_Z1), (back - ramp, BIG), (BIG, BIG), (BIG, low), (back, low)], -BIG, BIG)
    w = P.FOOT_X0 - P.GAP
    body = body + bx(-w, w, back - 1, P.NOSE_Y, z0, low)
    ends = [e for e in body.edges().filter_by(b.Axis.Z) if abs(abs(e.center().X) - w) < EPS and abs(e.center().Y - back) < EPS]
    body = b.fillet(ends, P.NOTCH_R) - clear
    body += bx(-w, w, P.EASE, P.NOSE_Y, z0, P.PLATE_Z0 + P.NOSE_LIP)       # upright, so the belly plate still drops straight out
    seat = [e for e in body.edges().filter_by(b.Axis.X) if abs(e.center().Y - P.EASE) < EPS and abs(e.center().Z - low) < EPS]
    return b.fillet(seat, P.NOTCH_R)


def swing(body, deg):
    return body.rotate(b.Axis((0, P.SHAFT_Y, P.SHAFT_Z), (1, 0, 0)), deg)


def baseplate(nose=False):
    """Belly plate with the posts that carry the battery, the ESC and the three motors."""
    x, z0, z1 = P.SIDE_X, P.BASE_Z0, P.BASE_Z1
    body = bx(-x, x, P.REAR_Y, -P.PLATE_T - P.EASE, z0, z1) - both(wheel_well())
    if nose:
        body = nose_bar(body)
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
    slot = bx(P.FORK_X - P.SLOT_W / 2, P.FORK_X + P.SLOT_W / 2, P.FORK_HEEL_Y, P.NOSE_Y + 1, 0, BIG)
    body -= both(b.fillet(slot.edges().filter_by(b.Axis.Z).group_by(b.Axis.Y)[0], P.NOTCH_R))
    for px, py in P.base_screws():
        body -= cyl((px, py, 0), (0, 0, 1), P.M2_CLEAR / 2, z1 * 2)
        body -= b.Pos(px, py, z0 + P.CSK_K / 2) * b.Cone(P.CSK_D / 2, P.M2_CLEAR / 2, P.CSK_K)
    return body


def inward(x, s, r, depth, start):
    """Cylinder normal to the plate, from `start` to `depth` behind its front face."""
    return cyl(plate_pt(x, s, -start), [-c for c in P.PLATE_N], r, depth - start)


def drive_room():
    """Space for one drive motor, open below."""
    w = P.N10_W / 2 + P.POCKET_EASE
    return bx(P.MOTOR_X - P.N10_BACK - P.POCKET_EASE, P.MOTOR_X + P.N10_FACE + P.POCKET_EASE, P.WHEEL_Y - w, P.WHEEL_Y + w, 0,
              P.AXLE_Z + P.N10_H / 2 + P.POCKET_TOP)


def arm_room():
    w = P.N10_W / 2 + P.POCKET_EASE
    return bx(P.ARM_MOTOR_X - P.N10_BACK - P.POCKET_EASE, P.ARM_MOTOR_X + P.N10_FACE + P.POCKET_EASE, P.ARM_MOTOR_Y - w, P.ARM_MOTOR_Y + w, 0,
              P.DECK_Z - P.SKIN)


def pocket_low():
    """The pocket walls stop just above the ESC and its posts."""
    return P.ESC_AT[2] + P.ESC[2] / 2 + P.EASE


def drive_pocket():
    """Walls round one drive motor, hanging from the deck (left side is the mirror)."""
    t, room = P.POCKET_T, drive_room().bounding_box()
    top = room.max.Z + t
    walls = bx(room.min.X - t, P.MOUNT_X - 1, room.min.Y - t, room.max.Y + t, pocket_low(), P.DECK_Z - P.SKIN)
    walls -= bx(room.min.X - t - 1, P.MOUNT_X, room.min.Y, room.max.Y, top, P.DECK_Z)
    walls -= bx(P.GEAR_X0 - P.GAP, P.MOUNT_X, room.max.Y, 0, 0, P.DECK_Z)     # the pinion turns here
    return walls - bx(room.min.X - t - 1, room.min.X + 1, P.WHEEL_Y - P.POST, room.max.Y, 0, room.max.Z)


def arm_pocket():
    t, room = P.POCKET_T, arm_room().bounding_box()
    y, z, x1 = P.ARM_MOTOR_Y, P.ARM_MOTOR_Z, room.max.X
    body = bx(room.min.X - t, P.GEAR_X0 - P.GAP, room.min.Y - t, room.max.Y + t, pocket_low(), P.DECK_Z - P.SKIN)
    body -= bx(x1 - 1, x1 + t + 1, y - P.BUSH_R, y + P.BUSH_R, 0, z) + cylx(x1 - 1, x1 + t + 1, y, z, P.BUSH_R)
    return body - bx(room.min.X - t - 1, room.min.X + 1, y - P.POST, y + P.POST, 0, z + P.POST)


def bosses():
    """Two bearing bosses for the arm shaft on the deck."""
    inner = (P.GEAR_X0 + P.GEAR_T + P.GAP, -(P.ARM_X + P.ARM_W / 2 + P.GAP) - P.BOSS_L)
    body = b.Part()
    for x in inner:
        body += cylx(x, x + P.BOSS_L, P.SHAFT_Y, P.SHAFT_Z, P.BOSS_R)
        body += bx(x, x + P.BOSS_L, P.SHAFT_Y - P.BOSS_R, P.SHAFT_Y + P.BOSS_R, P.DECK_Z - P.SKIN, P.SHAFT_Z)
    return body


def insert_blocks():
    """Solid blocks for every heat-set insert, run into the nearest walls so nothing stands alone."""
    deep = P.M2_INSERT_L + P.INSERT_DEEP + P.WALL
    wall, z0, g = P.SIDE_X - 1, P.BASE_Z1, P.LUG
    low = z0 + deep
    (_, _), (sx, sy), (rx, ry) = P.BASE_SCREWS
    y1 = P.WHEEL_Y + P.WHEEL_R + P.WHEEL_GAP
    half = bx(P.CORNER_X0, wall, sy + g, 0, z0, P.HEAD_Z0 + P.POST)
    half += bx(sx - g, wall, y1 + 1, sy + g, z0, low)
    half += bx(rx - g, P.MOUNT_X - 1, P.REAR_Y + 1, ry + g, z0, low)
    lx = P.LID_SCREW_X
    half += bx(lx - g, P.MOUNT_X - 1, P.REAR_Y + 1, drive_room().bounding_box().min.Y, P.DECK_Z - deep, P.DECK_Z - 1)
    half += bx(P.MOUNT_X - P.WALL, wall, y1 + 1, 0, P.HEAD_Z0, P.DECK_Z - 1)
    by, bz = P.FORK_BOLT
    top = bz + P.FORK_TAB + P.NOTCH_R + P.EASE + P.WALL       # a roof over the fork slot
    half += bx(P.RIB_X0, P.FORK_X, by - g, 0, bz - g, top) + bx(P.FORK_X, P.CORNER_X0 + 1, sy + g, 0, z0, P.HEAD_Z0 + P.POST)
    return both(half)


def bores():
    ri, deep = P.M2_INSERT_D / 2, P.M2_INSERT_L + P.INSERT_DEEP + P.EASE
    cut = b.Part()
    for x, s in P.plate_holes():
        cut += bore(plate_pt(x, s, -P.PLATE_T), [-c for c in P.PLATE_N], ri, deep)
    for x, y in P.base_screws():
        cut += bore((x, y, P.BASE_Z1), (0, 0, 1), ri, deep)
    for x, y in P.lid_screws():
        cut += bore((x, y, P.DECK_Z), (0, 0, -1), ri, deep)
    by, bz = P.FORK_BOLT
    cut += both(cylx(P.RIB_X0 - 1, P.FORK_X, by, bz, ri))
    cut += both(cylx(P.FORK_X, P.SIDE_X + 1, by, bz, P.DRIVER_D / 2))
    return cut


def chassis():
    """Tub printed deck down: panels, sloped front wall, deck, motor pockets, guards. Open below (belly plate)."""
    x, t, y0 = P.SIDE_X, P.WALL, P.REAR_Y
    bay_y = P.WHEEL_Y + P.WHEEL_R + P.WHEEL_GAP
    roof = P.DECK_Z - P.SKIN
    outer = prism(body_profile(), -x, x) + bx(-P.MOUNT_X, P.MOUNT_X, y0, P.PANEL_Y1 + 1, P.BASE_Z1, P.DECK_Z)
    end = 2 * P.PLATE_LEN      # open above: the deck starts behind the plate
    behind = back_of_plate(P.PLATE_T + P.FRONT_WALL)
    room = both(bx(0, x - P.PANEL_T, bay_y + t, 0, -1, roof)) + bx(-P.MOUNT_X + t, P.MOUNT_X - t, y0 + t, bay_y + t + 1, -1, roof)
    solids = both(drive_pocket()) + arm_pocket() + insert_blocks()
    room = (room & behind) - solids
    drive, arm = drive_room().bounding_box(), arm_room().bounding_box()
    room += both(drive_room()) + arm_room()
    body = outer - room - both(wheel_well())
    body += both(bx(x - P.PANEL_T, P.GUARD_X, y0 - P.TAIL, P.PANEL_Y1 + 1, P.BASE_Z1, P.GUARD_Z))
    body = soften(solid(body + bosses() - bx(-BIG, BIG, -BIG, BIG, -BIG, P.BASE_Z1)))
    # the arm and drive motor pockets run into each other: clear the feather the rounding leaves along that line
    body -= bx(drive.min.X + 2 * P.NOTCH_R, arm.max.X, drive.max.Y - 1, arm.min.Y + 1, 0, drive.max.Z)
    # front plate seat, forks, inserts
    seat = [P.on_plate(-P.SLOT_W, 1), P.on_plate(end, 1), P.on_plate(end, -P.PLATE_T), P.on_plate(-P.SLOT_W, -P.PLATE_T)]
    body -= (prism(seat, -x, x) & bx(-x, x, -BIG, BIG, -BIG, P.DECK_Z)) + bx(-x, x, P.DECK_Y1, BIG, P.DECK_Z, BIG) + bx(-x, x, -P.TOE, 1, 0, BIG)
    body -= fork_slot() + bores()
    # drive shafts, gear slot, switch and its wires
    y, z, r = P.WHEEL_Y, P.AXLE_Z, P.BUSH_R
    body -= both(cylx(P.MOUNT_X - t - 1, P.MOUNT_X + 1, y, z, r) + bx(P.MOUNT_X - t - 1, P.MOUNT_X + 1, y - r, y + r, 0, z))
    gx = (P.GEAR_X0 - P.GAP, P.GEAR_X0 + P.GEAR_T + P.GAP)
    for n, cy, cz in ((P.GEAR_N, P.SHAFT_Y, P.SHAFT_Z), (P.PINION_N, P.ARM_MOTOR_Y, P.ARM_MOTOR_Z)):
        slot = cylx(*gx, cy, cz, P.GEAR_M * (n / 2 + P.GEAR_ADD) + P.GAP)
        body -= b.fillet(slot.edges().filter_by(b.GeomType.CIRCLE), P.NOTCH_R)
    body -= cylx(-x, x, P.SHAFT_Y, P.SHAFT_Z, P.SHAFT_D / 2 + P.EASE)
    return body - around(P.SWITCH_AT, P.SWITCH, -P.SWITCH_LIP, roof - 1, BIG)


def build(part="chassis", side=1, swing_deg=0.0, nose=False):
    """`swing_deg` lifts the arms with their shaft and gear (the pinion follows); `nose` adds the aws72 nose bar."""
    made = {"plate": plate, "arms": lambda: arms(swing_deg > 0), "shaft": shaft, "gear": gear, "pinion": pinion, "lid": lid,
            "baseplate": lambda: baseplate(nose), "chassis": chassis}
    sided = {"fork": fork, "foot": foot, "hub": hub, "tyre": tyre}
    body = b.Part() + (sided[part](side) if part in sided else made[part]())
    if swing_deg and part in ("arms", "gear"):
        body = swing(body, swing_deg)
    elif swing_deg and part == "pinion":
        body = body.rotate(b.Axis((0, P.ARM_MOTOR_Y, P.ARM_MOTOR_Z), (1, 0, 0)), -swing_deg * P.GEAR_N / P.PINION_N)
    return solid(body)
