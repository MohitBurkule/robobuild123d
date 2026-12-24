"""Printed, cut and bent parts of PLA-ST, each built in the robot frame (assembled position). Sizes live in params.py."""
from functools import partial
from math import sqrt

from build123d import (Align, Axis, Box, Circle, Cylinder, Edge, Face, Plane, PolarLocations, Polygon, Polyline, Pos, Rectangle,
                       Rot, Side, Sketch, Spline, Vector, Wire, chamfer, extrude, fillet, make_face, make_hull, offset, revolve)

from robot.cad import rounding
from robot.cad.rounding import ease_many, near

from . import params as P

ease = partial(rounding.ease, upright=rounding.AXIS_R, passes=4, checks=(rounding.no_new_slivers,))     # neighbours change after each fillet: look again

MIN3 = (Align.MIN,) * 3
SIDES = (1, -1)


# ------------------------------------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN3)


def yz(points, x0, x1):
    """(y, z) outline extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    return Pos(x0, 0, 0) * extrude(Plane.YZ * Polygon(*points, align=None), x1 - x0, dir=(1, 0, 0))


def hull_yz(circles, x0, x1):
    """Convex outline round (y, z, r) circles, extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    sk = Sketch() + [Pos(y, z) * Rot(0, 0, 200) * Circle(r) for y, z, r in circles]      # seam away from the tangent points
    return Pos(x0, 0, 0) * extrude(Plane.YZ * make_hull(sk.edges()), x1 - x0, dir=(1, 0, 0))


def cyl_x(r, x0, x1, y, z):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))


def cyl_y(r, y0, y1, x, z):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def cyl_z(r, z0, z1, x, y):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))


def total(items):
    items = list(items)
    out = items[0]
    for i in items[1:]:
        out += i
    return out


def both(fn):
    """Union of fn(+1) and fn(-1): build one side, repeat on the other."""
    return total(fn(s) for s in SIDES)


# ------------------------------------------------------------------------------------------------ chassis
def _outer():
    """Front box, cross box and rear box as solid blocks, their inner corners rounded."""
    z, y0, y1 = P.FLOOR_Z0, *P.TOWER_Y
    plan = _rect(-P.BOX_X, P.BOX_X, P.REAR_Y, P.FRONT_Y) + _rect(-P.TOWER_X, P.TOWER_X, y0, y1)
    plan = _round(plan, [v for v in plan.vertices() if abs(abs(v.X) - P.BOX_X) < P.SNUG and y0 - 1 < v.Y < y1 + 1])
    b = Pos(0, 0, z) * extrude(plan, P.BOX_TOP - z)
    return b + both(lambda s: box(s * P.BOX_X, s * P.TOWER_X, y0, y1, z, P.TOWER_TOP))


def _inner():
    """Room inside the three boxes: one open space around the screw posts, which stand on the floor. Every upright corner is round."""
    w = P.WALL
    c = _rect(w - P.BOX_X, P.BOX_X - w, P.REAR_Y + w, P.FRONT_Y - w)
    c += _rect(w - P.TOWER_X, P.TOWER_X - w, P.TOWER_Y[0] + w, P.TOWER_Y[1] - w)
    c -= total(_post_plan(x, y) for _, x, y, _ in lid_screws())

    def flush(v):
        """The corner of a rear post that continues in the edge of the step's roof stays square."""
        return abs(abs(v.X) - P.NOTCH_X) < P.SNUG and abs(v.Y - P.NOTCH_Y) < P.SNUG

    return Pos(0, 0, P.IN_Z) * extrude(_round(c, [v for v in c.vertices() if not flush(v)]), P.THRU)


def _round(plan, corners):
    """Rounds the corners of an outline one by one, each with the largest radius of the list that fits."""
    for v in sorted((v.X, v.Y) for v in corners):
        for r in (P.CORNER_R, *P.EASE):
            here = min(plan.vertices(), key=lambda q: (q.X - v[0]) ** 2 + (q.Y - v[1]) ** 2)  # noqa: B023
            try:
                new = fillet(here, r)
            except Exception:  # noqa: BLE001,S112 - the sides here are too short for this radius
                continue
            if new.is_valid:
                plan = new
                break
    return plan


