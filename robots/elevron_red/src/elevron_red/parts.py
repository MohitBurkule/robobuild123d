"""Elevron Red printed parts, built from the masters in params.py. build(part=...) is the spec's `model` entry point.

Right-hand (+x) parts are built once and mirrored. `front` picks the build: "forks" (AWS74) or "short" (AWS72).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from build123d import (Align, Axis, Box, Cone, Cylinder, Face, GeomType, Plane, Polygon, Pos, Rectangle, RectangleRounded, Rot, Shell, Solid, Sphere, Wire, extrude, fillet,  # noqa: E402
                       mirror)
from scipy.spatial import ConvexHull, HalfspaceIntersection  # noqa: E402

import params as P  # noqa: E402
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Rails, ServoSeat, Shell as Tub  # noqa: E402
from robot.cad.parts_lib import plan_profile as _plan, rod_x as _cyl_x  # noqa: E402

EPS = 0.01
FAR = 200.0
NOTCH_TURN = 30.0        # degrees: flatter inside corners need no radius
LOG = __name__ == "__main__"


# ---------------------------------------------------------------- shapes
def _box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def _cyl_y(r, x, y0, y1, z):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def _cyl_z(r, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def _side(pts, x0, x1):
    return extrude(Plane.YZ.offset(x0) * Polygon(*pts, align=None), x1 - x0, dir=(1, 0, 0))


def _mx(s, sx=-1):
    return s if sx > 0 else mirror(s, Plane.YZ)


def _planes(pts):
    """distinct outward planes (n, d) with n.x + d <= 0 of the hull of pts"""
    eq = ConvexHull(np.asarray(pts, float), qhull_options="Qt").equations
    out = []
    for e in eq:
        if not any(np.allclose(e, f, atol=2e-4) for f in out):
            out.append(e)
    return np.array(out)


MERGE = 0.08             # corners closer than this become one


def _hull(pts, inset=0.0, open_down=False):
    """Convex solid round pts with flat faces; `inset` moves every face inward (the bottom out instead when open_down)."""
    eq = _planes(pts)
    if inset:
        shift = np.full(len(eq), inset)
        if open_down:
            shift[eq[:, 2] < -0.99] = -1.0
        eq = eq.copy()
        eq[:, 3] += shift
        from scipy.optimize import linprog
        r = linprog([0, 0, 0, -1], A_ub=np.c_[eq[:, :3], np.ones(len(eq))], b_ub=-eq[:, 3], bounds=[(None, None)] * 3 + [(0, None)])
        if r.status or r.x[3] < 0.2:
            return None
        v = HalfspaceIntersection(eq, r.x[:3]).intersections
    else:
        v = np.asarray(pts, float)
    pick = []
    for q in v:   # near-equal corners make sliver faces: keep one of each
        if not any(np.linalg.norm(q - p) < MERGE for p in pick):
            pick.append(q)
    v = np.array(pick)
    faces = [Face(Wire.make_polygon([tuple(v[i]) for i in tri], close=True)) for tri in ConvexHull(v).simplices]
    return Solid(Shell(faces)).fix().clean()


def _round(s, r, pick):
    """fillet the picked edges, largest radius that builds"""
    edges = [e for e in s.edges() if pick(e)]
    for k in (1.0, 0.7, 0.4):
        try:
            t = fillet(edges, r * k)
            if t.is_valid:
                return t
        except Exception:  # noqa: BLE001 - OCC refuses a radius: try a smaller one
            continue
    return s


def _notches(body):
    """inside corners: edges where two faces meet at less than a straight angle through air"""
    owners = {}
    for f in body.faces():
        for e in f.edges():
            owners.setdefault(hash(e), []).append((e, f))
    out = []
    for pair in owners.values():
        if len(pair) != 2:
            continue
        (e, f1), (_, f2) = pair
        p = e.position_at(0.5)
        n1, n2 = f1.normal_at(p), f2.normal_at(p)
        if n1.get_angle(n2) < NOTCH_TURN or (e.geom_type == GeomType.CIRCLE and e.radius < P.NOTCH_R):   # a pilot's floor stays flat
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not f1.is_inside(p + u * EPS, EPS / 10):
            u = u * -1
        if u.dot(n2) > EPS:
            out.append(e)
    return sorted(out, key=lambda e: e.length)       # the order decides which corners round together: keep it the same however the part was made


def soften(body, r=P.NOTCH_R):
    """round every inside corner of a print in one kernel call, halving the set where the kernel refuses it"""
    def rounded(group):
        try:
            new = body.fillet(r, group)
        except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
            return None
        return new if new.is_valid and len(new.solids()) == 1 else None

    body = body.solids()[0]
    best, taken, queue = body, [], [_notches(body)]
    while queue:
        group = queue.pop(0)
        new = rounded(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
        elif group and LOG:
            print("   corner left sharp:", tuple(round(v, 1) for v in group[0].center()), round(group[0].length, 2))
    return best


def _stations():
    return [(sx, sy * P.AXLE_Y) for sx in (1, -1) for sy in (1, -1)]


def _well(sx, y):
    w = _box(P.well_x(), FAR, y - P.well_half(), y + P.well_half(), -FAR, FAR)
    return _mx(fillet(w.edges().filter_by(Axis.Z).sort_by(Axis.X)[:2], P.WELL_R), sx)


# ---------------------------------------------------------------- tub + lid
def _ramp():
    """cutter: the front top edge runs down under the arm"""
    y, z, r = P.CH_FRONT, P.CH_TOP, P.FRONT_RAMP
    return _side([(y - r, z + EPS), (y + 1, z + EPS), (y + 1, z - r - 1)], -FAR, FAR)


def _block():
    """the tub's outside: rectangle with a flank between the wheels, wheel wells, front cut back under the arm"""
    b = _box(-P.MID_X, P.MID_X, P.CH_REAR, P.CH_FRONT, P.CH_Z0, P.lid_z0())
    b += _box(-P.FLANK_X, P.FLANK_X, P.CH_REAR, P.CH_FRONT, P.CH_Z0, P.WEB_TOP - P.SKIN - P.FIT)
    for sx, y in _stations():
        b -= _well(sx, y)
    return b - _ramp()


