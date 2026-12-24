"""Solids of Diplomatic Embargo (AWS 76), every dimension from params."""
from __future__ import annotations

import build123d as bd

from . import common as C
from . import params as P
from .common import BIG, both, box, one, rod_x, slab_x
from .fasteners import screws
from .screws import cut_holes as _cut

def cut_holes(name, solid):
    return _cut(screws(), name, solid)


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


def tub():
    body = bd.Pos(0, 0, P.BOTTOM) * bd.extrude(plan(), P.TOP - P.BOTTOM)
    body &= slab_x(P.SIDE_PROFILE, -BIG, BIG)
    # bevel on the top front of the cradles
    c = P.CRADLE_BEVEL
    inner = P.FORK_X + P.CRADLE_W / 2 + P.EDGE_R / 2
    body -= slab_x([(P.CRADLE_YF - c, P.TOP), (P.CRADLE_YF + 1, P.TOP - c - 1), (P.CRADLE_YF + 1, P.TOP + 1), (P.CRADLE_YF - c, P.TOP + 1)],
                   -inner, inner)
    body -= both(C.wells(P))
    for x in P.FORK_XS:
        body -= box(x - P.SLOT_W / 2, x + P.SLOT_W / 2, P.FRAME_YF, BIG, -BIG, BIG)
    body -= box(-P.BAY_X, P.BAY_X, P.BAY_YR, P.BAY_YF, P.BOTTOM + P.SKIN, BIG)
    for r in C.tub_ribs(P):
        body += r
    for y in (P.WHEEL_YF, P.WHEEL_YR):
        body -= both(C.axle_slot(P, y))
    body -= C.lid_seat(P)
    body = C.switch_mount(P, body)
    # hinge pins: pressed through the cheeks, each slides in from the right through the pod
    body -= rod_x(P.PIN_BORE / 2, -P.FORK_X - P.CRADLE_W / 2 - P.LID_GAP, P.POD_X0 - P.RUN, P.HINGE_Y, P.HINGE_Z)
    body -= rod_x(P.PIN_FREE / 2, P.POD_X0 - P.RUN, BIG, P.HINGE_Y, P.HINGE_Z)
    return one(cut_holes("tub", body))


# ---------------------------------------------------------------- lid
def lid():
    s = C.lid_seat(P, -P.LID_GAP)
    for r in C.lid_ribs(P):
        s += r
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
    # the slot is open below; its roof corners are bevelled and so are the long edges of the tang
    outline = tip_outline(P.LID_GAP / 2)
    y0, y1 = min(y for y, _ in outline), max(y for y, _ in outline)
    roof = [p for p in outline if p[1] > tip_top(p[0]) - P.LID_GAP]
    slot = slab_x([*sorted(roof), (y1, P.FLOOR), (y0, P.FLOOR)], -w, w)
    body -= bd.chamfer(tang_edges(slot), P.TANG_BEVEL[1])
    return one(cut_holes("fork", body))


def tip_outline(gap=0.0):
    pts = P.TIP_PROFILE
    if not gap:
        return pts
    f = bd.offset(bd.make_face(bd.Polyline(*pts, close=True)), gap, kind=bd.Kind.INTERSECTION)
    w = f.faces()[0].outer_wire()
    return [(v.X, v.Y) for v in (e.position_at(0) for e in w.order_edges())]


def tip_top(y):
    """Height of the tip's upper outline."""
    (y0, z0), (y1, z1), (y2, z2) = P.TIP_PROFILE[:3]
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0) if y < y1 else z1 + (z2 - z1) * (y - y1) / (y2 - y1)


def tang_edges(solid):
    """Upper long edges behind the bend and the edges of the back end, where tang and slot meet."""
    back = min(v.Y for v in solid.vertices())
    out = []
    for e in solid.edges():
        c = e.center()
        side = abs(e.position_at(0).X - e.position_at(1).X) < P.LID_GAP
        if (side and c.Y < P.TIP_PROFILE[1][0] and c.Z > tip_top(c.Y) - P.LID_GAP) or (c.Y < back + P.LID_GAP and c.Z > min(v.Z for v in solid.vertices()) + P.LID_GAP):
            out.append(e)
    return out


def fork_tip():
    w = P.TIP_W / 2
    s = slab_x(P.TIP_PROFILE, -w, w)
    y, z = P.TIP_PROFILE[4]                    # the heel under the blade is concave: leave room for the cutter
    heel = s.edges().filter_by(bd.Axis.X).sort_by_distance((0, y, z))[0]
    s = bd.fillet(heel, P.TIP_HEEL_R)
    return one(cut_holes("fork_tip", bd.chamfer(tang_edges(s), P.TANG_BEVEL[0])))


def hinge_pin():
    return one(rod_x(P.PIN_D / 2, -P.PIN_X, P.PIN_X))


# ---------------------------------------------------------------- wheels (
def tyre():
    return C.tyre(P)


def wheel_hub():
    return C.wheel_hub(P)


PARTS = {f.__name__: f for f in (tub, lid, fork, fork_tip, hinge_pin, tyre, wheel_hub)}


def build(part: str):
    return PARTS[part]()
