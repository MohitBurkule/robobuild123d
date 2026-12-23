"""Wendsleydale made parts (build123d), all modelled in the robot frame at rest."""
import math

import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN

from .params import *  # noqa: F401,F403

EPS = 1e-3
QUARTER = 90.0
UNDER = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)


# ------------------------------------------------------------------------------------------------------- helpers
def mirror_x(s):
    return s.mirror(bd.Plane.YZ)


def slab(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def poly_yz(pts, x0, x1):
    """Closed (y, z) polygon extruded from x0 to x1."""
    f = bd.make_face(bd.Polyline(*[(x0, y, z) for y, z in pts], close=True))
    return bd.Solid.extrude(f.face(), bd.Vector(x1 - x0, 0, 0))


def rod_x(r, x0, x1, y, z):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Cylinder(r, x1 - x0, rotation=(0, 90, 0))


def on_lid(x, y, up=0.0):
    """Location `up` above the lid surface at (x, y), z square to the surface."""
    return bd.Pos(x, y, lid_top(y)) * bd.Rot(-lid_slope(y), 0, 0) * bd.Pos(0, 0, up)


def normal_rod(r, x, y, up, down):
    """Cylinder square to the lid surface at (x, y): from `up` above to `down` below its top face."""
    return on_lid(x, y, (up - down) / 2) * bd.Cylinder(r, up + down)


def pilot_x(x0, x1, y, z):
    """Screw pilot along x, open at x1, ball end at x0."""
    return rod_x(SCREW_PILOT / 2, x0, x1, y, z) + bd.Pos(x0, y, z) * bd.Sphere(SCREW_PILOT / 2)


def sector(r0, r1, a0, a1, x0, x1):
    """Annular sector about the axle, angles in degrees from +y."""
    mid = (a0 + a1) / 2
    p = {(r, a): (x0, *on_circle(AXLE_Y, AXLE_Z, r, a)) for r in (r0, r1) for a in (a0, mid, a1)}
    f = bd.make_face(bd.Wire([
        bd.Line(p[r0, a0], p[r1, a0]), bd.ThreePointArc(p[r1, a0], p[r1, mid], p[r1, a1]),
        bd.Line(p[r1, a1], p[r0, a1]), bd.ThreePointArc(p[r0, a1], p[r0, mid], p[r0, a0])]))
    return bd.Solid.extrude(f.face(), bd.Vector(x1 - x0, 0, 0))


def lid_line(drop=0.0, y0=LID_REAR[0], y1=LID_FRONT[0]):
    """Lid top line lowered square to each slope by `drop`: [(y, z)...] rear to front."""
    dr, df = (drop / math.cos(math.radians(a)) for a in (REAR_SLOPE, FRONT_SLOPE))
    tr, tf = (math.tan(math.radians(a)) for a in (REAR_SLOPE, FRONT_SLOPE))
    zc = LID_CREASE[1]
    y = LID_CREASE[0]
    yc = y - (df - dr) / (tf - tr)
    return [(y0, zc - dr - (y0 - y) * tr), (yc, zc - dr - (yc - y) * tr), (y1, zc - df - (y1 - y) * tf)]


def round_edges(s, r, pick):
    e = [x for x in s.edges() if pick(x)]
    return bd.fillet(e, r) if e else s


def corners(body):
    """(edge, n1, n2, inside?) of the straight edges that turn more than NOTCH_TURN; n1, n2 are the face normals."""
    faces = {}
    for f in body.faces():
        for e in f.edges():
            faces.setdefault(hash(e), []).append((e, f))
    for pair in (v for v in faces.values() if len(v) == 2):
        (e, f1), (_, f2) = pair
        p = e.position_at(0.5)
        n1, n2 = f1.normal_at(p), f2.normal_at(p)
        if e.geom_type != bd.GeomType.LINE or n1.get_angle(n2) < NOTCH_TURN:
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not f1.is_inside(p + u * EPS, EPS / 10):
            u = u * -1
        yield e, n1, n2, u.dot(n2) > EPS


def notches(body):
    return [c[:3] for c in corners(body) if c[3]]


def round_posts(body):
    """Round the upright outside corners that stand on the tub floor."""
    solid = body.solids()[0]
    posts = [e for e, _, _, notch in corners(solid) if not notch and along_z(e)
             and abs(min(e.position_at(0).Z, e.position_at(1).Z) - FLOOR_Z) < EPS]
    return solid.fillet(POST_R, posts)


def cove(e, n1, n2, r, inside, extra=0.0):
    """Round filler of radius r along a straight inside corner, None where a face is too narrow to carry it."""
    a, b = sorted((e.position_at(0), e.position_at(1)), key=lambda p: p.Z)
    t1, t2 = (n2 - n1 * n1.dot(n2)).normalized(), (n1 - n2 * n1.dot(n2)).normalized()
    reach = r / math.tan(math.radians(t1.get_angle(t2) / 2))
    for t in (NOTCH_END, 0.5, 1 - NOTCH_END):
        if not all(inside(e.position_at(t) + d * reach - n * (10 * EPS)) for d, n in ((t1, n1), (t2, n2))):
            return None
    b = b + (b - a).normalized() * extra
    c = a + t1 * reach + n1 * r
    f = bd.make_face(bd.Polyline(a, a + t1 * reach, c, a + t2 * reach, close=True)).face()
    rod = bd.Solid.make_cylinder(r, (b - a).length, bd.Plane(origin=c, z_dir=b - a))
    return bd.Solid.extrude(f, b - a) - rod


def corner_plug(v, normals, r):
    """Ball-rounded filler where three square inside corners meet at v."""
    n1, n2, n3 = normals
    c = v + (n1 + n2 + n3) * r
    cube = bd.Plane(origin=v + (n1 + n2 + n3) * (r / 2), x_dir=n1, z_dir=n3).location * bd.Box(r, r, r)
    return cube - bd.Pos(*c) * bd.Sphere(r)


def corner_plugs(coved, r):
    """Fillers for the vertices shared by three rounded edges on square faces."""
    at = {}
    for e, n1, n2 in coved:
        for v in (e.position_at(0), e.position_at(1)):
            at.setdefault(tuple(round(q, 2) for q in v), (v, []))[1].extend((n1, n2))
    for v, normals in at.values():
        own = []
        for n in normals:
            if all(abs(n.dot(m)) < EPS for m in own):
                own.append(n)
        if len(own) == 3 and len(normals) >= 2 * len(own):
            yield corner_plug(v, own, r)


def post_foot(e, z, r):
    """Round filler round the foot of a rounded upright: e is the arc where it meets the floor at height z."""
    c, big = e.arc_center, e.radius
    q = r * (1 - math.sqrt(0.5))
    foot, rim, head = bd.Vector(big, 0, 0), bd.Vector(big + r, 0, 0), bd.Vector(big, 0, r)
    f = bd.make_face(bd.Wire([bd.Line(foot, rim), bd.ThreePointArc(rim, (big + q, 0, q), head), bd.Line(head, foot)]))
    p, m = e.position_at(0), e.position_at(0.5)
    x_dir = (p - c) if (p - c).cross(m - c).Z > 0 else (e.position_at(1) - c)
    return bd.Plane(origin=(c.X, c.Y, z), x_dir=x_dir, z_dir=(0, 0, 1)).location * bd.revolve(f, bd.Axis.Z, QUARTER)


def soften(body, keep_out=(), r=NOTCH_R, trimmed=lambda e: False):
    """Round every straight inside corner of a print, except where the filler would touch a bought part.
    Corners that `trimmed` picks run on by r at their top, for a later cut to finish."""
    solid = body.solids()[0]
    probe = BRepClass3d_SolidClassifier(solid.wrapped)

    def inside(p):
        probe.Perform(p.to_pnt(), EPS)
        return probe.State() == TopAbs_IN

    boxes = [(k, k.bounding_box()) for k in keep_out]

    def clear(q):
        return not any(q.bounding_box().overlaps(b) and (q & k).volume > EPS for k, b in boxes)

    fill, coved = [], []
    for n in notches(solid):
        q = cove(*n, r, inside, r if trimmed(n[0]) else 0.0)
        if q is not None and clear(q):
            fill.append(q)
            coved.append(n)
    feet = [post_foot(e, FLOOR_Z, r) for e in solid.edges().filter_by(bd.GeomType.CIRCLE)
            if abs(e.radius - POST_R) < EPS and abs(e.center().Z - FLOOR_Z) < EPS]
    fill += [q for q in (*corner_plugs(coved, r), *feet) if clear(q)]
    return solid.fuse(*fill).clean()


def along_x(e):
    return e.geom_type == bd.GeomType.LINE and abs(e.tangent_at(0).X) > 1 - FIT


def along_z(e):
    return e.geom_type == bd.GeomType.LINE and abs(e.tangent_at(0).Z) > 1 - FIT


# ------------------------------------------------------------------------------------------------------- chassis
def _house_profile(x0, x1):
    y0, z0, z1 = HOUSE_REAR, HOUSE_Z0, HOUSE_TOP
    s = poly_yz([(EAR_FRONT, z0), (y0, z0), (y0, z1), (EAR_FRONT, z1)], x0, x1)
    s = round_edges(s, HOUSE_R_TOP, lambda e: along_x(e) and e.center().Y < y0 + FIT and e.center().Z > z1 - FIT)
    return round_edges(s, HOUSE_R_LOW, lambda e: along_x(e) and e.center().Y < y0 + FIT and e.center().Z < z0 + FIT)


def _under_lid(s):
    """Trim a solid to stay below the lids."""
    line = lid_line(SKIN, EAR_FRONT, TUB_FRONT)
    return s & poly_yz([(EAR_FRONT, 0), *line, (TUB_FRONT, 0)], -CUT, CUT)


def _half_tub():
    """Right half: side bay, wheel-well wall, housing side with motor pocket and ear."""
    bay = slab(0, SIDE_X, WELL_Y, TUB_FRONT, HOUSE_Z0, CUT)
    bay += slab(0, HOUSE_X, EAR_FRONT, WELL_Y + WALL, HOUSE_Z0, CUT)
    room = slab(BAY_X + WALL, SIDE_X - WALL, WELL_Y + WALL, TUB_FRONT - WALL, FLOOR_Z, CUT)
    room = round_edges(room, R_IN, along_z)
    channel = slab(-BAY_X, BAY_X, HOUSE_REAR + WALL, TUB_FRONT - WALL, FLOOR_Z, CUT)
    channel = round_edges(channel, HOUSE_R_LOW - WALL, lambda e: along_x(e) and e.center().Y < HOUSE_REAR + 2 * WALL)
    neck = slab(-CUT, HOUSE_X - WALL, EAR_FRONT, WELL_Y + 2 * WALL, FLOOR_Z, CUT)
    bay = _under_lid(bay - room - channel - neck)

    house = _house_profile(0, HOUSE_X) - channel
    house -= slab(-FIT, BAY_X, HOUSE_REAR - WALL, HOUSE_REAR + 2 * WALL, WINDOW_Z, CUT)

    # motor pocket block, open below: the motor goes in from underneath, the can back butts on a stop with a wire slot
    x0, x1 = MOTOR_X - MOTOR_BACK - FIT, MOTOR_X + MOTOR_FACE
    hw, hh = MOTOR_W / 2 + MOTOR_WALL, MOTOR_H / 2 + MOTOR_WALL
    xb = x0 - WALL - FIT - WALL       # leaves a full wall beside the clamp recess
    block = slab(xb, HOUSE_X, AXLE_Y - hw, AXLE_Y + hw, HOUSE_Z0, AXLE_Z + hh)
    block += slab(xb, HOUSE_X, AXLE_Y, AXLE_Y + CLAMP_HALF_Y + WALL, HOUSE_Z0, AXLE_Z + hh)
    ramp = poly_yz([(HOUSE_REAR + WALL / 2, WINDOW_Z), (HOUSE_REAR + WALL + RAMP, WINDOW_Z - RAMP),
                    (HOUSE_REAR + WALL + RAMP, FLOOR_Z - WALL / 2), (HOUSE_REAR + WALL / 2, FLOOR_Z)], 0, BAY_X)
    s = bay + house + block + ramp
    pw, roof = MOTOR_W / 2 + FIT / 2, AXLE_Z + MOTOR_H / 2 + FIT / 3
    s -= slab(x0, x1, AXLE_Y - pw, AXLE_Y + pw, 0, roof) + _clamp_blank(FIT)
    ease = NOTCH_R * math.sqrt(0.5)             # rounds that pass through the corners, the motor's own are square
    for side in (-1, 1):
        y = AXLE_Y + side * (pw - ease)
        s -= rod_x(NOTCH_R, BAY_X - 2 * NOTCH_R, x1, y, roof - ease)
        x = x0 + math.sqrt(NOTCH_R ** 2 - CORNER_IN ** 2)
        s -= bd.Pos(x, AXLE_Y + side * (pw - CORNER_IN), roof) * bd.Cylinder(NOTCH_R, roof - CLAMP_TOP + WALL, align=UNDER)
    s -= slab(xb - WALL, x0 + WALL, AXLE_Y - TAB_SLOT_Y, AXLE_Y + TAB_SLOT_Y, AXLE_Z - TAB_SLOT_Z, CUT)
    # the servo, the flipper's hinge hub and the horn sit right above the motor can
    s -= slab(0, BAY_X, HOUSE_REAR + WALL + RAMP, WELL_Y, SERVO_BOT - FIT, CUT)
    for dy in (-CLAMP_SCREW_DY, CLAMP_SCREW_DY):
        tip = bd.Pos(CLAMP_SCREW_X, AXLE_Y + dy, HOUSE_Z0 + CLAMP_SINK + CLAMP_SCREW_L)
        s -= tip * bd.Cylinder(SCREW_PILOT / 2, CLAMP_SCREW_L + WALL, align=UNDER) + tip * bd.Sphere(SCREW_PILOT / 2)
    return s


def _clamp_blank(grow=0.0):
    """Outline of the flat plate that closes the motor pocket from below, open to the rear and outboard."""
    x0 = MOTOR_X - MOTOR_BACK - FIT - WALL - grow
    x1, y0 = (HOUSE_X + WALL, HOUSE_REAR - WALL) if grow else (HOUSE_X, HOUSE_REAR)
    y1 = AXLE_Y + CLAMP_HALF_Y + grow
    s = slab(x0, x1, y0, y1, HOUSE_Z0 - grow, CLAMP_TOP)
    return s if grow else round_edges(s, CLAMP_R, lambda e: along_z(e) and e.center().X < x0 + FIT and e.center().Y > AXLE_Y)


def motor_clamp_r():
    """Belly plate under one gearmotor; its rear end carries on the round of the housing."""
    s = round_edges(_clamp_blank(), CLAMP_EASE, lambda e: abs(e.center().Z - CLAMP_TOP) < EPS
                    and e.center().X < HOUSE_X - FIT and e.center().Y > HOUSE_REAR + FIT)
    s &= _house_profile(-CUT, CUT) + slab(0, HOUSE_X, AXLE_Y, 0, HOUSE_Z0, CUT)
    for dy in (-CLAMP_SCREW_DY, CLAMP_SCREW_DY):
        s -= bd.Pos(CLAMP_SCREW_X, AXLE_Y + dy, 0) * bd.Cylinder(SCREW_CLR / 2, CUT)
        sink = bd.Pos(CLAMP_SCREW_X, AXLE_Y + dy, HOUSE_Z0 + CLAMP_SINK) * bd.Cylinder(SINK_R, 2 * CLAMP_SINK, align=UNDER)
        s -= bd.fillet(sink.edges().group_by(bd.Axis.Z)[-1], NOTCH_R - EPS)
    return s


def _half_bosses(s):
    """Screw bosses and pilots of the lids and the side plate."""
    bay = slab(0, SIDE_X, WELL_Y, TUB_FRONT, HOUSE_Z0, CUT)
    h = BOSS_OD / 2
    side, top = (*PLATE_SCREWS, *GUARD_SCREWS), (*LID_SCREWS, *PAD_SCREWS)
    for y, z in side:
        s += _under_lid(slab(SIDE_X - SCREW_L, SIDE_X, y - h, y + h, HOUSE_Z0, CUT)) & bay
    for x, y in top:
        lean = SCREW_L * math.sin(math.radians(lid_slope(y)))       # the screws lean back with the lid
        s += _under_lid(slab(x - h, x + h, y - h - lean, TUB_FRONT if (x, y) in PAD_SCREWS else y + h, HOUSE_Z0, CUT)) & bay
    for y, z in side:
        s -= pilot_x(SIDE_X - SCREW_L + WALL, SIDE_X + WALL, y, z)
    for x, y in top:
        s -= normal_rod(SCREW_PILOT / 2, x, y, SKIN, SCREW_L + FIT)
        s -= on_lid(x, y, -SCREW_L - FIT) * bd.Sphere(SCREW_PILOT / 2)
    return s


def _half_ear(s):
    """Hinge bore, fender socket and the slot that lets the driver reach the servo screw."""
    s -= rod_x(PIN_D / 2, EAR_X0 - WALL, HOUSE_X + WALL, HINGE_Y, HINGE_Z)
    s -= rod_x(FEND_PEG_D / 2 + FIT, HOUSE_X - FEND_PEG_L - FIT, HOUSE_X + WALL, *FEND_PEG)
    y = SERVO_Y + TAB_HOLE
    return s - slab(BAY_X - WALL, BAY_X + 2 * WALL, y - HEAD_CLR_R, y + HEAD_CLR_R, HINGE_Z - HEAD_CLR_R, CUT)


def _at_lid(e):
    """An upright corner that ends under a lid."""
    top = max((e.position_at(0), e.position_at(1)), key=lambda p: p.Z)
    return EAR_FRONT - EPS < top.Y < TUB_FRONT and lid_top(top.Y) - top.Z < SKIN + WALL / 2


def _battery_walls():
    """Two low walls on the battery's open sides: one along it, one in front of it."""
    x = BAT[0] + BAT_W / 2 + PACK_GAP
    y = BAT[1] + BAT_L / 2 + PACK_GAP
    z0, z1 = FLOOR_Z - FLOOR_T / 2, FLOOR_Z + PACK_WALL_H
    y0, y1 = LID_REAR_Y + BOSS_OD / 2 + PACK_WALL_GAP, y - PACK_WALL_GAP
    x1 = -(INNER_X + BOSS_OD / 2 + PACK_WALL_GAP)
    return slab(x, x + PACK_WALL_T, y0, y1, z0, z1) + slab(-SIDE_X + WALL / 2, x1, y, y + PACK_WALL_T, z0, z1)


def _bought():
    """Envelopes of the bought parts that live in the tub, for the corner rounding."""
    pack = lambda at, le, w, h: bd.Pos(*at) * bd.Box(w, le, h)  # noqa: E731
    motor = slab(MOTOR_X - MOTOR_BACK, MOTOR_X + MOTOR_FACE, AXLE_Y - MOTOR_W / 2, AXLE_Y + MOTOR_W / 2,
                 AXLE_Z - MOTOR_H / 2, AXLE_Z + MOTOR_H / 2)
    case = bd.Pos(SERVO_X, SERVO_Y, HINGE_Z) * bd.Box(SERVO_H, SERVO_L, SERVO_W)
    ears = slab(TAB_X, TAB_X + TAB_T, SERVO_Y - TAB_HALF, SERVO_Y + TAB_HALF, SERVO_BOT, SERVO_TOP)
    screws = [bd.Pos(CLAMP_SCREW_X, AXLE_Y + dy, 0) * bd.Cylinder(SCREW_PILOT / 2, SCREW_L * 3)
              for dy in (-CLAMP_SCREW_DY, CLAMP_SCREW_DY)]
    clamp = motor_clamp_r()
    # the mouth of the motor pocket: a filler would end in a feather edge there
    mouth = slab(BAY_X - NOTCH_R, BAY_X, AXLE_Y - MOTOR_W / 2 - WALL, AXLE_Y + MOTOR_W / 2 + WALL, SERVO_BOT, SERVO_TOP)
    return [mouth, mirror_x(mouth), pack(BAT, BAT_L, BAT_W, BAT_H), pack(ESC, ESC_L, ESC_W, ESC_H), motor, mirror_x(motor), case, ears,
            clamp, mirror_x(clamp), *screws, *(mirror_x(q) for q in screws)]


def chassis():
    half = _half_ear(_half_bosses(_half_tub()))
    s = half + mirror_x(half)
    # servo cradle: a rib under the case and a post behind the front mounting ear
    x1 = TAB_X
    x0 = x1 - SCREW_L + TAB_T - WALL
    y1 = SERVO_Y + SERVO_L / 2
    z0 = FLOOR_Z - FLOOR_T / 2
    s += slab(-WALL, WALL, HOUSE_REAR + WALL / 2, y1, z0, SERVO_BOT)
    s -= slab(-2 * WALL, 2 * WALL, *CRADLE_GAP_Y, FLOOR_Z, SERVO_BOT - 2 * WALL)      # wires pass under the servo
    s += slab(x0, x1, y1 + FIT, SERVO_Y + TAB_HALF, z0, SERVO_TOP - WALL)
    s -= pilot_x(x0 + BOSS_OD / 2, x1 + WALL, SERVO_Y + TAB_HOLE, HINGE_Z)
    s += _battery_walls()
    # the front wall and the bay walls stay clear of the arm's ribs
    gap = [(y, z - RUN) for y, z in ARM_UNDER[:4]]
    s -= poly_yz([*gap, (gap[-1][0], CUT), (gap[0][0], CUT)], -BAY_X, BAY_X)
    # wires cross the channel through the bay walls
    s -= slab(-BAY_X - 2 * WALL, BAY_X + 2 * WALL, WIRE_Y0, WIRE_Y1, FLOOR_Z + WALL, WIRE_Z1)
    s = soften(round_posts(s), _bought(), trimmed=lambda e: along_z(e) and _at_lid(e))
    line = lid_line(SKIN, EAR_FRONT, TUB_FRONT + WALL)        # corner fillers stop under the lids
    over = poly_yz([*line, (line[-1][0], CUT), (line[0][0], CUT)], LID_X0, CUT)
    s -= over + mirror_x(over)
    # the front posts end in an acute rim against the steep front of the lids: blunt it
    y0 = PLATE_SCREWS[0][0] - BOSS_OD / 2
    s = s.solids()[0]
    rims = [e for e in s.edges() if along_x(e) and abs(e.center().Y - y0) < EPS and e.center().Z > FLOOR_Z + NOTCH_R + EPS]
    return s.chamfer(RIM_CUT, None, rims) if rims else s


# ------------------------------------------------------------------------------------------------------- flipper
def _arm_solid(half_x, drop, bottom):
    """Region between the arm's top line lowered by `drop` and the (y, z) polyline `bottom` (front to rear)."""
    pt = lambda p: (-half_x, p[0], p[1] - drop)  # noqa: E731
    a, m, b, q, c, e = (pt(p) for p in (*HUMP, ARM_LOW, LID_CREASE, (TEE_Y0, TEE_BACK_Z)))
    low = bd.Polyline(e, *[(-half_x, *p) for p in bottom], a)
    f = bd.make_face(bd.Wire([bd.ThreePointArc(a, m, b), bd.Line(b, q), bd.Line(q, c), bd.Line(c, e), *low.edges()]))
    return bd.Solid.extrude(f.face(), bd.Vector(2 * half_x, 0, 0))


def flipper():
    """One print: root strip between the ears, hump over the servo, straight arm between the lids, full-width front plate with two lips."""
    s = _arm_solid(ARM_X, 0, ARM_UNDER) - _arm_solid(CHEEK_X, SKIN, ((TEE_Y0, -CUT), (HUMP[0][0], -CUT)))
    s -= slab(-CHEEK_X, CHEEK_X, -CUT, HUMP[0][0], 0, CUT)
    root = slab(-ARM_X, ARM_X, ROOT_Y, HUMP[0][0] + SKIN, HUMP[0][1] - ROOT_T, HUMP[0][1])
    s += root - slab(TAB_X - RUN, TAB_X + TAB_T + RUN, *EAR_SLOT_Y, 0, CUT)
    s += rod_x(HUB_R_ARM, -ARM_X, ARM_X, HINGE_Y, HINGE_Z) - slab(-CHEEK_X, CHEEK_X, -CUT, 0, 0, CUT)
    # front plate: a thin wedge from the lid line down to the lip
    tee = poly_yz([(TEE_Y0, TEE_Z0), (TEE_Y1, TEE_Z0), (TEE_Y1, TEE_Z0 + LIP_T), (TEE_Y0, TEE_BACK_Z)], -TEE_X, TEE_X)
    s += tee - poly_yz(TEE_HOLLOW, -TEE_X + RIB_T, TEE_X - RIB_T)
    lip = slab(TAB_FRONT_X - TAB_FRONT_W / 2, TAB_FRONT_X + TAB_FRONT_W / 2, TEE_Y1 - WALL, TEE_Y1 + TAB_FRONT_L,
               TEE_Z0, TEE_Z0 + LIP_T)
    s += lip + mirror_x(lip)
    s -= rod_x(PIN_D / 2 + FIT, -CUT, CUT, HINGE_Y, HINGE_Z)
    return s - _horn(FIT / 3)


def _horn(grow=0.0):
    x0, x1 = HORN_X0 - grow, HORN_X1 + grow
    w = HORN_W / 2 + grow
    y1 = HINGE_Y + HORN_L - HORN_W / 2
    s = rod_x(HORN_R + grow, x0, x1, HINGE_Y, HINGE_Z) + slab(x0, x1, HINGE_Y, y1, HINGE_Z - w, HINGE_Z + w)
    return s + rod_x(w, x0, x1, y1, HINGE_Z)


def horn():
    return _horn()


def hinge_pin_r():
    x0 = HORN_X1 + FIT
    return rod_x(PIN_D / 2, x0, x0 + PIN_L, HINGE_Y, HINGE_Z)


# --------------------------------------------------------------------------------------------------- lids and pads
def _lid():
    dr, df = (SKIN * math.sin(math.radians(a)) for a in (REAR_SLOPE, FRONT_SLOPE))    # square ends
    s = poly_yz([*lid_line(), *reversed(lid_line(SKIN, LID_REAR[0] - dr, LID_FRONT[0] - df))], LID_X0, LID_X1)
    s -= slab(0, HOUSE_X + 2 * FIT, -CUT, EAR_FRONT + NOTCH_R + 2 * FIT, 0, CUT)      # notch round the ear
    for x, y in (*LID_SCREWS, *PAD_SCREWS):
        s -= normal_rod(SCREW_CLR / 2, x, y, SKIN, 2 * SKIN)
    return s


def _keeper(x, z_top):
    """Rib under a lid that ends just above the pack on the floor."""
    return slab(x - KEEP_L / 2, x + KEEP_L / 2, KEEP_Y, KEEP_Y + KEEP_T, z_top + FIT, lid_top(KEEP_Y) - SKIN / 2)


def switch_pose():
    """Flange flat against the underside of the right lid, lever up through it."""
    a = lid_slope(SWITCH_Y)
    return bd.Pos(SWITCH_X, SWITCH_Y, lid_top(SWITCH_Y)) * bd.Rot(-a, 0, 0) * bd.Pos(0, 0, -SKIN - SW_FLANGE[2])


def lid_l():
    return mirror_x(_lid() + _keeper(-BAT[0], BAT[2] + BAT_H / 2))


def lid_r():
    """Right lid: keeper rib for the ESC, socket and lever slot for the power switch."""
    fl, fw, fz = SW_FLANGE
    sock = bd.Pos(0, 0, fz - SW_BODY[1] / 2) * (
        bd.Box(fl + 2 * WALL, fw + 2 * WALL, SW_BODY[1] + SKIN) - bd.Box(fl, fw, CUT))
    slot = bd.Pos(0, 0, fz) * bd.Box(2 * (SW_LEVER[2] + SW_LEVER[0] / 2 + 2 * FIT), SW_LEVER[1] + 4 * FIT, 3 * SKIN)
    return _lid() + _keeper(ESC[0], ESC[2] + ESC_H / 2) + switch_pose() * sock - switch_pose() * slot


def pad_r():
    a = math.radians(FRONT_SLOPE)
    y1 = LID_FRONT[0] - PAD_T * math.sin(a) / 2
    foot = [(y, lid_top(y)) for y in (y1, y1 - PAD_L * math.cos(a))]
    head = [(y + PAD_T * math.sin(a), z + PAD_T * math.cos(a)) for y, z in reversed(foot)]
    s = poly_yz([*foot, *head], LID_X0, LID_X1)
    for x, y in PAD_SCREWS:
        s -= normal_rod(SCREW_CLR / 2, x, y, 2 * PAD_T, SKIN)
    return s


# -------------------------------------------------------------------------------------- clear plates, guards, fenders
def side_plate_r():
    pts = [(TIP_Y, TIP_Z), (PLATE_SHOULDER_Y, PLATE_TOP_Z), (PLATE_REAR_Y, PLATE_TOP_Z), (PLATE_REAR_Y, PLATE_Z0),
           (TUB_FRONT, PLATE_Z0)]
    s = poly_yz(pts, PLATE_IN, PLATE_OUT)
    for (y, z), r in zip(pts, (TIP_R, PLATE_R_TOP, PLATE_R_TOP, PLATE_R_LOW)):
        s = round_edges(s, r, lambda e: along_x(e) and math.hypot(e.center().Y - y, e.center().Z - z) < FIT)
    for y, z in (*PLATE_SCREWS, *GUARD_SCREWS, *FEND_SCREWS):
        s -= rod_x(SCREW_CLR / 2, PLATE_IN - WALL, PLATE_OUT + WALL, y, z)
    return s


def guard_r():
    x0, x1 = PLATE_OUT, PLATE_OUT + GUARD_T
    s = sector(GUARD_R - GUARD_W / 2, GUARD_R + GUARD_W / 2, -GUARD_A, GUARD_A, x0, x1)
    for y, z in GUARD_SCREWS:
        s += rod_x(GUARD_BOSS_R, x0, x1, y, z)
    for y, z in GUARD_SCREWS:
        s -= rod_x(SCREW_CLR / 2, x0 - WALL, x1 + WALL, y, z)
    return s


def fender_r():
    s = round_edges(sector(FEND_R0, FEND_R1, FEND_A0, FEND_A1, HOUSE_X + FIT, PLATE_IN), R_IN, along_x)
    s += rod_x(FEND_PEG_D / 2, HOUSE_X - FEND_PEG_L, HOUSE_X + WALL, *FEND_PEG)
    for y, z in FEND_SCREWS:
        s -= rod_x(SCREW_PILOT / 2, PLATE_IN - SCREW_L + PLATE_T - FIT, PLATE_IN + WALL, y, z)
    return s


# -------------------------------------------------------------------------------------------------------- wheels
def _axle(r, x0, x1):
    return rod_x(r, x0, x1, AXLE_Y, AXLE_Z)


def hub_r():
    """Cup hub: the ring reaches back over the gearbox, the web sits outboard of it."""
    s = _axle(HUB_R, TYRE_X0, HUB_X1) - _axle(HUB_R - HUB_WALL, TYRE_X0 - WALL, WEB_X0)
    s -= _axle(HUB_R - HUB_WALL, WEB_X1, HUB_X1 + WALL)
    s += _axle(BOSS_R, WEB_X0, HUB_X1)
    for a in (0, 180):
        s -= rod_x(SPOKE_HOLE_R, WEB_X0 - WALL, HUB_X1, *on_circle(AXLE_Y, AXLE_Z, SPOKE_R, a))
    bore = _axle(SHAFT_D / 2 + FIT / 3, WEB_X0 - WALL, HUB_X1 + WALL)
    return s - (bore & slab(0, CUT, -CUT, CUT, 0, AXLE_Z + SHAFT_FLAT + FIT / 3))


def tyre_r():
    s = round_edges(_axle(WHEEL_R, TYRE_X0, TYRE_X1), GROOVE_W, lambda e: e.geom_type == bd.GeomType.CIRCLE)
    s -= _axle(HUB_R, TYRE_X0 - WALL, TYRE_X1 + WALL)
    pitch = (TYRE_X1 - TYRE_X0) / (GROOVES + 1)
    for i in range(GROOVES):
        x = TYRE_X0 + (i + 1) * pitch
        s -= _axle(CUT, x - GROOVE_W / 2, x + GROOVE_W / 2) - _axle(WHEEL_R - GROOVE_D, x - GROOVE_W, x + GROOVE_W)
    return s


RIGHT = {"pad": pad_r, "side_plate": side_plate_r, "guard": guard_r, "fender": fender_r, "hub": hub_r,
         "tyre": tyre_r, "hinge_pin": hinge_pin_r, "motor_clamp": motor_clamp_r}
PARTS = {"chassis": chassis, "flipper": flipper, "horn": horn, "lid_r": lid_r,
         "lid_l": lid_l}
for _n, _f in RIGHT.items():
    PARTS[f"{_n}_r"] = _f
    PARTS[f"{_n}_l"] = (lambda f: lambda: mirror_x(f()))(_f)
