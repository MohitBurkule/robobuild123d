"""Made parts of The Undertaker. `build(part=...)` returns one solid in world coordinates (blade, shaft: own axis frame);
every size comes from params.py.

The black shell and the base plate that closes it come from robot.cad.chassis. The shell is open below, so it is described the way
it is printed, deck down: that frame is the robot turned half round about Y (`turned`). There the deck is the floor, the base plate
the lid, and the gearmotors, the pack and the weapon ESC go in from above."""
import math
from dataclasses import replace
from functools import partial

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Rails, Shell
from robot.cad.parts_lib import both, extrude_z as plate, polar, rect, span as box
from robot.cad.rounding import at_mid, soften

from . import params as P

MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
BIG = 200.0
EPS = 0.01
OVER = 1.0          # cutters run this far past the face they open


# ---------------------------------------------------------------- helpers
def cyl(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, z0) * bd.Cylinder(r, z1 - z0, align=MIN)


def cylx(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos(x0, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0, align=MIN)


def disc(r, x=0.0, y=0.0):
    return bd.Pos(x, y) * bd.Circle(r)


def poly(*pts):
    return bd.make_face(bd.Polyline(*pts, close=True))


def one(shape):
    return max(shape.solids(), key=lambda q: q.volume)


def close_corners(sketch, r=P.IN_R):
    """Round every inside corner of a plan: grow by r, shrink by r."""
    return bd.offset(bd.offset(sketch, r, kind=bd.Kind.ARC), -r, kind=bd.Kind.ARC)


def open_corners(sketch, r=P.IN_R):
    """Round every corner of a pocket's plan, face by face; a corner with no room for r takes the largest step that fits."""
    out = bd.Sketch()
    for face in sketch.faces():
        try:
            out += bd.fillet(face.vertices(), r)
            continue
        except (ValueError, RuntimeError):
            pass
        for q in [(v.X, v.Y) for v in face.vertices()]:
            for k in (r, 0.8 * r, 0.6 * r, 0.3 * r):
                v = min(face.vertices(), key=lambda v: math.dist((v.X, v.Y), q))
                if math.dist((v.X, v.Y), q) > EPS:
                    break
                try:
                    face = bd.fillet([v], k)
                    face = face.faces()[0]
                    break
                except (ValueError, RuntimeError):
                    continue
        out += face
    return out


def _is_inside_corner(shape, edge, eps=0.05, n=8):
    p, t = edge.position_at(0.5), edge.tangent_at(0.5)
    ring = bd.Plane(origin=p, z_dir=t)
    pts = (ring.from_local_coords(bd.Vector(*polar(eps, 360 * (k + 0.5) / n))) for k in range(n))
    return sum(shape.is_inside(q) for q in pts) > n / 2 + 1


def round_inside(shape, pick, radius=P.ROOT_R):
    """Fillet the inside corners `pick(edge)` accepts: all at once, else halve the set until the refused ones are alone."""
    mids = [e.position_at(0.5) for e in shape.edges() if e.length > 4 * EPS and pick(e) and _is_inside_corner(shape, e)]

    def go(s, mids, r):
        edges = [min(s.edges(), key=lambda q: (q.position_at(0.5) - m).length) for m in mids]
        try:
            new = one(bd.fillet(edges, r))
            if new.is_valid and abs(new.volume / s.volume - 1) < P.FILLET_CHANGE:      # the kernel can return a broken 'valid' solid
                return new
        except (ValueError, RuntimeError):
            pass
        if len(mids) > 1:
            half = len(mids) // 2
            return go(go(s, mids[:half], r), mids[half:], r)
        return s

    return go(shape, mids, radius) if mids else shape


def round_edges(cutter, pick, radius=P.ROOT_R):
    """Round the picked edges of a cutter, so the pocket it leaves has round roots."""
    new = one(bd.fillet([e for e in cutter.edges() if pick(e)], radius))
    if not new.is_valid or abs(new.volume / cutter.volume - 1) > P.FILLET_CHANGE:
        raise ValueError("cutter fillet went wrong")
    return new


# ---------------------------------------------------------------- plan of the body
def nose_y(x, r):
    """y on the nose arc of radius r (body P.NOSE_R, guard outside it) at x."""
    return P.NOSE_TIP - P.NOSE_R + math.sqrt(r * r - x * x)


def deck_plan():
    """The high part of the body: all but the ends of the motor bar."""
    return close_corners(PLAN.sketch() - rect(-BIG, BIG, -BIG, P.STEP_Y) + block_plan())


def block_plan():
    """Lid block between the wheels, with a round post at each rear corner."""
    s = rect(-P.BLOCK_X, P.BLOCK_X, P.REAR_Y, P.STEP_Y + 1)
    return s + ears()


def ears():
    """Round post for each rear lid screw, square at the rear wall."""
    x, y = P.EAR_AT
    return both(disc(P.EAR_R, x, y) + rect(x - P.EAR_R, x + P.EAR_R, P.REAR_Y, y))


def slope_cut():
    """Everything above the falling front deck."""
    y1 = 40.0
    prof = bd.Plane.YZ * poly((P.SLOPE_Y, P.DECK_Z), (y1, P.DECK_Z - P.SLOPE * (y1 - P.SLOPE_Y)), (y1, BIG), (P.SLOPE_Y, BIG))
    return bd.extrude(prof, BIG, both=True)


# ---------------------------------------------------------------- shell
def lead_slot(z0, z1):
    s = box(0, P.BAY_R + P.BOSS_R + P.WALL, -P.LEAD_W / 2, P.LEAD_W / 2, z0, z1)
    s = bd.fillet(s.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1], P.IN_R)
    return bd.Pos(0, P.AXIS_Y, 0) * bd.Rot(0, 0, P.LEAD_DEG) * s


