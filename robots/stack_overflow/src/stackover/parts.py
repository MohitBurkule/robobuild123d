"""Stack Overflow parts, one function per made part."""
import math

import build123d as bd
from robot.cad import gears

from . import params as P
from .shapes import (
    Sheet,
    both,
    hollow,
    left,
    one,
    pit,
    plan,
    rod_along,
    rod_x,
    rod_z,
    side_profile,
    soften,
    span,
)


# ================================================================================================= clear box
def _side_outline():
    return [(P.SIDE_REAR, P.SIDE_Z0), (P.FRONT_LOW_Y, P.SIDE_Z0), (P.FRONT_TOP_Y, P.SIDE_TOP), (P.SIDE_REAR, P.SIDE_TOP)]


def _side_sheet(x0, x1):
    p = side_profile(_side_outline(), x0, x1)
    for y, z in P.SIDE_SCREWS:
        p -= rod_x(P.M2_CLEAR / 2, x0 - 1, x1 + 1, y, z)
    return one(p)


def side():
    """Clear side, notched at the bottom for the floor's tab."""
    half, top = P.TAB_L / 2 + P.CUT_R + P.GAP, P.FLOOR_Z + P.FIT
    notch = bd.Pos(P.TAB_Y, 0) * bd.RectangleRounded(2 * half, 2 * top, P.CUT_R)
    return one(_side_sheet(P.IN_X, P.HALF_W) - side_profile(notch, 0, P.FAR))


def green():
    return _side_sheet(P.HALF_W, P.HALF_W + P.GREEN_T)


def floor():
    front = P.front_y(P.FLOOR_Z, P.FRONT_T) - P.FIT
    x, wheel_x, y = P.IN_X - P.FIT, P.BLOCK_X1, P.LID_WHEEL_Y
    ta, tb = P.TAB_Y + P.TAB_L / 2, P.TAB_Y - P.TAB_L / 2
    right = [(x, front), (x, ta), (P.HALF_W, ta), (P.HALF_W, tb), (x, tb), (x, y), (wheel_x, y), (wheel_x, P.REAR_Y)]
    p = plan(right + [(-a, b) for a, b in reversed(right)], P.SIDE_Z0, P.FLOOR_Z, P.CUT_R)
    for a, b in P.POST_FLOOR_SCREWS + P.BLOCK_FLOOR_SCREWS + P.FRAME_SCREWS:
        p -= both(rod_z(P.M2_CLEAR / 2, 0, P.FLOOR_Z + 1, a, b))
    return one(p)


def front():
    """Right front piece, leaning back between the side sheet and the wedge."""
    y = P.front_y
    pts = [(y(P.SIDE_Z0), P.SIDE_Z0), (y(P.SIDE_TOP), P.SIDE_TOP)]
    n = P.F_N
    pts += [(a - P.FRONT_T * n[0], b - P.FRONT_T * n[1]) for a, b in reversed(pts)]
    p = side_profile(pts, P.FRONT_IN_X, P.IN_X - P.FIT)
    for at, d in front_screws():
        p -= rod_along(P.M2_CLEAR / 2, bd.Vector(*at) - bd.Vector(*d), d, P.FRONT_T + 2)
    return one(p)


def front_screws(sx=1):
    return [((sx * P.FRONT_SCREW_X, P.front_y(z), z), (0.0, -P.F_N[0], -P.F_N[1])) for z in P.FRONT_SCREW_Z]


def lid_r(notch=P.STUB_NOTCH[0]):
    x, front_edge = P.IN_X - P.FIT, P.front_y(P.SIDE_TOP, P.FRONT_T) - P.FIT
    nx, (_, y0, y1) = notch, P.STUB_NOTCH
    pts = [(P.LID_X1, front_edge), (x, front_edge), (x, P.LID_WHEEL_Y), (P.LID_WHEEL_X, P.LID_WHEEL_Y), (P.LID_WHEEL_X, P.LID_REAR),
           (P.LID_X0, P.LID_REAR), (P.LID_X0, y0), (nx, y0), (nx, y1), (P.LID_X1, y1)]
    p = plan(pts, P.POST_TOP, P.SIDE_TOP, P.CUT_R)
    for a, b in P.LID_SCREWS:
        p -= rod_z(P.M2_CLEAR / 2, P.POST_TOP - 1, P.SIDE_TOP + 1, a, b)
    return one(p)


