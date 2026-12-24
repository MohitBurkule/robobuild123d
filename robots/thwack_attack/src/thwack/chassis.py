"""Printed tub with its gear tower, the two lids, side plates, wedge plate and forks."""

from __future__ import annotations

import math

import build123d as bd
from shapely.geometry import Point, box
from shapely.ops import unary_union

from robot.cad.rounding import at_mid, blend, rounded

from . import params as P
from .shapes import rod_x, rod_z, slab_x, solid, span


def _sx(side, a, b):
    return tuple(sorted((side * a, side * b)))


def _tower_outline():
    """Side view of a tower cheek: upright back, round top, sloping front."""
    top = [(P.TOWER_ARC_Y + P.TOWER_ARC_R * math.cos(a), P.TOWER_ARC_Z + P.TOWER_ARC_R * math.sin(a))
           for a in (math.pi * (1 - i / P.TOWER_ARC_N) for i in range(P.TOWER_ARC_N + 1))]
    return [(P.CHEEK_Y0, P.Z_FLOOR - 1)] + top + [(P.TOWER_FOOT_Y, P.TOWER_FOOT_Z), (P.TOWER_FOOT_Y, P.Z_FLOOR - 1)]


def _drive_block(side):
    w = P.FIT + P.WALL
    return _sx(side, P.MOTOR_X - P.N10_TAIL - w, P.IN_X), (P.IN_REAR, P.REAR_Y + P.N10_HALF_W + w)


def _drive_pocket(side):
    y0, y1, f = P.REAR_Y - P.N10_HALF_W, P.REAR_Y + P.N10_HALF_W, P.FIT
    tail, seat, over = P.MOTOR_X - P.N10_TAIL, P.WHEEL_R - P.N10_HALF_T - P.SEAT_GAP, P.Z_DECK + 1
    out = [span(_sx(side, tail - f, P.IN_X), (y0 - f, y1 + f), (seat, over))]
    out += [span(_sx(side, tail + a, tail + b), (y0 + P.SLACK, y1 - P.SLACK), (P.Z_FLOOR, over)) for a, b in P.RIB_SLOTS]
    out.append(span(_sx(side, tail - P.TERMINAL_L, tail), [P.REAR_Y + s * P.TERMINAL_HALF_W for s in P.SIDES], (P.Z_FLOOR + 1, over)))
    slot = [P.REAR_Y + s * P.SHAFT_SLOT for s in P.SIDES]
    out.append(span(_sx(side, P.IN_X - 1, P.HALF_W + 1), slot, (P.WHEEL_R - P.SHAFT_SLOT, over)))
    return out


ARM_MOTOR_Y = tuple(P.AM_Y + s * (P.N10_HALF_T + P.FIT) for s in P.SIDES)


def _arm_motor_block():
    return (P.CHEEK_R_X[1], P.AM_X + P.N10_TAIL + P.FIT + P.WALL), (ARM_MOTOR_Y[0] - P.WALL, P.IN_FRONT)


def _arm_motor_pocket():
    over, tail, floor = P.Z_DECK + 1, P.AM_X + P.N10_TAIL, P.Z_FLOOR + P.AM_LIFT
    return [span((P.AM_FACE_X - P.FIT, tail + P.FIT), ARM_MOTOR_Y, (floor, over)),
            span((tail, tail + P.TERMINAL_L), [P.AM_Y + s * P.TERMINAL_HALF_W for s in P.SIDES], (floor, over)),
            span((P.CHANNEL_X[1] - 1, P.AM_FACE_X), [P.AM_Y + s * P.SHAFT_SLOT for s in P.SIDES], (P.AM_Z - P.SHAFT_SLOT, over))]


def _battery_blocks():
    x, y, _ = P.BATTERY_AT
    hl, hw, _ = P.BATTERY_HALF
    inner, back = x + hw + P.BATTERY_FIT, y - hl - P.BATTERY_FIT
    fence = ((inner, inner + P.WALL), (back - P.WALL, P.IN_FRONT))
    stop = ((-P.IN_X, inner + P.WALL), (back - P.WALL, back))
    return [fence, stop]


def _battery_rails():
    x, y, z = P.BATTERY_AT
    hl, hw, hh = P.BATTERY_HALF
    return [span((x - hw - P.BATTERY_FIT, x + hw + P.BATTERY_FIT + 1), (y - hl + a, y - hl + a + P.WALL), (P.Z_FLOOR - 1, z - hh)) for a in P.BATTERY_RAILS]


def _switch_blocks():
    x, y, _ = P.SWITCH_AT
    a, b, h = P.SWITCH_POST
    return [((x + s * (P.SWITCH_PITCH - a), x + s * (P.SWITCH_PITCH + b)), (y - h, y + h)) for s in P.SIDES]


