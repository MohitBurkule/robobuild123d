"""Stronghold's made parts, each in world coordinates at rest. Dimensions live in params.py.

The tub and the belly plate that closes it come from robot.cad.chassis. The tub is open below, so it is described the way it is
printed, deck down: that frame is the robot turned half round about Y (`turned`). There the deck is the floor, the belly plate
the lid, and every motor drops in from above."""
from dataclasses import replace
from math import radians, tan

import build123d as b

from robot.cad.bay import Box3
from robot.cad.chassis import Bracket, Chassis, Cradle, Lid, MotorSeat, Plan, Press, Shell, Stop
from robot.cad.parts_lib import span as bx
from robot.cad.rounding import along, soften_chains

from . import params as P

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
    top = [(ty, tz), (ty, tz + P.FORK_BLUNT), P.FORK_BARB, P.FORK_NOTCH, P.FORK_BEND, P.on_plate(P.FORK_TOP_S),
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
    r, flat = P.ARM.shaft_r, P.ARM.flat
    half = (r**2 - flat**2) ** 0.5
    body = gear_solid(P.PINION_N, x0, x1, y, z, r, P.pinion_phase()) + (cylx(x0, x1, y, z, r) - dbore(P.ARM, x0 - 1, x1 + 1, y, z))
    for side in (-1, 1):        # wire relief in the two corners of the D
        body -= cylx(x0 - 1, x1 + 1, y + side * half, z + flat, P.WIRE_RELIEF)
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
    return body + web - dbore(P.DRIVE, x - half - 1, x + half + 1, P.WHEEL_Y, P.AXLE_Z)


def dbore(motor, x0, x1, y, z):
    """D bore for a motor's shaft (flat towards +z, like the catalogue shaft)."""
    r = motor.shaft_r
    return cylx(x0, x1, y, z, r) - bx(x0, x1, y - r, y + r, z + motor.flat, z + 2 * r)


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


# ---------------------------------------------------------------- the chassis, in its print frame
def turned(shape):
    """From the robot's frame to the print frame, deck down, and back."""
    return shape.rotate(b.Axis.Y, 180)


def turned_box(box):
    (x0, y0, z0), (x1, y1, z1) = box.lo, box.hi
    return Box3((-x1, y0, -z1), (-x0, y1, -z0))


def pocket_low():
    """The motor saddles stop just above the ESC and its posts."""
    return P.ESC_AT[2] + P.ESC[2] / 2 + P.EASE


def bare(motor):
    """The motor without the room of its solder tabs: they hang over the battery in the open middle of the tub."""
    return replace(motor, back=motor.tail)


def arm_body():
    m, x = P.ARM, P.ARM_MOTOR_X
    w, h, y, z = m.width / 2, m.height / 2, P.ARM_MOTOR_Y, P.ARM_MOTOR_Z
    return Box3((x + m.tail, y - w, z - h), (x + m.face, y + w, z + h))


def drive_seat():
    """Two saddles hanging from the deck; the one at the gearbox runs into the motor wall, clear of the pinion."""
    m, t = P.DRIVE, P.POCKET_T
    x0, x1 = P.MOTOR_X + m.tail, P.MOUNT_X - P.WALL / 2
    half, up = (m.width / 2 + P.POCKET_EASE + t - P.POST) / 2, P.AXLE_Z + m.height / 2 - pocket_low()
    stop = Stop(-1, half, t, up, P.POCKET_EASE, -(P.POST + half))        # beside the tabs
    return MotorSeat("drive motor", bare(m), P.MOTOR_X, P.WHEEL_Y, -P.AXLE_Z, ribs=((x0, x0 + P.SADDLE_T), (P.PINION_X1, x1)), cheek=t,
                     gap=P.POCKET_EASE, slip=P.POCKET_EASE, under=P.POCKET_TOP, stop=stop, slot_gap=P.BUSH_EASE, grip=up, way=0.0)


def arm_seat():
    """The same for the arm motor, which lies in the middle; its bush passes between the two stops at its face."""
    m, t, body = P.ARM, P.POCKET_T, turned_box(arm_body())
    side, bush = m.width / 2 + P.POCKET_EASE + t, m.collar_r + P.BUSH_EASE
    up, thin = P.ARM_MOTOR_Z + m.height / 2 - pocket_low(), P.WALL - P.GAP
    stops = [Stop(end, (side - free) / 2, wall, up, P.POCKET_EASE, s * (side + free) / 2)
             for end, free, wall in ((-1, bush, thin), (1, P.POST, t)) for s in (-1, 1)]
    ribs = ((body.lo[0], body.lo[0] + P.SADDLE_T), (body.hi[0] - P.SADDLE_T, body.hi[0]))
    return Cradle("arm motor", body, ribs, t, up, P.POCKET_EASE, P.POCKET_TOP, tuple(stops))


def belly_brackets():
    """Insert blocks for the belly plate's screws behind the corner blocks, on the tub's rim."""
    _, (sx, sy), (rx, ry) = P.BASE_SCREWS
    low, g = -(P.BASE_Z1 + P.BLOCK_H), P.LUG
    return Bracket.at_wall(PLAN, P.WALL, sx, sy, g, low), Bracket((rx - g, P.MOUNT_X, P.REAR_Y, ry + g), low)


PLAN = Plan.tee(P.MOUNT_X, P.SIDE_X, P.REAR_Y, P.BAY_Y, 0.0, 0.0, 0.0, 0.0)       # narrow between the wheels
BELLY = Plan.tee(P.MOUNT_X, P.SIDE_X, P.REAR_Y, P.BAY_Y, P.BELLY_Y1, 0.0, 0.0, 0.0)
SEAT = drive_seat()
CHASSIS = Chassis(
    # `soften` rounds the inside corners of the finished tub all together, so the plan leaves them square
    Shell(PLAN, P.WALL, -P.DECK_Z, P.SKIN - P.DECK_Z, -P.BASE_Z1, corner_r=0.0, notch_r=0.0),
    Lid(BELLY, -P.BASE_Z1, -P.BASE_Z0),
    motors=(SEAT,),
    bays=(arm_seat(),),
    presses=tuple(Press("drive motor", body, P.STOP_T, 2 * P.POST, P.EASE, P.PRESS_SPREAD)
                  for body in (SEAT.body, turned_box(replace(SEAT, z=P.AXLE_Z).body))),
    loose=tuple((name, turned_box(pack.at(*at[:2], at[2] - pack.size[2] / 2)))
                for name, pack, at in (("battery", P.BAT_PACK, P.BAT_AT), ("ESC", P.ESC_PACK, P.ESC_AT))),
    brackets=belly_brackets(),
)


def wheel_strips(z0, z1, y0):
    """What closes the wheel bays on the outside, in line with the side panels."""
    return both(bx(P.SIDE_X - P.PANEL_T, P.SIDE_X, y0, P.BAY_Y + 1, z0, z1))


def round_bays(body):
    """Round the four inside corners at the front end of the wheel bays."""
    corners = [e for e in body.edges().filter_by(b.Axis.Z) if abs(e.center().Y - P.BAY_Y) < EPS
               and any(abs(abs(e.center().X) - x) < EPS for x in (P.MOUNT_X, P.SIDE_X - P.PANEL_T))]
    return b.fillet(corners, P.NOTCH_R)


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
    z0, z1 = P.BASE_Z0, P.BASE_Z1
    body = round_bays(b.Part() + turned(CHASSIS.lid()) + wheel_strips(z0, z1, P.REAR_Y))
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
    gx = P.ARM_MOTOR_X + P.ARM.face
    body += bx(gx - P.POST, gx - P.STOP_T, P.ARM_MOTOR_Y - P.POST, P.ARM_MOTOR_Y + P.POST, z0, P.ARM_MOTOR_Z - P.ARM.height / 2 - P.EASE)
    # where the arm motor's post runs into the ESC's side stop
    body = soften_chains(body, P.NOTCH_R, along("Z", lambda p: gx - P.POST - EPS < p.X < gx and abs(p.Y - P.ESC_AT[1]) < P.POST / 2 + EPS))
    slot = bx(P.FORK_X - P.SLOT_W / 2, P.FORK_X + P.SLOT_W / 2, P.FORK_HEEL_Y, P.NOSE_Y + 1, 0, BIG)
    body -= both(b.fillet(slot.edges().filter_by(b.Axis.Z).group_by(b.Axis.Y)[0], P.NOTCH_R))
    for px, py in P.base_screws():
        body -= cyl((px, py, 0), (0, 0, 1), P.M2_CLEAR / 2, z1 * 2)
        body -= b.Pos(px, py, z0 + P.CSK_K / 2) * b.Cone(P.CSK_D / 2, P.M2_CLEAR / 2, P.CSK_K)
    return body


def bosses():
    """Two bearing bosses for the arm shaft on the deck."""
    inner = (P.GEAR_X0 + P.GEAR_T + P.GAP, -(P.ARM_X + P.ARM_W / 2 + P.GAP) - P.BOSS_L)
    body = b.Part()
    for x in inner:
        body += cylx(x, x + P.BOSS_L, P.SHAFT_Y, P.SHAFT_Z, P.BOSS_R)
        body += bx(x, x + P.BOSS_L, P.SHAFT_Y - P.BOSS_R, P.SHAFT_Y + P.BOSS_R, P.DECK_Z - P.SKIN, P.SHAFT_Z)
    return body


def insert_blocks():
    """The robot's own blocks at the front and under the lid, run into the nearest walls so nothing stands alone: behind the
    corners of the front plate, under the deck behind its top edge, round the fork bolts and round the lid screws."""
    wall, z0, g = P.SIDE_X - 1, P.BASE_Z1, P.LUG
    sy = P.BASE_SCREWS[1][1]
    half = bx(P.CORNER_X0, wall, sy + g, 0, z0, P.HEAD_Z0 + P.POST)
    half += bx(P.LID_SCREW_X - g, P.MOUNT_X - 1, P.REAR_Y + 1, P.WHEEL_Y - P.DRIVE.width / 2 - P.POCKET_EASE, P.DECK_Z - P.BLOCK_H, P.DECK_Z - 1)
    half += bx(P.MOUNT_X - P.WALL, wall, P.BAY_Y + 1, 0, P.HEAD_Z0, P.DECK_Z - 1)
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


def outside():
    """The tub's outside: sloped behind the front plate, panels and guards beside the wheels."""
    body = b.Part() + turned(CHASSIS.shell.block()) + wheel_strips(P.BASE_Z1, P.DECK_Z, P.PANEL_Y1) + wheel_strips(P.BASE_Z1, P.GUARD_Z, P.REAR_Y - P.TAIL)
    return round_bays(body) & back_of_plate(0.0)


def plate_seat():
    """Room of the front plate, and everything ahead of it and of the deck's front edge."""
    x, end = P.SIDE_X, 2 * P.PLATE_LEN      # open above: the deck starts behind the plate
    seat = prism([P.on_plate(-P.SLOT_W, 1), P.on_plate(end, 1), P.on_plate(end, -P.PLATE_T), P.on_plate(-P.SLOT_W, -P.PLATE_T)], -x, x)
    return (seat & bx(-x, x, -BIG, BIG, -BIG, P.DECK_Z)) + bx(-x, x, P.DECK_Y1, BIG, P.DECK_Z, BIG) + bx(-x, x, -P.TOE, 1, 0, BIG)


def gear_slots():
    gx = (P.GEAR_X0 - P.GAP, P.GEAR_X0 + P.GEAR_T + P.GAP)
    for n, y, z in ((P.GEAR_N, P.SHAFT_Y, P.SHAFT_Z), (P.PINION_N, P.ARM_MOTOR_Y, P.ARM_MOTOR_Z)):
        slot = cylx(*gx, y, z, P.GEAR_M * (n / 2 + P.GEAR_ADD) + P.GAP)
        yield b.fillet(slot.edges().filter_by(b.GeomType.CIRCLE), P.NOTCH_R)


def chassis():
    """The tub: motor saddles and brackets from the generator, with this robot's insert blocks and shaft bosses."""
    out = outside()
    shaft_hole = cylx(-P.SIDE_X, P.SIDE_X, P.SHAFT_Y, P.SHAFT_Z, P.SHAFT_D / 2 + P.EASE)
    switch_hole = around(P.SWITCH_AT, P.SWITCH, -P.SWITCH_LIP, P.DECK_Z - P.SKIN - 1, BIG)
    cuts = [plate_seat(), fork_slot(), bores(), *gear_slots(), shaft_hole, switch_hole]
    return turned(CHASSIS.tub([turned(insert_blocks() & out), turned(bosses())], [turned(c) for c in cuts], turned(out),
                              turned(back_of_plate(P.PLATE_T + P.FRONT_WALL)), finish=soften))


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