SWITCH_YS = (P.SW_Y - P.SW_HOLE, P.SW_Y + P.SW_HOLE)


def lid_l():
    """Left lid: the right one mirrored, with the switch screws and lever slot."""
    p = lid_r(P.LIFT_NOTCH)
    for y in SWITCH_YS:
        p -= rod_z(P.M2_CLEAR / 2, P.POST_TOP - 1, P.SIDE_TOP + 1, P.SW_X, y)
    slot = bd.Pos(P.SW_X, P.SW_Y + P.SW_LEVER_AT, P.POST_TOP - 1) * bd.extrude(bd.RectangleRounded(P.SW_LEVER[1], P.SW_LEVER[0], P.CUT_R), P.LID_T + 2)
    return one(bd.mirror(p - slot, bd.Plane.YZ))


def rear():
    x, (nx, nw, nd) = P.REAR_X, P.REAR_NOTCH
    pts = [(-x, P.REAR_Z0), (x, P.REAR_Z0), (x, P.REAR_Z1), (nx + nw / 2, P.REAR_Z1), (nx + nw / 2, P.REAR_Z1 - nd),
           (nx - nw / 2, P.REAR_Z1 - nd), (nx - nw / 2, P.REAR_Z1), (-x, P.REAR_Z1)]
    face = bd.make_face(bd.Polyline(*pts, close=True))
    p = bd.Pos(0, P.REAR_Y, 0) * bd.extrude(bd.Plane.XZ * bd.fillet(face.vertices(), P.CUT_R), P.REAR_T, dir=(0, -1, 0))
    for z in P.REAR_SCREW_Z:
        p -= both(rod_along(P.M2_CLEAR / 2, (P.REAR_SCREW_X, P.REAR_Y + 1, z), (0, -1, 0), P.REAR_T + 2))
    return one(p)


# ================================================================================================= printed posts
def _pilot(at, d, length, grip):
    """Pilot hole for a thread-forming screw whose head sits at `at`, `grip` of sheet before the print."""
    start = bd.Vector(*at) + bd.Vector(*d) * (grip - P.EPS)
    return rod_along(P.M2_TAP / 2, start, d, length - grip + P.SCREW_TIP)


def _switch_seat(p, y):
    """Top of a left post (drawn on the right): lowered under the switch's ear, with the pilot of its screw."""
    ear = P.SW_FLANGE + P.EPS
    lo, hi, r, z = P.SW_Y - P.SEAT_HALF, P.SW_Y + P.SEAT_HALF, P.SEAT_RAMP, P.POST_TOP
    p -= side_profile([(lo, z - ear), (hi, z - ear), (hi + r, z), (hi + r, z + 1), (lo - r, z + 1), (lo - r, z)], 0, P.FAR)
    return p - _pilot((P.SW_X, y, P.SIDE_TOP), (0, 0, -1), P.SIDE_SCREW_L, P.LID_T + P.SW_FLANGE)


def post_corner_l():
    return one(bd.mirror(_switch_seat(post_corner(P.SW_Y + P.SW_BODY / 2 + P.GAP, P.FLOOR_Z + P.PAD_L), SWITCH_YS[1]), bd.Plane.YZ))


def post_mid_l():
    return one(bd.mirror(_switch_seat(post_mid(P.SW_Y - P.SW_BODY / 2 - P.GAP), SWITCH_YS[0]), bd.Plane.YZ))


LEDGE_Z = P.FLOOR_Z + P.BAT[2] + P.LEDGE_GAP


def post_corner(reach=P.CORNER_BACK, ledge=LEDGE_Z):
    f = P.front_y
    lo, hi = P.FLOOR_Z, P.POST_TOP
    in_y = lambda z: f(z, P.FRONT_T) - P.EPS
    back, over = P.CORNER_Y0, P.CORNER_Y0 - P.LEDGE
    rise = over - reach
    pts = [(back, lo), (in_y(lo), lo), (in_y(hi), hi), (reach, hi), (reach, ledge + rise), (over, ledge), (back, ledge)]
    p = side_profile(pts, P.POST_X0, P.IN_X - P.EPS)
    p = soften(p, P.POST_R)
    p -= _pilot((*P.LID_SCREWS[1], P.SIDE_TOP), (0, 0, -1), P.SCREW_L, P.LID_T)
    p -= _pilot((*P.POST_FLOOR_SCREWS[1], P.SIDE_Z0), (0, 0, 1), P.SCREW_L, P.FLOOR_T)
    for at, d in front_screws():
        p -= _pilot(at, d, P.SIDE_SCREW_L, P.FRONT_T)
    y, z = P.SIDE_SCREWS[1]
    p -= _pilot((P.HALF_W + P.GREEN_T, y, z), (-1, 0, 0), P.SIDE_SCREW_L, P.GREEN_T + P.SIDE_T)
    return one(p)