def _room(x, blocks):
    """Cutters for the open space between the blocks: upright corners rounded in plan, then the floor edge."""
    plan = box(x[0], P.IN_REAR, x[1], P.IN_FRONT) - unary_union([box(bx[0], by[0], bx[1], by[1]) for bx, by in blocks])
    plan = plan.buffer(-P.ROOT_R, join_style="mitre").buffer(P.ROOT_R, join_style="mitre")       # slits no tool fits stay solid
    wire = lambda ring: bd.Wire.make_polygon([bd.Vector(*q, P.Z_FLOOR) for q in ring.simplify(0).coords[:-1]], close=True)  # noqa: E731
    out = []
    for g in getattr(plan, "geoms", [plan]):
        f = bd.Face(wire(g.exterior), [wire(h) for h in g.interiors])
        inside = [v for v in f.vertices() if _corner_share(g, v) < 0.5]
        out.append(rounded(bd.Solid.extrude(f.fillet_2d(P.ROOT_R, inside), bd.Vector(0, 0, P.Z_DECK + 1 - P.Z_FLOOR)), P.ROOT_R, floor_only=True))
    return out


def _corner_share(plan, v):
    """Share of a small circle round a vertex that lies in the plan: under a half at a corner the tool must round."""
    probe = Point(v.X, v.Y).buffer(P.RUN)
    return plan.intersection(probe).area / probe.area


def _mount_block():
    """Right wedge mount: its front is square to the plate's back; the fork screws to its outer side."""
    top, low = P.on_plate((P.WP_TOP[1] - P.BLOCK_TOP) / -P.WP_DZ, P.WP_T), P.on_plate(P.WP_LEN, P.WP_T)
    pts = [(P.IN_FRONT, P.Z_BELLY), (low[0] + (low[1] - P.Z_BELLY) * P.WP_DY / -P.WP_DZ, P.Z_BELLY), top, (P.IN_FRONT, P.BLOCK_TOP)]
    return slab_x(pts, *P.BLOCK_X)


def build_tub():
    tub = span((-P.HALF_W, P.HALF_W), (P.Y_REAR, P.Y_FRONT), (P.Z_BELLY, P.Z_DECK))
    left = list(P.SCREW_BLOCKS_L) + [_drive_block(-1)] + _battery_blocks() + _switch_blocks()
    right = list(P.SCREW_BLOCKS_R) + [_drive_block(1), _arm_motor_block()]
    for r in _room((-P.IN_X, P.CHEEK_L_X[0]), left) + _room((P.CHEEK_R_X[1], P.IN_X), right):
        tub = tub - r
    # tower cheeks and the crest between them
    outline = _tower_outline()
    tub = tub + slab_x(outline, *P.CHEEK_L_X) + slab_x(outline, *P.CHEEK_R_X)
    tub = tub + span(P.CREST_X, (P.IN_FRONT, P.CREST_Y1), (P.Z_BELLY, P.CREST_Z))
    # arm channel, open at the back, and the gear pit
    over = (P.Z_FLOOR, P.FAR)
    pit = span((P.CHEEK_L_X[1], P.CHEEK_R_X[0]), (P.CHEEK_Y0 - 1, P.PIT_Y1), over) + span((P.CHEEK_L_X[1], P.CHANNEL_X[1]), (P.CHEEK_R_Y1, P.PIT_Y1), over)
    tunnel = span((P.CHEEK_L_X[0], P.CHEEK_R_X[1]), (P.WINDOW_Y[0] - P.WALL, P.WINDOW_Y[1] + P.WALL), (0, P.WINDOW_Z[1] + P.WALL))      # covers the wires
    tub = tub - rounded(solid(span(P.CHANNEL_X, (-P.FAR, P.CHEEK_Y0), over) + pit - tunnel), P.ROOT_R, skip_top=True)
    for s in P.SIDES:
        for c in _drive_pocket(s):
            tub = tub - c
        for y in P.POST_Y:
            tub = tub + rod_x(P.POST_R, s * (P.HALF_W - 1), s * P.POST_X1, y, P.POST_Z)
    for c in _arm_motor_pocket():
        tub = tub - c
    for r in _battery_rails():
        tub = tub + r
    # lead window under the pack, switch posts lowered to their working height
    _, (_, stop) = _battery_blocks()
    tub = tub - rounded(span(P.BATTERY_WINDOW[0], (stop[0] - P.WALL, stop[1] + P.WALL), P.BATTERY_WINDOW[1]), P.ROOT_R)
    for x, y in _switch_blocks():
        tub = tub - span(x, y, (P.SWITCH_AT[2] + P.SWITCH_EAR_Z - P.SWITCH_EAR_T, P.Z_DECK))
    block = _mount_block()
    px, py, pz = P.BLOCK_POCKET
    block = solid(block - rounded(span(px, py, pz), P.ROOT_R))
    tub = tub + block + block.mirror(bd.Plane.YZ)
    tub = blend(tub, P.ROOT_R, at_mid(lambda c: abs(c.Y - P.Y_FRONT) < P.RUN and min(abs(abs(c.X) - x) for x in P.BLOCK_X) < P.RUN))
    # the arm motor drops in with its pinion on: its shaft needs a slot right up through the right cheek
    slot = P.AM_Y - P.SHAFT_SLOT, P.AM_Y + P.SHAFT_SLOT
    cheek = (P.CHANNEL_X[1] - 1, P.CHEEK_R_X[1] + 1)
    tub = tub - span(cheek, slot, (P.Z_DECK, P.FAR)) - span(cheek, (slot[0], P.FAR), (P.CHEEK_R_FRONT_TOP, P.FAR))
    # bores
    tub = tub - rod_x(P.PIN_D / 2, P.CHEEK_L_X[0] - 1, P.CHEEK_R_X[1] + 1, P.PIVOT_Y, P.PIVOT_Z)
    for s in P.SIDES:
        tub = tub - rod_x(P.AXLE_D / 2, s * P.AXLE_BORE_IN, s * (P.HALF_W + 1), P.FRONT_Y, P.WHEEL_R)
    for (cx, cy, _), slots in ((P.RX_AT, P.RX_TIE_Y), (P.ESC_AT, P.ESC_TIE_Y)):
        for s in P.SIDES:
            tub = tub - span((cx - P.TIE_HALF, cx + P.TIE_HALF), [cy + s * v for v in slots], (0, P.Z_FLOOR + 1))
    # wire windows through both channel walls
    tub = tub - rounded(span((P.CHEEK_L_X[0] - 2, P.CHEEK_R_X[1] + 2), P.WINDOW_Y, P.WINDOW_Z), P.ROOT_R)
    return solid(tub)


