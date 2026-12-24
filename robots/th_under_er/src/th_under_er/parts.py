"""Made parts of Th'UNDER'er. `build(part=...)` returns one solid; every size comes from params.py."""
import math

import build123d as bd

from robot.cad.bay import Face
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Rails, Shell, Stop
from robot.cad.parts_lib import both, extrude_z as plate, polar, rect, span as box
from robot.cad.rounding import soften

from . import params as P

MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
BIG = 200.0
EPS = 0.01


def cyl(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, z0) * bd.Cylinder(r, z1 - z0, align=MIN)


def cylx(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos(x0, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0, align=MIN)


def one(shape):
    s = shape.solids()
    return max(s, key=lambda q: q.volume)


def pocket_box(x0, x1, y0, y1, z0, z1):
    """A pocket for a square part: round reliefs in the four corners, so the part seats and no corner is sharp."""
    s = box(x0, x1, y0, y1, z0, z1)
    dx, dy = (P.INNER_R - v for v in P.RELIEF)
    for x in (x0 + dx, x1 - dx):
        for y in (y0 + dy, y1 - dy):
            s += cyl(P.INNER_R, z0, z1, x, y)
    return s


def _is_inside_corner(shape, edge, eps=0.05, n=8):
    """True when more than half of a small circle round the edge's middle lies in the material."""
    p, t = edge.position_at(0.5), edge.tangent_at(0.5)
    ring = bd.Plane(origin=p, z_dir=t)
    pts = (ring.from_local_coords(bd.Vector(*polar(eps, 360 * (k + 0.5) / n))) for k in range(n))
    return sum(shape.is_inside(q) for q in pts) > n / 2 + 1


def round_inside(shape, pick, radius=P.ROOT_R):
    """Fillet the inside corners `pick(edge)` accepts: all at once, else halve the set until the edges OpenCascade cannot
    round are alone; those try half the radius, then stay sharp and the verifier names them."""
    mids = [e.position_at(0.5) for e in shape.edges() if e.length > 4 * EPS and pick(e) and _is_inside_corner(shape, e)]

    def go(s, mids, r):
        edges = [min(s.edges(), key=lambda q: (q.position_at(0.5) - m).length) for m in mids]
        try:
            new = one(bd.fillet(edges, r))
            if new.is_valid:
                return new
        except (ValueError, RuntimeError):
            pass
        if len(mids) > 1:
            half = len(mids) // 2
            return go(go(s, mids[:half], r), mids[half:], r)
        return go(s, mids, r / 2) if r == radius else s

    return go(shape, mids, radius) if mids else shape


def is_upright(e):
    return e.geom_type == bd.GeomType.LINE and abs(e.tangent_at(0.5).Z) > 0.99


# ------------------------------------------------------------------ tub and lid from the shared generator
_CORNERS = ((P.JOG_X[0], P.NOSE_Y), (P.JOG_X[1], -P.END_Y), (P.END_X, -P.END_Y), (P.END_X, P.END_Y), *P.FLANK)
PLAN = Plan(tuple((*c, P.OUTLINE_FILLET) for c in _CORNERS))
SOLID_X = P.GM_STOP - P.GM_STOP_T                       # the motors sit in solid blocks from here to the end walls
MOTOR_BLOCK = (SOLID_X, P.END_X, P.NOSE_Y, P.MOT.width / 2 + P.GM_GAP + P.WALL)
END_BLOCK = (P.DECK_X - P.BOSS_R + P.RELIEF[1], P.END_X, -P.END_Y, P.END_Y)     # deck and pod screws


def _both_sides(*spans):
    return spans + tuple((-x1, -x0, y0, y1) for x0, x1, y0, y1 in spans)


# The battery stands lower than the rest, in the belly: that is the chassis' floor, and `cavity()` ends the rooms higher up elsewhere.
CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.BAT_FLOOR - P.FLOOR_T, P.BAT_FLOOR, P.CAV_TOP, keep=_both_sides(MOTOR_BLOCK, END_BLOCK),
          corner_r=0.0, notch_r=0.0),
    Lid(PLAN, P.CAV_TOP, P.DECK_TOP),
    motors=(MotorSeat("drive", P.MOT, P.GM_X, 0.0, 0.0, (), 0.0, P.GM_GAP, P.GM_GAP,
                      Stop(-1, P.MOT.width / 2, P.GM_STOP_T, P.MOT.height / 2 + P.GM_SLOT_Z, P.GM_GAP),
                      slot_gap=P.GM_SLOT_GAP, way=0.0, tab_half=P.MOT.tab_out + P.GM_TAB_GAP),),
    bays=(Rails("weapon ESC", P.WESC_BOX, P.RIB_T, P.CAV_BOT + P.RIB_H - P.BAT_FLOOR, P.BAY_GAP, lap=P.RIB_LAP),),
    loose=(("battery", P.BATTERY_BOX), ("receiver", P.RECEIVER_BOX), ("switch", P.SWITCH_BOX.with_coord(Face(2, 1), P.CAV_TOP))),
)