def post_mid(reach=P.MID_Y1 + P.LEDGE):
    ledge = LEDGE_Z
    y1 = P.MID_Y1
    pts = [(P.MID_Y0 + P.EPS, P.FLOOR_Z), (y1, P.FLOOR_Z), (y1, ledge), (y1 + P.LEDGE, ledge), (reach, ledge + max(reach - y1 - P.LEDGE, P.EPS)), (reach, P.POST_TOP), (P.MID_Y0 + P.EPS, P.POST_TOP)]
    p = soften(side_profile(pts, P.MID_X0, P.IN_X - P.EPS), P.POST_R)
    p -= _pilot((*P.LID_SCREWS[0], P.SIDE_TOP), (0, 0, -1), P.SCREW_L, P.LID_T)
    p -= _pilot((*P.POST_FLOOR_SCREWS[0], P.SIDE_Z0), (0, 0, 1), P.SCREW_L, P.FLOOR_T)
    y, z = P.SIDE_SCREWS[0]
    p -= _pilot((P.HALF_W + P.GREEN_T, y, z), (-1, 0, 0), P.SIDE_SCREW_L, P.GREEN_T + P.SIDE_T)
    return one(p)


def block():
    """Right motor block: floor, roof, front wall and the outer cheek the gearbox is screwed to; the rear plate closes it."""
    x0, x1 = P.BLOCK_X0, P.BLOCK_X1
    y0, half_h = P.REAR_Y + P.EPS, P.GB_H / 2 + P.BLOCK_AIR
    cave = P.AXLE_Y + P.GB_W / 2 + P.BLOCK_AIR
    p = span(x0, x1, y0, cave + P.BLOCK_FRONT, P.FLOOR_Z, P.POST_TOP)
    p += span(x0, P.LUG_X1, y0, P.LUG_Y1, P.FLOOR_Z, P.POST_TOP)
    p -= span(x0 - 1, P.MOTOR_FACE_X + P.EPS, y0 - 1, cave, P.AXLE_Z - half_h, P.AXLE_Z + half_h)
    p = soften(p, P.POST_R)
    p -= rod_x(P.BUSH_R + P.GAP, P.MOTOR_FACE_X - 1, x1 + 1, P.AXLE_Y, P.AXLE_Z)
    for s in (1, -1):
        p -= rod_x(P.M16_CLEAR / 2, P.MOTOR_FACE_X - 1, x1 + 1, P.AXLE_Y + s * P.FACE_SCREW, P.AXLE_Z)
    p -= _pilot((*P.LID_SCREWS[2], P.SIDE_TOP), (0, 0, -1), P.SCREW_L, P.LID_T)
    for x, y in P.BLOCK_FLOOR_SCREWS:
        p -= _pilot((x, y, P.SIDE_Z0), (0, 0, 1), P.SCREW_L, P.FLOOR_T)
    for z in P.REAR_SCREW_Z:
        p -= _pilot((P.REAR_SCREW_X, P.REAR_Y - P.REAR_T, z), (0, 1, 0), P.SCREW_L, P.REAR_T)
    return one(p)