PILOT_SPARE = 0.6        # a pilot runs on past the screw's tip
EAR_POST = 2.4           # ear pocket wall reach along x beside the ear plate
SW_HOOK = (1.6, 0.9, 1.2)     # lid hooks under the switch ends: inner and outer half width, reach
SW_BACK = 2.5            # half length of the rib behind the switch
SW_LIP = (0.85, 3.5)     # lid over the switch's rim: inner side (no wire shows beside it), rear
CLAMP = 0.05             # lid pads and posts to the part they hold
BUTTON_R = 2.0           # M2 button head recess radius
ESC_LAP = 1.5            # corner stops of the ESC reach this far along its sides
PAD = (-5.5, 7.5, 2.6)   # pads above and below a motor: rear and front end from its origin, half width
BAT_PAD, ESC_PAD = (5.0, 9.0), (4.0, 6.0)      # half sizes of the pads under battery and ESC
PAD_RUN = 2.0            # run of a pad's side per mm of height
CRADLE_OPEN = 3.0        # the cradle walls stop this far short of the motor's rear end, for its wires
BAT_POST, ESC_POST = (5.0, 9.5, 2.2), (-5.0, 7.5, 2.0)      # lid posts: x and y from the part's middle, radius


def _pad(x0, x1, y0, y1, z_root, z_face):
    """low pad with sides so flat that its foot needs no round"""
    k = abs(z_face - z_root) * PAD_RUN
    return _hull([(x + i * e, y + j * e, z) for x, i in ((x0, -1), (x1, 1)) for y, j in ((y0, -1), (y1, 1))
                  for e, z in ((0, z_face), (k, z_root - np.sign(z_face - z_root) * EPS))])


def _outline(y1):
    """Plan of the lid: narrow beside the four wheels, wider between them."""
    w, m, y = P.well_x(), P.MID_X, P.FLANK_Y
    return Plan(((w, P.CH_REAR, 0), (w, -y, P.WELL_R), (m, -y, 0), (m, y, 0), (w, y, P.WELL_R), (w, y1, 0)))


def _keep(sx):
    """What stays solid in the room on one side: the side wall, thicker in front of the two gearboxes."""
    x, w, m, half = P.bay_x(), P.well_x(), P.motor_x() + P.MOT.face + P.FIT, P.MOTOR_W / 2 + P.FIT + P.WALL
    spans = [(x, w, P.CH_REAR, P.CH_FRONT)] + [(m, w, sy * P.AXLE_Y - half, sy * P.AXLE_Y + half) for sy in (1, -1)]
    return [span if sx > 0 else (-span[1], -span[0], *span[2:]) for span in spans]


def _build_chassis():
    f, w = P.FIT, P.WALL
    front = P.CH_FRONT - P.FRONT_RAMP + P.LID_T - P.EDGE
    # the end walls back the motors, so they are thinner or thicker than the side walls; the columns under the cover
    # screws run on to the wheel well's wall
    thin = min(w, -P.bay_y() - P.CH_REAR)
    reach = P.well_x() - thin - P.COV_SCREWS[0][0] - P.COL_R + EPS
    posts = tuple(Post(sx * x, y, P.COL_R, square=True, min_gap=reach) for sx in (1, -1) for x, y in P.COV_SCREWS)
    keep = (*_keep(1), *_keep(-1), *((-P.well_x(), P.well_x(), *ys) for ys in ((P.CH_REAR, -P.bay_y()), (P.bay_y(), P.CH_FRONT))))
    x = P.motor_x()
    ribs = ((x - P.MOTOR_BACK + CRADLE_OPEN, P.well_x()),)
    motors = tuple(MotorSeat(f"{n} motor", P.MOT, x, y, 0, ribs, w, f, f, slot_gap=P.SHAFT_ROOM - P.MOT.collar_r,
                             grip=P.lid_z0() + P.MOTOR_H / 2, under=P.SEAT_LIFT) for n, y in (("rear", -P.AXLE_Y), ("front", P.AXLE_Y)))
    battery, esc = P.PACK.at(*P.bat_center()[:2], P.floor_top() + P.SEAT_LIFT), P.BOARD.at(*P.esc_center()[:2], P.floor_top() + P.SEAT_LIFT)
    return Chassis(
        Tub(Plan.rect(P.well_x(), P.CH_REAR, P.CH_FRONT), thin, P.CH_Z0, P.floor_top(), P.lid_z0(), posts, keep, corner_r=0, notch_r=0),
        Lid(_outline(front), P.lid_z0(), P.CH_TOP), motors,
        bays=(Rails("battery", battery, w, P.SEAT_LIFT + P.BAT_H / 2, f, lap=P.BAT_W / 2 + f),
              Rails("receiver", esc, w, P.SEAT_LIFT + P.ESC_H, f, lap=ESC_LAP),
              ServoSeat("servo", P.LIFT_SERVO, P.servo_center(), (EAR_POST, w), P.SERVO_W, f, f)))


CHASSIS = _build_chassis()


def _esc_corners():
    """The ESC's corner stops run on to the columns of the cover screws."""
    x, w, f, z = P.esc_center()[0], P.ESC_W / 2, P.FIT, P.floor_top()
    y0, y1 = P.ESC_L / 2 + f, P.BAT_L / 2 + f + P.WALL
    sides = (x - w - f - P.WALL, x - w + ESC_LAP), (x + w - ESC_LAP, P.bay_x() + EPS)
    return [_box(*xs, sy * y0, sy * y1, z - EPS, z + P.SEAT_LIFT + P.ESC_H) for xs in sides for sy in (1, -1)]


