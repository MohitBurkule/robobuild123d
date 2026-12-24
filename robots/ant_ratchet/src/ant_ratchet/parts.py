"""Ant Ratchet manufactured parts. Static parts and the lifter are built in the robot frame at rest; wheels and tyres
in their axle frame (origin at the wheel centre, axis X). One side is modelled, the other mirrored across YZ."""
import math
from functools import partial

import build123d as bd

from robot.cad.parts_lib import both, mirrored as mirror_x, rod_x as xcyl, single as one, span as box

from . import artwork
from .params import *  # noqa: F401,F403

EPS = 0.5       # cut overshoot
BIG = 100.0     # larger than the robot half
CENTER, MIN = bd.Align.CENTER, bd.Align.MIN


# ------------------------------------------------------------------------------------------------ helpers
def ccw(pts):
    """The outline wound counter-clockwise, so extrusions always go the positive way."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, list(pts[1:]) + [pts[0]]))
    return list(pts) if area > 0 else list(pts)[::-1]


def yz(pts, x0, x1):
    """Side outline (y, z) extruded from x0 to x1."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.Polygon(*ccw(pts), align=None), amount=x1 - x0)


def xy(pts, z0, z1):
    """Plan outline (x, y) extruded from z0 to z1."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.Polygon(*ccw(pts), align=None), amount=z1 - z0)


def drill(at, d, r, z0, z1):
    """Cylinder along direction d through `at`, from z0 to z1 measured along d."""
    pl = bd.Plane(origin=at, z_dir=d)
    return pl * bd.Pos(0, 0, z0) * bd.Cylinder(r, z1 - z0, align=(CENTER, CENTER, MIN))


def insert_bore(at, d):
    """Heat-set bore entering at the joint face `at` along d, then room for the screw tip: tapered step and round end,
    so no notch sits next to a loaded screw. One turned profile (radius, depth)."""
    r, r1, end = INSERT_BORE / 2, CLEAR_D / 2, INSERT_L + BORE_EXTRA
    pts = [(0, -EPS), (r, -EPS), (r, INSERT_L), (r1, INSERT_L + BORE_STEP), (r1, end - r1)]
    tip = (TIP_FLAT, end - r1 + math.sqrt(r1 ** 2 - TIP_FLAT ** 2))     # a small flat: a sphere's pole meshes badly
    line = bd.Polyline(*pts) + bd.RadiusArc(pts[-1], tip, -r1) + bd.Polyline(tip, (0, tip[1]), pts[0])
    cut = bd.revolve(bd.Plane.XZ * bd.make_face(line), bd.Axis.Z)
    return bd.Plane(origin=at, z_dir=d) * cut


def _into(face, edge, p, n):
    """Unit direction from the middle `p` of `edge` into `face` (normal n)."""
    t = n.cross(edge.tangent_at(0.5)).normalized()
    return t if face.distance_to(p + t * PROBE) < face.distance_to(p - t * PROBE) else -t


def _concave(p, edges):
    """Those of `edges` where p turns inwards."""
    faces = {}
    for f in p.faces():
        for e in f.edges():
            faces.setdefault(hash(e), []).append(f)
    out = []
    for e in edges:
        pair = faces.get(hash(e), [])
        if len(pair) == 2:
            mid = e.position_at(0.5)
            n1, n2 = (f.normal_at(mid) for f in pair)
            if _into(pair[0], e, mid, n1).dot(n2) > math.sin(math.radians(MIN_TURN_DEG)):
                out.append(e)
    return out


def soften(p, screws, top=math.inf, r=NOTCH_R):
    """Round every straight inside corner that passes within NOTCH_REACH of a screw [(head point, direction, length)]
    or runs up to within LID_REACH of the joint face at height `top`."""
    lines = [bd.Edge.make_line(at, along(at, d, n)) for at, d, n in screws]

    def sharp():
        return _concave(p, [e for e in p.edges().filter_by(bd.GeomType.LINE) if _key(e) not in done and (
            max(e.position_at(0).Z, e.position_at(1).Z) > top - LID_REACH
            or min(e.distance_to(k) for k in lines) < NOTCH_REACH)])

    done = set()
    for group in _clusters(sharp()):        # corners that meet are rounded together, the kernel likes that best
        p = _round(p, group, r) or p
    while todo := sharp():                  # what is left goes one by one
        done.add(_key(todo[0]))
        p = _round(p, todo[:1], r) or _round(p, todo[:1], r, bevel=True) or p
    return p


def _round(p, edges, r, bevel=False):
    """p with those edges rounded (or bevelled as wide), None when the kernel cannot do it."""
    try:
        q = p.chamfer(BEVEL * r, None, edges) if bevel else p.fillet(r, edges)
    except Exception:  # noqa: BLE001  OCC raises its own bare errors
        return None
    return q if q.is_valid and len(q.solids()) == 1 else None


def _clusters(edges):
    """Edges grouped by shared end points."""
    groups = []
    for e in edges:
        hit = [g for g in groups if any(e.distance_to(k) < PROBE for k in g)]
        groups = [g for g in groups if not any(g is h for h in hit)] + [sum(hit, []) + [e]]
    return groups


def _key(e):
    return tuple(round(v, 2) for q in sorted([tuple(e.position_at(0)), tuple(e.position_at(1))]) for v in q)


# ------------------------------------------------------------------------------------------- screw layouts
def guard_screws():
    """[(point on the guard's outer face, inward direction)] for the +X guard."""
    rear = [((OVERALL_W / 2, GUARD_REAR_SCREW_Y, z), (-1, 0, 0)) for z in GUARD_REAR_SCREWS_Z]
    y, z = GUARD_FRONT_SCREW
    return rear + [((outer_x(y), y, z), (-FL_N[0], -FL_N[1], 0))]


def skid_screws():
    """[(point on the skid's outer face, inward direction)] for the +X skid."""
    return [((outer_x(y), y, z), (-FL_N[0], -FL_N[1], 0)) for y, z in SKID_SCREWS]


def along(at, d, t):
    return tuple(a + t * k for a, k in zip(at, d))


def lid_screws():
    pts = [(s * LID_SCREW_X, y) for s in (1, -1) for y in LID_SCREW_YS]
    return pts + [LID_MID_SCREW]


def plate_screws():
    """[(point on the backing face, (y, z) s position)] of the six lifter plate screws."""
    return [(s * PLATE_SCREW_X, *slope_pt(t)) for s in (1, -1) for t in PLATE_SCREW_S]


PLATE_IN = (0.0, -SL_S, -SL_C)      # direction into the lifter plate


# ------------------------------------------------------------------------------------------------ chassis
def _cheek():
    back = LID_FRONT_Y
    outline = [(back, CLEAR_Z), (back, top_z(back)), NOSE, TOE, (TOE[0], CLEAR_Z)]
    return yz(outline, IN_X, HALF_W)


def _pod():
    """Side pod ahead of the tyre: carries the wheel guard and the skid."""
    y1 = (OVERALL_W / 2 - SKID_T - HALF_W) / TAPER + BEND_Y
    corner = GUARD_IN_X - SEAT
    pts = [(HALF_W - WALL, FLARE_REAR_Y), (corner, FLARE_REAR_Y), (corner, BEND_IN_Y),
           (pod_x(SKID_Y0) - SEAT, SKID_Y0), (skid_in_x(SKID_Y0), SKID_Y0), (HALF_W, y1), (HALF_W - WALL, y1)]
    top = [(FLARE_REAR_Y - EPS, CLEAR_Z), (FLARE_REAR_Y - EPS, FLARE_TOP), (FLARE_KNEE_Y, FLARE_TOP),
           (y1, SKID_YZ[2][1]), (y1 + EPS, CLEAR_Z)]
    under = yz(top, 0, BIG)
    leg = BEVEL * NOTCH_R                   # bevel where the pod stands proud of the cheek's slope
    x = HALF_W - WALL
    slope = bd.Plane(origin=(0, *slope_pt(0)), x_dir=(1, 0, 0), z_dir=(0, SL_C, -SL_S))
    bevel = bd.extrude(slope * bd.Polygon(*ccw([(x - leg, 0), (x - leg, -WALL), (x + leg, -WALL), (x + leg, 2 * leg)]),
                                          align=None), amount=BIG)
    return (xy(pts, CLEAR_Z, FLARE_TOP) + bevel) & under & box(0, BIG, 0, y1, 0, BIG)


def _drive_pod():
    """Closed pocket for one N10, open outboard, with a terminal window inboard."""
    hy, hz = DRIVE_HALF[0] + FIT, DRIVE_HALF[1] + FIT
    x0 = DRIVE_IN_X - FIT
    block = box(x0 - POD_WALL, HALF_W, WHEEL_Y - hy - POD_WALL, WHEEL_Y + hy + POD_WALL, CLEAR_Z, AXLE_Z + hz + POD_WALL)
    pocket = box(x0, HALF_W + EPS, WHEEL_Y - hy, WHEEL_Y + hy, AXLE_Z - hz, AXLE_Z + hz)
    return block, pocket + _drive_window()


def _drive_window(side=1):
    """Round terminal window through the inboard wall of a drive pocket."""
    x0 = DRIVE_IN_X - FIT
    a, b = sorted((side * (x0 - 2 * POD_WALL), side * (x0 + EPS)))
    return xcyl(TERMINAL_WINDOW / 2, a, b, WHEEL_Y, AXLE_Z)


def _lid_posts():
    """One column along the side wall for both side screws of the lid."""
    r = BOSS_D / 2
    x0 = LID_SCREW_X - r
    seam = box(x0, HALF_W, LID_FRONT_Y - NOTCH_R, LID_FRONT_Y + EPS, LID_Z0 - EPS, LID_Z0 + NOTCH_R)
    seam -= xcyl(NOTCH_R, x0, HALF_W, LID_FRONT_Y - NOTCH_R, LID_Z0 + NOTCH_R)      # rounds the corner behind the cheek
    y1 = LID_FRONT_Y + EPS
    plan = [(HALF_W, REAR_Y), (x0, REAR_Y), (x0, LID_FRONT_Y - 2 * (IN_X - x0)), (IN_X, LID_FRONT_Y), (IN_X, y1), (HALF_W, y1)]
    return xy(plan, CLEAR_Z, LID_Z0) + (seam & xy(plan, 0, BIG))     # tapers to the cheek's inner face, no step


def _frame(size, y, h):
    """Low locating rib round a flat component on the floor."""
    lx, ly = size[0] / 2 + 0.2, size[1] / 2 + 0.2
    z0 = FLOOR_Z1 - WALL / 2
    outer = box(-lx - RIB_T, lx + RIB_T, y - ly - RIB_T, y + ly + RIB_T, z0, FLOOR_Z1 + h)
    return outer - box(-lx, lx, y - ly, y + ly, z0 - EPS, FLOOR_Z1 + h + EPS)


def _pivot_cuts():
    """Hub side (+X) keyed hole and pin side (-X) press bore, both with the round outside recess.
    The key cut runs on over the side pod, so the hub slides in from outside."""
    z = PIV_Z
    key_x0 = HALF_W - HUB_KEY_L
    key = xcyl(HUB_KEY_D / 2 + PRESS, key_x0, OVERALL_W / 2, 0, z) & \
        box(0, BIG, -BIG, BIG, z - HUB_KEY_AF / 2 - PRESS, z + HUB_KEY_AF / 2 + PRESS)
    hub = xcyl(HUB_D / 2 + FIT, 0, key_x0 + EPS, 0, z) & box(IN_X - EPS, BIG, -BIG, BIG, 0, BIG)
    pin = xcyl(PIN_D / 2 - PRESS, -HALF_W - EPS, -IN_X + EPS, 0, z)
    recess = xcyl(RECESS_D / 2, -HALF_W - EPS, -HALF_W + RECESS, 0, z)
    return [key + hub, pin + recess]


def chassis():
    half = _cheek() + _pod() + _lid_posts()
    half += box(0, HALF_W, REAR_Y, FLOOR_FRONT_Y, CLEAR_Z, FLOOR_Z1)
    half += box(0, HALF_W, REAR_Y, REAR_Y + WALL, CLEAR_Z, LID_Z0)
    half += box(SIDE_IN_X, HALF_W, REAR_Y, LID_FRONT_Y + EPS, CLEAR_Z, LID_Z0)
    block, pocket = _drive_pod()
    swing = xcyl(SWING_R + RUN, 0, IN_X, 0, PIV_Z)
    half = half + (block - swing) - pocket
    for at, d in guard_screws():
        half -= insert_bore(along(at, d, GUARD_T + SEAT), d)
    skid_t = SKID_T * FL_N[0]
    for at, d in skid_screws():
        half -= insert_bore(along(at, d, skid_t), d)
    body = both(half)
    mx, my = LID_MID_SCREW
    body += bd.Pos(mx, my, CLEAR_Z) * bd.Cylinder(BOSS_D / 2, LID_Z0 - CLEAR_Z, align=(CENTER, CENTER, MIN))
    body += _frame(BAT_SIZE, BAT_Y, RIB_H)
    body += box(-BULKHEAD_X, BULKHEAD_X, FLOOR_FRONT_Y - RIB_T, FLOOR_FRONT_Y, FLOOR_Z1 - WALL / 2, BULKHEAD_Z)
    for x, y in lid_screws():
        body -= insert_bore((x, y, LID_Z0), (0, 0, -1))
    screws = [((x, y, BODY_H), (0, 0, -1), SCREW_REACH) for x, y in lid_screws()]
    side = [(at, d, SCREW_REACH) for at, d in guard_screws()] + [(at, d, SKID_T + SCREW_REACH) for at, d in skid_screws()]
    screws += side + [((-at[0], *at[1:]), (-d[0], *d[1:]), n) for at, d, n in side]
    body = soften(one(body), screws, LID_Z0)
    for c in _pivot_cuts():
        body -= c
    return one(body)


# ---------------------------------------------------------------------------------------------------- lid
def lid():
    p = box(-HALF_W, HALF_W, REAR_Y, LID_FRONT_Y, LID_Z0, BODY_H)
    sx, sy = SWITCH_XY
    lx, ly = SWITCH_SIZE[0] / 2 + FIT, SWITCH_SIZE[1] / 2 + FIT
    z0 = SWITCH_Z - SWITCH_SIZE[2] / 2
    p += box(sx - lx - SWITCH_LIP, sx + lx + SWITCH_LIP, sy - ly - SWITCH_LIP, sy + ly + SWITCH_LIP, z0, LID_Z0 + EPS)
    p -= box(sx - lx, sx + lx, sy - ly, sy + ly, z0 - EPS, BODY_H + EPS)
    p -= bd.Pos(*LED_XY, BODY_H) * bd.Cylinder(LED_D / 2, BIG)
    skirt = _concave(p, [e for e in p.edges().filter_by_position(bd.Axis.Z, LID_Z0, LID_Z0)
                         if abs(e.center().X - sx) < lx + 2 * SWITCH_LIP and abs(e.center().Y - sy) < ly + 2 * SWITCH_LIP])
    p = p.fillet(NOTCH_R, skirt)
    front = p.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Y)[-1].sort_by(bd.Axis.Z)[0]
    p = p.fillet(NOTCH_R + SEAT, [front])       # clears the rounded inside corner of the cheeks
    for x, y in lid_screws():
        p -= bd.Pos(x, y, BODY_H) * bd.Cylinder(CLEAR_D / 2, BIG)
        p -= bd.Pos(x, y, BODY_H - CSK_CONE) * bd.Cone(CLEAR_D / 2, CSK_D / 2, CSK_CONE, align=(CENTER, CENTER, MIN))
    return one(p)


# ------------------------------------------------------------------------------------------------- lifter
def _skin(depth, s_end, x0, x1, depth_end=None):
    """Bar + plate skin of the given depth below the top line."""
    depth_end = depth if depth_end is None else depth_end
    y0 = BAR_REAR_Y
    top = [(y0, top_z(y0)), NOSE, slope_pt(s_end)]
    knee_y = NOSE[0] - depth * (SL_S + DIP_S) / 2
    knee = (knee_y, top_z(knee_y) - depth / DIP_C)
    return yz(top + [slope_pt(s_end, -depth_end), knee, (y0, top_z(y0) - depth / DIP_C)], x0, x1)


def _tilted(hy, hz, x0, x1):
    """Box centred on the pivot, turned to the bar's shallow slope."""
    return bd.Pos((x0 + x1) / 2, 0, PIV_Z) * bd.Rot(-DIP, 0, 0) * bd.Box(x1 - x0, 2 * hy, 2 * hz)


def lifter():
    pad = _skin(PAD_T, BACK_LEN, PAD_X, LIFTER_X)
    p = one(_skin(SKIN_T, BACK_LEN, -LIFTER_X, LIFTER_X) + both(pad))
    p = p.fillet(NOTCH_R, _concave(p, [e for e in p.edges() if abs(abs(e.center().X) - PAD_X) < PROBE]))
    disc = xcyl(FLANGE_R, LIFTER_X - FLANGE_T, LIFTER_X, 0, PIV_Z)
    disc &= yz([(-BIG, top_z(-BIG)), (BIG, top_z(BIG)), (0, -BIG)], 0, BIG)     # nothing above the bar
    p += both(disc)
    hy, hz = LIFT_HALF[0] + FIT, LIFT_HALF[1] + FIT
    front = _tilted(hy + BOX_WALL, hz + BOX_WALL, LIFT_BOX_X0, LIFT_FACE_X + MOTOR_FLANGE_T)
    front &= xcyl(SWING_R, LIFT_BOX_X0, HUB_X0, 0, PIV_Z) + box(LIFT_BOX_X0, HUB_X0, 0, BIG, 0, BIG)
    p += front
    p -= _tilted(hy, hz, LIFT_BOX_X0 - EPS, LIFT_FACE_X)
    p -= xcyl(SHAFT_D / 2 + JOURNAL_FIT, 0, LIFTER_X, 0, PIV_Z)
    p -= xcyl(HUB_D / 2 + JOURNAL_FIT, HUB_X0 - HUB_GAP, LIFTER_X + EPS, 0, PIV_Z)
    p -= xcyl(PIN_D / 2 + JOURNAL_FIT, -LIFTER_X - EPS, 0, 0, PIV_Z) & box(-BIG, -PLATE_SCREW_X, -BIG, BIG, 0, BIG)
    for at in plate_screws():
        p -= insert_bore(at, PLATE_IN) + drill(at, PLATE_IN, CLEAR_D / 2, INSERT_L, BIG)
    return one(p)


def lifter_plate():
    """Clear PC face on the art print; its free lower edge is bent flatter and is the lip."""
    y1, z1 = slope_pt(BEND_S)
    tip = (y1 + LIP_LEN * LIP_C, z1 - LIP_LEN * LIP_S)
    half = PLATE_T * math.tan(math.radians((SLOPE - LIP_DEG) / 2))
    pts = [slope_pt(PLATE_GAP), (y1, z1), tip, (tip[0] + PLATE_T * LIP_S, tip[1] + PLATE_T * LIP_C),
           slope_pt(BEND_S - half, PLATE_T), slope_pt(PLATE_GAP, PLATE_T)]
    p = yz(pts, -LIFTER_X, LIFTER_X)
    for (y, z), r in (((y1, z1), LIP_BEND_R + PLATE_T), (slope_pt(BEND_S - half, PLATE_T), LIP_BEND_R)):
        edge = min(p.edges().filter_by(bd.Axis.X), key=lambda e: math.dist((e.center().Y, e.center().Z), (y, z)))
        p = p.fillet(r, [edge])
    for at in plate_screws():
        p -= drill(at, PLATE_IN, CLEAR_D / 2, -2 * PLATE_T, PLATE_T)
    return one(bd.Pos(0, ART_T * SL_S, ART_T * SL_C) * p)


def art(ink):
    """All areas of one colour of the print, flat: X as on the robot, Y down the slope from the nose, Z out of the plate."""
    areas = artwork.areas(LIFTER_X - ART_SIDE, ART_TOP, BACK_LEN)[ink]
    holes = [bd.Pos(s * PLATE_SCREW_X, v) * bd.Cylinder(CLEAR_D / 2, 1) for s in (1, -1) for v in PLATE_SCREW_S]
    return bd.Compound([s for a in areas for s in (bd.extrude(artwork.face(a), ART_T, dir=(0, 0, 1)) - holes).solids()])


def pivot_pin():
    """Turned steel pin: 4 mm journal pressed through the -X cheek, washer and nut face outside."""
    x = -HALF_W + RECESS
    p = xcyl(PIN_D / 2, x - EPS, -LIFTER_X + PIN_IN, 0, PIV_Z)
    p += xcyl(WASHER_D / 2, x - WASHER_T, x, 0, PIV_Z)
    return one(p + xcyl(NUT_D / 2, x - RECESS, x - WASHER_T, 0, PIV_Z))


def _d_bore(x0, x1, z=0.0, turn=0.0):
    r = SHAFT_D / 2 + FIT
    return bd.Pos(0, 0, z) * bd.Rot(turn, 0, 0) * (xcyl(r, x0, x1) & box(x0, x1, -r, r, -r, FLAT + FIT))


def anchor_hub():
    """Fixed aluminium hub: keyed in the +X cheek, D-bore holds the lifter motor's shaft, outside is the journal."""
    key_x0 = HALF_W - HUB_KEY_L
    p = xcyl(HUB_D / 2, HUB_X0, HALF_W, 0, PIV_Z)
    p += xcyl(HUB_KEY_D / 2, key_x0 + FIT, HALF_W, 0, PIV_Z) & \
        box(0, BIG, -BIG, BIG, PIV_Z - HUB_KEY_AF / 2, PIV_Z + HUB_KEY_AF / 2)
    return one(p - _d_bore(HUB_X0 - EPS, LIFTER_X + RUN, PIV_Z, 90 - DIP))


# ---------------------------------------------------------------------------------------- guards and skids
def guard():
    """+X wheel guard: one bend, octagonal front end."""
    y0, y1 = GUARD_Y
    outer = [(OVERALL_W / 2, y0), (OVERALL_W / 2, BEND_Y), (outer_x(y1), y1)]
    inner = [(pod_x(y1 - GUARD_T * FL_N[1]), y1 - GUARD_T * FL_N[1]), (GUARD_IN_X, BEND_IN_Y), (GUARD_IN_X, y0)]
    z0, z1 = GUARD_Z
    p = xy(outer + inner, z0, z1)
    for x, r in ((OVERALL_W / 2, GUARD_BEND_R + GUARD_T), (GUARD_IN_X, GUARD_BEND_R)):
        edge = min(p.edges().filter_by(bd.Axis.Z), key=lambda e: abs(e.center().X - x) + abs(e.center().Y - BEND_Y))
        p = p.fillet(r, [edge])
    c, lo, hi = GUARD_NOSE
    side = [(y0, z0), (c, z0), (y1, lo), (y1, hi), (c, z1), (y0, z1)]
    p = p & yz(side, 0, BIG)
    for at, d in guard_screws():
        p -= drill(at, d, CLEAR_D / 2, -GUARD_T, 2 * GUARD_T)
    return one(p)


def skid():
    """+X black TPU corner skid with recessed screws."""
    y0, y1 = min(y for y, _z in SKID_YZ), max(y for y, _z in SKID_YZ)
    plan = xy([(skid_in_x(y0), y0), (outer_x(y0), y0), (outer_x(y1), y1), (skid_in_x(y1), y1)], 0, BIG)
    keep = box(HALF_W + SKID_REAR_GAP, BIG, 0, TOE[0] + SKID_REAR_GAP, 0, BIG) + \
        box(IN_X, BIG, TOE[0] + SKID_REAR_GAP, BIG, 0, HOOK_Z) + \
        box(HALF_W + SKID_REAR_GAP, BIG, TOE[0], BIG, 0, BIG)
    p = plan & yz(SKID_YZ, 0, BIG) & keep
    for at, d in skid_screws():
        p -= drill(at, d, CLEAR_D / 2, 0, 2 * SKID_T) + drill(at, d, CBORE_D / 2, -2 * SKID_T, SKID_HEAD_DEPTH)
    return one(p)


# ------------------------------------------------------------------------------------------------- wheels
def wheel_hub():
    """+X printed wheel: hub with D-bore, inboard disc, rim."""
    h = WHEEL_W / 2
    p = xcyl(RIM_R, -h, h) - xcyl(RIM_R - RIM_T, -h + DISC_T, h + EPS)
    p += xcyl(WHUB_R, -h - WHUB_COLLAR, -h + WHUB_L)     # the collar hides the shaft and runs up to the gearbox
    return one(p - _d_bore(-h - WHUB_COLLAR - EPS, -h + WHUB_L + EPS))


def tyre():
    """TPU gear-tread ring."""
    h = WHEEL_W / 2
    root = AXLE_Z - TOOTH_H
    p = xcyl(AXLE_Z, -h, h) - xcyl(RIM_R, -h - EPS, h + EPS)
    gap = 3.1416 * root / TEETH
    slot = box(-h - EPS, h + EPS, -gap / 2, gap / 2, root, BIG)
    return one(p - [bd.Rot(360 * (k + 1 / 2) / TEETH, 0, 0) * slot for k in range(TEETH)])


PARTS = {
    "chassis": chassis, "lid": lid, "lifter": lifter, "lifter_plate": lifter_plate, "pivot_pin": pivot_pin,
    "anchor_hub": anchor_hub, "guard_l": guard, "guard_r": lambda: mirror_x(guard()), "skid_l": skid,
    "skid_r": lambda: mirror_x(skid()), "whub_l": wheel_hub, "whub_r": lambda: mirror_x(wheel_hub()),
    "wheel_l": tyre, "wheel_r": lambda: mirror_x(tyre()),
} | {f"art_{ink}": partial(art, ink) for ink in artwork.INKS}


def build(part="chassis"):
    return PARTS[part]()