def _post_plan(x, y):
    """Block round one insert, run into the nearest walls."""
    r, s = P.POST_R, 1 if x > 0 else -1
    front, back = P.TOWER_Y[1] if abs(x) > P.BOX_X else P.FRONT_Y, P.TOWER_Y[0] if abs(x) > P.BOX_X else P.REAR_Y
    side = P.TOWER_X if abs(x) > P.BOX_X else P.BOX_X
    y0, y1 = (y - r, front) if front - y < P.POST_NEAR else (back, y + r) if y - back < P.POST_NEAR else (y - r, y + r)
    if side - abs(x) > P.POST_NEAR:                                     # stands on the front wall only
        return _rect(x - r, x + r, y0, y1)
    return _rect(x - s * r, s * side, y0, y1)


def _rear_step(b):
    """The rear box steps down under the arm legs and gets a roof there; the corners step down behind their lid screws."""
    y0, x, z, w = P.REAR_Y, P.NOTCH_X, P.NOTCH_Z, P.WALL
    b -= box(-x, x, -P.THRU * 2, P.NOTCH_Y, z, P.THRU) + box(-P.THRU, P.THRU, -P.THRU * 2, P.POCKET_Y, z, P.THRU)
    b += box(-x - w, x + w, y0, P.NOTCH_Y, z - w, z) + box(-P.BOX_X, P.BOX_X, y0, P.POCKET_Y, z - w, z)
    b += both(lambda s: box(s * x, s * P.BOX_X, P.POCKET_Y, P.POCKET_Y + w, z - w, P.BOX_TOP))
    r = P.EASE[0]                                                       # round corner between that roof and the posts
    b += both(lambda s: box(s * (x - r), s * x, P.POCKET_Y, P.NOTCH_Y, z, z + r) - cyl_y(r, P.POCKET_Y - 1, P.NOTCH_Y + 1, s * (x - r), z + r))
    return b + both(lambda s: box(s * x, s * (x + w), P.POCKET_Y, P.REAR_LID_SCREWS[-1][1], z - w, P.BOX_TOP))


def _pivot_lug():
    y, z = P.PIVOT
    r, x = P.LUG_R, P.LUG_X
    lug = cyl_x(r, -x, x, y, z) + box(-x, x, y - r, y + r, P.FLOOR_Z0, z)
    core = box(P.RIB * 1.5 - x, x - P.RIB * 1.5, y - r + P.RIB, y + r + 1, P.IN_Z, P.NOTCH_Z - P.RIB * 3)
    return lug - core


def _motor_seat(ay):
    """Per motor: a cradle outside the box under the gearbox with a face plate, a rib under the can and an end stop."""
    h, z = P.MOTOR_HY + P.SNUG, P.MOTOR_Z0
    top = P.AXLE_Z - 2 * P.RIB
    tail, can = P.MOTOR_CX - P.MOTOR_TAIL - P.SNUG, P.MOTOR_CX - P.MOTOR_CAN - P.SNUG

    def one(s):
        out = box(s * (P.BOX_X - 1), s * (P.FACE_X + P.SNUG + P.RIB), ay - h - P.RIB, ay + h + P.RIB, P.FLOOR_Z0, top)
        out -= box(s * (P.BOX_X - P.WALL), s * (P.FACE_X - P.RIB * 2), ay - h + 1, ay + h - 1, P.IN_Z, z - P.RIB)
        rib = box(s * (tail + 2 * P.RIB), s * (tail + P.RIB * 3), ay - P.MOTOR_HZ + 4, ay + h + P.RIB, P.IN_Z, z)
        rib += box(s * (can - P.RIB), s * can, ay, ay + P.TAB_GAP, P.IN_Z, P.AXLE_Z)             # stops the can between its two solder tabs
        return out + rib
    return both(one)


def _motor_room(ay):
    h, z = P.MOTOR_HY + P.SNUG, P.MOTOR_Z0
    return both(lambda s: box(s * P.TOWER_IN / 2, s * (P.FACE_X + P.SNUG), ay - h, ay + h, z, P.THRU))


def lid_screws():
    """Every lid screw as (lid part, x, y, top of the printed post)."""
    out = [("lid_front", x, y, P.BOX_TOP) for x, y in P.FRONT_LID_SCREWS]
    out += [("lid_rear", x, y, P.BOX_TOP) for x, y in P.REAR_LID_SCREWS]
    out += [("lid_tower_r", *P.TOWER_INNER_SCREW, P.TOWER_TOP)]
    return out + [(f"lid_tower_{n}", s * P.TOWER_SCREW_X, y, P.TOWER_TOP) for n, s in (("r", 1), ("l", -1)) for y in P.TOWER_SCREW_Y]