def chassis():
    f, w, my, z = P.FIT, P.WALL, P.LEAD_Y, P.floor_top()
    # room for the battery lead in the left flank, between the two side screws; room for the horn's hub; screw pilots
    x, mid, hx = P.bay_x(), P.MID_X - w, P.horn_x()
    cuts = [_box(-mid, -x + EPS, -my, my, z, P.lid_z0() + 1), _box(-P.FLANK_X + w, -x + EPS, -my, my, z, P.WEB_TOP - P.SKIN - f - w),
            _cyl_x(P.HORN_HUB_R + P.HORN_ROOM, hx[0] - 1, hx[1] + P.HORN_ROOM, P.horn_y(), P.SERVO_Z)]
    for sx in (1, -1):
        cuts += [_cyl_z(P.TAP_D / 2, sx * a, y, P.COV_SEAT_Z - P.COV_SCREW_L - PILOT_SPARE, FAR) for a, y in P.COV_SCREWS]
        cuts += [_mx(_cyl_x(P.TAP_D / 2, x - 1, FAR, y, P.SIDE_SCREW_Z), sx) for y in P.SIDE_SCREWS]
    body = CHASSIS.tub(_esc_corners(), cuts, _block())
    # low pads under the motors, the battery and the ESC keep their edges clear of the rounded pocket floors
    xo, under = P.motor_x(), -P.MOTOR_H / 2
    for sx, y in _stations():
        body += _mx(_pad(xo + PAD[0], xo + PAD[1], y - PAD[2], y + PAD[2], under - P.SEAT_LIFT, under - CLAMP), sx)
    for (x, *_), (dx, dy) in ((P.bat_center(), BAT_PAD), (P.esc_center(), ESC_PAD)):
        body += _pad(x - dx, x + dx, -dy, dy, z, z + P.SEAT_LIFT - CLAMP)
    return soften(body)


LEAD_GROOVE_R = 2.5
LUG_R, LUG_FOOT = 4.6, 8.5       # lug eye radius, half length of its foot


def _lugs():
    """pivot lugs standing on the lid, one each side of the arm"""
    x0, x1 = P.lug_x()
    py, pz, r = P.PIVOT_Y, P.PIVOT_Z, LUG_R
    b = P.CH_TOP - P.LID_T / 2
    lug = _side([(py - LUG_FOOT, b), (py + LUG_FOOT, b), (py + r, pz), (py - r, pz)], x0, x1) + _cyl_x(r, x0, x1, py, pz)
    left = _mx(lug)
    # right lug: pad out to the cover's inner wall round the stud, countersunk on the arm side
    lug += _cyl_x(P.CSK_D / 2 + P.STUD_WALL, x0, P.COV_X0 - EPS, P.STUD_Y, P.STUD_Z)
    lug -= _cyl_x(P.PIVOT_D / 2 + P.BOLT_PLAY, x0 - 1, P.COV_X0 + 1, P.STUD_Y, P.STUD_Z)
    lug -= Pos(x0 + P.CSK_K / 2 - EPS, P.STUD_Y, P.STUD_Z) * Rot(0, 90, 0) * Cone(P.CSK_D / 2, P.PIVOT_D / 2 + P.BOLT_PLAY, P.CSK_K)
    hole = _cyl_x(P.PIVOT_D / 2 + P.PIVOT_PLAY, -FAR, FAR, py, pz)
    return (lug - hole) + (left - hole)


def lid():
    f = P.FIT
    adds, cuts = [_lugs()], [_ramp()]
    # pads clamping the motors, the battery and the ESC
    for sx, y in _stations():
        adds += [_mx(_pad(P.motor_x() + PAD[0], P.motor_x() + PAD[1], y - PAD[2], y + PAD[2], P.lid_z0(), P.MOTOR_H / 2 + CLAMP), sx)]
    bx, _, bz = P.bat_center()
    ex, _, ez = P.esc_center()
    for sy in (1, -1):
        for x, z, (dx, dy, rad) in ((bx, bz + P.BAT_H / 2, BAT_POST), (ex, ez + P.ESC_H / 2, ESC_POST)):
            adds += [_cyl_z(rad, x + dx, sy * dy, z + CLAMP, P.lid_z0() + EPS)]
    # groove for the battery lead over the pack
    r, z, x0, x1, ye = LEAD_GROOVE_R, P.CH_TOP - P.EDGE - LEAD_GROOVE_R, -P.bay_x(), bx, P.BAT_L / 2 + 2 * P.FIT + P.WALL
    cuts += [_cyl_x(r, x0, x1, 0, z), _cyl_y(r, x1, -ye, ye, z)]
    for x, y in ((x0, 0), (x1, ye), (x1, -ye)):
        cuts += [Pos(x, y, z) * Sphere(r)]
    # slot for the horn's travel
    hx, y = P.horn_x(), P.horn_y()
    reach = (P.CH_TOP - P.SERVO_Z) * np.tan(np.radians(P.HORN_TRAVEL_DEG)) + P.HORN_W / 2 + P.HORN_ROOM
    cuts += [_box(hx[0] - P.HORN_SLOT, hx[1] + P.HORN_SLOT, y - P.HORN_W / 2 - 2 * P.HORN_ROOM, y + reach, P.lid_z0() - 1, P.CH_TOP + 1)]
    # the switch hangs in two hooks under the lid; it slides in from the outside, where the tub wall then stops it
    sx, sy, sz = P.sw_center()
    (hi, ho, reach), f = SW_HOOK, P.FIT
    bottom = sz - P.SW_H / 2 - f
    for k in (1, -1):
        ye = sy + k * (P.SW_L / 2 + f)
        adds += [_box(sx - hi, sx + ho, ye, ye + k * P.WALL, bottom - P.WALL, P.lid_z0() + EPS), _box(sx - hi, sx + ho, ye - k * (reach + f), ye + k * P.WALL, bottom - P.WALL, bottom)]
    adds += [_box(sx - P.SW_W / 2 - f - P.WALL, sx - P.SW_W / 2 - f, sy - SW_BACK, sy + SW_BACK, sz, P.lid_z0() + EPS)]
    # opening over the slider, from the tub wall to the front hook
    cuts += [_box(sx - P.SW_W / 2 + SW_LIP[0], sx + P.SW_W / 2 + f, sy - P.SW_L / 2 + SW_LIP[1], sy + P.SW_L / 2 + f, P.lid_z0() - 1, P.CH_TOP + 1)]
    for x, y in P.COV_SCREWS:
        for k in (1, -1):
            cuts += [_cyl_z(P.CLEAR_D / 2, k * x, y, P.lid_z0() - 1, P.CH_TOP + 1)]
    return soften(CHASSIS.lid(adds, cuts))