def outline():
    """The generator's plan and the round bulge of the weapon bay in its straight edge."""
    f = PLAN.sketch() + bd.Circle(P.BULGE_R)
    x = math.sqrt(P.BULGE_R ** 2 - P.NOSE_Y ** 2)
    return bd.fillet([v for v in f.vertices() if math.dist((abs(v.X), v.Y), (x, P.NOSE_Y)) < EPS], P.OUTLINE_FILLET)


def screw_points():
    """Deck screws: (x, y) for one side."""
    return [(P.DECK_X, -P.DECK_Y), (P.DECK_X, P.DECK_Y), P.NOSE_SCREW]


def lug_points():
    return [polar(P.LUG_PCR, a) for a in P.LUG_ANGLES]


def lock_point():
    """The far tooth's hole at the rest angle: the lock pin goes up through it into the tub floor."""
    return polar(P.BLADE_HOLE_PCR, P.BLADE_REST + 180)


def lead_slot(z0, z1):
    s = box(0, P.BULGE_R + P.BOSS_R, -P.LEAD_W / 2, P.LEAD_W / 2, z0, z1)
    s = bd.fillet(s.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0], P.INNER_R)
    return bd.Rot(0, 0, P.LEAD_ANGLE) * s


def disc(r, x=0.0, y=0.0):
    return bd.Pos(x, y) * bd.Circle(r)


def close_corners(sketch, r=P.INNER_R):
    """Round every inside corner of a plan: grow by r, shrink by r."""
    return bd.offset(bd.offset(sketch, r, kind=bd.Kind.ARC), -r, kind=bd.Kind.ARC)


def tub_walls():
    """Plan of all that stands floor to deck: the generator's walls and motor blocks, and round them this robot's weapon bay
    ring and screw bosses. (The boss at the nose is no `Post`: it shares the corner beside the motor's solder tabs.)"""
    walls = outline() - CHASSIS.shell.rooms()
    walls += (disc(P.BULGE_R) & rect(-BIG, BIG, -BIG, 0)) + disc(P.RING_R) + disc(P.STUD_BOSS_R, 0, P.STUD_Y)
    x, y = P.NOSE_SCREW
    for at in ((x, y), (-x, y), *lug_points()):
        walls += disc(P.BOSS_R, *at)
    return close_corners(walls & outline()) & outline()


def jog_rooms():
    """The room in the step of the outline beside each motor block: the generator leaves one this small solid, and the robot
    has no weight to spare."""
    room = PLAN.sketch(P.WALL) & rect(SOLID_X, END_BLOCK[0], -P.END_Y, P.NOSE_Y)
    room = bd.offset(bd.offset(room, -P.INNER_R), P.INNER_R, kind=bd.Kind.ARC)
    return both(plate(room, P.CAV_BOT, P.CAV_TOP + 1)).solids()


def battery_rect(margin):
    b = P.BATTERY_BOX.grown(P.BAY_GAP + margin)
    return b.lo[0], b.hi[0], b.lo[1], b.hi[1]


def cavity():
    """What may be hollow: all over the floor, and the battery's belly pocket below that."""
    return plate(PLAN.sketch(), P.CAV_BOT, BIG) + pocket_box(*battery_rect(0), P.BAT_FLOOR, P.CAV_BOT + EPS)


def tub_block():
    """The outside: body, the skirt that shields the bell, the battery's belly."""
    skirt = close_corners(outline() + disc(P.SKIRT_R)) & disc(P.SKIRT_R)
    belly = bd.fillet(rect(*battery_rect(P.FLOOR_T)).vertices(), P.INNER_R)
    body = plate(outline(), P.BODY_BOT, P.CAV_TOP) + plate(skirt, P.SKIRT_BOT, P.BODY_BOT)
    return one(body + plate(belly, P.BAT_FLOOR - P.FLOOR_T, P.BODY_BOT))