# ================================================================================================= frame
def _tower_face():
    """Side outline of a tower: sloping back, round pivot boss, flat forward shoulder."""
    y0, k = P.TOWER_REAR, P.TOWER_KNEE_Z
    c = bd.Vector(P.PIVOT_Y, P.PIVOT_Z)
    foot = bd.Vector(y0, k)
    d = (c - foot).length
    a = math.atan2(c.Y - foot.Y, c.X - foot.X) + math.asin(P.BOSS_R / d)          # tangent from the knee to the boss
    reach = math.sqrt(d ** 2 - P.BOSS_R ** 2)
    touch = (y0 + reach * math.cos(a), k + reach * math.sin(a))
    body = bd.make_face(bd.Polyline((y0, P.FLOOR_Z), (P.TOWER_FRONT, P.FLOOR_Z), (P.TOWER_FRONT, P.TOWER_TOP),
                                    (P.PIVOT_Y + P.BOSS_R, P.TOWER_TOP), (P.PIVOT_Y + P.BOSS_R, P.PIVOT_Z), (P.PIVOT_Y, P.PIVOT_Z), touch, (y0, k), close=True))
    return body + bd.Pos(P.PIVOT_Y, P.PIVOT_Z) * bd.Circle(P.BOSS_R)


def _tower_rooms():
    """Hollows of the right tower: the main room follows the outline, a pit reaches down between the two screw pads."""
    x0, x1, w = P.TOWER_X0 + P.CHEEK, P.TOWER_X1 - P.WALL, P.WALL
    base, pad_top = P.FLOOR_Z + P.BASE_T, P.FLOOR_Z + P.PAD_H
    room = bd.offset(_tower_face(), -w, kind=bd.Kind.INTERSECTION) & bd.Pos(0, pad_top + P.FAR / 2) * bd.Rectangle(P.FAR, P.FAR)
    (_, ya), (_, yb) = P.FRAME_SCREWS
    return [hollow(room, x0, x1), pit(x0, x1, ya + P.PAD_L / 2, yb - P.PAD_L / 2, base, pad_top + 2 * P.SOFT_R)]


def _barrel_face(low):
    r = P.BARREL_R
    box = bd.Pos(P.BARREL_Y, (low + P.BARREL_Z) / 2) * bd.Rectangle(2 * r, P.BARREL_Z - low)
    return (box + bd.Pos(P.BARREL_Y, P.BARREL_Z) * bd.Circle(r)) & bd.Pos(P.BARREL_Y, low + 2 * r) * bd.Rectangle(4 * r, 4 * r)


def _grown(face, by):
    return bd.offset(face, by, kind=bd.Kind.INTERSECTION) if by > P.EPS else face


def _flare(low):
    """Collar where a barrel grows out of the right tower's wall: a fillet in FLARE_N flats."""
    f = P.FLARE
    turns = [math.pi / 2 * i / P.FLARE_N for i in range(P.FLARE_N + 1)]
    rings = [bd.Pos(P.TOWER_X1 + f - f * math.cos(a), 0, 0) * (bd.Plane.YZ * _grown(_barrel_face(low), f - f * math.sin(a))) for a in turns]
    collar = bd.loft(rings, ruled=True)
    return collar & side_profile(_tower_face(), P.TOWER_X1, P.BARREL_X1)


def _nose():
    """Block under the wedge's centre face, from the towers' front to the tip."""
    depth, y0, y1, top = P.WEDGE_T + P.EPS, P.FRONT_LOW_Y + P.GAP, P.NOSE_END, P.TOWER_TOP
    crest = P.WEDGE_TOP[0] + (P.wedge_z(P.WEDGE_TOP[0], depth) - top) * P.W_D[0] / -P.W_D[1]
    back = P.TOWER_FRONT - P.WALL / 2
    return side_profile([(back, P.FLOOR_Z), (y0, P.FLOOR_Z), (y0, P.NOSE_Z0), (y1, P.NOSE_Z0), (y1, P.wedge_z(y1, depth)), (crest, top), (back, top)], -P.NOSE_X, P.NOSE_X)