# ---------------------------------------------------------------- red covers
def _cover_pts():
    b0, b1 = P.CH_TOP, P.CH_TOP + P.SKIN
    x0, x1 = P.COV_X0, P.COV_X1
    base = [(x, y, z) for z in (b0, b1) for x, y in ((x0, P.COV_REAR), (x1, P.COV_REAR), (x1, P.COV_FRONT), (x0, P.COV_FRONT))]
    return base + [(x, y, P.RIDGE_Z) for x in (x0, x0 + P.RIDGE_W) for y in (P.RIDGE_REAR, P.RIDGE_FRONT)]


def _bay(x0, y, half, z0):
    """cut-out open upward and to the outside, with rounded corners"""
    b = _box(x0, x0 + FAR, y - half, y + half, z0, z0 + FAR)
    b = fillet(b.edges().filter_by(Axis.Z).group_by(Axis.X)[0], P.CORNER_R)
    return fillet(b.faces().sort_by(Axis.Z)[0].edges(), P.NOTCH_R)


def cover():
    """right cover: inner wall beside the arm, roof sloping out to the lid, open notch over the switch"""
    pts = _cover_pts()
    outer = _hull(pts)
    s = outer - _box(P.NOTCH_X, FAR, P.NOTCH_Y0, P.NOTCH_Y1, 0, FAR)
    x0, x1, y0, y1, z1 = P.COV_CORE
    core = _box(P.COV_X0 + x0, P.COV_X0 + x1, y0, y1, 0, z1)
    s -= fillet(core.edges().filter_by(Axis.Z), P.NOTCH_R)
    s &= _box(P.COV_X0, P.COV_X1, P.COV_REAR, P.COV_FRONT, P.CH_TOP, FAR)
    # stud through the inner wall, its nut in an open seat; cover screws with recessed button heads
    s -= _cyl_x(P.PIVOT_D / 2 + P.BOLT_PLAY, P.COV_X0 - 1, P.COV_X0 + 12, P.STUD_Y, P.STUD_Z)
    s -= _bay(P.COV_X0 + P.SKIN, P.STUD_Y, P.NUT_ROOM, P.NUT_FLOOR)
    for x, y in P.COV_SCREWS:
        s -= _cyl_z(P.CLEAR_D / 2, x, y, 0, FAR) + _bay(x - P.COV_SEAT_R, y, P.COV_SEAT_R, P.COV_SEAT_Z)
    return soften(s)


def mark(ch):
    """one digit of the "0 1" on the right cover's slope, black, printed through the skin"""
    a, b = np.array([P.COV_X0 + P.RIDGE_W, P.RIDGE_Z]), np.array([P.COV_X1, P.CH_TOP + P.SKIN])
    d = (b - a) / np.linalg.norm(b - a)
    q = a + d * (P.MARK_H / 2 + 0.5)
    pl = Plane(origin=(q[0], P.MARK_Y[ch], q[1]), x_dir=(0, 1, 0), z_dir=(-d[1], 0, d[0]))
    w, h, t = P.MARK_W, P.MARK_H, P.MARK_STROKE
    if ch == 0:
        sk = RectangleRounded(w, h, w / 2 - EPS) - RectangleRounded(w - 2 * t, h - 2 * t, w / 2 - t - EPS)
    else:
        sk = Rectangle(t, h)
    return extrude(pl * sk, -P.MARK_D) + extrude(pl * sk, P.MARK_PROUD)


# ---------------------------------------------------------------- arm
def _deck(y):
    """top of the arm (z) ahead of its horns: straight rake to the front"""
    (y0, z0), (y1, z1) = ARM_RAKE
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


FUSE_LAP = 0.5           # the two colours overlap this much, so they print as one body
ARM_RAKE = ((24.2, 22.8), (74.5, -7.0))
ARM_FRONT = (74.0, -9.7)
ARM_HEEL = (51.5, -9.7)
ARM_BELLY = (33.2, 8.3)
ARM_TUCK = (-7.0, 8.3)   # the belly turns up to the boss here
SADDLE = ((-14.4, 29.8), (-5.2, 25.2), (20.0, 26.0))
ARM_CORE_REAR = (-12.0, 27.5)          # rear upper corner of the hollow, before the roof's thickness
HOOK = (2.4, 1.6, 2.0, 1.4)      # hook round the push rod's pin: reach behind, roof, front wall, drop
HOOK_LAP = 0.3
STRIP_REAR, STRIP_TURN, TONGUE_LAP = 2.0, 30.0, 8.0     # strip: start behind the pivot, y where it faces forward, overlap with the blade tongue
TONGUE_RISE = 1.6        # the tongue's root stands this much over the rake
ARM_SOLID_Y = 50.5       # solid round the front bolt from here
ARM_REAR_BLOCK = ((-100.0, -20.0), (-36.5, -20.0), (6.7, 40.0), (-100.0, 40.0))   # solid boss, its front face square to the arm's belly
HORNS = ((21.6, 27.6), (25.9, 28.2), (26.5, 27.3), (24.7, 25.2))     # the two black hooks on the lips