def motor_pocket():
    """The generator cuts the motor's own box; this is its clearance, with every corner round."""
    seat, end = CHASSIS.motors[0], P.END_X - P.GM_END_WALL
    hw, half = seat.body.size[1] / 2 + P.GM_GAP, P.GM_SLOT_W / 2
    pocket = box(P.GM_STOP, end, -hw, hw, seat.body.lo[2] - P.GM_FLOOR_GAP, P.CAV_TOP + 1)
    pocket = bd.fillet(pocket.edges() - pocket.faces().sort_by(bd.Axis.Z)[-1].edges(), P.GM_POCKET_R)
    slot = bd.fillet(rect(SOLID_X - 2 * P.INNER_R, P.GM_STOP + 2 * P.INNER_R, -half, half).vertices(), P.INNER_R)
    slot = plate(slot, P.GM_SLOT_Z, P.CAV_TOP + 1)
    return pocket + bd.fillet(slot.faces().sort_by(bd.Axis.Z)[0].edges(), P.INNER_R - 2 * EPS)


def tub():
    lx, ly = lock_point()
    rear = battery_rect(P.INNER_R)[3]

    def root(e):
        q = e.position_at(0.5)
        tail = abs(q.Z - P.CAV_BOT) < EPS and q.Y > rear
        return (tail or abs(q.Z - P.BODY_BOT) < EPS) and abs(e.tangent_at(0.5).Z) < EPS

    def lead_corner(e):
        return e.geom_type == bd.GeomType.LINE and abs(e.position_at(0.5).Z - P.LEAD_Z) < EPS

    adds = [plate(tub_walls(), P.CAV_BOT, P.CAV_TOP),
            cyl(P.LOCK_R + P.WALL, P.CAV_BOT - EPS, P.CAV_TOP, lx, ly)]          # full height: the lock pin can never touch a wire
    cuts = [*both(motor_pocket()).solids(), *jog_rooms(), cyl(P.BAY_R, P.SKIRT_BOT - 1, P.CAV_TOP + 1), lead_slot(P.LEAD_Z, P.CAV_TOP + 1)]
    body = CHASSIS.tub(adds, cuts, tub_block(), cavity(), finish=lambda s: soften(one(s), P.ROOT_R, root))
    body = one(body + skid_key(0, P.KEY_H)) - cyl(P.LOCK_R, P.BODY_BOT - 1, P.CAV_TOP + 1, lx, ly)
    return soften(one(body), P.ROOT_R, lead_corner)


def skid_key(clear, height):
    """Tapered key under the tail that sits in the skid's tab: it centres the foot and leaves no sharp root."""
    base = bd.fillet(rect(-P.KEY_HALF_W - clear, P.KEY_HALF_W + clear, P.KEY_Y[0] - clear, P.KEY_Y[1] + clear).vertices(), 1.5 * P.INNER_R)
    return bd.mirror(bd.extrude(base, height, taper=P.KEY_TAPER), about=bd.Plane.XY).moved(bd.Location((0, 0, P.BODY_BOT)))


def skid():
    """Replaceable rear foot, clamped under the tail by the M3 screw."""
    y0 = P.KEY_Y[0] - P.WALL
    plan = rect(-P.FOOT_R, P.FOOT_R, y0, P.STUD_Y) + disc(P.FOOT_R, 0, P.STUD_Y)
    slope = bd.Polyline((y0, P.BODY_BOT - P.TAB_T), (P.STUD_Y - P.FOOT_R, P.FOOT_Z), (y0, P.FOOT_Z), close=True)
    s = plate(plan, P.FOOT_Z, P.BODY_BOT) - bd.extrude(bd.make_face(bd.Plane.YZ * slope), amount=BIG, both=True)
    return one(s - skid_key(P.SWITCH_FIT, P.KEY_H + P.SWITCH_FIT / 2))


