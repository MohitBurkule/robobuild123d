"""Printed, cut and bent parts of PLA-ST, each built in the robot frame (assembled position). Sizes live in params.py."""
from dataclasses import replace
from functools import partial
from math import sqrt

from build123d import (Align, Axis, Box, Circle, Cylinder, Edge, Face, Plane, PolarLocations, Polygon, Polyline, Pos, Rectangle,
                       Rot, Side, Sketch, Spline, Vector, Wire, chamfer, extrude, fillet, make_face, make_hull, offset, revolve)

from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Rails, Shell, Stop
from robot.cad.parts_lib import (
    extrude_z,
    hull_yz, rect as _rect, rod_x as cyl_x, rod_y as cyl_y, rod_z as cyl_z, side_profile as yz, total,
)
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


def both(fn):
    """Union of fn(+1) and fn(-1): build one side, repeat on the other."""
    return total(fn(s) for s in SIDES)


# ------------------------------------------------------------------------------------------------ chassis
def _plan(*seats):
    """Front box, cross box and rear box seen from above, with the seats of the motors at `seats`, which stand out of the boxes."""
    x, out, (y0, y1), r = P.BOX_X, P.SEAT_X, P.TOWER_Y, P.CORNER_R

    def seat(y):
        return [(x, y - P.SEAT_HY, 0), (out, y - P.SEAT_HY, 0), (out, y + P.SEAT_HY, 0), (x, y + P.SEAT_HY, 0)] if y in seats else []
    return Plan(((x, P.REAR_Y, 0), *seat(P.AXLE_R), (x, y0, r), (P.TOWER_X, y0, 0), (P.TOWER_X, y1, 0), (x, y1, r), *seat(P.AXLE_F), (x, P.FRONT_Y, 0)))


def lid_screws():
    """Every lid screw as (lid part, x, y, top of the printed post)."""
    out = [("lid_front", x, y, P.BOX_TOP) for x, y in P.FRONT_LID_SCREWS]
    out += [("lid_rear", x, y, P.BOX_TOP) for x, y in P.REAR_LID_SCREWS]
    out += [("lid_tower_r", *P.TOWER_INNER_SCREW, P.TOWER_TOP)]
    return out + [(f"lid_tower_{n}", s * P.TOWER_SCREW_X, y, P.TOWER_TOP) for n, s in (("r", 1), ("l", -1)) for y in P.TOWER_SCREW_Y]


def _motor_seat(name, y):
    """The gearbox bears on the floor of its seat and on a face plate, the can on a post between its solder tabs."""
    stop = Stop(-1, P.TAB_GAP / 2, P.RIB, P.MOTOR_HZ, P.SNUG, P.TAB_GAP / 2)
    return MotorSeat(name, P.MOT, P.MOTOR_CX, y, P.AXLE_Z, ((P.BOX_X - P.WALL / 2, P.FACE_X + P.SNUG),), cheek=P.RIB, gap=P.SNUG, slip=P.SNUG, stop=stop,
                     slot_gap=P.COLLAR_ROOM, grip=P.MOTOR_HZ - 2 * P.RIB, under=0.0)


def _to_wall(part):
    """How long a rib has to be to run from a part in a tower into the front wall."""
    return P.TOWER_Y[1] - P.WALL / 2 - part.hi[1]


def _servo_seat():
    """Ribs across the servo box, which stands on its short end; the clear tower lid clamps it from above."""
    b, g, w = P.SERVO_BOX, P.SNUG, P.RIB
    grip = P.SERVO_L / 2 + P.SERVO_RIB_UP
    behind = Stop(-1, w / 2, P.TOWER_X - P.WALL / 2 + b.lo[0], grip, g, -w / 2)
    front = Stop(1, P.SERVO_W / 2 + g, w, P.SERVO_OUT[1] - P.HUB_R - 1 - b.lo[2], g)
    return Cradle("servo", b, ((b.lo[0] - g + w, b.lo[0] - g + 2 * w), (-P.TOWER_IN - w, -P.TOWER_IN)), _to_wall(b) - g, grip, g, g, (behind, front))


def _battery_seat():
    """The pack stands on the floor between ribs to both tower walls and split end stops."""
    b, g, w = P.BATTERY_BOX, P.FIT / 2, P.RIB
    x, far = b.center[0], b.size[1] / 2 + g + w
    half, off = (far - P.BATTERY_GAP) / 2, (far + P.BATTERY_GAP) / 2
    ribs = tuple(tuple(sorted((x + s * P.BATTERY_RIB, x + s * (P.BATTERY_RIB + w)))) for s in SIDES)
    return Cradle("battery", b, ribs, _to_wall(b) - g, P.BATTERY_GRIP, g, stops=tuple(Stop(e, half, w, P.BATTERY_GRIP, g, s * off) for e in SIDES for s in SIDES))


def _esc_seat():
    """Fences at the board's ends and behind it."""
    b, g = P.ESC_BOX, P.FIT / 2
    share = P.ESC_TAB / (b.size[1] / 2 + g), P.ESC_GRIP / (b.size[0] / 2 + g)
    return Rails("esc", b, P.RIB, b.hi[2] - P.SNUG - P.IN_Z, g, share, skip=("+y",))


