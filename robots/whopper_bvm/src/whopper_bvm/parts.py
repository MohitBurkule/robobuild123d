"""Whopper BVM parts, one function per made part, in world coordinates at rest (wheels: axle frame).
Right-hand parts are drawn, left-hand ones are their mirror images."""
import math

import build123d as bd
import numpy as np
from scipy.spatial import ConvexHull

from robot.cad.chassis import Bracket, Chassis, Cradle, Lid, MotorSeat, Post, ServoSeat, Shell, Stop

from robot.cad.parts_lib import both, mirror_of as mirrored, one, plan_profile as plan, side_profile as side, span, Tyre

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def rod(r, a, b):
    """Round bar between two points."""
    a, b = bd.Vector(*a), bd.Vector(*b)
    return bd.extrude(bd.Plane(a, z_dir=b - a) * bd.Circle(r), (b - a).length)


def hull(points):
    """Convex solid round a set of points, one planar face per side."""
    pts = np.array(points, float)
    h = ConvexHull(pts)
    sides = {}
    for tri, eq in zip(h.simplices, h.equations):
        sides.setdefault(tuple(np.round(eq, 5)), set()).update(tri)
    faces = []
    for eq, idx in sides.items():
        n, q = np.array(eq[:3]), pts[sorted(idx)]
        c = q.mean(0)
        u = (q[0] - c) / np.linalg.norm(q[0] - c)
        w = np.cross(n, u)
        order = np.argsort(np.arctan2((q - c) @ w, (q - c) @ u))
        faces.append(bd.Face(bd.Wire.make_polygon([tuple(p) for p in q[order]], close=True)))
    return bd.Solid(bd.Shell(faces))


def concave(solid, eps=0.02):
    """Straight inside edges: walking off the edge into one face goes out in front of the other."""
    pairs, out = {}, []
    for f in solid.faces():
        for e in f.edges():
            pairs.setdefault(hash(e), (e, []))[1].append(f)
    for e, near in pairs.values():
        if len(near) != 2 or e.geom_type != bd.GeomType.LINE:
            continue
        p, t = e @ 0.5, e.tangent_at(0.5)
        n1, n2 = (f.normal_at(p) for f in near)
        if abs(n1.dot(n2)) > 0.85:
            continue
        d = n2.cross(t) * eps
        q = p + d if near[1].distance_to(bd.Vertex(*(p + d))) < eps / 10 else p - d
        if (q - p).dot(n1) > 0:
            out.append(e)
    return out


def blend(part, r=P.BLEND, keep=None):
    """Round every inside edge that takes the radius: upright ones first, then the rest, halving a batch that fails."""
    solid = one(part)

    def attempt(s, edges):
        if not edges:
            return s
        try:
            out = s.fillet(r, edges)
            if out.is_valid and len(out.solids()) == 1 and abs(out.volume - s.volume) < 0.2 * s.volume:
                return out.solids()[0]
        except Exception:  # the kernel refuses this batch
            pass
        if len(edges) == 1:
            return s
        half = len(edges) // 2
        for part_ in (edges[:half], edges[half:]):
            mids = [e @ 0.5 for e in part_]
            live = [e for e in concave(s) if any((e @ 0.5 - m).length < 0.05 for m in mids)]
            s = attempt(s, live)
        return s
    for up in (True, False, False):
        edges = [e for e in concave(solid) if (abs(e.tangent_at(0.5).Z) > 0.85) == up and (keep is None or keep(e @ 0.5))]
        solid = attempt(solid, edges)
    return solid


# ------------------------------------------------------------------------------------------------ outlines
def bar_outline(x0, inset=0.0):
    """Right half of the bar in plan: straight rear and side, corner cut from side face to ramp."""
    w, r, f = P.BODY_HW - inset, P.REAR_Y + inset, P.FRONT_Y - inset
    slope = (P.LID_FRONT_Y - P.BEVEL_Y) / (P.BODY_HW - P.RAMP_OUT)
    shift = inset * math.hypot(1, slope)
    bevel = P.BEVEL_Y - shift + slope * inset
    return [(x0, r), (w, r), (w, bevel), (w - (f - bevel) / slope, f), (x0, f)]


def ramp_hull():
    """Side ramp: flat strip falling from the lid to the floor tip, with the bevel that widens to the side face."""
    top, low, tip = P.TOP_Z, P.BELLY_Z, P.TIP_Z
    root = [(P.RAMP_IN, P.LID_FRONT_Y), (P.RAMP_OUT, P.LID_FRONT_Y), (P.BODY_HW, P.BEVEL_Y), (P.RAMP_IN, P.BEVEL_Y)]
    end = [(P.RAMP_TIP_IN, P.RAMP_TIP_Y), (P.RAMP_TIP_OUT, P.RAMP_TIP_Y), (P.BODY_HW, P.RAMP_TIP_Y - 2 * P.RUN)]
    return hull([(*p, z) for p in root for z in (low, top)] + [(*p, z) for p in end for z in (tip, tip + P.RAMP_BLUNT)])