def turned(shape):
    """From the robot's frame to the print frame, deck down, and back."""
    return shape.rotate(bd.Axis.Y, 180)


def turned_box(b):
    (x0, y0, z0), (x1, y1, z1) = b.lo, b.hi
    return Box3((-x1, y0, -z1), (-x0, y1, -z0))


PLAN = Plan(((P.BAR_X, P.REAR_Y, 0), (P.BAR_X, P.BAR_Y1, 0), (P.STEP_X, P.BAR_Y1, P.IN_R), (P.STEP_X, P.NOTCH_Y, P.IN_R), (P.FLANK_X, P.NOTCH_Y, 0),
             (*P.FACET, 0), *((*at, r) for at, r in zip(P.nose_corners(), (P.KINK_R, P.NOSE_R)))))
PACK = turned_box(P.PACK.at(*P.BAT_AT, P.FLOOR + P.BAT_TOP_GAP / 2))
# the solder tabs reach through a slot in the wall behind the can: that slot is the robot's own cut. The pocket's corners are rounded
# into its clearance (`motor_pocket`), so the seat itself only takes the motor's plain way out and its shaft's
SEAT = MotorSeat("drive motor", replace(P.GEARMOTOR, back=P.GEARMOTOR.tail), P.GM_X, P.AXLE_Y, -P.WHEEL_R, ribs=(), cheek=0.0, gap=P.GM_GAP,
                 slip=P.GM_GAP, under=P.GM_TOP_GAP, slot_gap=P.GM_SLOT_GAP, way=0.0)

def solid_blocks():
    """(x0, x1, y0, y1) of what stands in the front room beside the round posts: thread columns of the side guard screws, and the
    link from each front post well into the slanted wall."""
    r, inner = P.BOSS_R, P.FLANK_X - P.WALL - P.GUARD_BOLT_L
    (rear, _), (front, _) = P.GUARD_BOLTS
    x, y = P.NOSE_BOSS
    right = [(inner, P.FLANK_X, rear - r, rear + r), (inner, P.FLANK_X, front - r, front + r + P.FACET_FILL), (x, x + 2 * r, y - r, y + r)]
    return *right, *((-x1, -x0, y0, y1) for x0, x1, y0, y1 in right)


