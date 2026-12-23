"""Solids of Diplomatic Embargo (AWS 76), every dimension from params."""
from __future__ import annotations

import build123d as bd

from . import params as P
from .fasteners import cut_holes

BIG = 200.0


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def slab_x(points, x0, x1):
    """Outline in the side view (y, z) extruded from x0 to x1."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def both(solid):
    return solid + bd.mirror(solid, about=bd.Plane.YZ)


def one(shape):
    s = shape.solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)}")
    return s[0]


# ---------------------------------------------------------------- tub
def plan():
    """Outline from above: frame, three fork cradles, two pods, with rounded notch roots and corners."""
    hw = P.CRADLE_W / 2
    pts = [(0, P.FRAME_YR), (P.WELL_OUT, P.FRAME_YR), (P.WELL_OUT, P.SIDE_PROFILE[5][0]), (P.HALF_W, P.SIDE_PROFILE[5][0]),
           (P.HALF_W, P.POD_YF), (P.POD_X0, P.POD_YF), (P.POD_X0, P.FRAME_YF)]
    for x in (P.FORK_X, 0.0):
        pts += [(x + hw, P.FRAME_YF), (x + hw, P.CRADLE_YF)]
        if x:
            pts += [(x - hw, P.CRADLE_YF), (x - hw, P.FRAME_YF)]
    pts.append((0, P.CRADLE_YF))
    half = bd.make_face(bd.Polyline(*pts, close=True))
    face = half + bd.mirror(half, about=bd.Plane.YZ)
    roots = [v for v in face.vertices() if abs(v.Y - P.FRAME_YF) < P.RUN]
    # the narrow notch between the outer cradle and the pod takes a smaller root than the wide ones
    narrow = P.POD_X0 - P.FORK_X - hw
    wide = [v for v in roots if abs(v.X) < P.FORK_X]
    face = bd.fillet(wide, P.NOTCH_R)
    side = [v for v in face.vertices() if abs(v.Y - P.FRAME_YF) < P.RUN / 100 and abs(v.X) > P.FORK_X + hw - P.RUN / 100]
    face = bd.fillet(side, narrow / 2 - P.LID_GAP)
    tips = [v for v in face.vertices() if v.Y > P.POD_YF - P.RUN / 100]
    return bd.fillet(tips, P.EDGE_R)


def axle_slot(y, sign_x=1):
    """Slot the gearbox boss and axle drop into from above."""
    r = P.AXLE_SLOT / 2
    return box(P.BAY_X - 1, P.WELL_IN + 1, y - r, y + r, 0, P.TOP + 1) + rod_x(r, P.BAY_X - 1, P.WELL_IN + 1, y)


def wells():
    """Both wheel wells of the right side, open above and below, the rear one open to the back."""
    web = P.PARTITION / 2
    front = box(P.WELL_IN, P.WELL_OUT, P.PARTITION_Y + web, P.WELL_YF, -BIG, BIG)
    rear = box(P.WELL_IN, P.WELL_OUT, -BIG, P.PARTITION_Y - web, -BIG, BIG)
    return front + rear


def lid_seat(gap=0.0):
    """The lid's outline: plate plus a tab over each axle slot (gap < 0 gives the lid itself)."""
    s = box(-P.LID_X - gap, P.LID_X + gap, P.LID_YR - gap, P.LID_YF + gap, P.LID_Z, P.TOP)
    for y in (P.WHEEL_YF, P.WHEEL_YR):
        h = P.TAB_W / 2 + gap
        s += both(box(P.BAY_X, P.WELL_IN, max(y - h, P.LID_YR - gap), min(y + h, P.LID_YF + gap), P.LID_Z, P.TOP))
    return s