def front_bevel():
    """Material removed from the bar's top front edge, below the lid; it fades out before the hook brackets."""
    y0, y, z, d, far = P.LID_LIP_Y, P.FRONT_Y, P.LID_Z0, P.BEVEL_DROP, P.FAR
    a, b, _ = P.LID_TAB
    foot = (a + b) / 2 - P.RUN
    pts = [(b, y, z), (b, far, z), (foot, y, z - d), (foot, far, z - d)] + [(a, y0, z), (a, y0, far), (b, y, far), (b, far, far)]
    return hull([(s * x, yy, zz) for x, yy, zz in pts for s in (1, -1)])


def arch():
    """The front face sweeping forward into the ramp; its foot sits further back than its top, which dips into the ramp."""
    back = P.FRONT_Y - 2 * P.WALL
    (xa, ya), (xb, yb) = P.ARCH_LOW
    pts = [(x, y, P.BELLY_Z) for x, y in ((xa, ya), (xb, yb), (xa, back), (xb, back))]
    (xa, ya), (xb, yb) = P.ARCH_HIGH
    flat = P.HOOK_SCREW_OUT[1] + P.HEAD_R + 1
    pts += [(xa, ya, z) for z in (P.LOW_TOP, P.TOP_Z)] + [(x, y, z) for x, y in ((xa, back), (xb, back), (P.HOOK_SCREW_OUT[0] - P.HEAD_R - 1, flat), (xb, flat)) for z in (P.LOW_TOP, P.TOP_Z)]
    return hull(pts + [(xb, yb, P.LOW_TOP), (xb, yb, P.LOW_TOP + P.RUN)])


# ------------------------------------------------------------------------------------------------ chassis
def lid_bosses():
    return [P.SCREW_REAR_IN, P.SCREW_REAR_OUT, P.SCREW_FRONT, P.HOOK_SCREW_IN]


def _posts():
    """Screw columns of the lids, right and left; those near a wall grow into it."""
    return tuple(Post(s * x, y, P.BOSS_R2, square=True) for x, y in lid_bosses() for s in (1, -1))


def _solid():
    """What stays solid between the rooms: the towers beside the arm, the corner round the outer front screw."""
    x, y = P.SCREW_FRONT
    right = ((P.TOWER_X0, P.TOWER_X1, P.REAR_Y, P.FRONT_Y), (x - P.BOSS_R2, P.BODY_HW, P.AXLE_Y + P.WELL_R, y + P.BOSS_R2))
    return right + tuple((-b, -a, c, d) for a, b, c, d in right)


def _motor():
    """Cheeks up to the lid beside the gearbox, the rear one part of a screw column, and a post behind half of the can."""
    m = P.MOTOR
    y0, z0 = -m.width / 2 + P.WALL, P.AXLE_Z - m.height / 2
    stop = Stop(-1, -y0 / 2, P.WALL, P.DECK_Z + P.STOP_H - z0, P.MOTOR_FIT, y0 / 2)
    cheeks = (P.SCREW_REAR_OUT[0] - P.BOSS_R2, P.WELL_X0 + P.EPS)
    return MotorSeat("motor", m, P.MOTOR_X, P.AXLE_Y, P.AXLE_Z, (), P.WALL, P.MOTOR_FIT, P.MOTOR_FIT, stop,
                     slot_gap=P.SHAFT_GAP, grip=P.LID_Z0 - z0, way=0.0, walls=cheeks)


def _battery():
    """The pack's outer end stops against a wall that runs on from the motor's front cheek; the rest are screw columns."""
    body, start = P.BATTERY.at(P.BAT_X, P.BAT_Y, P.BAT_Z - P.BAT_H / 2), P.BAT_X + P.BAT_L / 2 + P.POCKET
    wall = Stop(1, P.WALL / 2, P.WELL_X0 + P.EPS - start, P.LID_Z0 - body.lo[2], P.POCKET, (P.WALL - P.BAT_W) / 2 - P.BAT_SLIP)
    return Cradle("battery", body, (), gap=P.POCKET, stops=(wall,))


def _receiver():
    """Two shelf posts with lips on the board's long sides, a stop at each end; the leads leave beside the stops."""
    body = P.ESC.at(P.ESC_X, P.ESC_Y, P.ESC_Z - P.ESC_H / 2)
    b, h, off = P.BOSS_R2, P.WALL, -P.HOOK_SCREW_IN[0] - P.ESC_X         # the front post lines up with a screw column
    stops = []
    for end in (1, -1):
        stops += [Stop(end, b, 2 * h, -P.FIT, -h, off, 1), Stop(end, b, h - P.POCKET, P.LID_Z0 - body.lo[2], P.POCKET, off, 1),
                  Stop(end, h, P.RIB, P.ESC_H / 2, P.FIT)]
    return Cradle("receiver", body, (), gap=P.FIT, stops=tuple(stops), lifts=False)   # the round feet of the lips reach under its blunt edges