def _tangent(c, r, p):
    """where the line from p touches the circle's underside"""
    d = np.subtract(p, c)
    t = np.arctan2(d[1], d[0]) - np.arccos(r / np.linalg.norm(d))
    return np.add(c, r * np.array([np.cos(t), np.sin(t)]))


def _arm_side(horns):
    py, pz, r = P.PIVOT_Y, P.PIVOT_Z, P.BOSS_R
    top = [(py, pz + r), *SADDLE, *(HORNS if horns else ()), ARM_RAKE[0], ARM_RAKE[1]]
    return top + [ARM_FRONT, ARM_HEEL, ARM_BELLY, ARM_TUCK, tuple(_tangent((py, pz), r, ARM_TUCK))]


def _arm_body(x, horns):
    return _side(_arm_side(horns), -x, x) + _cyl_x(P.BOSS_R, -x, x, P.PIVOT_Y, P.PIVOT_Z)


def _tongue(tip, tip_t):
    """red blade: runs out of the strip to the floor"""
    y0 = ARM_RAKE[1][0] - TONGUE_LAP
    z = ARM_FRONT[1]
    return _side([(y0, z), (tip, z), (tip, z + tip_t), (ARM_RAKE[1][0], _deck(ARM_RAKE[1][0]) + TONGUE_RISE), (y0, _deck(y0))], -P.LIP_X, P.LIP_X)


def arm():
    """black: two cheeks with lips, a web between them under the red strip, open underneath"""
    s = _arm_body(P.ARM_X, True)
    x = P.ARM_X - P.CHEEK_T
    drop = P.RAIL_T + P.ROOF_T
    chan = Pos(0, 0, -drop) * _arm_body(x, False)
    keep = _side(ARM_REAR_BLOCK, -x, x) + _box(-x, x, ARM_SOLID_Y, FAR, -FAR, FAR)
    chan -= keep
    lower = _side([(q[0], q[1] - drop) for q in (ARM_CORE_REAR, SADDLE[1], SADDLE[2], ARM_RAKE[0], (ARM_SOLID_Y, _deck(ARM_SOLID_Y)))]
                  + [(ARM_SOLID_Y, -FAR), (ARM_CORE_REAR[0], -FAR)], -x, x)
    s -= chan + (lower - keep)
    s -= _strip_zone(P.RAIL_T - FUSE_LAP) + (_arm_body(P.LIP_X, True) - _arm_body(P.LIP_X, False))
    # cross bolts tie the cheeks; a tube round each keeps them apart
    for (y, z), sink in zip(P.ARM_BOLTS, P.ARM_NUT_SINK):
        s += _cyl_x(P.ARM_TUBE_R, -P.ARM_X + EPS, P.ARM_X - EPS, y, z)
        s += _box(-P.ARM_X + EPS, P.ARM_X - EPS, y - P.ARM_TUBE_R, y + P.ARM_TUBE_R, z, FAR) & Pos(0, 0, -P.RAIL_T) * _arm_body(P.ARM_X, False)
        if sink:
            # backing behind the let-in nut, run up into the roof
            pad = _cyl_x(P.ARM_NUT_PAD, -P.ARM_X + EPS, -P.ARM_X + sink + P.CHEEK_T, y, z)
            s += pad + (_box(-P.ARM_X + EPS, -P.ARM_X + sink + P.CHEEK_T, y - P.ARM_NUT_PAD, y + P.ARM_NUT_PAD, z, FAR) & Pos(0, 0, -P.RAIL_T) * _arm_body(P.ARM_X, False))
            room = Cylinder(P.ARM_NUT_R, FAR, align=(Align.CENTER, Align.CENTER, Align.MIN))
            room = fillet(room.edges().sort_by(Axis.Z)[0], P.NOTCH_R)
            s -= Pos(-P.ARM_X + sink, y, z) * Rot(0, -90, 0) * room
        s -= _cyl_x(P.PIVOT_D / 2 + P.BOLT_PLAY, -FAR, FAR, y, z)
    s -= _cyl_x(P.PIVOT_D / 2 + P.PIVOT_PLAY, -FAR, FAR, P.PIVOT_Y, P.PIVOT_Z)
    # hook on the right cheek: the push rod's bent end sits in its notch, open to the rear and below
    y, z = P.ROD_ARM
    c = P.ROD_D / 2 + P.PIN_PLAY
    back, roof, wall, drop = HOOK
    s += _side([(y - back, z + c + roof), (y + c + wall, z + c + roof), (y + c + wall, z - drop), (y + c, z - drop), (y + c, z + c), (y - back, z + c)],
               P.ARM_X - HOOK_LAP, P.horn_x()[1])
    return soften(s)


def _strip_zone(depth):
    """room of the red strip: the top `depth` between the lips, from the boss to the front"""
    body = _arm_body(P.LIP_X, False)
    band = body - Pos(0, 0, -depth) * body
    band &= _box(-P.LIP_X, P.LIP_X, P.PIVOT_Y - STRIP_REAR, FAR, 0, FAR) + _box(-P.LIP_X, P.LIP_X, STRIP_TURN, FAR, -FAR, FAR)
    y = ARM_RAKE[1][0] - TONGUE_LAP + FUSE_LAP
    return band + _box(-P.LIP_X, P.LIP_X, y, FAR, -FAR, FAR)