def _servo_seat():
    """Ribs round the servo box, which stands on its short end; the clear tower lid clamps it from above."""
    g, z0 = P.SNUG, P.SERVO_Z0 - P.SNUG
    y0, y1 = P.SERVO_AT[1] - P.SERVO_W / 2 - g, P.SERVO_AT[1] + P.SERVO_W / 2 + g
    x0, x1, wall = P.SERVO_X0 - g, P.SERVO_FACE + g, P.TOWER_X - P.WALL / 2
    w0, w1 = P.TOWER_Y[0] + P.WALL / 2, P.TOWER_Y[1] - P.WALL / 2
    tall = P.SERVO_AT[2] + P.SERVO_RIB_UP
    s = total(box(x, x + P.RIB, w0, w1, P.IN_Z, z0) for x in (x0 + P.RIB, P.SERVO_AT[0] + P.SERVO_RIB_UP))           # feet
    s += total(box(x, x + P.RIB, y1, w1, P.IN_Z, tall) for x in (x0 + P.RIB, -P.TOWER_IN - P.RIB))   # front cheeks
    s += total(box(x, x + P.RIB, w0, y0, P.IN_Z, tall) for x in (x0 + P.RIB, -P.TOWER_IN - P.RIB))
    s += box(-wall, x0, P.SERVO_AT[1] - P.RIB, P.SERVO_AT[1], P.IN_Z, tall)                                         # behind the servo
    return s + box(x1, x1 + P.RIB, y0, y1, P.IN_Z, P.SERVO_OUT[1] - P.HUB_R - 1)


def _battery_stop():
    x, y, _ = P.BATTERY_AT
    hx, hy, t = P.BATTERY[0] / 2 + P.FIT / 2, P.BATTERY[2] / 2 + P.FIT / 2, P.RIB
    top, w0, w1 = P.BATTERY_AT[2] + 2, P.TOWER_Y[0] + P.WALL / 2, P.TOWER_Y[1] - P.WALL / 2
    ends = box(x - hx, x - hx - t, y - hy - t, y + hy + t, P.IN_Z, top)              # the outer end stops at the screw posts
    ends -= box(-P.THRU, P.THRU, y - 2, y + 2, P.IN_Z, P.THRU)
    sides = [box(x + s * 8, x + s * (8 + t), *span, P.IN_Z, top) for s in SIDES for span in ((w0, y - hy), (y + hy, w1))]
    return ends + total(sides)


def _esc_seat():
    """Two pads under the board and fences round it; the front motors keep it down."""
    x, y, z = P.ESC_AT
    hx, hy, g = P.ESC[0] / 2 + P.FIT / 2, P.ESC[1] / 2 + P.FIT / 2, P.RIB
    z0 = z - P.ESC[2] / 2 - P.SNUG
    tab, grip, top = P.ESC_TAB, P.ESC_GRIP, z + P.ESC[2] / 2 - P.SNUG
    pads = both(lambda s: box(x + s * (hx - grip), x + s * (hx + g), y - tab, y + tab, P.IN_Z, z0))
    ends = both(lambda s: box(x + s * hx, x + s * (hx + g), y - tab, y + tab, P.IN_Z, top))
    rear = box(x - grip, x + grip, y - hy - g, y - hy, P.IN_Z, top) + box(x - grip, x + grip, y - hy - g, y - hy + grip, P.IN_Z, z0)
    front = both(lambda s: box(x + s * P.ESC_FRONT_X, x + s * (P.ESC_FRONT_X + g), y + hy, P.AXLE_F + P.MOTOR_HY, P.IN_Z, top))
    return pads + ends + rear + front


def _switch_seat(b):
    x, z, y = P.SWITCH_X, P.SWITCH_Z, P.REAR_Y
    hx, hz = P.SWITCH_HOLE
    r = P.POST_R
    b += both(lambda s: box(x + s * P.SWITCH_EAR - r + .4, min(x + s * P.SWITCH_EAR + r - .4, P.BOX_X), y, y + P.SWITCH_BLOCK, P.IN_Z, P.NOTCH_Z - P.WALL / 2))      # up into the roof
    b += box(P.LUG_X - 1, x - P.SWITCH_EAR, y, y + P.SWITCH_BLOCK, P.IN_Z, P.NOTCH_Z - P.WALL / 2)      # no slit beside the pivot lug
    hole = box(x - hx, x + hx, y - 1, y + P.SWITCH_BLOCK + 1, z - hz, z + hz)
    b -= fillet(hole.edges().filter_by(Axis.Y), P.EASE[0])
    return b - both(lambda s: cyl_y(P.M2_TAP_R, y - 1, y + P.SWITCH_BLOCK - 1, x + s * P.SWITCH_EAR, z))