ESC_SEAT = _esc_seat()
CHASSIS = Chassis(
    Shell(_plan(P.AXLE_F, P.AXLE_R), P.WALL, P.FLOOR_Z0, P.IN_Z, P.TOWER_TOP, tuple(Post(x, y, P.POST_R, square=True) for _, x, y, _ in lid_screws()),
          corner_r=P.EASE[0], notch_r=P.EASE[1]),
    Lid(Plan.rect(P.TOWER_X, *P.TOWER_Y), P.TOWER_TOP, P.TOWER_TOP + P.LID_T),
    motors=(_motor_seat("front motor", P.AXLE_F), _motor_seat("rear motor", P.AXLE_R)),
    bays=(_servo_seat(), _battery_seat(), ESC_SEAT),
)


def _step(back=0.0):
    """What the rear box lacks under the arm legs and behind the rear lid screws, or `back` more all round."""
    far, z = P.THRU, P.NOTCH_Z - back
    legs = box(-P.NOTCH_X - back, P.NOTCH_X + back, -2 * far, P.NOTCH_Y, z, far)
    return legs + box(-far, far, -2 * far, P.POCKET_Y + back, z, far)


def _outside():
    """The low boxes with the seats of the motors, a step at the rear, and the two towers."""
    z = P.FLOOR_Z0
    low = extrude_z(CHASSIS.shell.plan.sketch(), z, P.SEAT_TOP) + extrude_z(_plan().sketch(), z, P.BOX_TOP)
    return low - _step() + both(lambda s: box(s * P.BOX_X, s * P.TOWER_X, *P.TOWER_Y, z, P.TOWER_TOP))


def _under_step():
    """Room that leaves a roof under the step."""
    far = 2 * P.THRU
    return box(-far, far, -far, far, 0, far) - _step(P.WALL)


def _step_corners():
    """The free corner of each rear screw post stays square, for it continues the edge of the roof, and is round towards that roof."""
    x, y, z, r = P.NOTCH_X, P.NOTCH_Y, P.NOTCH_Z, P.EASE[0]
    b = both(lambda s: box(s * x, s * (x + 2 * r), y - 2 * r, y, P.IN_Z, P.BOX_TOP))
    return b + both(lambda s: box(s * (x - r), s * (x + 1), P.POCKET_Y, y, z - 1, z + r) - cyl_y(r, P.POCKET_Y - 1, y + 1, s * (x - r), z + r))


def _pivot_lug():
    y, z = P.PIVOT
    r, x = P.LUG_R, P.LUG_X
    lug = cyl_x(r, -x, x, y, z) + box(-x, x, y - r, y + r, P.FLOOR_Z0, z)
    core = box(P.RIB * 1.5 - x, x - P.RIB * 1.5, y - r + P.RIB, y + r + 1, P.IN_Z, P.NOTCH_Z - P.RIB * 3)
    return lug - core


def _can_rib(ay):
    """Per motor: a rib under the can, beside the wires."""
    tabs = P.MOTOR_CX + P.MOT.back - P.SNUG
    far, near, reach = P.CAN_RIB
    return both(lambda s: box(s * (tabs + near * P.RIB), s * (tabs + far * P.RIB), ay - reach, ay + P.SEAT_HY, P.IN_Z, P.MOTOR_Z0))


def _esc_pads():
    """Pads under the board and fences in front of it; the front motors keep it down."""
    b, g, w = P.ESC_BOX, P.FIT / 2, P.RIB
    (x, y, _), hx, hy, z0 = b.center, b.size[0] / 2 + g, b.size[1] / 2 + g, b.lo[2] - P.SNUG
    tab, grip, front = P.ESC_TAB, P.ESC_GRIP, P.ESC_FRONT_X
    pads = both(lambda s: box(x + s * (hx - grip), x + s * (hx + w), y - tab, y + tab, P.IN_Z, z0))
    pads += box(x - grip, x + grip, y - hy - w, y - hy + grip, P.IN_Z, z0)
    return pads + both(lambda s: box(x + s * front, x + s * (front + w), y + hy, P.AXLE_F + P.MOTOR_HY, P.IN_Z, b.hi[2] - P.SNUG))


def _switch_block():
    """Block behind the rear wall that takes the switch's screws, up into the roof, without a slit beside the pivot lug."""
    x, y0, y1 = P.SWITCH_X, P.REAR_Y, P.REAR_Y + P.SWITCH_BLOCK
    r, z0, z1 = P.POST_R - 2 * P.FIT, P.IN_Z, P.NOTCH_Z - P.WALL / 2
    b = both(lambda s: box(x + s * P.SWITCH_EAR - r, min(x + s * P.SWITCH_EAR + r, P.BOX_X), y0, y1, z0, z1))
    return b + box(P.LUG_X - 1, x - P.SWITCH_EAR, y0, y1, z0, z1)