def _nose_cells():
    """Hollows of the nose, open towards the wedge sheet. What stays: two ribs, the sole, a cross wall and a pad under every screw."""
    depth, w = P.WEDGE_T + P.EPS, P.WALL
    y0, x = P.FRONT_LOW_Y + P.GAP, P.NOSE_X - w
    sole, half, inner = P.NOSE_Z0 + P.BASE_T, P.NOSE_SCREW_W / 2, P.WEDGE_SCREW_X - P.NOSE_SCREW_W / 2
    n = bd.Vector(*P.W_N)

    def square(y):
        """Line square to the wedge through its underside at y: its points over the sheet and on the sole."""
        q = bd.Vector(y, P.wedge_z(y, depth))
        up, down = q + n * P.PAD_H, q - n * ((q.Y - sole) / n.Y)
        return (up.X, up.Y), (down.X, down.Y)

    def cell(ya, yb, x0, x1):
        """Hollow between two of those lines; from the cross wall on when ya is None."""
        up, down = square(yb)
        if ya is not None:
            return hollow([square(ya)[1], square(ya)[0], up, down], x0, x1)
        wall = y0 + w
        meet = up[1] + (wall - up[0]) * n.Y / n.X          # where the pad's back runs into the cross wall
        foot = [(wall, meet)] if meet > sole else [down, (wall, sole)]
        return hollow([(wall, P.FAR), (up[0], P.FAR), up] + foot, x0, x1)

    end = P.NOSE_END - 2 * w
    out = [cell(None, end, -inner, inner)]
    for sx, row in ((1, P.WEDGE_SCREW_Y), (-1, P.WEDGE_SCREW_Y[:P.WEDGE_LEFT_N])):
        starts, stops = [None] + [y + half for y in row], [y - half for y in row] + [end]
        out += [cell(a, b, 0, sx * x) for a, b in zip(starts, stops) if a is None or b - a > 2 * P.SOFT_R]
    out.append(pit(-x, x, P.TOWER_FRONT, y0, P.FLOOR_Z + P.BASE_T, P.FAR))
    out.append(pit(-x, x, P.TOWER_FRONT + P.PAD_L / 2, y0 + 2 * P.PAD_L, P.FLOOR_Z + 2 * P.PAD_H, P.FAR))
    return out


def wedge_screws():
    d = (0.0, -P.W_N[0], -P.W_N[1])
    ys = P.WEDGE_SCREW_Y
    return [((x, y, P.wedge_z(y)), d) for x, row in ((P.WEDGE_SCREW_X, ys), (-P.WEDGE_SCREW_X, ys[:P.WEDGE_LEFT_N])) for y in row]


def frame():
    """Grey-blue frame: pivot towers, lift motor barrel, bearing barrel and the wedge support in one print.
    Solid outline first, then hollows that are rounded before they are cut."""
    x1, bx, w = P.TOWER_X1, P.BARREL_X1, P.WALL
    base, r = P.FLOOR_Z + P.BASE_T, P.SOFT_R
    y0, y1 = P.BARREL_Y - P.BARREL_R, P.BARREL_Y + P.BARREL_R
    p = side_profile(_tower_face(), -x1, x1) + _nose()
    edge, (ya, yb) = x1 + P.SHELF_W, P.SHELF_Y
    p += plan([(x1 - 1, P.TOWER_REAR), (edge, P.TOWER_REAR), (edge, ya), (x1, yb), (x1 - 1, yb)], P.SHELF_Z, P.SHELF_Z + P.SHELF_T)
    # left: the motor's barrel stands on the floor; right: a short barrel for the pinion's bearing pin
    p += side_profile(_barrel_face(P.FLOOR_Z), -bx, -x1 + 1) + bd.mirror(_flare(P.FLOOR_Z), bd.Plane.YZ)
    stub = side_profile(_barrel_face(P.BARREL_LOW), x1 - 1, bx)
    p += stub
    p += _flare(P.BARREL_LOW)
    p = soften(p)
    gap = pit(-P.TOWER_X0, P.TOWER_X0, -P.FAR, P.TOWER_FRONT + 2 * r, base, P.FAR)
    under = pit(-P.FAR, -x1, y0 + w, y1 - w, base, P.LIFT_Z - P.GB_H / 2 - w)
    bore = rod_x(P.STUB_BORE, x1 + w, P.FAR, P.BARREL_Y, P.STUB_BORE_Z)
    bore = bd.fillet(bore.edges().sort_by(bd.Axis.X)[0], r)
    rooms = _tower_rooms()
    for tool in [gap, under, bore, *rooms, *(bd.mirror(q, bd.Plane.YZ) for q in rooms), *_nose_cells(), _lift_pocket()]:
        p -= tool
    p -= rod_x(P.PIN_R, -x1 - 1, x1 + 1, P.PIVOT_Y, P.PIVOT_Z)
    p -= rod_x(P.PIN_R, 0, x1 + 2 * w, P.BARREL_Y, P.LIFT_Z)
    for a, b in P.FRAME_SCREWS:
        p -= both(_pilot((a, b, P.SIDE_Z0), (0, 0, 1), P.SCREW_L, P.FLOOR_T))
    for at, d in wedge_screws():
        p -= _pilot(at, d, P.SCREW_L, P.WEDGE_T)
    return one(p)