CHASSIS = Chassis(
    Shell(PLAN, P.WALL, -P.DECK_Z, P.DECK_T - P.DECK_Z, -P.FLOOR,
          posts=tuple(Post(s * x, y, P.BOSS_R) for x, y in P.BASE_SCREWS for s in (1, -1)),
          keep=((-BIG, BIG, -BIG, P.BAR_Y1), *solid_blocks()),                             # the motor bar is solid, its pockets are cut
          corner_r=0.0, notch_r=0.0),                                                      # `main_room` rounds plan and ceiling together
    Lid(PLAN, -P.FLOOR, -P.BASE_Z),
    motors=(SEAT,),
    bays=(Rails("battery", PACK, P.BAT_RIB_W, P.DECK_Z - P.DECK_T - P.FLOOR, P.BAT_GAP,
                share=tuple(n / (size + 2 * P.BAT_GAP) for n, size in zip(P.BAT_RIB_L, P.BAT)), skip=("-y",)),),
    loose=(("weapon ESC", turned_box(P.ESC_PACK.at(*P.ESC_AT, P.FLOOR))),),
)


def motor_stop():
    """x of the wall behind the gearmotor's can."""
    return SEAT.body.lo[0] - SEAT.slip


def motor_pocket():
    """Cutter for the right gearmotor: a snug box with every wall and ceiling corner rounded."""
    (_, y0, _), (x1, y1, _) = SEAT.body.lo, SEAT.body.hi
    b = box(motor_stop(), x1 + SEAT.slip, y0 - SEAT.gap, y1 + SEAT.gap, P.FLOOR - 2 * OVER, P.SHELF_Z0)
    rounded = [b.fillet(P.GM_POCKET_R, [e for e in b.edges().filter_by(ax) if e.center().Z > b.bounding_box().min.Z + EPS]) for ax in (bd.Axis.X, bd.Axis.Y, bd.Axis.Z)]
    return one(rounded[0] & rounded[1] & rounded[2])


def middle_bay():
    """Plan of the bay between the gearmotors, open to the battery room in front."""
    mid = motor_stop() - P.GM_STOP_T
    wall = rect(-2 * mid, 2 * mid, 2 * P.REAR_Y, P.BAY_REAR)
    return open_corners(rect(-mid, mid, P.BAY_REAR, P.STEP_Y + P.MID_DOOR)) - close_corners(wall + disc(P.BOSS_R, *P.REAR_BOSS))


def opening():
    """Hole under the lid."""
    return rect(-P.BLOCK_X + P.WALL, P.BLOCK_X - P.WALL, P.BAY_REAR, P.LID_FRONT - P.RIM_IN)


def main_room():
    """The room under the deck, on the plan that the chassis leaves free: a level half and a half that falls with the front slope,
    each with a rounded ceiling edge, round the column of the weapon motor bay."""
    top, y, free = P.DECK_Z - P.DECK_T, P.CEILING_Y, CHASSIS.shell.rooms()
    solid = close_corners(disc(P.BAY_R + P.BAY_WALL, 0, P.AXIS_Y) + (PLAN.sketch() - free))
    slope = bd.Pos(0, y - P.SLOPE_Y, -P.DECK_T - P.CEILING_STEP) * slope_cut()
    boss = plate(disc(P.BOSS_R, *P.TAB_AT), P.FLOOR + P.BAT[2] + P.BAT_TOP_GAP, BIG)       # lid screw boss over the pack
    room = plate(open_corners(bd.Sketch() + (free - solid)), P.FLOOR - 2 * OVER, top) - boss

    def ceiling(e):
        q = e.position_at(0.5)
        return abs(e.tangent_at(0.5).Z) < 0.3 and q.Z > P.PAD_Z - 2 * P.DECK_T and abs(q.Y - y) > EPS

    halves = one(room & box(-BIG, BIG, -BIG, y, -BIG, BIG)), one(room & box(-BIG, BIG, y, BIG, -BIG, BIG) - slope)
    return bd.Part() + [round_edges(h, ceiling) for h in halves]