def _lug():
    """Block behind the front wall for the screw of the fork carrier."""
    (x, z), b = P.LUG_SCREW, P.BOSS_R2
    return Bracket((x - b, x + b, P.BAY_FRONT, P.LOW_FRONT + P.EPS), z - b)


CHASSIS = Chassis(
    Shell(P.PLAN, P.WALL, P.BELLY_Z, P.DECK_Z, P.LID_Z0, posts=_posts(), keep=_solid(), corner_r=0, notch_r=0),
    Lid(P.LID_PLAN, P.LID_Z0, P.TOP_Z),
    motors=(_motor(),), bays=(_battery(), _receiver()), brackets=(_lug(),))
# The servo is taller than the tub: it stands up under the arm and its cover, so it has no lid over it that `Chassis` could check
SERVO = ServoSeat("servo", P.SERVO, (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), (P.EAR_POST, P.EAR_POST), P.SERVO_W - P.RUN, P.POCKET, P.SERVO_Z - P.SERVO_W / 2 - P.DECK_Z)


# ------------------------------------------------------------------------------------------------ tub
def servo_posts():
    """Posts at the servo's ears; the one beside the horn stays out of the way of the arm's leg."""
    posts = [b for b in SERVO.blocks(P.DECK_Z) if not (b.lo[0] > P.SERVO_X + P.SERVO.ears[1].hi[0] and b.lo[1] > P.SERVO_Y)]
    return [b.solid() for b in posts]


def pilot(x, y, top, length):
    return rod(P.M2_TAP / 2, (x, y, top - length - P.CHIP_ROOM), (x, y, top + P.EPS))


def tower():
    """The hinge on the wall beside the arm."""
    y, z, foot = P.HINGE_Y, P.HINGE_Z, P.LID_Z0 - P.RUN
    r = P.TOWER_TOP - z
    web = [(P.INNER_REAR + P.RUN, foot), (P.INNER_REAR + P.RUN, P.LID_Z0), (y - r, z), (y, z + r), (y + r, z + r / 2),
           (P.INNER_FRONT - P.RUN, P.LID_Z0), (P.INNER_FRONT - P.RUN, foot)]
    return side(web, P.TOWER_X0, P.TOWER_X1) + rod(r, (P.TOWER_X0, y, z), (P.TOWER_X1, y, z))


def battery_stops():
    """Wedges on the centre wall; leads pass below."""
    x0, x1, low = P.TOWER_X1, P.BAT_X - P.BAT_L / 2 - P.POCKET, P.LOW_TOP - P.RUN
    top = P.LID_Z0 - P.RUN
    k = P.PAD_SLOPE * (x1 - x0 + P.EPS)
    out = None
    for y in (P.BAT_Y - P.BAT_W / 4, P.BAT_Y + P.BAT_W / 4):
        w = hull([(x0 - P.EPS, y + s * (P.RIB + k), z) for s in (1, -1) for z in (low - k, top)] + [(x1, y + s * P.RIB, z) for s in (1, -1) for z in (low, top - k)])
        out = w if out is None else out + w
    return out


def lug_box(grow=0.0):
    """Key on the back of the fork carrier, sunk in the bar's front face: a flat eight-sided cone."""
    x, z = P.LUG_SCREW
    (kx, kz), c = P.KEY_HALF, P.KEY_CORNER
    pts = []
    for y, k in ((P.FRONT_Y - P.CARRIER_KEY - grow, grow), (P.FRONT_Y + P.FIT, grow + P.KEY_SLOPE * (P.CARRIER_KEY + P.FIT))):
        a, b = kx + k, kz + k
        pts += [(x + s * u, y, z - P.KEY_DROP + t * v) for s in (1, -1) for t in (1, -1) for u, v in ((a, b - c), (a - c, b))]
    return hull(pts)


def outer():
    slab = both(plan(bar_outline(-P.EPS), P.BELLY_Z, P.LID_Z0)) - front_bevel()
    return slab + both(ramp_hull() - span(-P.FAR, P.FAR, -P.FAR, P.FRONT_Y, 0, P.BELLY_Z))


def low_room():
    """Room for the battery lead, further forward than the other rooms, under the bevel; screw columns stay in it."""
    x0, x1, b = P.TOWER_X1, P.ARCH_HIGH[0][0], P.BOSS_R2
    room = span(x0, x1, P.INNER_FRONT - P.EPS, P.LOW_FRONT, P.DECK_Z, P.LOW_TOP)
    (hx, _), (lx, lz) = P.HOOK_SCREW_IN, P.LUG_SCREW
    return room - span(hx - b, hx + b, -P.FAR, P.FAR, 0, P.FAR) - span(lx - b, lx + b, -P.FAR, P.FAR, lz - b, P.FAR)