def deck():
    bulge = outline() & rect(-BIG, BIG, -BIG, 0)
    b = P.SWITCH_BOX.grown(P.SWITCH_FIT)
    s = CHASSIS.lid([plate(bulge, P.CAV_TOP, P.DECK_TOP)], [cyl(P.BAY_R, 0, BIG), pocket_box(b.lo[0], b.hi[0], b.lo[1], b.hi[1], 0, BIG)])
    vent = box(P.VENT_PCR - P.VENT_W / 2, P.VENT_PCR + P.VENT_W / 2, -P.VENT_L / 2, P.VENT_L / 2, P.DECK_TOP - P.VENT_DEPTH, BIG)
    return soften(one(s - bd.Rot(0, 0, P.VENT_ANGLE) * vent), P.ROOT_R, is_upright, upright=1.0)


def cap():
    sk = bd.Sketch() + bd.Circle(P.CAP_R)
    for x, y in lug_points():
        sk += bd.Pos(x, y) * bd.Circle(P.LUG_R)
    return round_inside(one(plate(sk, P.DECK_TOP, P.DECK_TOP + P.CAP_T)), is_upright)


def _soften(face, sharp, radii):
    """Round every corner except the `sharp` ones, each with the largest of `radii` that fits."""
    for q in [(v.X, v.Y) for v in face.vertices()]:
        if min(math.dist(q, t) for t in sharp) < 1:
            continue
        for r in radii:
            v = min(face.vertices(), key=lambda v: math.dist((v.X, v.Y), q))
            try:
                face = bd.fillet([v], r)
                break
            except (ValueError, RuntimeError):
                continue
    return face


# ------------------------------------------------------------------ blade (own frame: axis z, mid-plane z = 0)
def blade():
    f = bd.make_face(bd.Polyline(*P.TOOTH, close=True))
    tip = P.TOOTH[P.TOOTH_TIP]
    f = f + bd.Rot(0, 0, 180) * f + bd.Circle(P.BLADE_HUB_R)
    f = _soften(f, [tip, (-tip[0], -tip[1])], P.BLADE_FILLETS)
    f -= bd.Circle(P.SHAFT_CLEAR_R)
    f -= bd.PolarLocations(P.BLADE_HOLE_PCR, 2) * bd.Circle(P.BLADE_HOLE_R)
    return one(plate(f, -P.BLADE_T / 2, P.BLADE_T / 2))


# ------------------------------------------------------------------ wheel (own frame: axis x, x = 0 at the axle, right side)
def hub():
    rim = cylx(P.RIM_R, P.WHEEL_IN, P.WHEEL_OUT)
    rim += cylx(P.LIP_R, P.WHEEL_IN, P.WHEEL_IN + P.LIP_W) + cylx(P.LIP_R, P.WHEEL_OUT - P.LIP_W, P.WHEEL_OUT)
    rim -= cylx(P.RIM_R - P.RIM_T, P.WHEEL_IN - 1, P.WHEEL_OUT - P.WEB_T)
    rim += cylx(P.HUB_R, P.HUB_IN, P.WHEEL_OUT)
    holes = bd.PolarLocations(P.SPOKE_PCD_R, P.SPOKES) * bd.Cylinder(P.SPOKE_HOLE_R, BIG)
    rim -= bd.Rot(0, 90, 0) * bd.Compound(children=list(holes))
    r = P.SHAFT_R - P.BORE_FIT
    bore = cylx(r, P.HUB_IN - 1, P.WHEEL_OUT + 1)
    bore -= box(0, BIG, -BIG, BIG, P.SHAFT_FLAT, BIG)
    return one(rim - bore)


def tyre():
    t = cylx(P.WHEEL_R, P.WHEEL_IN, P.WHEEL_OUT) - cylx(P.RIM_R, 0, BIG)
    t -= cylx(P.LIP_R, 0, P.WHEEL_IN + P.LIP_W) + cylx(P.LIP_R, P.WHEEL_OUT - P.LIP_W, BIG)
    for k in range(P.RIBS):
        y, z = polar(P.WHEEL_R, 360 * (k + 0.5) / P.RIBS)
        t -= cylx(P.RIB_R, 0, BIG, y, z)
    return one(t)


# ------------------------------------------------------------------ pod (right side)
def _below(shape, a, b, c, shift=0.0):
    """Keep the part of `shape` on the inboard side of the plane through a, b, c (moved `shift` along x)."""
    a, b, c = (bd.Vector(*p) + bd.Vector(shift, 0, 0) for p in (a, b, c))
    n = (b - a).cross(c - a).normalized()
    n = n if n.X > 0 else n * -1
    return bd.split(shape, bisect_by=bd.Plane(origin=a, z_dir=n), keep=bd.Keep.BOTTOM)