def _switch_cuts():
    x, z, y0, y1 = P.SWITCH_X, P.SWITCH_Z, P.REAR_Y - 1, P.REAR_Y + P.SWITCH_BLOCK
    hx, hz = P.SWITCH_HOLE
    hole = box(x - hx, x + hx, y0, y1 + 1, z - hz, z + hz)
    return fillet(hole.edges().filter_by(Axis.Y), P.EASE[0]) + both(lambda s: cyl_y(P.M2_TAP_R, y0, y1 - 1, x + s * P.SWITCH_EAR, z))


def body():
    adds = [_pivot_lug(), _step_corners(), *(_can_rib(y) for y in (P.AXLE_F, P.AXLE_R)), _esc_pads(), _switch_block()]
    cuts = [_switch_cuts(), cyl_x(P.M3_CLEAR_R, -P.THRU, P.THRU, *P.PIVOT)]
    cuts += [cyl_z(P.INSERT_R, top - P.POST_H + 1, P.THRU, x, y) for _, x, y, top in lid_screws()]
    cuts += [cyl_z(P.CORE_R, -1, top - P.POST_H - P.WALL, x, y) for _, x, y, top in lid_screws() if abs(x) < P.TOWER_SCREW_X]     # hollow from below
    cuts += [cyl_x(P.M2_TAP_R, s * (P.TOWER_X - P.SKIRT_BOSS - 1), s * P.THRU, y, z) for s in SIDES for y, z in P.SKIRT_SCREWS]
    b = CHASSIS.tub(adds, cuts, block=_outside(), room=_under_step())
    return ease_many(b, P.EASE * 2, near(_loads(), P.EASE_REACH), checks=(rounding.no_new_slivers,))


def _loads():
    spots = [(x, y, top - P.POST_H / 2) for _, x, y, top in lid_screws()]
    spots += [(s * (P.TOWER_X - d), y, z) for s in SIDES for y, z in P.SKIRT_SCREWS for d in (P.SKIRT_BOSS / 2, 2 * P.SKIRT_BOSS)]     # both ends
    spots += [(P.SWITCH_X + s * P.SWITCH_EAR, P.REAR_Y + d, P.SWITCH_Z) for s in SIDES for d in (P.WALL, P.SWITCH_BLOCK)]
    return spots + [(0, P.PIVOT[0] + d, P.NOTCH_Z) for d in (-P.LUG_R, P.LUG_R)]


# ------------------------------------------------------------------------------------------------ clear lids, skirts
def _holes(lid, z):
    return [cyl_z(P.M2_CLEAR_R, z - 1, z + P.LID_T + 1, x, y) for n, x, y, _ in lid_screws() if n == lid]


def _box_lid(y0, y1):
    """The chassis with a lid on one of the low boxes, which clamps the motors under it."""
    return replace(CHASSIS, lid_plate=Lid(Plan.rect(P.BOX_X, y0, y1), P.BOX_TOP, P.BOX_TOP + P.LID_T), bays=(ESC_SEAT,))


def lid_front():
    """Runs on between the towers up to the link, so the board under it is covered from behind too."""
    y, z = P.TOWER_Y[1] + P.FIT, P.BOX_TOP
    x0, x1 = P.WALL - P.TOWER_IN, P.RIGHT_LID_X0
    tongue = box(x0, x1, P.HORN_PIN[0] + P.EYE_R + P.LID_LINK_GAP, y + P.WALL, z, z + P.LID_T)

    def rounded(lid):
        return fillet(lid.edges().filter_by(Axis.Z).filter_by(lambda e: abs(e.center().Y - y) < P.SNUG and abs(e.center().X) < P.BOX_X - P.SNUG), P.EASE[0])
    return _box_lid(y, P.FRONT_Y).lid([tongue], _holes("lid_front", z), rounded)


def lid_rear():
    """Slot at the front for the link, step at the rear round the arm legs."""
    step = _rect(-P.NOTCH_X - P.FIT, P.NOTCH_X + P.FIT, -2 * P.THRU, P.NOTCH_Y + P.WALL)
    slot = _rect(P.LINK_X[0] - P.SLOT_GAP, P.LINK_X[1] + P.SLOT_GAP, P.AXLE_R + P.MOTOR_HY, 0)
    cuts = [extrude_z(fillet(s.vertices(), 1), 0, P.THRU) for s in (step, slot)]
    return _box_lid(P.POCKET_Y, P.TOWER_Y[0] - P.FIT).lid(cuts=[*cuts, *_holes("lid_rear", P.BOX_TOP)])


def _tower_lid(name, x0, x1):
    """The part of the plate over both towers from x0 to x1."""
    rest = [box(a, b, -2 * P.THRU, 0, 0, P.THRU) for a, b in ((-P.THRU, x0), (x1, P.THRU))]
    return CHASSIS.lid(cuts=[*rest, *_holes(name, P.TOWER_TOP)])


def lid_tower_r():
    return _tower_lid("lid_tower_r", P.RIGHT_LID_X0, P.TOWER_X)


def lid_tower_l():
    return _tower_lid("lid_tower_l", -P.TOWER_X, P.WALL - P.TOWER_IN)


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