def well():
    """Room round the wheel, open below it and above."""
    y1 = P.AXLE_Y + P.WELL_R
    return span(P.WELL_X1, P.INNER_HW, P.INNER_REAR, y1, P.DECK_Z, P.FAR) + span(P.WELL_X1, P.INNER_HW, P.AXLE_Y - P.WELL_R, y1, 0, P.DECK_Z)


def outside():
    """The bar with its bevels, ramps and arches, from which the rooms are cut."""
    far = P.FAR
    body = outer() + both(arch()) - span(-far, far, -far, far, P.TOP_Z, far) - span(-far, far, -far, P.FRONT_Y + P.LID_GROOVE, P.LID_Z0, far)
    body -= span(-P.STEP_X, P.STEP_X, -far, far, P.LID_Z0, far)   # no feather edge where the step runs out
    body -= both(span(P.ARCH_HIGH[1][0], far, -far, P.FRONT_Y + P.RAMP_FLAT, P.LID_Z0, far))
    return body - both(low_room()) - both(well()) - front_bevel()


def tail_boss():
    """Screw block of the arm's rear cover; its underside climbs away from the rear wall."""
    (sx, sy), (low, high), b, wall = P.TAIL_SCREW, P.TAIL_BOSS_Z, P.BOSS_R2, P.INNER_REAR
    return side([(wall, low), (sy + b, high), (sy + b, P.LID_Z0), (wall - P.EPS, P.LID_Z0), (wall - P.EPS, low)], sx - b, sx + b)


def finish(body):
    """Rounded relief where the gearbox corners sit, every inside corner rounded, then the low pads that take no fillet."""
    x, half = P.WELL_X0 - P.RELIEF_IN, P.MOTOR.width / 2 - P.RELIEF_BACK
    for y in (P.AXLE_Y - half, P.AXLE_Y + half):
        body -= both(rod(P.RELIEF_R, (x, y, P.DECK_Z), (x, y, P.FAR)))
    return blend(body) + pads() + battery_stops()


def tub_cuts():
    """The low front wall under the arm, screw holes, hinge pin, wires."""
    (sx, sy), far = P.TAIL_SCREW, P.FAR
    x, k = P.TOWER_X0, P.PAD_SLOPE * (P.LID_Z0 - P.CENTRE_TOP)
    out = [hull([(s * (x + dx), y, z) for s in (1, -1) for y in (P.INNER_FRONT - P.WALL, 0) for dx, z in ((-k, P.CENTRE_TOP), (0, P.LID_Z0), (0, P.TOP_Z))])]
    cut = pilot(sx, sy, P.LID_Z0, P.LID_SCREW_L + P.LID_Z0 - P.TAIL_SEAT)
    for x, y in lid_bosses():
        cut += pilot(x, y, P.LID_Z0, P.LID_SCREW_L - P.LID_T)
    x, y = P.HOOK_SCREW_OUT
    cut += pilot(x, y, P.TOP_Z, P.LID_SCREW_L - P.HOOK_T)
    x, z = P.LUG_SCREW
    cut += rod(P.M2_TAP / 2, (x, P.LUG_FACE - P.LUG_SCREW_L - P.CHIP_ROOM, z), (x, P.FRONT_Y + P.EPS, z))
    cut += lug_box(P.FIT)
    cut += rod(P.PIN_R - P.PIN_PRESS, (P.TOWER_X0 - P.EPS, P.HINGE_Y, P.HINGE_Z), (P.TOWER_X1 + P.EPS, P.HINGE_Y, P.HINGE_Z))
    # wire window through the centre walls behind the servo
    ya, yb, za, zb = P.WIRE_WINDOW
    cut += span(P.TOWER_X0 - P.EPS, P.TOWER_X1 + P.EPS, P.INNER_REAR + ya, P.INNER_REAR + yb, za, zb)
    return out + [half for tool in cut.solids() for half in (tool, bd.mirror(tool, bd.Plane.YZ))]


def tub():
    """Printed tub: floor, walls, hinge towers, wheel wells, seats."""
    adds = [*servo_posts(), both(tower()), both(tail_boss())]
    return CHASSIS.tub(adds, tub_cuts(), outside(), finish=finish)


def tail():
    """Static cover behind the arm: closes the servo bay from above and behind."""
    x, r = P.TOWER_X0 - P.FIT, P.REAR_Y
    top = P.TAIL_Z0 + P.TAIL_T
    sx, sy = P.TAIL_SCREW
    foot = sy + P.TAIL_FOOT
    body = blend(side([(r, P.LID_Z0), (foot, P.LID_Z0), (foot, P.TAIL_Z0), (P.TAIL_Y1, P.TAIL_Z0), (P.TAIL_Y1, top), (r, top)], -x, x))
    return one(body - both(rod(P.M2_CLEAR / 2, (sx, sy, 0), (sx, sy, P.FAR)) + rod(P.HEAD_R + P.FIT, (sx, sy, P.TAIL_SEAT), (sx, sy, P.FAR))))