def pod_envelope(shift=0.0):
    prof = bd.make_face(bd.Plane.YZ * bd.Polyline(*P.SIDE, close=True))
    s = bd.Pos(P.POD_IN, 0, 0) * bd.extrude(prof, dir=(1, 0, 0), amount=BIG)
    c0, c1 = P.CREASE
    s = _below(s, P.TOP_EDGE, c0, c1, shift)
    s = _below(s, P.LOW_EDGE, c0, c1, shift)
    for (x0, y0), (x1, y1) in zip(P.CORNER, P.CORNER[1:]):
        s = _below(s, (x0, y0, 0), (x1, y1, 0), (x1, y1, 1), shift)
    return s


def pod():
    s = pod_envelope()
    room = pod_envelope(-P.POD_WALL) & box(P.POD_CAVITY_IN, BIG, P.POD_FRONT + P.POD_WALL, P.POD_REAR - P.POD_WALL, -BIG, BIG)
    wheel = cylx(P.TYRE_CLEAR_R, P.POD_CAVITY_IN, P.POD_CAVITY_OUT)
    s -= wheel
    zt = P.POD_TOP - P.PLATE_EDGE_T
    s -= box(P.POD_CAVITY_IN, P.POD_CAVITY_OUT, -math.sqrt(P.TYRE_CLEAR_R ** 2 - zt ** 2), 0, zt, BIG)
    s -= pod_envelope(-P.POD_WALL) & box(P.POD_CAVITY_IN, BIG, P.POD_REAR - 2 * P.POD_WALL, BIG, -BIG, P.POD_REAR_BOT)
    s -= room - box(0, BIG, -BIG, P.PLATE_Y, P.PLATE_BOT, BIG)
    s -= box(0, P.POD_CAVITY_IN + EPS, -P.END_Y, P.END_Y, -BIG, BIG)                      # tub end sits here
    s -= box(0, P.POD_CAVITY_OUT, -P.END_Y, P.END_Y, -BIG, -P.POD_SCREW_Z)
    # inboard edge: mount flange, 45 deg corbel, blade notch, foot
    z0 = P.BODY_BOT
    z1 = z0 - (P.NOTCH_IN - P.POD_IN)
    foot = z1 - P.BLADE_T
    prof = [(0, z0), (P.POD_IN, z0), (P.NOTCH_IN, z1), (P.NOTCH_IN, foot), (P.FOOT_IN, foot - (P.NOTCH_IN - P.FOOT_IN)),
            (P.FOOT_IN, -BIG), (0, -BIG)]
    cut = bd.extrude(bd.make_face(bd.Plane.XZ * bd.Polyline(*prof, close=True)), amount=BIG, both=True)
    s -= cut
    s -= box(0, P.POD_CAVITY_IN, 0, BIG, P.ARM_Z[1], BIG) + box(0, P.POD_CAVITY_IN, 0, BIG, -BIG, P.ARM_Z[0])
    x0, x1, y = P.TONGUE
    fin = bd.make_face(bd.Plane.YZ * bd.Polyline((y, P.POD_TOP), (P.POD_FRONT + EPS, P.POD_TOP), (P.POD_FRONT + EPS, P.POD_BOT), (y, P.TONGUE_BEND), close=True))
    s += bd.Pos(x0, 0, 0) * bd.extrude(fin, dir=(1, 0, 0), amount=x1 - x0)
    return round_inside(one(s), lambda e: True)


def shaft():
    """The motor's own shaft (own frame of the blade: z = 0 at its mid-plane)."""
    return cyl(P.SHAFT_D / 2, P.BLADE_T / 2 - P.SHAFT_STUB, P.DECK_TOP - P.SHAFT_SINK - P.BLADE_Z)


PARTS = {"shaft": shaft, "tub": tub, "skid": skid, "deck": deck, "cap": cap, "blade": blade, "hub": hub, "tyre": tyre, "pod": pod}


def build(part, side=1, holes=()):
    """`side` -1 mirrors a right-hand part; `holes` = fastener hole cutters [(at, axis, screw, kwargs)] from make_spec."""
    from robot.cad.holes import hole_tool

    s = PARTS[part]()
    if side < 0:
        s = bd.mirror(s, about=bd.Plane.YZ)
    for at, axis, screw, kw in holes:
        s = s - hole_tool(tuple(at), tuple(axis), screw, **kw)[0]
    return one(s)