def outside():
    """The body as one block: high deck and low motor bar, falling front, sunk round pad over the weapon motor."""
    body = plate(deck_plan(), P.FLOOR, P.DECK_Z) + plate(PLAN.sketch(), P.FLOOR, P.SHELF_Z)

    def ledge(e):                                                                            # where the deck block stands on the low motor bar
        q = e.position_at(0.5)
        return abs(q.Z - P.SHELF_Z) < EPS and (abs(q.X) > P.BLOCK_X - EPS or q.Y < P.REAR_Y + EPS)

    body = round_inside(one(body), ledge) - slope_cut()
    pad = cyl(P.PAD_R, P.PAD_Z, BIG, 0, P.AXIS_Y) + box(-P.PAD_R, P.PAD_R, P.AXIS_Y, BIG, P.PAD_Z, BIG)
    return one(body) - round_edges(one(pad.clean()), lambda e: e.position_at(0.5).Z < P.PAD_Z + EPS and abs(e.tangent_at(0.5).Z) < EPS)


def shell_cuts():
    """The robot's own openings: motor pockets with their tab slots, middle bay, electronics room, weapon bay, switch slot."""
    z0, zd = P.FLOOR, P.DECK_Z
    out = [*both_of(motor_pocket()), round_edges(one(plate(middle_bay(), z0 - OVER, P.SHELF_Z0)), lambda e: e.position_at(0.5).Z > P.SHELF_Z0 - EPS)]
    mid = motor_stop() - P.GM_STOP_T
    slot = box(mid - OVER, motor_stop() + OVER, P.AXLE_Y - P.GM_SLOT_W / 2, P.AXLE_Y + P.GM_SLOT_W / 2, z0 - OVER, P.WHEEL_R + P.GM_SLOT_H)
    out += both_of(round_edges(slot, lambda e: abs(e.tangent_at(0.5).X) > 0.9 and e.position_at(0.5).Z > P.WHEEL_R))
    # electronics room above the shelf, open to the lid
    out.append(round_edges(plate(open_corners(opening()), P.SHELF_Z, zd + OVER), lambda e: e.position_at(0.5).Z < P.SHELF_Z + EPS))
    out.append(plate(open_corners(rect(*P.SHELF_HOLE)), P.SHELF_Z0 - OVER, P.SHELF_Z + OVER))
    # weapon motor bay, opening round its bearing, lead slot
    out.append(round_edges(cyl(P.BAY_R, z0 - OVER, P.MOTOR_BASE, 0, P.AXIS_Y), lambda e: e.position_at(0).Z > P.MOTOR_BASE - EPS))
    out += [cyl(P.PAD_HOLE_R, 0, BIG, 0, P.AXIS_Y), lead_slot(z0 - OVER, z0 + P.LEAD_H)]
    (x, y), (sx, sy, _h), g = P.SWITCH_AT, P.SWITCH, P.SWITCH_GAP
    return [*out, box(x - sx / 2 - g, x + sx / 2 + g, y - sy / 2 - g, y + sy / 2 + g, zd - P.SWITCH_CUT, BIG)]


def both_of(shape):
    return [shape, shape.mirror(bd.Plane.YZ)]


def shell():
    room = main_room() + plate(rect(-BIG, BIG, -BIG, P.BAR_Y1), P.FLOOR - 2 * OVER, P.SHELF_Z0)       # the motor bar's own pockets
    ribs = at_mid(lambda q: abs(q.Z - CHASSIS.shell.floor) < EPS and P.BAR_Y1 + P.IN_R < q.Y < P.CEILING_Y - EPS and abs(q.X) < P.BAT[0] / 2 + 2 * P.BAT_RIB_W)
    return one(turned(CHASSIS.tub(cuts=[turned(c) for c in shell_cuts()], block=one(turned(outside())), room=turned(room),
                                  finish=partial(soften, r=P.ROOT_R, pick=ribs))))


