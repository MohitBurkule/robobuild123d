"""Hood: crown, plate behind it, bearing cheeks of the gear.

The plan of the crown and the cheeks stands as a tall block on the plate, gets its round foot there, and only then is cut down to
the zig-zag edge, the facets and the slot: so the foot never has to fade out where the crown is low."""

import build123d as bd

from robot.cad.parts_lib import extrude_z, one, rect, rod_x, rod_z, side_profile, span
from robot.cad.rounding import closed_mesh, combined, fillet_at, fills, inside_edges, soften_plan
from robot.cad.servo_lifter import FAR, M2_CLEAR

from . import params as P
from .planes import C, clipped, front_y, links, over_facets, plan_at


def crest():
    """The zig-zag edge of the crown as points (x, y, z) from the left side to the right, without the tower."""
    w, (xv, zv), zp = P.TOWER[0], P.VALLEY, P.PEAK_Z
    out = []
    for s, mid in ((1, P.GEAR_X), (-1, -P.GEAR_X)):          # each side seen as the right one
        lines = ((mid + w, P.SHOULDER_Z), (xv, zv), (P.HALF_W, zp))
        ends = [(x, front_y(z), z) for x, z in lines[:2]]
        x, z = xv, zv
        while (low := plan_at(z)) and x < low[1][0]:         # walk up the front facet to its seam with the corner facet
            x += P.STEP
            z = zv + (zp - zv) * (x - xv) / (P.HALF_W - xv)
        ends += [(x, front_y(z), z), (P.HALF_W, plan_at(zp)[0][1], zp)]
        out.append([(s * x, y, z) for x, y, z in ends])
    return [*reversed(out[1]), *out[0]]


def outline(points):
    return bd.make_face(bd.Polyline(*points, close=True))


def back_wall():
    """Plan of the crown's back, left to right, beyond the sides of the robot: a peak, its seam, valley and tower on each side."""
    pts = [(x, y - (P.CREST if abs(x) <= P.VALLEY[0] else P.CREST_SIDE)) for x, y, _ in crest()]
    return [(-FAR, pts[0][1]), *pts, (FAR, pts[-1][1])]


def block():
    """Tall crown and cheeks on the plate, inside corners rounded."""
    z0, z1, (w, _), wall = P.LID_TOP, P.LID_TOP + P.BASE_T, P.TOWER, back_wall()
    mid = bd.Pos(P.GEAR_X, 0)
    tall = outline([*wall, (FAR, FAR), (-FAR, FAR)]) + mid * rect(-w, w, P.CHEEK_BACK, FAR / 2)
    plate = rect(-FAR, FAR, front_y(z1) - P.BASE_BACK, FAR) + mid * rect(-P.BRIDGE_HW, P.BRIDGE_HW, P.BRIDGE, FAR / 2)
    body = one(extrude_z(soften_plan(plate, P.UPRIGHT_R), z0, z1) + extrude_z(soften_plan(tall, P.UPRIGHT_R), z0, P.AXLE_Z + P.GEAR_R))
    feet = [e @ 0.5 for e in inside_edges(body) if abs((e @ 0.5).Z - z1) < P.STEP]
    return fillet_at(body, feet, P.FOOT_R, checks=(fills, closed_mesh()))


def under_edge():
    """Room under the zig-zag edge and the tower's top, between the sides of the robot, behind the upright front edge; and what is above the slant of the cheeks."""
    w, high = P.TOWER
    edge = outline([*((x, z) for x, _, z in crest()), (P.HALF_W, 0), (-P.HALF_W, 0)]) + rect(P.GEAR_X - w, P.GEAR_X + w, 0, high)
    rise = bd.Plane.XZ * bd.extrude(soften_plan(edge, P.BLEND), FAR, both=True)
    front = outline(C.mirrored_plan([(P.HALF_W, -FAR), *plan_at(P.LID_TOP + P.EDGE_T)]))
    y = front_y(high) - P.CREST - P.TOWER_BACK
    return one(rise & extrude_z(front, 0, FAR)), side_profile([(P.CHEEK_BACK, P.CHEEK_Z), (y, high), (y, FAR), (-FAR, FAR), (-FAR, P.CHEEK_Z)], -FAR, FAR)


def hood():
    """Upper end of the plough with its crown, the plate behind it and the gear's bearing, all in one print on top of the lid."""
    (rise, slant), w = under_edge(), P.TOWER[0]
    body = combined(clipped(one(block() & rise), [slant, *over_facets()]), rod_x(P.BOSS_R, P.GEAR_X - w, P.GEAR_X + w, P.AXLE_Y, P.AXLE_Z))
    inner = P.GEAR_W / 2 + P.SIDE_GAP
    slot = span(P.GEAR_X - inner, P.GEAR_X + inner, P.SLOT_Y, FAR, 0, FAR)
    rear = slot.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0]
    holes = [one(slot.fillet(P.BLEND, rear)), *(rod_z(M2_CLEAR / 2, 0, FAR, *at) for at in (*C.screws[2:], *links()))]
    for hole in [*holes, rod_x(P.AXLE_D / 2 - P.PRESS, -FAR, FAR, P.AXLE_Y, P.AXLE_Z)]:
        body = combined(body, hole, cut=True)
    return body
