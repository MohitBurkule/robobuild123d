"""Wendsleydale made parts (build123d), all modelled in the robot frame at rest.

The tub is robot.cad.chassis inside this robot's own outside: a housing between the wheels, whose gearmotors go in from below,
and a bay ahead of each wheel under a lid with a crease."""
import math
from dataclasses import replace

import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Cradle, Lid, Post, Shell, Stop, Window
from robot.cad.parts_lib import rod_x, span as slab
from robot.shapes import pair

from .params import *  # noqa: F401,F403

EPS = 1e-3
QUARTER = 90.0
UNDER = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)


# ------------------------------------------------------------------------------------------------------- helpers
def mirror_x(s):
    return s.mirror(bd.Plane.YZ)


def poly_yz(pts, x0, x1):
    """Closed (y, z) polygon extruded from x0 to x1."""
    f = bd.make_face(bd.Polyline(*[(x0, y, z) for y, z in pts], close=True))
    return bd.Solid.extrude(f.face(), bd.Vector(x1 - x0, 0, 0))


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


def outside():
    """The housing with its ears, both bays up to the underside of their lids, and the servo's place between them."""
    middle = slab(-LID_X0, LID_X0, EAR_FRONT, SERVO_Y + TAB_HALF, HOUSE_Z0, HOUSE_TOP)
    return _house_profile(-HOUSE_X, HOUSE_X) + _under_lid(CHASSIS.shell.block()) + middle


def room():
    """What bounds the hollow: the round between floor and rear wall, and the lids."""
    s = slab(-CUT, CUT, HOUSE_REAR + WALL, CUT, FLOOR_Z, CUT)
    s = round_edges(s, HOUSE_R_LOW - WALL, lambda e: along_x(e) and e.center().Y < 0 and e.center().Z < FLOOR_Z + FIT)
    return s - _over_lids(EAR_FRONT, TUB_FRONT)


def screw_posts():
    """Right-hand posts: under the lid's and the pad's screws, and on the outer wall for the screws through the side plate."""
    h = BOSS_OD / 2
    spots = [*LID_SCREWS, *PAD_SCREWS, (SIDE_X - SCREW_L + h, PLATE_SCREWS[0][0]), (SIDE_X - SCREW_L + h, LID_REAR_Y)]
    return [Post(x, y, h, square=True, min_gap=POST_GAP) for x, y in spots]


def solid_spots():
    """(x0, x1, y0, y1) right of the middle that stay solid: the ear, the bay's inner wall, and what the lid's screws lean back into."""
    h = BOSS_OD / 2
    lean = [(x - h, x + h, y - h - SCREW_L * math.sin(math.radians(lid_slope(y))), y) for x, y in (*LID_SCREWS, *PAD_SCREWS)]
    return [(BAY_X, HOUSE_X, HOUSE_REAR, EAR_FRONT), (BAY_X, BAY_X + WALL, WELL_Y + 2 * WALL, TUB_FRONT), *lean]


def motor_bay(name, side):
    """The gearmotor goes in from below and stands out of the housing, into the hub."""
    x = sorted(side * (MOTOR_X + end) for end in (MOTOR.tail, MOTOR.face))
    body = Box3((x[0], AXLE_Y - MOTOR_W / 2, AXLE_Z - MOTOR_H / 2), (x[1], AXLE_Y + MOTOR_W / 2, AXLE_Z + MOTOR_H / 2))
    return Window(Cradle(name, body, (), lifts=False), "+x" if side > 0 else "-x", 0.0, 0.0)


def servo_bay():
    """A rib under the case, run on to the rear wall, and a post behind the front mounting ear."""
    body = SERVO_BOXES[""]
    x0 = TAB_X - SCREW_L + TAB_T - WALL
    heel = Stop(-1, WALL, body.lo[1] - HOUSE_REAR - WALL / 2, 0.0, off=-SERVO_X, axis=1)
    post = Stop(1, (TAB_X - x0) / 2, TAB_HALF - SERVO_L / 2 - FIT, SERVO_W - WALL, FIT, (TAB_X + x0) / 2 - SERVO_X, axis=1)
    return Cradle("servo", body, ((-WALL, WALL),), stops=(heel, post), seat=SERVO_L)


def battery_bay():
    """Two low walls on the battery's open sides, one along it, one in front of it; screw posts and the outer wall are the others."""
    up, half = PACK_WALL_H - PACK_LIFT, BAT_L / 2 + PACK_GAP - PACK_WALL_GAP
    x0, x1 = WALL / 2 - SIDE_X, -(INNER_X + BOSS_OD / 2 + PACK_WALL_GAP)
    front = Stop(1, (x1 - x0) / 2, PACK_WALL_T, up, PACK_GAP, (x0 + x1) / 2 - BAT[0], axis=1)
    return Cradle("battery", BATTERY.at(*BAT[:2], FLOOR_Z + PACK_LIFT), (), stops=(Stop(1, half, PACK_WALL_T, up, PACK_GAP), front))