# ------------------------------------------------------------------------------------------------ lids
def gusset():
    """Prop of the tower on the lid's inner edge."""
    x0, z, t = P.TOWER_X1 + P.FIT, P.TOP_Z, P.LID_Z0
    y0, y1, x1 = P.INNER_REAR + 1, P.GUSSET_FRONT, x0 + P.GUSSET_W
    return hull([(x, y, t) for x in (x0, x1) for y in (y0, y1)] + [(x1, y0, z), (x1, y1, z), (x0, y1, z)]
                + [(x0 + dx, P.HINGE_Y + s * P.GUSSET_FLAT, P.HINGE_Z) for dx in (0, P.GUSSET_TOP_W) for s in (1, -1)])


def lid(more, cuts, bump=None):
    """The chassis' lid right of the arm, with its gusset, the ribs `more` and a `bump`."""
    x0, y1 = P.TOWER_X1 + P.FIT, P.GUSSET_FRONT
    xa, from_hinge, from_front = P.GUSSET_SLOT
    slot = span(x0 + xa, x0 + P.GUSSET_W, P.HINGE_Y + from_hinge, y1 - from_front, P.TOP_Z, P.FAR)      # seen in the photo

    def rounded(body):
        body = blend(body - span(-P.FAR, x0, -P.FAR, P.FAR, 0, P.FAR) - slot)
        return (blend(body + bump) if bump else body) + more
    return CHASSIS.lid([gusset()], [*cuts, wheel_slot(), lid_screw_holes()], finish=rounded)


def wheel_slot():
    return round_slot(span(P.WELL_X1, P.WHEEL_OUT + P.RUN, P.AXLE_Y - P.WELL_R, P.AXLE_Y + P.WELL_R, 0, P.FAR))


def truss():
    """Raised cross ribs on the lid."""
    a, b, c, d, e = (bd.Vector(*p) for p in P.TRUSS)
    out = None
    for p, q in ((a, b), (d, e), (b, c)):
        u = (q - p).normalized()
        n = bd.Vector(-u.Y, u.X)
        w = P.TRUSS_W / 2
        foot = P.TRUSS_SLOPE * (P.TRUSS_H + P.TRUSS_H)
        pts = [(v + n * s * (w + k) + u * e * k, z) for k, z in ((0, P.TOP_Z + P.TRUSS_H), (foot, P.TOP_Z - P.TRUSS_H))
               for v, e in ((p, -1), (q, 1)) for s in (1, -1)]
        bar = hull([(v.X, v.Y, z) for v, z in pts])
        out = bar if out is None else out + bar
    return out


def pad(x0, x1, y0, y1, top):
    """Low pad on the floor with leaning sides."""
    z = P.DECK_Z - P.EPS
    k = P.PAD_SLOPE * (top - z)
    return hull([(x, y, top) for x in (x0, x1) for y in (y0, y1)] + [(x, y, z) for x in (x0 - k, x1 + k) for y in (y0 - k, y1 + k)])


def cone(x, y, top, height):
    """Low round pad with a leaning side."""
    k = P.PAD_SLOPE * height
    return bd.Pos(x, y, top - height / 2) * bd.Cone(P.HEAD_R + k, P.HEAD_R, height)


def pads():
    """Rests on the floor for the gearmotors, the battery and the servo."""
    b, t = P.BOSS_R2, P.WALL
    out = both(pad(P.MOTOR_X - b, P.MOTOR_X + b, P.AXLE_Y - t, P.AXLE_Y + t, P.AXLE_Z - P.MOTOR.height / 2 - P.FIT / 2))
    out += pad(P.BAT_X - t, P.BAT_X + t, P.BAT_Y - P.BAT_W / 4, P.BAT_Y + P.BAT_W / 4, P.BAT_Z - P.BAT_H / 2 - P.FIT)
    return out + pad(P.SERVO_X - t, P.SERVO_X, P.SERVO_Y - t, P.SERVO_Y + t, P.DECK_Z + P.FIT)


def round_slot(slot, r=P.BLEND_UP):
    """Box cutter with rounded upright corners."""
    s = slot.solids()[0]
    return s.fillet(r, s.edges().filter_by(bd.Axis.Z))


def lid_screw_holes():
    out = None
    for x, y in lid_bosses():
        h = rod(P.M2_CLEAR / 2, (x, y, 0), (x, y, P.TOP_Z + P.EPS))
        out = h if out is None else out + h
    return out


def lid_l():
    return one(bd.mirror(lid(truss(), []), bd.Plane.YZ))