def _lift_pocket():
    half_y, half_z = P.GB_W / 2 + P.LIFT_AIR, P.GB_H / 2 + P.LIFT_AIR
    y, z, face = P.BARREL_Y, P.LIFT_Z, P.LIFT_FACE_X + P.LIFT_SEAT
    return pit(-P.FAR, face, y - half_y, y + half_y, z - half_z, z + half_z, P.POST_R) + rod_x(P.BUSH_R + P.GAP, face - 1, 0, y, z)


# ================================================================================================= wedge sheet
def wedge():
    """Folded 1 mm aluminium: centre face, two side facets falling back to the box corners, an ear folded back at each top corner."""
    t = P.WEDGE_T
    y0, z0 = P.WEDGE_TOP
    fold_v = P.FOLD_X - (P.BEND_R + t) * math.tan(math.radians(12))
    centre = Sheet((0, y0, z0), (0, *P.W_D), (1, 0, 0))
    out = centre.flat([(0, 0), (0, fold_v), (P.W_LEN, fold_v), (P.W_LEN, 0)])
    corner = bd.Vector(*P.WEDGE_CORNER) - centre.at(0, fold_v, t + P.BEND_R)
    a, b, ro = corner.dot(centre.o), corner.dot(centre.n), P.BEND_R + t
    angle = math.pi / 2 - math.atan2(b, a) - math.acos(ro / math.hypot(a, b))      # facet plane through the corner, tangent to the bend
    bend, facet = centre.fold(0, P.W_LEN, fold_v, angle)
    cu, cv = facet.uv(P.WEDGE_CORNER)
    du, dv = facet.uv(P.EAR_D)
    out += bend + facet.flat([(0, 0), (du, dv), (cu, cv), (P.W_LEN, 0)])
    # the ear: folded along the facet's edge from the top corner to EAR_D
    edge = facet.at(du, dv) - facet.at(0, 0)
    away = facet.e * -edge.dot(facet.o) + facet.o * edge.dot(facet.e)
    away = away if away.dot(facet.e) < 0 else -away
    ear0 = Sheet(facet.at(0, 0), edge, away)
    tip = bd.Vector(*P.EAR_A) - ear0.at(0, 0, t + P.BEND_R)
    a, b = tip.dot(ear0.o), tip.dot(ear0.n)
    turn = math.pi / 2 - math.atan2(b, a) - math.acos(ro / math.hypot(a, b))
    m = 1.5 * t
    length = edge.length
    bend, ear = ear0.fold(m, length - m, 0, turn)
    (au, av), (bu, bv) = ear.uv(P.EAR_A), ear.uv(P.EAR_B)
    out += bend + ear.flat([(m, 0), (max(au, m), av), (min(bu, length - m), min(bv, av + 2 * t)), (length - m, 0)])
    out = both(out)
    slot = (P.ARM_SLOT_Y - y0) / P.W_D[0]
    out -= bd.extrude(bd.make_face(bd.Polyline(*[centre.at(u, v, -1) for u, v in ((-P.FAR, -P.ARM_SLOT_X), (slot, -P.ARM_SLOT_X), (slot, P.ARM_SLOT_X), (-P.FAR, P.ARM_SLOT_X))], close=True)), P.PAD_H, dir=-centre.n)
    for at, d in wedge_screws():
        out -= rod_along(P.M2_CLEAR / 2, bd.Vector(*at) - bd.Vector(*d), d, 2 * t + 1)
    return one(out)


# ================================================================================================= arm
def _yaw(part):
    return bd.Pos(P.ARM_X, P.PIVOT_Y, 0) * bd.Rot(0, 0, -P.ARM_YAW) * bd.Pos(0, -P.PIVOT_Y, 0) * part