def arm_rail(front="forks"):
    """red strip and blade tongue, one print with the arm (second colour)"""
    forks = front == "forks"
    body = _arm_body(P.LIP_X, False)
    band = (body - Pos(0, 0, -P.RAIL_T) * body) & (_box(-FAR, FAR, P.PIVOT_Y - STRIP_REAR, FAR, 0, FAR)
                                                   + _box(-FAR, FAR, STRIP_TURN, ARM_RAKE[1][0] - TONGUE_LAP, -FAR, FAR))
    s = band + (_tongue(P.TIP_74, P.TONGUE_T) if forks else _tongue(P.TIP_72 - P.BLADE_OUT, 2 * P.BLADE_COVER + P.BLADE_T))
    return s if forks else s - blade()


def blade():
    """AWS72: steel edge. The print is paused, the sheet laid in, and plastic runs through its two holes: it cannot come out"""
    z = ARM_FRONT[1] + P.BLADE_COVER
    b = _box(-P.LIP_X, P.LIP_X, P.TIP_72 - P.BLADE_OUT - P.BLADE_LAP, P.TIP_72, z, z + P.BLADE_T)
    for sx in (1, -1):
        b -= _cyl_z(P.BLADE_HOLE_R, sx * P.LIP_X / 2, P.TIP_72 - P.BLADE_OUT - P.BLADE_LAP / 2, -FAR, FAR)
    return b


def horn():
    x0, x1 = P.horn_x()
    y, z = P.horn_y(), P.SERVO_Z
    hw, tr, zt = P.HORN_W / 2, P.HORN_TIP_R, P.HORN_TOP - P.HORN_TIP_R
    s = _side([(y - hw, z), (y + hw, z), (y + tr, zt), (y - tr, zt)], x0, x1) + _cyl_x(tr, x0, x1, y, zt) + _cyl_x(P.HORN_HUB_R, x0, x1, y, z)
    return s - _cyl_x(P.ROD_D / 2 + P.PIN_PLAY, x0 - 1, x1 + 1, y, P.HORN_PIN_Z)


def pushrod():
    """flat printed link with a pin at each end: horn hole to the hook on the arm's cheek"""
    x, r = P.rod_x(), P.ROD_D / 2
    a, b = np.array([P.horn_y(), P.HORN_PIN_Z]), np.array(P.ROD_ARM)
    x0, x1 = x - P.ROD_T / 2, x + P.ROD_T / 2
    w = P.ROD_W / 2
    n = np.array([a[1] - b[1], b[0] - a[0]]) / np.linalg.norm(b - a) * w
    s = _side([tuple(a + n), tuple(b + n), tuple(b - n), tuple(a - n)], x0, x1) + _cyl_x(w, x0, x1, *a) + _cyl_x(w, x0, x1, *b)
    return s + _cyl_x(r, P.horn_x()[0], x, *a) + _cyl_x(r, P.ARM_X + HOOK_LAP, x, *b)


def pivot_cap():
    x0 = P.lug_x()[1]
    return _cyl_x(P.CAP_R, x0, x0 + P.CAP_T, P.PIVOT_Y, P.PIVOT_Z) - _cyl_x(P.PIVOT_D / 2 + P.BOLT_PLAY, x0 - 1, x0 + 3, P.PIVOT_Y, P.PIVOT_Z)


# ---------------------------------------------------------------- side panels (+x built, -x mirrored)
def _rows(sections):
    """hull points of plan sections [(z, [(x, y) ...])]"""
    return [(x, y, z) for z, pts in sections for x, y in pts]