def body():
    b = _outer() - _inner()
    b = _rear_step(b) + _pivot_lug()
    b += _motor_seat(P.AXLE_F) + _motor_seat(P.AXLE_R)
    b += _servo_seat() + _battery_stop() + _esc_seat()
    b -= _motor_room(P.AXLE_F) + _motor_room(P.AXLE_R)
    b = _switch_seat(b)
    b -= cyl_x(P.M3_CLEAR_R, -P.THRU, P.THRU, *P.PIVOT)
    b -= total(cyl_z(P.INSERT_R, top - P.POST_H + 1, P.THRU, x, y) for _, x, y, top in lid_screws())
    b -= total(cyl_z(P.CORE_R, -1, top - P.POST_H - P.WALL, x, y) for _, x, y, top in lid_screws() if abs(x) < P.TOWER_SCREW_X)   # hollow from below
    b -= both(lambda s: total(cyl_x(P.M2_TAP_R, s * (P.TOWER_X - P.SKIRT_BOSS - 1), s * P.THRU, y, z) for y, z in P.SKIRT_SCREWS))
    return ease_many(b, P.EASE, near(_loads(), P.EASE_REACH), checks=(rounding.no_new_slivers,))


def _loads():
    spots = [(x, y, top - P.POST_H / 2) for _, x, y, top in lid_screws()]
    spots += [(s * (P.TOWER_X - P.SKIRT_BOSS / 2), y, z) for s in SIDES for y, z in P.SKIRT_SCREWS]
    spots += [(P.SWITCH_X + s * P.SWITCH_EAR, P.REAR_Y + d, P.SWITCH_Z) for s in SIDES for d in (P.WALL, P.SWITCH_BLOCK)]
    return spots + [(0, P.PIVOT[0] + d, P.NOTCH_Z) for d in (-P.LUG_R, P.LUG_R)]


# ------------------------------------------------------------------------------------------------ clear lids, skirts
def _sheet(outline, z, holes):
    s = extrude(outline, P.LID_T)
    return Pos(0, 0, z) * s - total(cyl_z(P.M2_CLEAR_R, z - 1, z + P.LID_T + 1, x, y) for x, y in holes)


def _rect(x0, x1, y0, y1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2) * Rectangle(abs(x1 - x0), abs(y1 - y0))


def _holes(lid):
    return [(x, y) for n, x, y, _ in lid_screws() if n == lid]


def lid_front():
    return _sheet(_rect(-P.BOX_X, P.BOX_X, P.TOWER_Y[1] + P.FIT, P.FRONT_Y), P.BOX_TOP, _holes("lid_front"))


def lid_rear():
    """Slot at the front for the link, step at the rear round the arm legs."""
    y1 = P.TOWER_Y[0] - P.FIT
    s = _rect(-P.BOX_X, P.BOX_X, P.POCKET_Y, y1)
    step = _rect(-P.NOTCH_X - P.FIT, P.NOTCH_X + P.FIT, -2 * P.THRU, P.NOTCH_Y + P.WALL)
    slot = _rect(P.LINK_X[0] - 1.5, P.LINK_X[1] + 1.5, P.AXLE_R + P.MOTOR_HY, 0)
    s = s - fillet(step.vertices(), 1) - fillet(slot.vertices(), 1)
    return _sheet(s, P.BOX_TOP, _holes("lid_rear"))


def lid_tower_r():
    return _sheet(_rect(P.RIGHT_LID_X0, P.TOWER_X, *P.TOWER_Y), P.TOWER_TOP, _holes("lid_tower_r"))


def lid_tower_l():
    return _sheet(_rect(-P.TOWER_X, -P.TOWER_IN + P.WALL, *P.TOWER_Y), P.TOWER_TOP, _holes("lid_tower_l"))