def tub_ribs():
    """Ribs on the belly: motor cradles and end stops, battery walls and rails, screw posts."""
    base = P.BOTTOM + P.SKIN / 2
    t = P.RIB
    under = -P.MOTOR_HALF_Z - P.LID_GAP / 2
    ribs = []
    for y, y0, y1 in ((P.WHEEL_YF, P.WHEEL_YF - P.MOTOR_HALF_Y, P.BAY_YF + t), (P.WHEEL_YR, P.BAY_YR - t, P.WHEEL_YR + P.MOTOR_HALF_Y)):
        for dx in P.MOTOR_RIB_X:
            x = P.MOTOR_X + dx
            ribs.append(both(box(x - t / 2, x + t / 2, y0, y1, base, under)))
        x = P.MOTOR_X - P.MOTOR_TAIL - P.LID_GAP
        ribs.append(both(box(x - t, x, y0, y1, base, under + P.STOP_H)))
    # battery: walls on four sides, two rails under it
    wx, wy = P.BAT_WALL_X, P.BAT_WALL_Y
    frame = box(-wx - t, wx + t, P.MID_Y - wy - t, P.MID_Y + wy + t, base, P.BAT_WALL_TOP)
    frame -= box(-wx, wx, P.MID_Y - wy, P.MID_Y + wy, base - 1, P.BAT_WALL_TOP + 1)
    frame -= box(-P.PORT_GAP / 2, P.PORT_GAP / 2, P.MID_Y, P.MID_Y + BIG, P.RAIL_TOP, BIG)
    ribs.append(frame)
    ribs.append(both(box(P.RAIL_X - t / 2, P.RAIL_X + t / 2, P.MID_Y - wy - t / 2, P.MID_Y + wy + t / 2, base, P.RAIL_TOP)))
    for x, y in P.POSTS:
        h = P.LID_Z - base
        ribs.append(bd.Pos(x, y, base + h / 2) * bd.Cylinder(P.POST_R, h))
    return ribs


def tub():
    body = bd.Pos(0, 0, P.BOTTOM) * bd.extrude(plan(), P.TOP - P.BOTTOM)
    body &= slab_x(P.SIDE_PROFILE, -BIG, BIG)
    # bevel on the top front of the cradles
    c = P.CRADLE_BEVEL
    inner = P.FORK_X + P.CRADLE_W / 2 + P.EDGE_R / 2
    body -= slab_x([(P.CRADLE_YF - c, P.TOP), (P.CRADLE_YF + 1, P.TOP - c - 1), (P.CRADLE_YF + 1, P.TOP + 1), (P.CRADLE_YF - c, P.TOP + 1)],
                   -inner, inner)
    body -= both(wells())
    for x in P.FORK_XS:
        body -= box(x - P.SLOT_W / 2, x + P.SLOT_W / 2, P.FRAME_YF, BIG, -BIG, BIG)
    body -= box(-P.BAY_X, P.BAY_X, P.BAY_YR, P.BAY_YF, P.BOTTOM + P.SKIN, BIG)
    for r in tub_ribs():
        body += r
    for y in (P.WHEEL_YF, P.WHEEL_YR):
        body -= both(axle_slot(y))
    body -= lid_seat()
    body -= box(P.SW_X - P.SW_SLOT[1] / 2, P.SW_X + P.SW_SLOT[1] / 2, P.MID_Y - P.SW_SLOT[0] / 2, P.MID_Y + P.SW_SLOT[0] / 2,
                -BIG, P.BOTTOM + P.SKIN + P.SNUG)
    # hinge pin: pressed through the cheeks, slides in from the right through the pod
    body -= rod_x(P.PIN_BORE / 2, -P.PIN_X - P.LID_GAP, P.POD_X0 - P.RUN, P.HINGE_Y, P.HINGE_Z)
    body -= rod_x(P.PIN_FREE / 2, P.POD_X0 - P.RUN, BIG, P.HINGE_Y, P.HINGE_Z)
    return one(cut_holes("tub", body))