def base():
    return one(turned(CHASSIS.lid(cuts=[turned(cyl(P.BAY_R, 0, BIG, 0, P.AXIS_Y))])))


# ---------------------------------------------------------------- lid
def lid_plan():
    s = rect(-P.BLOCK_X, P.BLOCK_X, P.LID_REAR, P.LID_FRONT) + disc(P.TAB_R, *P.TAB_AT) + rect(-P.TAB_R, P.TAB_R, *(P.TAB_AT[1], P.LID_FRONT - 2))
    return close_corners(s + ears())


def lid():
    """Thin cover, hollow underneath; its three screws place it."""
    z0, z1 = P.DECK_Z, P.DECK_Z + P.LID_H
    hollow = plate(open_corners(opening()), z0 - OVER, z1 - P.LID_T)
    return one(plate(lid_plan(), z0, z1) - round_edges(hollow, lambda e: e.position_at(0.5).Z > z0))


# ---------------------------------------------------------------- weapon
def blade():
    """Snail-shaped ring with one hooked tooth, three spokes; one flat waterjet cut."""
    tooth, inner_tip = (polar(r, a) for a, r in P.TOOTH)
    edge = bd.Spline(inner_tip, *P.GULLET, *(polar(r, a) for a, r in P.RIM))         # gullet and rim are one smooth curve
    outline = bd.make_face(bd.Wire([edge, bd.Line(edge @ 1, tooth), bd.Line(tooth, inner_tip)]))
    hub = cyl(P.HUB_R, -BIG, BIG)
    for a, w in P.SPOKES:
        hub += bd.Rot(0, 0, a) * box(0, P.RIM[4][1], -w / 2, w / 2, -BIG, BIG)
    t = P.BLADE_T / 2
    hole = bd.make_face(bd.Spline(*(polar(r, a) for a, r in P.HOLE), periodic=True))
    s = plate(outline, -t, t)
    for w in (plate(hole, -2 * t, 2 * t) - hub).solids():
        s -= w.fillet(P.SPOKE_R, w.edges().filter_by(bd.Axis.Z))
    s = one(s)
    return one(s - cyl(P.SHAFT_CLEAR_R, -P.BLADE_T, P.BLADE_T))


def shim():
    return one(cyl(P.SHIM_R, P.BLADE_T / 2, P.BLADE_T / 2 + P.SHIM_T) - cyl(P.SHAFT_CLEAR_R, 0, P.BLADE_T))


def shaft():
    return cyl(P.SHAFT_D / 2, P.BLADE_T / 2 - P.SHAFT_STUB, P.SHAFT_TOP - P.BLADE_Z)


def guard():
    """Rolled strip round the nose, one arc on the body's own."""
    c = P.NOSE_TIP - P.NOSE_R
    ring = disc(P.NOSE_R + P.GUARD_T, 0, c) - disc(P.NOSE_R, 0, c)
    x, y = (BIG / P.NOSE_R * q for q in (P.GUARD_X, nose_y(P.GUARD_X, P.NOSE_R + P.GUARD_T) - c))
    ring &= poly((0, c), (x, y + c), (-x, y + c))
    return one(plate(ring, P.GUARD_Z0, P.GUARD_Z0 + P.GUARD_H))


def guard_screw():
    """(point on the guard's outer face, direction into the body) of the right-hand screw."""
    (x, z), r = P.GUARD_SCREW, P.NOSE_R + P.GUARD_T
    y = nose_y(x, r)
    return (x, y, z), (-x / r, -(y - P.NOSE_TIP + P.NOSE_R) / r, 0.0)