def _band(points, t0, t1, r):
    """Face between two offsets (inward) of the arm's top line, its bend rounded."""
    (a, b, c) = (bd.Vector(*p) for p in points)
    d1, d2 = (b - a).normalized(), (c - b).normalized()
    n1, n2 = bd.Vector(d1.Y, -d1.X), bd.Vector(d2.Y, -d2.X)
    mid = (n1 + n2) / (1 + n1.dot(n2))
    out = [a + n1 * t0, b + mid * t0, c + n2 * t0, c + n2 * t1, b + mid * t1, a + n1 * t1]
    face = bd.make_face(bd.Polyline(*[(v.X, v.Y) for v in out], close=True))
    for q, rad in ((out[1], r + P.ARM_T - t0), (out[4], r + P.ARM_T - t1)):
        near = min(face.vertices(), key=lambda w: (w.X - q.X) ** 2 + (w.Y - q.Y) ** 2)
        face = bd.fillet(near, rad)
    return face


def arm_screws():
    """(head point, direction) of the three screws, in the arm's own straight frame."""
    (y0, z0), (y1, z1) = P.ARM_TOP[:2]
    k = (z1 - z0) / (y1 - y0)
    n = math.hypot(1, k)
    c, s = math.cos(math.radians(P.ARM_YAW)), math.sin(math.radians(P.ARM_YAW))
    out = []
    for y in P.ARM_SCREWS:
        r = y - P.PIVOT_Y
        d = (k / n * s, k / n * c, -1 / n)
        out.append(((P.ARM_X + r * s, P.PIVOT_Y + r * c, z0 + (y - y0) * k), d))
    return out


def arm():
    p = _yaw(side_profile(_band(P.ARM_TOP, 0, P.ARM_T, P.ARM_BEND_R), -P.ARM_W / 2, P.ARM_W / 2))
    for at, d in arm_screws():
        p -= rod_along(P.M2_CLEAR / 2, bd.Vector(*at) - bd.Vector(*d), d, P.ARM_T + 2)
    return one(p)


def sleeve():
    """Black sleeve shrunk on the outer part of the finger."""
    b, c = (bd.Vector(*q) for q in P.ARM_TOP[1:])
    d = (c - b).normalized()
    n = bd.Vector(d.Y, -d.X)
    s0, s1 = P.SLEEVE
    t = P.SLEEVE_T

    def quad(g):
        pts = [b + d * s0 - n * g, b + d * s1 - n * g, b + d * s1 + n * (P.ARM_T + g), b + d * s0 + n * (P.ARM_T + g)]
        return [(v.X, v.Y) for v in pts]

    h = P.ARM_W / 2
    return one(_yaw(side_profile(quad(t), -h - t, h + t) - side_profile(quad(0), -h, h)))