def lid_r():
    """Right lid with the raised switch housing at the rear."""
    x, h, y, r, far = P.SWITCH_X, P.BUMP_HX, P.SWITCH_Y, P.REAR_Y, P.FAR
    base = P.TOP_Z - P.EPS
    crest = y + P.SW_ROOM[1] + P.RIB
    bump = side([(r, base), (r, P.BUMP_TOP), (crest, P.BUMP_TOP), (P.BUMP_Y1, base)], x - h, x + h)
    lx, ly = P.SW_ROOM
    bx = P.SW_BODY_L / 2 + P.POCKET
    pocket = round_slot(span(x - lx, x + lx, y - ly, y + ly, P.SW_SEAT - P.SW_PAD, far), P.SW_CORNER + P.FIT)
    pocket = pocket.fillet(P.SW_CORNER, pocket.faces().sort_by(bd.Axis.Z)[0].edges())
    for s in (1, -1):
        pocket -= cone(x + s * P.SW_HOLE, y, P.SW_SEAT, P.SW_PAD)
    cut = pocket + round_slot(span(x - bx, x + bx, y - ly, y + ly, 0, far))
    for s in (1, -1):
        cut += rod(P.M2_TAP / 2, (x + s * P.SW_HOLE, y, 0), (x + s * P.SW_HOLE, y, far))
    ribs = truss() - span(x - h - P.WALL, P.FAR, r, P.BUMP_Y1 + P.WALL, 0, far)
    return lid(ribs, [cut], bump)


# ------------------------------------------------------------------------------------------------ hooks on the front corners
def hook_r():
    """Screwed bracket with a curved horn; it bridges the lid's front edge and the tub's corner."""
    (xa, ya), (xb, yb) = P.HOOK_SCREW_IN, P.HOOK_SCREW_OUT
    r, far, base, top = P.HEAD_R + 1, P.FAR, P.TOP_Z, P.TOP_Z + P.HOOK_T
    ty, tz = P.HOOK_TIP
    root = P.HOOK_ROOT + P.FRONT_Y
    front = bd.ThreePointArc((root, top), (root + P.RUN, (top + tz) / 2), (ty, tz - P.WALL))
    rest = bd.Polyline(front @ 1, (ty, tz), (ty - P.HOOK_TIP_T, tz), (ya, top), (ya, base), (root, base), front @ 0)
    body = bd.Pos(P.HOOK_X - P.HOOK_W / 2, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face([front, rest]), P.HOOK_W)
    foot = [(x + a, y + b) for x, y in ((xa, ya), (xb, yb)) for a in (-r, r) for b in (-r, r)]
    body = blend(body + hull([(*p, z) for p in foot for z in (base, top)]))
    for x, y in ((xa, ya), (xb, yb)):
        body -= rod(P.M2_CLEAR / 2, (x, y, 0), (x, y, far)) + rod(P.HEAD_R + P.FIT, (x, y, top), (x, y, far))
    return one(body)


# ------------------------------------------------------------------------------------------------ fork and its carrier
def fork_r():
    """Metal fork on edge: curved top, worn step near the tip."""
    pts = [bd.Vector(*p) for p in P.FORK_TOP]
    y0, (sy, sz), tip, z = pts[0].X, P.FORK_TOP[-1], P.FORK_TIP_Y, P.TIP_Z
    foot, heel = P.FORK_FOOT
    end = [(sy, sz), (sy, sz - P.STEP), (tip, z + P.BLUNT), (tip, z), (foot, z), (y0, heel), (y0, pts[0].Y)]
    face = bd.make_face([bd.Spline(*pts), bd.Polyline(*end)])
    body = bd.Pos(P.FORK_X - P.FORK_T / 2, 0, 0) * bd.extrude(bd.Plane.YZ * face, P.FORK_T)
    inner = [e for e in body.edges().filter_by(bd.Axis.X) if (e.center() - bd.Vector(e.center().X, sy, sz - P.STEP)).length < P.FIT]
    body = body.solids()[0].fillet(P.STEP_R, inner) - span(0, P.FAR, 0, sy, P.FORK_BACK_Z, P.FAR)
    for y, z in P.FORK_SCREWS:
        body -= rod(P.FORK_HOLE / 2, (0, y, z), (P.FAR, y, z))
    return one(body)


def carrier_r():
    """Printed clamp that holds the fork, keyed and screwed to the bar's front face."""
    x, z = P.LUG_SCREW
    r, f, face = P.LUG_R, P.FRONT_Y, P.LUG_FACE
    fx0, fx1 = P.FORK_X - P.FORK_T / 2, P.FORK_X + P.FORK_T / 2
    x0, x1 = fx0 - P.CHEEK_T, x + r
    z0, z1 = P.CARRIER_Z0, P.CARRIER_Z1
    tail = P.FORK_TOP[0][0] - P.SLOT_RELIEF
    end, (rise, nose) = P.FORK_SCREWS[-1][0] + P.CLAMP_END, P.CLAMP_NOSE
    zs = P.FORK_SCREWS[-1][1]
    lug = span(x - r, x + r, f, face, z - P.LUG_LOW, z) + rod(r, (x, f, z), (x, face, z))
    back = tail - P.CLAMP_BACK
    clamp = side([(back, z0), (back, z1), (tail, z1), (end - 2, zs + rise), (end, zs + nose), (end, z0)], x0, x1)
    neck = hull([(a, f, b) for a in (x - r, x + r) for b in (z - P.LUG_LOW, z - P.NECK_LOW)] + [(a, back, b) for a in (x0, x1) for b in (z0, z1)])
    slot = span(fx0, fx1, tail, P.FAR, 0, P.FAR)
    body = blend(lug + neck + clamp - slot) + lug_box()
    cut = rod(P.M2_CLEAR / 2, (x, -P.FAR, z), (x, face, z)) + rod(P.HEAD_R + P.HEAD_ROOM, (x, face, z), (x, P.FAR, z))
    for y, h in P.FORK_SCREWS:
        cut += rod(P.M2_CLEAR / 2, (0, y, h), (fx1, y, h)) + rod(P.M2_TAP / 2, (fx1 - P.EPS, y, h), (P.FAR, y, h))
    return one(body - cut)