# ---------------------------------------------------------------- side guard, wheel (right side)
def side():
    f = poly(*P.SIDE)
    for q in P.SIDE:
        for r in P.SIDE_FILLETS:
            v = min(f.vertices(), key=lambda v: math.dist((v.X, v.Y), q))
            try:
                f = bd.fillet([v], r)
                break
            except (ValueError, RuntimeError):
                continue
    s = bd.Pos(P.SIDE_IN, 0, 0) * bd.extrude(bd.Plane.YZ * f, P.SIDE_T, dir=(1, 0, 0))
    return one(s - box(0, P.TYRE_OUT + P.WHEEL_GAP_T, -BIG, P.AXLE_Y + P.WHEEL_R + P.WHEEL_GAP, -BIG, BIG))


def axle(shape):
    return bd.Pos(0, P.AXLE_Y, P.WHEEL_R) * shape


def hub():
    s = cylx(P.RIM_R, P.TYRE_IN, P.TYRE_OUT) + cylx(P.LIP_R, P.TYRE_IN, P.TYRE_IN + P.LIP_W) + cylx(P.LIP_R, P.TYRE_OUT - P.LIP_W, P.TYRE_OUT)
    s -= cylx(P.RIM_R - P.RIM_T, P.TYRE_IN - 1, P.TYRE_OUT - P.WEB_T)
    s += cylx(P.HUB_BOSS_R, P.HUB_IN, P.TYRE_OUT)
    s -= cylx(P.GEARMOTOR.shaft_r - P.BORE_FIT, 0, BIG) - box(0, BIG, -BIG, BIG, P.GEARMOTOR.flat, BIG)
    return one(axle(s))


def tyre():
    s = cylx(P.WHEEL_R, P.TYRE_IN, P.TYRE_OUT) - cylx(P.RIM_R, 0, BIG)
    s -= cylx(P.LIP_R, 0, P.TYRE_IN + P.LIP_W) + cylx(P.LIP_R, P.TYRE_OUT - P.LIP_W, BIG)
    for k in range(P.RIBS):
        y, z = polar(P.WHEEL_R, 360 * (k + 0.5) / P.RIBS)
        s -= cylx(P.RIB_R, 0, BIG, y, z)
    return one(axle(s))


# ---------------------------------------------------------------- lettering
def cuttable(face):
    """Letter with its inside corners rounded to what a cutter leaves; a radius that leaves a crumb of an edge is skipped."""
    for q in [(v.X, v.Y) for v in face.vertices()]:
        for r in P.INK_CUT_R:
            v = min(face.vertices(), key=lambda v: math.dist((v.X, v.Y), q))
            try:
                new = face.fillet_2d(r, [v])
            except (ValueError, RuntimeError):       # smooth vertex on a curve, nothing to round
                continue
            if new.area < face.area:                 # an outside corner stays sharp
                break
            if min(e.length for e in new.edges()) > P.INK_CRUMB:
                face = new
                break
    return face


def lettering(pid):
    """Cut film letters, own frame as you read them (turned half round to face the front)."""
    out = bd.Part()
    for text, (x, y), size in P.LETTERING[pid][2]:
        word = bd.Text(text, font_size=size, font=P.FONT, font_style=bd.FontStyle.BOLD)
        c = word.bounding_box().center()
        for f in word.faces():
            out += bd.extrude(bd.Pos(round(-x - c.X, 1), round(-y - c.Y, 1)) * cuttable(f), P.INK_T, dir=(0, 0, 1))
    return out


PARTS = {"shell": shell, "base": base, "lid": lid, "blade": blade, "shim": shim, "shaft": shaft, "guard": guard, "side": side, "hub": hub, "tyre": tyre}


def build(part, side=1, holes=()):
    """`side` -1 mirrors a right-hand part; `holes` = fastener hole cutters [(at, axis, screw, kwargs)] from make_spec."""
    from robot.cad.holes import hole_tool

    if part in P.LETTERING:
        return lettering(part)
    s = PARTS[part]()
    if side < 0:
        s = bd.mirror(s, about=bd.Plane.YZ)
    for at, axis, screw, kw in holes:
        s = s - hole_tool(tuple(at), tuple(axis), screw, **kw)[0]
    return one(s)