def _across(y, z):
    """Gear frame on an axle along X: gear x points forward, gear y up."""
    return bd.Plane((0, y, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location


def arm_gear():
    """Sector gear on the pivot with the tongue the arm is screwed to."""
    w = 2 * P.GEAR_X
    lay = _across(P.PIVOT_Y, P.PIVOT_Z)
    g = lay * bd.Rot(0, 0, P.MESH_DEG) * gears.spur(P.MODULE, P.GEAR_N, w, backlash=P.BACKLASH)
    a0, a1 = P.GEAR_SPAN
    pts = [(0, 0)] + [(P.FAR * math.cos(math.radians(a0 + (a1 - a0) * i / 8)), P.FAR * math.sin(math.radians(a0 + (a1 - a0) * i / 8))) for i in range(9)]
    keep = bd.extrude(bd.make_face(bd.Polyline(*pts, close=True)), P.FAR, both=True)
    p = g & (lay * keep)
    p += rod_x(P.GEAR_HUB_R, -P.GEAR_X, P.GEAR_X, P.PIVOT_Y, P.PIVOT_Z)
    (y0, z0), (y1, z1) = P.ARM_TOP[:2]
    k = (z1 - z0) / (y1 - y0)
    n = math.hypot(1, k)
    drop = lambda y, t: (y + t * k / n, z0 + (y - y0) * k - t / n)
    t0, t1 = P.ARM_T, P.ARM_T + P.TONGUE_T
    seat = y0 - P.FIT
    top = drop(seat, t0)
    tongue = side_profile([(P.PIVOT_Y, top[1]), top, drop(P.TONGUE_END, t0), drop(P.TONGUE_END, t1), drop(P.ARM_SCREWS[0], t1), (P.PIVOT_Y, P.PIVOT_Z - P.GEAR_HUB_R + P.FIT)], -P.GEAR_X, P.GEAR_X)
    p -= _yaw(side_profile([drop(seat, t0), drop(P.TONGUE_END, t0), drop(P.TONGUE_END, -P.FAR), drop(seat, -P.FAR)], -P.FAR, P.FAR))
    p += tongue
    p = soften(p, P.POST_R, lambda e: (e @ 0.5).Y > P.PIVOT_Y - P.PIN_R)
    p -= rod_x(P.PIN_R + P.PIN_RUN, -P.FAR, P.FAR, P.PIVOT_Y, P.PIVOT_Z)
    for at, d in arm_screws():
        p -= _pilot(at, d, P.ARM_SCREW_L, P.ARM_T)
    return one(p)


def pinion():
    """Nine-tooth pinion: D bore for the motor shaft from the left, round bore for the bearing pin from the right."""
    x = P.PINION_X
    lay = _across(P.BARREL_Y, P.LIFT_Z)
    g = lay * bd.Rot(0, 0, P.MESH_DEG + 180) * gears.spur(P.MODULE, P.PINION_N, 2 * x, backlash=P.BACKLASH, gap=True)
    r, tip = P.SHAFT_R + P.BORE_FIT, P.LIFT_FACE_X + 9.0 + P.GAP
    bore = rod_x(r, -P.FAR, tip, P.BARREL_Y, P.LIFT_Z)
    flat = P.LIFT_Z + P.FLAT_Z + P.BORE_FIT
    bore &= span(-P.FAR, tip, 0, P.FAR, 0, flat)
    return one(g - bore - rod_x(P.PIN_R + P.PIN_RUN, tip + 1, P.FAR, P.BARREL_Y, P.LIFT_Z))


def pivot_pin():
    return one(rod_x(P.PIN_R, -P.TOWER_X1, P.TOWER_X1, P.PIVOT_Y, P.PIVOT_Z))


def bearing_pin():
    return one(rod_x(P.PIN_R, P.LIFT_FACE_X + 9.0 + P.GAP + 1.5, P.TOWER_X1 + P.WALL, P.BARREL_Y, P.LIFT_Z))


# ================================================================================================= wheels
def hub():
    """Dish hub, axle frame: rim, web with round windows on the outer face, boss with a D bore."""
    h = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -h, h) - rod_x(P.HUB_R - P.RIM_T, -h - 1, h - P.WEB_T) + rod_x(P.BOSS_R, -h, h)
    r = P.SHAFT_R + P.BORE_FIT
    bore = rod_x(r, -h - 1, h + 1) & span(-h - 1, h + 1, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    ring = (P.BOSS_R + P.HUB_R - P.RIM_T) / 2
    for i in range(P.HUB_WINDOWS):
        a = 2 * math.pi * i / P.HUB_WINDOWS
        body -= rod_x(P.WINDOW_R, 0, h + 1, ring * math.cos(a), ring * math.sin(a))
    return one(body - bore)


def tyre():
    """Rubber tyre with fine cross ribs."""
    r1, h = P.WHEEL_D / 2, P.WHEEL_W / 2
    width = math.pi * r1 / P.RIB_N
    ring = bd.Circle(r1 - P.RIB_H)
    tooth = bd.Pos(r1 - P.RIB_H, 0) * bd.Rectangle(2 * P.RIB_H, width)
    sk = (ring + bd.PolarLocations(0, P.RIB_N) * tooth) & bd.Circle(r1)
    return one(bd.Pos(-h, 0, 0) * bd.extrude(bd.Plane.YZ * (sk - bd.Circle(P.HUB_R)), 2 * h, dir=(1, 0, 0)))


PARTS = {
    "floor": floor, "side_r": side, "side_l": left(side), "green_r": green, "green_l": left(green), "front_r": front, "front_l": left(front),
    "lid_r": lid_r, "lid_l": lid_l, "rear": rear, "post_corner_r": post_corner, "post_corner_l": post_corner_l, "post_mid_r": post_mid,
    "post_mid_l": post_mid_l, "block_r": block, "block_l": left(block), "frame": frame, "wedge": wedge, "arm": arm, "sleeve": sleeve,
    "arm_gear": arm_gear, "pinion": pinion, "pivot_pin": pivot_pin, "bearing_pin": bearing_pin, "hub_r": hub, "hub_l": left(hub), "tyre": tyre,
}