def skirt(s):
    """Clear sheet on the tower side, bent outwards below SKIRT_BEND."""
    t, x = P.SKIRT_T, P.TOWER_X
    line = Polyline((x + t / 2, P.SKIRT_TOP), (x + t / 2, P.SKIRT_BEND), (x + t / 2 + P.SKIRT_OUT, P.SKIRT_LOW))
    bent = fillet(line.vertices().sort_by(Axis.Y)[1], 2 * t)
    prof = _ribbon(bent, t)
    y0, y1 = P.SKIRT_Y
    p = extrude(Plane.XZ * prof, y1 - y0)
    p = Pos(0, y1 - p.bounding_box().max.Y, 0) * p
    c = P.SKIRT_CUT
    for y, d in ((y0, 1), (y1, -1)):
        p -= yz([(y - d, P.SKIRT_TOP + 1), (y + d * 2 * c, P.SKIRT_TOP + 1), (y - d, P.SKIRT_TOP - c)], 0, P.THRU)
    p -= total(cyl_x(P.M2_CLEAR_R, 0, P.THRU, y, z) for y, z in P.SKIRT_SCREWS)
    return p if s > 0 else p.mirror(Plane.YZ)


def _ribbon(wire, t):
    """Face of constant width t along an open wire."""
    a = [wire.offset_2d(d, side=side, closed=False) for d, side in ((t / 2, Side.LEFT), (t / 2, Side.RIGHT))]
    p, q = (w.edges().sort_by(Axis.Y) for w in a)
    ends = [Edge.make_line(min(p[0].vertices(), key=lambda v: v.Y).center(), min(q[0].vertices(), key=lambda v: v.Y).center()),
            Edge.make_line(max(p[-1].vertices(), key=lambda v: v.Y).center(), max(q[-1].vertices(), key=lambda v: v.Y).center())]
    return Sketch() + Face(Wire(list(p) + list(q) + ends))


# ------------------------------------------------------------------------------------------------ wedge
def _facets():
    """Front planes of the three facets as (point, outward normal): centre, right, left."""
    a = Vector(P.FOLD_X, 0, P.WEDGE_GAP)
    b = Vector(*P.slope(P.WEDGE_LEN, 0, P.FOLD_X))
    o = Vector(P.OUT_FLOOR[0], P.OUT_FLOOR[1], P.WEDGE_GAP)
    n0 = Vector(1, 0, 0).cross(b - a).normalized()
    n1 = (o - a).cross(b - a).normalized()
    fix = lambda n: n if n.Z > 0 else n * -1  # noqa: E731
    n0, n1 = fix(n0), fix(n1)
    return [(a, n0), (a, n1), (Vector(-a.X, a.Y, a.Z), Vector(-n1.X, n1.Y, n1.Z))]


_HALF = Box(P.THRU * 6, P.THRU * 6, P.THRU * 4, align=(Align.CENTER, Align.CENTER, Align.MIN))       # everything above a plane


def _behind(depth, r):
    """Solid behind the three facets, moved back by `depth`, with the two folds rounded."""
    t = P.THRU
    out = box(-t, t, -t, t, -t, t)
    for p, n in _facets():
        out -= Plane(origin=p - n * depth, z_dir=n) * _HALF
    folds = [e for e in out.edges() if abs(abs(e.position_at(.5).X) - P.FOLD_X) < P.WALL * 2 and abs(e.tangent_at(.5).Z) > .5
             and e.position_at(.5).Y > P.REAR_Y / 2]
    return fillet(folds, r)


def wedge():
    w = _behind(0, P.BEND_R + P.WEDGE_T) - _behind(P.WEDGE_T, P.BEND_R)
    w &= box(-P.THRU, P.THRU, -P.THRU, P.THRU, P.WEDGE_GAP, P.THRU)
    (bx, by), f, e = P.OUT_FLOOR, P.FOLD_X, P.WEDGE_LAND
    far = 2 * P.REAR_Y
    w &= extrude(Polygon((-bx, by - e), (-f, -e), (f, -e), (bx, by - e), (bx, far), (-bx, far), align=None), P.THRU, dir=(0, 0, 1))
    w = _trim(w)
    holes = [(x, d, P.M2_CLEAR_R) for x, d in P.WEDGE_SCREWS] + [(x, d, P.WEDGE_HOLE_R) for x, d in P.WEDGE_HOLES]
    return w - total(_slope_cyl(x, d, r, -P.THRU / 8, P.THRU / 8) for x, d, r in holes)