def _corner(cx, cy, r, a0, a1, n=5):
    """points of a rounded plan corner"""
    return [(cx + r * np.cos(t), cy + r * np.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]


def _run_out(cx, cy, r, a, x0):
    """where the tangent at the end `a` of a rounded corner reaches x0"""
    t = np.radians(a)
    x, y = cx + r * np.cos(t), cy + r * np.sin(t)
    return x0, y + (x - x0) * np.cos(t) / np.sin(t)


# param: organic pod skin points read off the solved photos
def _bulge(plan, z_top):
    """hull rows of a pod: `plan(inset)` drawn in at the rounded top and bottom edges, full width between"""
    g = P.sole_z()
    return _rows([(z_top, plan(2.8)), (z_top - 0.8, plan(1.4)), (z_top - 2.4, plan(0.3)), (z_top - 4.0, plan(0.0)), (g + 1.4, plan(0.0)), (g, plan(0.4))])


# param: organic pod skin points read off the solved photos
def _rear_pod():
    x0, x1 = P.pod_x0(), P.SP_X
    y0, y1 = P.SP_REAR, P.WAIST[0][0]
    r = 4.5

    def plan(d):
        return [(x0, y0 + d / 2), *_corner(x1 - d - r, y0 + d / 2 + r, r, -90, 0), *_corner(x1 - d - r, y1 - r + 1.0, r, 0, 75), _run_out(x1 - d - r, y1 - r + 1.0, r, 75, x0)]
    return _bulge(plan, P.REAR_TOP)


# param: organic pod skin points read off the solved photos
def _front_pod():
    x0, x1 = P.pod_x0(), P.SP_X
    y0, y1 = P.WAIST[1][1], P.AXLE_Y + P.well_half()
    r = 4.5

    def plan(d):
        return [_run_out(x1 - d - r, y0 + r - 1.0, r, -75, x0), *_corner(x1 - d - r, y0 + r - 1.0, r, -75, 0), (x1 - d, y1 + 1.5), (x0, y1 + 1.5)]
    return _bulge(plan, P.POD_TOP)


NOSE_BACK = 2.6          # the wedge reaches this far back into the pod


# param: organic pod skin points read off the solved photos
def _nose(front):
    """the wedge across the front of the wheel and tub, from the pod to the arm"""
    x1, g = P.SP_X, P.sole_z()
    y0, y1, t = P.AXLE_Y + P.well_half() - NOSE_BACK, P.NOSE_Y + 0.8, P.POD_TOP
    top = [(P.NOSE_X0, y0), (P.NOSE_X0, y1), (x1 - 6.5, y1 - 0.2), (x1 - 2.8, y0)]
    r = 5.0
    round_ = _corner(x1 - 1.0 - r, 43.0, r, 0, 70)
    if front == "forks":
        low = [(P.NOSE_X0, y0), (P.NOSE_X0, 49.6), (P.FORK_X0 + 6, 49.8), *round_, (x1 - 1.0, y0)]
    else:
        low = [(P.NOSE_X0, y0), (P.NOSE_X0, 59.6), (27.0, 53.0), (44.8, 48.9), *round_, (x1 - 1.0, y0)]
    mid = [(x1, y0), *_corner(x1 - r, 39.5, r, 0, 60)]
    return _rows([(t, top), (g, low), (g + 1.0, [(x, y - (0.3 if y > y1 else 0)) for x, y in low]), (g + 4.0, mid), (t - 4.0, [(x, min(y, y1 + 1.5)) for x, y in mid])])


# param: organic pod skin points read off the solved photos
def _nose_triangle():
    """photo: a triangle outline moulded into the wedge face"""
    a, b, c = (np.array(q) for q in ((P.NOSE_X0, P.NOSE_Y + 0.8, P.POD_TOP), (27.0, 52.7, P.sole_z() + 0.8), (44.8, 48.6, P.sole_z() + 0.8)))
    n = np.cross(c - a, b - a)
    n = n / np.linalg.norm(n) * (1 if np.cross(c - a, b - a)[1] > 0 else -1)
    pl = Plane(origin=tuple((a + b + c) / 3 + np.array([0, 0, 1.5])), x_dir=tuple(np.array([1.0, 0, 0]) - n * n[0]), z_dir=tuple(n))
    tri = [(-8.8, -4.4), (9.4, 5.0), (-6.3, 6.3)]
    m = np.mean(tri, axis=0)
    ring = Polygon(*tri, align=None) - Polygon(*[tuple(m + (np.array(q) - m) * 0.56) for q in tri], align=None)
    pts = _nose("short")
    return (extrude(pl * ring, 5.0) + extrude(pl * ring, -5.0)) & (_hull(pts, -P.FRAME_H) - _hull(pts))


# param: organic pod skin points read off the solved photos
def _fork_pts():
    x0, x1, g = P.FORK_X0, P.FORK_X1, P.sole_z()
    yb, yt = P.FORK_BARB_Y, P.FORK_TIP_Y
    root = [(x0, 40.0, z) for z in (g, P.fork_top(40))] + [(P.SP_X - 4.5, 40.0, P.fork_top(40)), (P.SP_X - 2.5, 40.0, g), (x1 + 0.6, 56.0, g), (x1 + 0.4, 56.0, P.fork_top(56))]
    neck = [(x0, 57.5, z) for z in (g, P.fork_top(57.5))]
    beam = [(x, y, z) for x in (x0, x1) for y in (50.0, yb + 1) for z in (g, P.fork_top(y))]
    barb = [(x, y, z) for x in (x0, x1) for y, z in ((yb, g), (yb, P.fork_top(yb) + P.FORK_BARB_H), (yt, g), (yt, g + P.TIP_T))]
    return [root + neck, beam, barb]


# param: organic pod skin points read off the solved photos
def _web():
    """thin waist between the pods: outer skin beside the tub flank and a top lip over it"""
    (a, b), (c, d) = P.WAIST
    g = P.sole_z()
    x0 = P.FLANK_X + P.SEAT_GAP
    s = _box(x0, P.WEB_X, a - 1, d + 1, g + 2.3, P.WEB_TOP) + _box(P.MID_X + P.FIT, P.WEB_X, a - 1, d + 1, P.WEB_TOP - P.SKIN, P.WEB_TOP)
    # scooped flares where the waist runs out into the pods
    x1 = P.SP_X
    for pts in ([(x0, a - 2), (x1 - 2, a - 2), (x1 - 2, a - 0.6), (P.WEB_X + 3.5, b - 3), (P.WEB_X, b), (x0, b)],
                [(x0, c), (P.WEB_X, c), (P.WEB_X + 3.5, c + 3.2), (x1 - 2.5, d - 3), (x1 - 2.5, d + 2), (x0, d + 2)]):
        s += _plan(pts, g + 1.6, P.WEB_TOP + 0.6)
    return s


TAB_HOOK, TAB_Z = 1.2, (P.POD_TOP - 3.0, P.POD_TOP + 1.0)      # tongue over the tub front: reach, bottom and top
VENTS = {"rear": (7.0, -5.0, 3), "forks": (3.5, 11.0, 5), "short": (3.5, 11.0, 4)}   # photo: first and last edge (y from the pod), count
VENT_Z = (2.2, 4.2)      # slot ends above the sole and below the pod's top


def _sew_small(s, tol=0.06):
    """merge the short leftover edges where rounded hulls cross"""
    from OCP.ShapeFix import ShapeFix_Wireframe
    fix = ShapeFix_Wireframe(s.wrapped)
    fix.SetPrecision(tol)
    fix.SetMaxTolerance(tol)
    fix.ModeDropSmallEdges = True
    fix.FixSmallEdges()
    fix.FixWireGaps()
    new = Solid(fix.Shape()) if fix.Shape().ShapeType().name.endswith("SOLID") else s
    return new if new.is_valid else s


def side_panel(front="forks"):
    g = P.sole_z()
    pods, nose = [_rear_pod(), _front_pod()], _nose(front)
    s = _web()
    for pts in pods + [nose] + (_fork_pts() if front == "forks" else []):
        s += _hull(pts)
    for pts in pods:
        s -= _hull(pts, P.SKIN, open_down=True)
    for pts in _fork_pts()[:2] if front == "forks" else []:     # forks: hollow from below, ahead of the wedge's skin
        s -= _hull(pts, P.SKIN, open_down=True) - _hull(nose)
    # the wedge is hollow up to the tyre's front wall, and runs into the pod beside it
    y = P.AXLE_Y + P.well_half() + P.SKIN
    s -= _hull(nose, P.SKIN, open_down=True) & (_box(0, FAR, y, FAR, -FAR, FAR) + _box(P.pod_x0() + P.SKIN, FAR, 0, FAR, -FAR, FAR))
    f = P.FIT
    # clear the tyres and the tub
    for y in (P.AXLE_Y, -P.AXLE_Y):
        s -= _box(0, P.pod_x0(), y - P.well_half(), y + P.well_half(), -FAR, FAR)
    s -= _box(0, P.well_x() + P.WHEEL_GAP / 2, -FAR, P.CH_FRONT + f, -FAR, FAR)
    s -= _box(0, P.MID_X + f, -P.FLANK_Y - f, P.FLANK_Y + f, -FAR, FAR)
    s -= _box(0, P.FLANK_X + P.SEAT_GAP, -P.FLANK_Y - f, P.FLANK_Y + f, -FAR, P.WEB_TOP - P.SKIN)
    for y in P.SIDE_SCREWS:
        s -= _cyl_x(P.CLEAR_D / 2, 0, FAR, y, P.SIDE_SCREW_Z) + _cyl_x(BUTTON_R, P.side_screw_x(), FAR, y, P.SIDE_SCREW_Z)
    if front == "short":
        s += _nose_triangle()
    # tongue over the tub front
    s += _box(P.TAB_X - P.TAB_W / 2, P.TAB_X + P.TAB_W / 2, P.CH_FRONT - TAB_HOOK, P.NOSE_Y, *TAB_Z) & _tab_zone()
    # vents (photo: III and IIIII), leaning like the photo
    rear, fore = VENTS["rear"], VENTS[front]
    for y0, y1, top, n in ((P.SP_REAR + rear[0], P.WAIST[0][0] + rear[1], P.REAR_TOP, rear[2]), (P.WAIST[1][1] + fore[0], P.AXLE_Y + fore[1], P.POD_TOP, fore[2])):
        z0, z1 = g + VENT_Z[0], top - VENT_Z[1]
        inside, m = P.SP_X - P.SKIN, 2 * P.VENT_D       # backing: the skin keeps its thickness behind the grooves
        s += _hull([(inside + EPS + a, y, z) for a, k in ((-P.VENT_D - EPS, 0), (0, m)) for y in (y0 - k, y1 + k) for z in (z0 - k, z1 + k)])
        for i in range(n):
            y = y0 + (y1 - y0) * (i + 0.5) / n
            s -= _box(P.SP_X - P.VENT_D, FAR, y - P.VENT_W / 2, y + P.VENT_W / 2, z0, z1)
    return _sew_small(s.solids()[0])


def _tab_zone():
    """above the cut-back tub front edge, with a gap"""
    r, f = P.FRONT_RAMP, P.FIT
    y0 = P.CH_FRONT - r
    return _side([(y0 + f, P.CH_TOP + 1), (P.NOSE_Y, P.CH_TOP + 1), (P.NOSE_Y, 0), (P.CH_FRONT + f, 0), (P.CH_FRONT + f, P.CH_TOP - r - f + 1.0)], 0, FAR)


# ---------------------------------------------------------------- wheels
def tyre(sx=1, sy=1):
    x, y = P.TRACK_X, sy * P.AXLE_Y
    t = _cyl_x(P.WHEEL_R, x - P.WHEEL_W / 2, x + P.WHEEL_W / 2, y, 0) - _cyl_x(P.HUB_R, x - P.WHEEL_W, x + P.WHEEL_W, y, 0)
    return _mx(t, sx)


def hub(sx=1, sy=1):
    x0, y = P.tyre_x0(), sy * P.AXLE_Y
    h = _cyl_x(P.HUB_R, x0, x0 + P.WHEEL_W, y, 0) - _cyl_x(1.55, x0 - 1, x0 + P.SHAFT_BITE + 0.5, y, 0)
    h -= _cyl_x(P.HUB_R - 1.4, x0 + P.SHAFT_BITE + 1.9, x0 + P.WHEEL_W + 1, y, 0)
    return _mx(h, sx)


PARTS = {"chassis": chassis, "lid": lid, "cover_r": cover, "cover_l": lambda: _mx(cover()), "arm": arm, "horn": horn, "pushrod": pushrod,
         "pivot_cap": pivot_cap, "mark_0": lambda: mark(0), "mark_1": lambda: mark(1), "blade": blade}


def build(part, sx=1, sy=1, front="forks"):
    if part == "tyre":
        return tyre(sx, sy)
    if part == "hub":
        return hub(sx, sy)
    if part == "arm_rail":
        return arm_rail(front)
    if part in ("side_r", "side_l"):
        return _mx(side_panel(front), 1 if part == "side_r" else -1)
    return PARTS[part]()


if __name__ == "__main__":
    for n in [*PARTS, "arm_rail", "side_r"]:
        for fr in (("forks", "short") if n in ("arm_rail", "side_r") else ("forks",)):
            s = build(n, front=fr)
            bb = s.bounding_box()
            print(f"{n:10s} {fr:6s} vol {s.volume:8.0f} solids {len(s.solids())} valid {s.is_valid} {tuple(round(v, 1) for v in (*bb.min, *bb.max))}")