def _lid(side):
    """Flat print with the photo's step beside the tower."""
    inner, (nx, ny) = (P.LID_IN_L, P.LID_NOTCH_L) if side < 0 else (P.LID_IN_R, P.LID_NOTCH_R)
    o = side * P.HALF_W
    pts = [(o, P.LID_REAR), (inner, P.LID_REAR), (inner, ny), (nx, ny), (nx, P.LID_FRONT), (o, P.LID_FRONT)]
    f = bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, P.Z_DECK) for x, y in pts], close=True))
    f = f.fillet_2d(P.LID_CORNER_R, f.vertices())
    return bd.Solid.extrude(f, bd.Vector(0, 0, P.LID_T))


def build_lid_l():
    x, y, _ = P.SWITCH_AT
    a, b, h = P.SWITCH_HOLE
    slot = span((x + a, x + b), (y - h, y + h), (0, P.FAR))
    return solid(_lid(-1) - slot.fillet(P.ROOT_R, slot.edges().filter_by(bd.Axis.Z)))


def build_lid_r():
    """Carries the upright fin that guards the weapon leads, and two ribs that hold the arm motor down."""
    lid = _lid(1)
    x0 = P.LID_NOTCH_R[0]
    y0, y1 = P.FIN_Y
    fin = slab_x([(y0, P.Z_DECK), (y1, P.Z_DECK), (y1, P.Z_TOP + P.FIN_H), (y0 + P.FIN_ROUND, P.Z_TOP + P.FIN_H), (y0, P.Z_TOP + P.FIN_H - P.FIN_ROUND)], x0, x0 + P.FIN_T)
    lid = blend(solid(lid + fin), P.ROOT_R, at_mid(lambda c: abs(c.X - x0 - P.FIN_T) < P.RUN and abs(c.Z - P.Z_TOP) < P.RUN))
    sx, sy, sz = P.SHELF_X, P.SHELF_Y, P.SHELF_Z
    well = rounded(span((sx[0] - P.WALL * 2, x0), (P.LID_NOTCH_R[1], sy[1] + P.WALL * 2), (sz[1], P.Z_TOP + 1)), P.ROOT_R, skip_top=True)
    lid = solid(lid + (span(sx, sy, (sz[0], P.Z_DECK + P.SEAT_GAP)) - well))
    lid = blend(lid, P.ROOT_R, at_mid(lambda c: abs(c.Z - P.Z_DECK) < P.RUN and (abs(c.X - sx[1]) < P.RUN or abs(c.Y - sy[0]) < P.RUN)))
    lid = lid - rod_z(P.LEAD_HOLE[2], *P.LEAD_HOLE[:2], 0, P.Z_DECK)
    for x in P.RIB_X:
        lid = lid + span((x - P.RIB_T / 2, x + P.RIB_T / 2), (ARM_MOTOR_Y[0] + 1, ARM_MOTOR_Y[1] - 1), (P.AM_Z + P.N10_HALF_W + P.RIB_DROP_GAP, P.Z_DECK + P.RUN))
    return solid(lid)