def _trim(w):
    """Cuts the top edges and the outer ends square to the sheet."""
    centre, right, left = _facets()
    top = Vector(*P.slope(P.WEDGE_LEN, 0, P.FOLD_X))
    out_top = _on_facet(right, *P.OUT_TOP)
    out_low = Vector(P.OUT_FLOOR[0], P.OUT_FLOOR[1], P.WEDGE_GAP)
    big = P.THRU * 4

    def half(p, along, n, away):
        """Everything on the `away` side of the plane through p that holds `along` and the facet normal n."""
        m = along.cross(n).normalized()
        m = m if m.dot(away) > 0 else m * -1
        return Plane(origin=p, z_dir=m, x_dir=n) * Pos(0, 0, big / 2) * Box(big, big, big)

    up = Vector(0, -1, 1)
    # both top cuts hold the middle normal, so they meet in one line on the fold and leave no sliver
    w -= half(top, Vector(1, 0, 0), centre[1], up) & box(-P.FOLD_X, P.FOLD_X, -P.THRU, P.THRU, 0, P.THRU)
    for s, f in ((1, right), (-1, left)):
        m = lambda v: Vector(s * v.X, v.Y, v.Z)  # noqa: E731,B023
        w -= half(m(top), m(out_top - top), centre[1], up) & box(s * P.FOLD_X, s * P.THRU, -P.THRU, P.THRU, 0, P.THRU)
        w -= half(m(out_low), m(out_top - out_low), f[1], Vector(s, 0, 0))
    return w


def _on_facet(f, x, y):
    p, n = f
    return Vector(x, y, p.Z - (n.X * (x - p.X) + n.Y * (y - p.Y)) / n.Z)


def _slope_block(x0, x1, d0, d1, n0, n1):
    return yz([P.slope(d, n)[1:] for d, n in ((d0, n0), (d1, n0), (d1, n1), (d0, n1))], x0, x1)


def _slope_cyl(x, d, r, n0, n1):
    mid = [(u + v) / 2 for u, v in zip(P.slope(d, n0, x), P.slope(d, n1, x))]
    return Pos(*mid) * Rot(-P.WEDGE_DEG, 0, 0) * Cylinder(r, abs(n1 - n0))


def wedge_mount():
    """Plate behind the wedge; its two-legged tongue goes under the arm's cross-piece."""
    x, t = P.MOUNT_X, P.WEDGE_T
    under = P.CROSS_N - P.CROSS_T - P.SNUG
    m = _slope_block(-x, x, *P.MOUNT_D, -t - P.SNUG / 2, -t - P.MOUNT_T)
    m += _slope_block(-x, x, *P.TONGUE_D, under, under - P.TONGUE_T)
    m += _slope_block(-x, x, P.TONGUE_D[0], P.CROSS_D[0] - P.TONGUE_CLEAR, -t - P.RIB, under)       # step from the plate down to the tongue
    w0 = P.WINDOW_D[0]
    m -= _slope_block(-P.WINDOW_X, P.WINDOW_X, w0, P.TONGUE_D[1] + 1, 1, -P.THRU)
    m -= _slope_block(-P.WINDOW_X, P.WINDOW_X, P.MOUNT_D[0] + P.WINDOW_RIM, w0 - P.WINDOW_RIM, -t - P.RIB, -P.THRU)
    m -= total(_slope_cyl(a, d, P.INSERT_R, 0, -P.WEDGE_LEN) for a, d in P.WEDGE_SCREWS)
    sx, sd = P.ARM_SCREW
    m -= both(lambda s: _slope_cyl(s * sx, sd, P.INSERT_R, 0, -P.WEDGE_LEN))
    spots = [P.slope(d, -t - P.MOUNT_T / 2, a) for a, d in P.WEDGE_SCREWS] + [P.slope(sd, under - P.TONGUE_T / 2, s * sx) for s in SIDES]
    return ease(m, P.EASE, near(spots, P.EASE_REACH))


# ------------------------------------------------------------------------------------------------ arm
def _rail(s):
    n0, n1 = P.CROSS_N, P.CROSS_N - P.CROSS_T
    d = P.TONGUE_D[1] + P.LEG_GAP
    front = [P.slope(P.CROSS_D[1], n0)[1:], P.slope(d, n0)[1:], P.slope(d, n1 - P.TONGUE_T)[1:]]
    py, pz = P.PIVOT
    side = [*reversed(front), *P.RAIL_TOP, (py - P.HEEL_R, pz), (py + P.HEEL_R, pz), *P.RAIL_BOTTOM]
    r = yz(side, s * P.RAIL_IN, s * P.RAIL_OUT) + cyl_x(P.HEEL_R, s * P.RAIL_IN, s * P.RAIL_OUT, py, pz)
    r += cyl_x(P.BOSS_R, s * P.RAIL_IN, s * P.BOSS_OUT, py, pz)
    return r - total(cyl_z(P.RAIL_HOLE_R, z - P.RAIL_HOLE_DEEP, z + 2, s * P.RAIL_MID, y) for y, z in P.RAIL_HOLES)


