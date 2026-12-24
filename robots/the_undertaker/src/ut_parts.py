"""Made parts of The Undertaker. `build(part=...)` returns one solid in world coordinates (blade, shaft: own axis frame);
every size comes from ut_params.py."""
import math
import sys
from pathlib import Path

import build123d as bd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ut_params as P  # noqa: E402

MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
BIG = 200.0
EPS = 0.01
OVER = 1.0          # cutters run this far past the face they open


# ---------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def cyl(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, z0) * bd.Cylinder(r, z1 - z0, align=MIN)


def cylx(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos(x0, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0, align=MIN)


def rect(x0, x1, y0, y1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(abs(x1 - x0), abs(y1 - y0))


def disc(r, x=0.0, y=0.0):
    return bd.Pos(x, y) * bd.Circle(r)


def poly(*pts):
    return bd.make_face(bd.Polyline(*pts, close=True))


def plate(sketch, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(sketch, z1 - z0, dir=(0, 0, 1))


def polar(r, deg):
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def both(shape):
    return shape + bd.mirror(shape, about=bd.Plane.YZ)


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


def front():
    """Body front: one arc round the nose, a concave turn, then a flat facet to the flank."""
    x0, r = P.NOSE_X, P.NOSE_R
    arc = bd.ThreePointArc((x0, nose_y(x0, r)), (0, P.NOSE_TIP), (-x0, nose_y(x0, r)))
    side = [(x0, nose_y(x0, r)), P.FACET, (P.FLANK_X, P.NOTCH_Y)]
    f = bd.make_face(bd.Wire([arc, *bd.Polyline(*side, *[(-x, y) for x, y in reversed(side)]).edges()]))
    kinks = [v for v in f.vertices() if abs(abs(v.X) - x0) < EPS]
    return bd.fillet(kinks, P.KINK_R)


def deck_plan():
    return close_corners(front() + rect(-P.STEP_X, P.STEP_X, P.STEP_Y, P.NOTCH_Y + 1) + block_plan() + rect(-P.BAR_X, P.BAR_X, P.STEP_Y, P.STEP_Y + P.WALL))


def block_plan():
    """Lid block between the wheels, with a round post at each rear corner."""
    s = rect(-P.BLOCK_X, P.BLOCK_X, P.REAR_Y, P.STEP_Y + 1)
    return s + ears()


def ears():
    """Round post for each rear lid screw, square at the rear wall."""
    x, y = P.EAR_AT
    return both(disc(P.EAR_R, x, y) + rect(x - P.EAR_R, x + P.EAR_R, P.REAR_Y, y))


def bar_plan():
    return rect(-P.BAR_X, P.BAR_X, P.REAR_Y, P.STEP_Y + P.WALL)


def footprint():
    return close_corners(front() + rect(-P.STEP_X, P.STEP_X, P.STEP_Y, P.NOTCH_Y + 1) + bar_plan())


def inset(sketch, d):
    return bd.offset(sketch, -d, kind=bd.Kind.INTERSECTION)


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


def motor_stop():
    """x of the wall behind the gearmotor's can."""
    return P.GM_X - P.GM_BACK - P.GM_GAP


def front_columns():
    """Plan of what stands inside the front room, deck to base."""
    s = disc(P.BAY_R + P.BAY_WALL, 0, P.AXIS_Y)
    for sx in (1, -1):
        s += disc(P.BOSS_R, sx * P.FLANK_BOSS[0], P.FLANK_BOSS[1]) + disc(P.BOSS_R, sx * P.NOSE_BOSS[0], P.NOSE_BOSS[1])
        for y, _z in P.GUARD_BOLTS:
            x = P.FLANK_X
            s += rect(sx * (x - P.WALL - P.GUARD_BOLT_L), sx * x, y - P.BOSS_R, y + P.BOSS_R)
    return s


def battery_ribs():
    """Plan of four ribs hanging from the deck: two in front of the pack, one at each end."""
    (x, y), (bx, by, _h), g, w = P.BAT_AT, P.BAT, P.BAT_GAP, P.BAT_RIB_W
    f, e = y + by / 2 + g, x + bx / 2 + g
    s = bd.Sketch()
    for sx in (1, -1):
        s += rect(sx * P.BAT_RIB_X[0], sx * P.BAT_RIB_X[1], f, f + w) + rect(sx * e, sx * (e + w), y - by / 3, y)
    return s


def motor_pocket():
    """Cutter for the right gearmotor: a snug box with every wall and ceiling corner rounded."""
    hw, z = P.GM_HALF_W + P.GM_GAP, P.FLOOR - 2 * OVER
    b = box(motor_stop(), P.BAR_X - P.GM_END_WALL, P.AXLE_Y - hw, P.AXLE_Y + hw, z, P.SHELF_Z0)
    rounded = [b.fillet(P.GM_POCKET_R, [e for e in b.edges().filter_by(ax) if e.center().Z > z + EPS]) for ax in (bd.Axis.X, bd.Axis.Y, bd.Axis.Z)]
    return one(rounded[0] & rounded[1] & rounded[2])


def middle_bay():
    """Plan of the bay between the gearmotors, open to the battery room in front."""
    mid = motor_stop() - P.GM_STOP_T
    wall = rect(-2 * mid, 2 * mid, 2 * P.REAR_Y, P.BAY_REAR)
    return open_corners(rect(-mid, mid, P.BAY_REAR, P.STEP_Y + P.MID_DOOR)) - close_corners(wall + disc(P.BOSS_R, *P.REAR_BOSS))


def opening():
    """Hole under the lid."""
    return rect(-P.BLOCK_X + P.WALL, P.BLOCK_X - P.WALL, P.BAY_REAR, P.LID_FRONT - P.RIM_IN)


def main_room(room):
    """Cutter of the room under the deck: a level half and a half that falls with the front slope, each with a rounded ceiling edge."""
    top, y = P.DECK_Z - P.DECK_T, P.CEILING_Y
    slope = bd.Pos(0, y - P.SLOPE_Y, -P.DECK_T - P.CEILING_STEP) * slope_cut()
    boss = plate(disc(P.BOSS_R, *P.TAB_AT), P.FLOOR + P.BAT[2] + P.BAT_TOP_GAP, BIG)       # lid screw boss over the pack
    room = plate(room - battery_ribs(), P.FLOOR - OVER, top) - boss

    def ceiling(e):
        q = e.position_at(0.5)
        return abs(e.tangent_at(0.5).Z) < 0.3 and q.Z > P.PAD_Z - 2 * P.DECK_T and abs(q.Y - y) > EPS

    halves = one(room & box(-BIG, BIG, -BIG, y, -BIG, BIG)), one(room & box(-BIG, BIG, y, BIG, -BIG, BIG) - slope)
    return bd.Part() + [round_edges(h, ceiling) for h in halves]


def shell():
    z0, zd = P.FLOOR, P.DECK_Z
    whole = front() + rect(-P.STEP_X, P.STEP_X, P.STEP_Y, P.NOTCH_Y + 1)
    room = inset(whole, P.WALL) - close_corners(front_columns() + (whole - inset(whole, P.WALL)))
    room = open_corners(bd.Sketch() + room)
    body = plate(deck_plan(), z0, zd) + plate(footprint(), z0, P.SHELF_Z)

    def ledge(e):                                                                            # where the deck block stands on the low motor bar
        q = e.position_at(0.5)
        return abs(q.Z - P.SHELF_Z) < EPS and (abs(q.X) > P.BLOCK_X - EPS or q.Y < P.REAR_Y + EPS)

    body = round_inside(one(body), ledge) - slope_cut()
    body -= main_room(room)
    # motor bar: two pockets and the middle bay
    body -= both(motor_pocket())
    body -= round_edges(one(plate(middle_bay(), z0 - OVER, P.SHELF_Z0)), lambda e: e.position_at(0.5).Z > P.SHELF_Z0 - EPS)
    mid = motor_stop() - P.GM_STOP_T
    slot = box(mid - OVER, motor_stop() + OVER, P.AXLE_Y - P.GM_SLOT_W / 2, P.AXLE_Y + P.GM_SLOT_W / 2, z0 - OVER, P.WHEEL_R + P.GM_SLOT_H)
    body -= both(round_edges(slot, lambda e: abs(e.tangent_at(0.5).X) > 0.9 and e.position_at(0.5).Z > P.WHEEL_R))
    shaft = cylx(P.GM_BOSS_R, P.BAR_X - 2 * P.GM_END_WALL, P.BAR_X + OVER, P.AXLE_Y, P.WHEEL_R)
    shaft += box(P.BAR_X - 2 * P.GM_END_WALL, P.BAR_X + OVER, P.AXLE_Y - P.GM_BOSS_R, P.AXLE_Y + P.GM_BOSS_R, z0 - OVER, P.WHEEL_R)
    body -= both(shaft)
    # electronics room above the shelf, open to the lid
    body -= round_edges(plate(open_corners(opening()), P.SHELF_Z, zd + OVER), lambda e: e.position_at(0.5).Z < P.SHELF_Z + EPS)
    body -= plate(open_corners(rect(*P.SHELF_HOLE)), P.SHELF_Z0 - OVER, P.SHELF_Z + OVER)
    # weapon bay, motor pad, lead slot
    bay = cyl(P.BAY_R, z0 - OVER, P.MOTOR_BASE, 0, P.AXIS_Y)
    body -= round_edges(bay, lambda e: e.position_at(0).Z > P.MOTOR_BASE - EPS)
    pad = cyl(P.PAD_R, P.PAD_Z, BIG, 0, P.AXIS_Y) + box(-P.PAD_R, P.PAD_R, P.AXIS_Y, BIG, P.PAD_Z, BIG)
    body = one(body) - round_edges(one(pad.clean()), lambda e: e.position_at(0.5).Z < P.PAD_Z + EPS and abs(e.tangent_at(0.5).Z) < EPS)
    body += (cyl(P.BAY_R + P.BAY_WALL, P.MOTOR_BASE, P.PAD_Z, 0, P.AXIS_Y) & plate(front(), 0, BIG)) - slope_cut()
    body -= cyl(P.PAD_HOLE_R, 0, BIG, 0, P.AXIS_Y)
    body -= lead_slot(z0 - OVER, z0 + P.LEAD_H)
    # switch slot
    (x, y), (sx, sy, _h), g = P.SWITCH_AT, P.SWITCH, P.SWITCH_GAP
    body -= box(x - sx / 2 - g, x + sx / 2 + g, y - sy / 2 - g, y + sy / 2 + g, zd - P.SWITCH_CUT, BIG)
    return one(body)


def base():
    s = plate(footprint(), P.BASE_Z, P.FLOOR) - cyl(P.BAY_R, 0, BIG, 0, P.AXIS_Y)
    return one(s)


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
    s -= cylx(P.SHAFT_R - P.BORE_FIT, 0, BIG) - box(0, BIG, -BIG, BIG, P.SHAFT_FLAT, BIG)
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