def build_side(side):
    """Wheel guard: two round ends joined by a lower straight, two pegs that meet the tub's posts."""
    def arc(y, a0, a1):
        return [(y + P.HUMP_R * math.cos(math.radians(a0 + (a1 - a0) * i / P.HUMP_STEPS)),
                 P.HUMP_Z + P.HUMP_R * math.sin(math.radians(a0 + (a1 - a0) * i / P.HUMP_STEPS))) for i in range(P.HUMP_STEPS + 1)]
    kink = math.degrees(math.asin((P.PLATE_TOP - P.HUMP_Z) / P.HUMP_R))
    low = math.degrees(math.asin((P.PLATE_FOOT - P.HUMP_Z) / P.HUMP_R))
    front, rear = arc(P.FRONT_Y, low, 180 - kink), arc(P.REAR_Y, kink, 180 - low)
    foot = P.PLATE_FOOT - P.PLATE_BOTTOM
    pts = [(front[0][0] - foot, P.PLATE_BOTTOM)] + front + rear + [(rear[-1][0] + foot, P.PLATE_BOTTOM)]
    s = slab_x(pts, *P.PLATE_X)
    for y in P.POST_Y:
        s = s + rod_x(P.PEG_R, P.POST_X1, P.PLATE_X[1], y, P.POST_Z)
    s = blend(solid(s), P.ROOT_R, at_mid(lambda c: abs(c.X - P.PLATE_X[0]) < P.RUN and min(abs(c.Y - y) for y in P.POST_Y) < P.PEG_R))
    return s if side > 0 else s.mirror(bd.Plane.YZ)


def build_wedge():
    """1 mm aluminium sheet, both ends folded back."""
    a, r, t = math.radians(P.WP_BEND), P.WP_BEND_R, P.WP_T
    c, s = math.cos(a), math.sin(a)
    f = P.WP_FLAT
    ends = lambda q: (f + (r + q) * s, -(r + t) + (r + q) * c)  # noqa: E731  point on the bend, q from its inner face
    mid = lambda q: (f + (r + q) * math.sin(a / 2), -(r + t) + (r + q) * math.cos(a / 2))  # noqa: E731
    o1, i1 = ends(t), ends(0)
    o2, i2 = [(p[0] + P.WING_REACH * c, p[1] - P.WING_REACH * s) for p in (o1, i1)]
    sec = [bd.Line((0, 0), (f, 0)), bd.ThreePointArc((f, 0), mid(t), o1), bd.Line(o1, o2), bd.Line(o2, i2), bd.Line(i2, i1),
           bd.ThreePointArc(i1, mid(0), (f, -t)), bd.Line((f, -t), (0, -t)), bd.Line((0, -t), (0, 0))]
    half = bd.Solid.extrude(bd.Face(bd.Wire(sec)), bd.Vector(0, 0, P.WP_LEN))        # (x, out of the face, down)
    out = [(f + u, d) for u, d in P.WING]
    keep = bd.Face(bd.Wire.make_polygon([bd.Vector(-1, -P.WING_REACH, 0)] + [bd.Vector(-1, -P.WING_REACH, P.WP_LEN)]
                                        + [bd.Vector(x, -P.WING_REACH, d) for x, d in reversed(out)], close=True))
    half = solid(half & bd.Solid.extrude(keep, bd.Vector(0, 2 * P.WING_REACH, 0)))
    body = solid(half + half.mirror(bd.Plane.YZ))
    for x, w, h in P.WP_NOTCHES:
        cut = span((x - w, x + w), (-P.WING_REACH, 1), (P.WP_LEN - h, P.WP_LEN + h))
        body = body - cut.fillet(P.FORK_R, [e for e in cut.edges().filter_by(bd.Axis.Y) if e.center().Z < P.WP_LEN])
    # local (x, out, down) to the world
    return solid(body).moved(bd.Location(bd.Plane(origin=(0, *P.WP_TOP), x_dir=(-1, 0, 0), z_dir=(0, P.WP_DY, P.WP_DZ))))


def build_fork(side):
    pts = [*P.FORK_TAIL, (P.BARB_Y, P.FORK_Z1), (P.BARB_Y, P.BARB_Z), (P.FORK_TIP_Y, P.FORK_Z0 + P.FORK_NOSE), (P.FORK_TIP_Y, P.FORK_Z0)]
    f = slab_x(pts, *P.FORK_X)
    inside = [e for e in f.edges().filter_by(bd.Axis.X) if any(math.dist((e.center().Y, e.center().Z), q) < P.RUN for q in ((P.BARB_Y, P.FORK_Z1), P.FORK_TAIL[-1]))]
    f = f.fillet(P.FORK_R, inside)
    return f if side > 0 else f.mirror(bd.Plane.YZ)