def arm():
    a = both(_rail) + _slope_block(-P.MOUNT_X, P.MOUNT_X, *P.CROSS_D, P.CROSS_N, P.CROSS_N - P.CROSS_T)
    low = Vector(*P.slope(P.CROSS_D[0], P.CROSS_N - P.CROSS_T, 0))
    a = chamfer(min(a.edges(), key=lambda e: e.distance_to(low)), P.CROSS_BREAK)
    a -= cyl_x(P.M3_CLEAR_R, 0, P.THRU, *P.PIVOT) + cyl_x(P.M3_TAP_R, -P.THRU, 0, *P.PIVOT)      # threads into the left boss
    a -= cyl_x(P.M2_CLEAR_R, -P.THRU, P.THRU, *P.ARM_PIN)
    sx, sd = P.ARM_SCREW
    a -= both(lambda s: _slope_cyl(s * sx, sd, P.M2_CLEAR_R, 1, -P.THRU / 8))
    spots = [(s * x, *P.PIVOT) for s in SIDES for x in (P.RAIL_IN, P.RAIL_OUT)] + [P.slope(sd, P.CROSS_N, s * sx) for s in SIDES]
    return ease(a, P.EASE, near(spots, P.EASE_REACH))


def link():
    b = hull_yz([(*P.ARM_PIN, P.BAR_R), (*P.HORN_PIN, P.BAR_R)], *P.LINK_X)
    b += cyl_x(P.EYE_R, -P.EYE_X, P.EYE_X, *P.ARM_PIN) + cyl_x(P.PIN_EYE_R, *P.LINK_X, *P.HORN_PIN)
    b -= cyl_x(P.M2_CLEAR_R, -P.THRU, P.THRU, *P.ARM_PIN) + cyl_x(P.PIN_R + P.FIT / 2, -P.THRU, P.THRU, *P.HORN_PIN)
    return ease(b, P.EASE, near([(P.LINK_X[0], *P.ARM_PIN)], P.EASE_REACH))


def horn():
    h = hull_yz([(*P.SERVO_OUT, P.HUB_R), (*P.HORN_PIN, P.PIN_EYE_R)], *P.HORN_X)
    h += cyl_x(P.HUB_R, P.HORN_HUB_X, P.HORN_X[1], *P.SERVO_OUT)
    return h - cyl_x(P.M2_TAP_R, -P.THRU, P.THRU, *P.HORN_PIN) - cyl_x(P.HORN_SCREW_R, -P.THRU, P.THRU, *P.SERVO_OUT)


def link_pin():
    """M2 screw used as the crank pin: threads into the horn, the link turns on its shank."""
    x = P.LINK_X[1] + P.SNUG
    return cyl_x(P.PIN_R, x - P.PIN_LEN, x, *P.HORN_PIN) + cyl_x(P.PIN_HEAD_R, x, x + P.PIN_HEAD, *P.HORN_PIN)


def saddle():
    """Open frame on the pack: two end plates with windows and two side rails, clamped by the clear lid."""
    x0, x1 = P.SADDLE_X
    y0, y1 = P.TOWER_Y[0] + P.WALL + P.SNUG * 2, P.TOWER_Y[1] - P.WALL - P.CORNER_R
    z0, t, r = P.IN_Z + P.BATTERY[1] + P.SNUG, P.SADDLE_T, P.SADDLE_RAIL
    z1 = P.TOWER_TOP - P.SNUG
    ends = box(x0, x1, y0, y1, z0, z1) - box(x0 + t, x1 - t, y0 - 1, y1 + 1, z0 - 1, z1 + 1)
    ends -= box(x0 - 1, x1 + 1, y0 + r, y1 - r, z0 + r, z1 - P.SADDLE_T)
    frame = ends + box(x0, x1, y0, y0 + t, z0 - P.SADDLE_SKIRT, z1) + box(x0, x1, y1 - t, y1, z0, z0 + r)      # closed at the back: the pack does not show there
    # a fork round the post of the inner lid screw keeps the frame from sliding along the pack
    x, y = P.TOWER_INNER_SCREW
    post = P.POST_R + P.SNUG
    frame += box(x - post - t, x + post + t, y - post - t, y1, z0, z0 + r)
    return frame - box(x - post, x + post, y - post, y1 + 1, z0 - 1, z1 + 1)