SERVO_BOXES = SERVO.at(SERVO_X, SERVO_Y, HINGE_Z)
CHASSIS = Chassis(
    # `soften` rounds the corners of the finished tub, so the plan leaves them square
    Shell(PLAN, WALL, HOUSE_Z0, FLOOR_Z, HOUSE_TOP,
          tuple(p for q in screw_posts() for p in (q, replace(q, x=-q.x))),
          tuple(k for x0, x1, *y in solid_spots() for k in ((x0, x1, *y), (-x1, -x0, *y))), corner_r=0.0, notch_r=0.0),
    Lid(PLAN, HOUSE_TOP, HOUSE_TOP + SKIN),         # nothing stands higher than the ears; the creased lids are `room()`'s business
    bays=(motor_bay("motor right", 1), motor_bay("motor left", -1), servo_bay(), battery_bay()),
    loose=(("servo rear ear", SERVO_BOXES[" ear low"]), ("servo front ear", SERVO_BOXES[" ear high"]),
           ("esc", ESC_PACK.at(*ESC[:2], FLOOR_Z + PACK_LIFT))),
)


# the motor pocket: its stop behind the can, and the block round it, which leaves a full wall beside the clamp's recess
POCKET_X0 = MOTOR_X - MOTOR_BACK - FIT
BLOCK_X0 = POCKET_X0 - WALL - FIT - WALL
BLOCK_Y1 = AXLE_Y + CLAMP_HALF_Y + WALL


def motor_block():
    """Block round the right motor's pocket."""
    y0, top = AXLE_Y - MOTOR_W / 2 - MOTOR_WALL, AXLE_Z + MOTOR_H / 2 + MOTOR_WALL
    # the servo, the flipper's hinge hub and the horn sit right above the motor can
    return slab(BLOCK_X0, BAY_X, y0, BLOCK_Y1, HOUSE_Z0, SERVO_BOT - FIT) + slab(BAY_X, HOUSE_X, y0, BLOCK_Y1, HOUSE_Z0, top)


def sill():
    """Ledge inside the rear window's sill, on 45 degrees."""
    y0, y1 = HOUSE_REAR + WALL / 2, HOUSE_REAR + WALL + RAMP
    return poly_yz([(y0, WINDOW_Z), (y1, WINDOW_Z - RAMP), (y1, FLOOR_Z - WALL / 2), (y0, FLOOR_Z)], -BAY_X, BAY_X)


def motor_pocket():
    """Cutters of the right pocket, open below and outboard, with a wire slot in the stop behind the can."""
    x0, x1 = POCKET_X0, MOTOR_X + MOTOR_FACE
    pw, roof = MOTOR_W / 2 + FIT / 2, AXLE_Z + MOTOR_H / 2 + FIT / 3
    out = [slab(x0, x1, AXLE_Y - pw, AXLE_Y + pw, 0, roof), _clamp_blank(FIT),
           slab(BLOCK_X0 - WALL, x0 + WALL, AXLE_Y - TAB_SLOT_Y, AXLE_Y + TAB_SLOT_Y, AXLE_Z - TAB_SLOT_Z, CUT)]
    ease = NOTCH_R * math.sqrt(0.5)             # rounds that pass through the corners, the motor's own are square
    x = x0 + math.sqrt(NOTCH_R ** 2 - CORNER_IN ** 2)
    for side in (-1, 1):
        out.append(rod_x(NOTCH_R, BAY_X - 2 * NOTCH_R, x1, AXLE_Y + side * (pw - ease), roof - ease))
        out.append(bd.Pos(x, AXLE_Y + side * (pw - CORNER_IN), roof) * bd.Cylinder(NOTCH_R, roof - CLAMP_TOP + WALL, align=UNDER))
    return out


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


def ear_cuts():
    """Right-hand hinge bore, fender socket and the slot that lets the driver reach the servo screw."""
    y = SERVO_Y + TAB_HOLE
    return [rod_x(PIN_D / 2, EAR_X0 - WALL, HOUSE_X + WALL, HINGE_Y, HINGE_Z),
            rod_x(FEND_PEG_D / 2 + FIT, HOUSE_X - FEND_PEG_L - FIT, HOUSE_X + WALL, *FEND_PEG),
            slab(BAY_X - WALL, BAY_X + 2 * WALL, y - HEAD_CLR_R, y + HEAD_CLR_R, HINGE_Z - HEAD_CLR_R, CUT)]