# ---------------------------------------------------------------- lid
def lid():
    s = lid_seat(-P.LID_GAP)
    root = P.LID_Z + P.SKIN / 2
    t = P.RIB
    down = P.MOTOR_HALF_Z + P.LID_GAP / 2
    for y in (P.WHEEL_YF, P.WHEEL_YR):
        w = P.AXLE_SLOT / 2 - P.LID_GAP
        s += both(box(P.BAY_X + P.LID_GAP, P.WELL_IN, y - w, y + w, P.BOSS_D / 2 + P.TONGUE_CLEAR, root))
        for dx in P.MOTOR_RIB_X:
            x, h = P.MOTOR_X + dx, P.MOTOR_HALF_Y - P.LID_GAP
            s += both(box(x - t / 2, x + t / 2, y - h, y + h, down, root))
    ex, ey = P.ESC_SIZE[0] / 2 + P.SNUG, P.ESC_SIZE[1] / 2 + P.SNUG
    low = P.ESC_Z
    for sy in (-1, 1):
        s += box(-ex + 2 * t, ex - 2 * t, P.MID_Y + sy * ey, P.MID_Y + sy * (ey + t), low, root)
    s += both(box(ex, ex + t, P.MID_Y - t, P.MID_Y + t, low, root))
    return one(cut_holes("lid", s))


# ---------------------------------------------------------------- forks
def fork():
    """Printed fork at x = 0 in world y, z: knuckle in the cradle slot, shoulder that stops on the cheeks, slot for the tip."""
    body = slab_x(P.FORK_PROFILE, -P.FORK_W / 2, P.FORK_W / 2)
    k = P.KNUCKLE_W / 2
    top, bot = P.NECK_Z
    neck = slab_x([(P.HINGE_Y, P.HINGE_Z + P.KNUCKLE_R), (P.SHOULDER_Y + 1, top), (P.SHOULDER_Y + 1, bot),
                   (P.HINGE_Y, P.HINGE_Z - P.KNUCKLE_R)], -k, k)
    body += neck + rod_x(P.KNUCKLE_R, -k, k, P.HINGE_Y, P.HINGE_Z)
    w = P.TIP_W / 2 + P.LID_GAP / 2
    body -= rod_x(P.PIN_FREE / 2, -P.FORK_W, P.FORK_W, P.HINGE_Y, P.HINGE_Z)
    body -= slab_x(tip_outline(P.LID_GAP / 2), -w, w)
    return one(cut_holes("fork", body))


def tip_outline(gap=0.0):
    pts = P.TIP_PROFILE
    if not gap:
        return pts
    f = bd.offset(bd.make_face(bd.Polyline(*pts, close=True)), gap, kind=bd.Kind.INTERSECTION)
    w = f.faces()[0].outer_wire()
    return [(v.X, v.Y) for v in (e.position_at(0) for e in w.order_edges())]


def fork_tip():
    w = P.TIP_W / 2
    s = slab_x(P.TIP_PROFILE, -w, w)
    y, z = P.TIP_PROFILE[4]                    # the heel under the blade is concave: leave room for the cutter
    heel = s.edges().filter_by(bd.Axis.X).sort_by_distance((0, y, z))[0]
    return one(cut_holes("fork_tip", bd.fillet(heel, P.TIP_HEEL_R)))


def hinge_pin():
    return one(rod_x(P.PIN_D / 2, -P.PIN_X, P.PIN_X))


# ---------------------------------------------------------------- wheels (axle along x, centred)
def tyre():
    h = P.WHEEL_W / 2
    ring = rod_x(P.WHEEL_R, -h, h) - rod_x(P.HUB_R, -h - 1, h + 1)
    return one(bd.fillet([e for e in ring.edges().filter_by(bd.GeomType.CIRCLE) if e.radius > P.HUB_R + 1], P.EDGE_R / 2))


def wheel_hub():
    h = P.WHEEL_W / 2
    r = P.SHAFT_D / 2
    bore = rod_x(r, -h - 1, h + 1) & box(-BIG, BIG, -BIG, BIG, -BIG, r - P.SHAFT_FLAT)
    return one(rod_x(P.HUB_R, -h, h) - bore)


PARTS = {f.__name__: f for f in (tub, lid, fork, fork_tip, hinge_pin, tyre, wheel_hub)}


def build(part: str):
    return PARTS[part]()