# ------------------------------------------------------------------------------------------------ mecanum wheels
def roller():
    """Barrel about local z: its skin lies on the wheel's rolling cylinder all along the slanted axis."""
    h, n = P.ROLLER_L / 2, 4
    pts = [(P.WHEEL_R - sqrt(P.ROLLER_D ** 2 + (h * i / n) ** 2 / 2), h * i / n) for i in range(-n, n + 1)]
    curve = Spline(*pts)
    face = make_face(curve + Polyline(pts[-1], (0, h), (0, -h), pts[0]))
    return revolve(Plane.XZ * face, Axis.Z)


def _wheel_rollers(hand):
    """Rollers round local z = the axle, middle plane at z = 0."""
    one = Pos(P.ROLLER_D, 0, 0) * Rot(hand * 45, 0, 0) * roller()
    lip, core = P.RING
    ring = extrude(Circle(core) - Circle(lip), P.RING_W / 2, both=True)
    return ring + total(Rot(0, 0, i * 360 / P.ROLLERS) * one for i in range(P.ROLLERS))


def _star():
    """Plate with one lobe per roller."""
    s = Circle(P.STAR_ROOT)
    for i in range(P.ROLLERS):
        lobe = make_hull((Pos(P.LOBE_R - P.LOBE_TIP, 0) * Rot(0, 0, 180) * Circle(P.LOBE_TIP)      # seam inwards
                          + Pos(P.STAR_ROOT - P.LOBE_FOOT_IN, 0) * Circle(P.LOBE_FOOT)).edges())
        s += Rot(0, 0, (i + .5) * 360 / P.ROLLERS) * lobe
    return s


def _place(s, ay, w):
    mid = (P.WHEEL_IN + P.WHEEL_OUT) / 2
    return Pos(s * mid, ay, P.AXLE_Z) * Rot(0, 90, 0) * (w if s > 0 else Rot(180, 0, 0) * w)


def wheel(s, ay, hand):
    """Eight rubber-sleeved rollers with their core ring; local z points outwards."""
    return _place(s, ay, _wheel_rollers(hand) - _hub_solid(P.SNUG))


def _hub_solid(grow=0.0):
    half = (P.WHEEL_OUT - P.WHEEL_IN) / 2
    star = extrude(_star() if not grow else offset(_star(), grow), P.STAR_T + grow)
    return Pos(0, 0, half - P.STAR_T - grow) * star + extrude(Circle(P.DRUM_R), half - P.STAR_T, both=True)


def hub(s, ay):
    half = (P.WHEEL_OUT - P.WHEEL_IN) / 2
    drum = extrude(Circle(P.DRUM_R) - Circle(P.DRUM_R - P.DRUM_T), P.RING_W / 2 + 1, both=True)
    h = Pos(0, 0, half - P.STAR_T) * extrude(_star(), P.STAR_T) + drum
    h += Pos(0, 0, P.RING_W / 2) * extrude(Circle(P.DRUM_R) - Circle(P.HUB_CORE_R), half - P.STAR_T - P.RING_W / 2)
    h += extrude(Circle(P.HUB_CORE_R), half - P.STAR_T, both=True) + Pos(0, 0, -half) * extrude(Circle(P.HUB_CORE_R), P.STAR_T)
    window = Pos(P.VENT_AT, 0, P.RING_W / 2 - 1) * extrude(Circle(P.VENT_R), P.THRU)
    h -= total(loc * window for loc in PolarLocations(0, P.VENTS))
    bore = Circle(P.BORE_R) - Pos(0, P.FLAT + P.BORE_R) * Rectangle(P.THRU, 2 * P.BORE_R)
    return _place(s, ay, h - Pos(0, 0, -half) * extrude(bore, P.BORE_LEN))


PARTS = {f.__name__: f for f in (body, lid_front, lid_rear, lid_tower_r, lid_tower_l, wedge, wedge_mount, arm, link, horn, link_pin, saddle)}
PARTS |= {"skirt_r": lambda: skirt(1), "skirt_l": lambda: skirt(-1)}
WHEELS = {f"{a}{b}": (s, y, h * s) for a, y, h in (("f", P.AXLE_F, 1), ("r", P.AXLE_R, -1)) for b, s in (("r", 1), ("l", -1))}
PARTS |= {f"wheel_{k}": (lambda s=s, y=y, h=h: wheel(s, y, h)) for k, (s, y, h) in WHEELS.items()}
PARTS |= {f"hub_{k}": (lambda s=s, y=y: hub(s, y)) for k, (s, y, h) in WHEELS.items()}