# ------------------------------------------------------------------------------------------------ arm
def on_plate(x, v, depth=0.0):
    """World point on the chevron plate's front face, `depth` behind it."""
    (uy, uz), (ny, nz) = P.PLATE_UP, P.PLATE_OUT
    return x, P.PLATE_BOT[1] + v * uy - depth * ny, P.PLATE_BOT[2] + v * uz - depth * nz


def arm_hull(inset=0.0, face=0.0):
    """Arm cover: flat top, long side chamfers, front leaning back behind the plate; `face` thickens the front of the cavity."""
    (yr, zr), (yf, zf) = P.ARM_TOP_R, P.ARM_TOP_F
    i, k = inset, inset / 2
    lean = P.PLATE_UP[0] / P.PLATE_UP[1]

    def front(z):
        return P.PLATE_BOT[1] + (z - P.PLATE_BOT[2]) * lean - (P.PLATE_T + i + face) / P.PLATE_OUT[0]
    low, mid = P.ARM_LOW - (P.RUN if i else 0), P.TOP_Z + P.SKIRT
    rear, top, wide = yr - 1 + i, P.ARM_TOP_HW - k, P.ARM_HW - i
    pts = [(top, yr + i, zr - i), (top, front(zf - i), zf - i), (wide, rear, P.HINGE_Z - k), (wide, front(mid), mid), (wide, rear, low), (wide, front(low), low)]
    return hull(pts + [(-x, y, z) for x, y, z in pts])


def tines():
    """Two tapering tines with the scoop between them, and the root block that ties them to the cover."""
    (ry, rz), (wy, wz), y0, t = P.TINE_ROOT, P.WEB_END, P.TINE_BACK, P.WEB_T
    prof = [(y0, P.TIP_Z), (y0, rz), (ry, rz), (P.TINE_TIP_Y, P.TIP_Z + P.RAMP_BLUNT), (P.TINE_TIP_Y, P.TIP_Z)]
    out = both(side(prof, P.TINE_IN, P.TINE_OUT))
    web = [(y0, rz - 2 * t), (y0, rz), (ry - 1, rz), (wy, wz), (wy - t, wz - t / 2), (ry - 1, rz - 2 * t)]
    out += side(web, -P.TINE_IN - P.EPS, P.TINE_IN + P.EPS)
    root = span(-P.TINE_OUT, P.TINE_OUT, y0, P.FAR, rz - 1, P.ARM_LOW + P.ROOT_H)
    return out + (root & behind_plate(P.FAR))


def behind_plate(depth, x0=-P.FAR, x1=P.FAR, v0=-P.FAR / 2, v1=P.FAR / 2):
    """Block behind the chevron plate, in the plate's own directions."""
    return hull([on_plate(x, v, d) for x in (x0, x1) for v in (v0, v1) for d in (P.PLATE_T, P.PLATE_T + depth)])


# param: organic free-form shark-fin curve traced from the photo
def fin():
    """Shark-fin tail behind the arm's chamfer."""
    x, y, z = P.FIN_TIP
    yr, zr = P.ARM_TOP_R
    c = bd.ThreePointArc((yr, zr - 0.3), (0.55 * yr + 0.45 * y, zr - 1.6), (y, z))
    tip = bd.Line(c @ 1, (y, z - P.FIN_BLUNT))
    d = bd.ThreePointArc(tip @ 1, (0.45 * yr + 0.55 * y, zr - 5.5), (yr + 1, zr - 9.0))
    face = bd.make_face([c, tip, d, bd.Polyline(d @ 1, (yr + 3, zr - 4), c @ 0)])
    return bd.Pos(x - P.FIN_T, 0, 0) * bd.extrude(bd.Plane.YZ * face, P.FIN_T)