def openings():
    """What is cut before the corners are rounded: motor pockets, ears, rear window, the arm's way and the wires' ways."""
    gap = [(y, z - RUN) for y, z in ARM_UNDER[:4]]                  # the front and the bay walls stay clear of the arm's ribs
    arm = poly_yz([*gap, (gap[-1][0], CUT), (gap[0][0], CUT)], 0, BAY_X)
    window = slab(0, BAY_X, HOUSE_REAR - WALL, HOUSE_REAR + 2 * WALL, WINDOW_Z, CUT)
    under_servo = slab(0, 2 * WALL, *CRADLE_GAP_Y, FLOOR_Z, SERVO_BOT - 2 * WALL)
    across = slab(0, BAY_X + 2 * WALL, WIRE_Y0, WIRE_Y1, FLOOR_Z + WALL, WIRE_Z1)
    return [half for c in (*motor_pocket(), *ear_cuts(), arm, window, under_servo, across) for half in pair(c)]


def pilots():
    """Every screw's pilot, with a ball end."""
    out = []
    for y, z in (*PLATE_SCREWS, *GUARD_SCREWS):
        out += pair(pilot_x(SIDE_X - SCREW_L + WALL, SIDE_X + WALL, y, z))
    for x, y in (*LID_SCREWS, *PAD_SCREWS):
        out += pair(normal_rod(SCREW_PILOT / 2, x, y, SKIN, SCREW_L + FIT) + on_lid(x, y, -SCREW_L - FIT) * bd.Sphere(SCREW_PILOT / 2))
    for dy in (-CLAMP_SCREW_DY, CLAMP_SCREW_DY):
        tip = bd.Pos(CLAMP_SCREW_X, AXLE_Y + dy, HOUSE_Z0 + CLAMP_SINK + CLAMP_SCREW_L)
        out += pair(tip * bd.Cylinder(SCREW_PILOT / 2, CLAMP_SCREW_L + WALL, align=UNDER) + tip * bd.Sphere(SCREW_PILOT / 2))
    x0 = TAB_X - SCREW_L + TAB_T - WALL
    return [*out, pilot_x(x0 + BOSS_OD / 2, TAB_X + WALL, SERVO_Y + TAB_HOLE, HINGE_Z)]


def _at_lid(e):
    """An upright corner that ends under a lid."""
    top = max((e.position_at(0), e.position_at(1)), key=lambda p: p.Z)
    return EAR_FRONT - EPS < top.Y < TUB_FRONT and lid_top(top.Y) - top.Z < SKIN + WALL / 2


def _bought():
    """The bought parts that live in the tub, the clamps and their screws: the corner rounding stays off them."""
    screws = [bd.Pos(CLAMP_SCREW_X, AXLE_Y + dy, 0) * bd.Cylinder(SCREW_PILOT / 2, SCREW_L * 3) for dy in (-CLAMP_SCREW_DY, CLAMP_SCREW_DY)]
    # the mouth of the motor pocket: a filler would end in a feather edge there
    mouth = slab(BAY_X - NOTCH_R, BAY_X, AXLE_Y - MOTOR_W / 2 - WALL, AXLE_Y + MOTOR_W / 2 + WALL, SERVO_BOT, SERVO_TOP)
    return [b.solid() for b in CHASSIS.boxes().values()] + [half for q in (mouth, motor_clamp_r(), *screws) for half in pair(q)]


def _over_lids(y0, y1):
    """Everything above the lids' undersides between y0 and y1."""
    line = lid_line(SKIN, y0, y1)
    over = poly_yz([*line, (line[-1][0], CUT), (line[0][0], CUT)], LID_X0, CUT)
    return over + mirror_x(over)


def _rounded(body):
    """The openings, then all inside corners round; the corner fillers stop under the lids."""
    s = soften(round_posts(body - openings()), _bought(), trimmed=lambda e: along_z(e) and _at_lid(e))
    s = (s - _over_lids(EAR_FRONT, TUB_FRONT + WALL)).solids()[0]
    # the front posts end in an acute rim against the steep front of the lids: blunt it
    y0 = PLATE_SCREWS[0][0] - BOSS_OD / 2
    rims = [e for e in s.edges() if along_x(e) and abs(e.center().Y - y0) < EPS and e.center().Z > FLOOR_Z + NOTCH_R + EPS]
    return s.chamfer(RIM_CUT, None, rims) if rims else s


def chassis():
    return CHASSIS.tub([*pair(motor_block()), sill()], pilots(), outside(), room(), _rounded)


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