def arm():
    """Lifter arm: cover over the servo, hinge ears, striker leg, tines."""
    y, z, r, yr = P.HINGE_Y, P.HINGE_Z, P.EAR_R, P.ARM_TOP_R[0]
    x0, x1 = P.ARM_HW - P.EAR_W, P.ARM_HW
    ear = side([(y, z - r), (yr + 1, z - r), (yr + 1, z), (y, z + r)], x0, x1) + rod(r, (x0, y, z), (x1, y, z))
    body = arm_hull() - arm_hull(P.ARM_WALL, P.PLATE_BACK) + both(ear) + both(fin()) + tines()
    behind, ahead = P.STRIKER_L
    low = span(P.HORN_X0, P.HORN_X1, P.ROLL_Y - behind, P.ROLL_Y + ahead, P.STRIKER_Z, P.ARM_LOW + 1)
    high = span(P.HORN_X0, P.HORN_X1, P.ROLL_Y - behind, P.ROLL_Y + ahead, P.ARM_LOW, P.FAR) & arm_hull(P.ARM_WALL / 2)
    v = P.PLATE_SCREW_V
    body += low + high
    body = blend(body - plate_sheet(P.FIT)) - plate_sheet(P.FIT)
    body -= both(rod(P.M2_TAP / 2, on_plate(P.PLATE_SCREW_X, v), on_plate(P.PLATE_SCREW_X, v, P.FAR / 2)) & behind_plate(P.ARM_WALL + P.PLATE_BACK + P.EPS))
    return one(body - rod(P.PIN_R + P.PIN_RUN, (-P.FAR, y, z), (P.FAR, y, z)))


def plate_sheet(grow=0.0):
    """The plate without its holes; `grow` widens the outline, not the thickness."""
    (xb, _, _), (xt, _, _), v = P.PLATE_BOT, P.PLATE_TOP, P.PLATE_L
    half = [(xb, 0), (xt, v), (P.PLATE_FLAT, v), (P.PLATE_VEE, P.PLATE_VEE_T * v)]
    half[0] = (xb + grow, -grow)
    pts = half + [(-x, h) for x, h in reversed(half)]
    frame = bd.Plane(on_plate(0, 0), x_dir=(-1, 0, 0), z_dir=(0, *P.PLATE_OUT))
    return blend(bd.extrude(frame * bd.make_face(bd.Polyline(*pts, close=True)), -P.PLATE_T))


def plate():
    """Chevron plate on the arm's front."""
    sheet = plate_sheet()
    for s in (1, -1):
        sheet -= rod(P.M2_CLEAR / 2, on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V, -1), on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V, P.WALL * 2))
    return one(sheet)


def hinge_pin():
    return one(rod(P.PIN_R, (-P.TOWER_X1, P.HINGE_Y, P.HINGE_Z), (P.TOWER_X1, P.HINGE_Y, P.HINGE_Z)))


def horn():
    """Servo horn with a rounded end that slides under the striker."""
    a, b = (P.SERVO_OUT_Y, P.SERVO_Z), (P.ROLL_Y, P.ROLL_Z)
    t = math.radians(P.HORN_REST)
    n = (-math.sin(t) * P.ROLL_R, math.cos(t) * P.ROLL_R)
    body = rod(P.HORN_HUB_R, (P.HORN_X0, *a), (P.HORN_X1, *a)) + rod(P.ROLL_R, (P.HORN_X0, *b), (P.HORN_X1, *b))
    body += side([(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1])], P.HORN_X0, P.HORN_X1)
    return one(body)


# ------------------------------------------------------------------------------------------------ wheels (axle frame)
def hub_r():
    """Printed hub: rim, spokes, boss with a D bore pressed on the shaft."""
    h = P.WHEEL_W / 2
    ring = rod(P.HUB_R, (-h, 0, 0), (h, 0, 0)) - rod(P.HUB_R - P.RIM_T, (-h - 1, 0, 0), (h + 1, 0, 0))
    body = ring + rod(P.BOSS_R, (-h, 0, 0), (h, 0, 0))
    spoke = span(-h + P.RUN, h - P.RUN, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, P.HUB_R - P.RIM_T / 2)
    for k in range(P.SPOKES):
        body += bd.Rot(360 * k / P.SPOKES, 0, 0) * spoke
    r = P.SHAFT_R + P.BORE_FIT
    return one(body - (rod(r, (-h - 1, 0, 0), (h + 1, 0, 0)) & span(-h - 1, h + 1, -r, r, -r, P.FLAT_Z + P.BORE_FIT)))


def tyre():
    """Ribbed rubber tyre."""
    return Tyre(P.WHEEL_D / 2, P.WHEEL_W, P.HUB_R, rib_h=P.RIB_H, ribs=P.RIB_N).build()


PARTS = {
    "tub": tub, "tail": tail, "lid_r": lid_r, "lid_l": lid_l, "hook_r": hook_r, "hook_l": mirrored(hook_r),
    "fork_r": fork_r, "fork_l": mirrored(fork_r), "carrier_r": carrier_r, "carrier_l": mirrored(carrier_r),
    "arm": arm, "plate": plate, "hinge_pin": hinge_pin, "horn": horn, "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
}
