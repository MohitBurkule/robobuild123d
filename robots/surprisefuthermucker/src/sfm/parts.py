"""Every made part. Chassis, lids and rod are drawn in world coordinates at rest, the disc plates and hubs in their own frame."""
import math

import build123d as bd

from . import params as P
from .rounding import one, round_inside
from .screws import drill, table, tool

EPS = 0.01


def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def prism(points, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def side_profile(points, x0, x1):
    """(y, z) outline extruded along x."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def rounded_inside(shape, clear=()):
    """Every straight square inside corner filled with a quarter round, except where it would touch a body of `clear`."""
    return bd.Part(round_inside(one(shape), P.COVE, clear=clear).wrapped)


def bought():
    """Boxes round the bought parts that sit in the chassis."""
    def box(at, size, z0):
        return bd.Pos(at[0], at[1], z0 + size[2] / 2) * bd.Box(*size)

    motor = (2 * P.MOTOR_HALF_L, 2 * P.MOTOR_HALF_W, 2 * P.MOTOR_HALF_H)
    turned = lambda s: (s[1], s[0], s[2])
    out = [box((s * P.MOTOR_X, y), motor, -P.MOTOR_HALF_H) for s in (1, -1) for y in (P.WHEEL_YF, P.WHEEL_YR)]
    low = P.Z_FLOOR + P.FIT / 2
    return [b.solid() for b in [*out, box(P.BAT_AT, turned(P.BAT_SIZE), low), box(P.RX_AT, turned(P.RX_SIZE), P.RX_FLOOR + P.FIT / 2)]]


def upright(part, limits=None):
    """Upright edges, optionally only those whose (x, y) passes `limits`."""
    es = part.edges().filter_by(bd.Axis.Z)
    return es if limits is None else es.filter_by(lambda e: limits(e.center().X, e.center().Y))


# ------------------------------------------------------------------------------------------------ outlines
def front_slope():
    return (P.FRONT_Y - P.FRONT_Y_IN) / (P.POD_X1 - P.POD_X0)


def pod_outline():
    """Right pod in plan, without the bulge: toed front edge, rear edge running into the spine."""
    return [*P.REAR_EDGE[::-1], (P.POD_X1, P.FRONT_Y), (P.POD_X0, P.FRONT_Y_IN), (P.POD_X0, P.SPINE_FRONT_Y), (0, P.SPINE_FRONT_Y),
            (0, P.SPINE_REAR_Y), (P.SPINE_REAR_X, P.SPINE_REAR_Y)]


def body():
    """Pods, spine and bulges, solid."""
    pod = prism(pod_outline(), P.Z_BOT, P.Z_TOP)
    bulge = prism([(P.POD_X1 - 1, -P.BULGE_Y1), (P.POD_X1, -P.BULGE_Y1), (P.BULGE_X, -P.BULGE_Y0), (P.BULGE_X, P.BULGE_Y0),
                   (P.POD_X1, P.BULGE_Y1), (P.POD_X1 - 1, P.BULGE_Y1)], P.Z_BOT, P.LID_BOT)
    top = bulge.faces().sort_by(bd.Axis.Z)[-1]
    bulge = bd.chamfer(top.edges().filter_by(lambda e: e.center().X > P.POD_X1 + EPS), P.BULGE_EDGE)
    pod = bd.chamfer(pod.edges().filter_by(lambda e: e.center().Y > P.FRONT_Y_IN + EPS and e.center().Z > P.Z_TOP - EPS
                                           and e.center().X < P.POD_X1 - EPS), P.FRONT_EDGE)
    foot = span(P.ARM_X0, P.POD_X0 + EPS, P.SPINE_FRONT_Y - EPS, P.FRONT_Y_IN, P.Z_BOT, P.ARM_FOOT_Z)
    return both(pod + bulge + foot)


# ------------------------------------------------------------------------------------------------ weapon arms
def at_yz(edge, y, z):
    c = edge.center()
    return math.hypot(c.Y - y, c.Z - z) < EPS


def arm():
    """Right weapon arm, before its bores: stands on the chassis strip, its root reaches back over the spine."""
    g, foot, back = P.FIT, P.ARM_FOOT_Z + P.FIT / 2, P.SPINE_FRONT_Y + P.FIT
    front, deck, tip = P.ARM_TOP[-1][0], P.Z_TOP + P.FIT / 2, P.ARM_TOP[0][0]
    a = side_profile([*P.ARM_TOP, (front, foot), (back, foot), (back, deck), (tip, deck)], P.ARM_X0, P.ARM_X1 - g / 2)
    along = a.edges().filter_by(bd.Axis.X)
    a = bd.fillet([e for e in along if at_yz(e, *P.ARM_TOP[-1])], P.NOSE_ROUND)
    a = bd.chamfer([e for e in a.edges().filter_by(bd.Axis.X) if at_yz(e, back, foot)], P.LID_BEVEL)
    outer = P.ARM_X1 - g / 2
    a = bd.chamfer([e for e in a.edges().filter_by(bd.Axis.Y) if abs(e.center().X - outer) + abs(e.center().Z - foot) < EPS], P.LID_BEVEL)
    x = (P.ARM_X0 + P.ARM_X1) / 2
    nose = a.edges().filter_by(lambda e: e.center().Y > P.ARM_TOP[1][0] and e.center().Z > P.ARM_TOP[-1][1] + 1 and abs(e.center().X - x) > 1)
    return bd.chamfer(nose, P.ARM_EDGE)


def rounded(box, axis, r=P.FILLET, side=None):
    """Box with its edges along `axis` rounded; `side` = (axis, 0 or -1) keeps only those on that side."""
    edges = box.edges().filter_by(axis)
    return bd.fillet(edges if side is None else edges.group_by(side[0])[side[1]], r)


def lead_chute():
    """(y, z) outline of the way down for the phase leads: a slot under the motor's base rim, then straight down to the lane."""
    a, half, lo, hi = P.rad(P.LEAD_DEG), P.LEAD_SPREAD, P.BELL_R, P.BELL_R + 2 * P.LEAD_R
    at = lambda r, t: (P.AXIS_Y - r * math.sin(a) - t * math.cos(a), P.AXIS_Z - r * math.cos(a) + t * math.sin(a))
    front, back = at(hi, -half), at(hi, half)
    z = P.LANE_Z[0] + P.FILLET
    return [at(lo, half), at(lo, -half), front, (front[0], z), (back[0], z), back]


def arm_r():
    """Motor arm: the three phase leads leave the motor down and back, drop through the arm and turn into the pod."""
    chute = lead_chute()
    x0, x1 = P.LEAD_X - P.LEAD_R, P.LEAD_X + P.LEAD_R
    cut = side_profile(chute, P.ARM_X0 - 1, x1)
    cut = bd.fillet(cut.faces().sort_by(bd.Axis.X)[-1].edges(), P.COVE) - span(P.ARM_X0 - 2, x0, -P.FAR, P.FAR, -P.FAR, chute[2][1])
    cut += sunk(span(x0, P.ARM_X1 + 2, chute[4][0], P.LANE_Y1, *P.LANE_Z))
    cut += wire_lane(P.LANE_R_Y0)
    room = rod_x(P.BELL_R + P.BELL_GAP, P.ARM_X0 - 1, P.MOTOR_BASE_X, P.AXIS_Y, P.AXIS_Z)
    cut += bd.fillet(room.faces().sort_by(bd.Axis.X)[-1].edges(), P.COVE)
    return drill(rounded_inside(arm() - cut), "arm_r", hosts=inserts("ins_arm_r"))


def sunk(box):
    """Pocket cutter that is open towards +x, every other edge rounded."""
    return bd.fillet([e for g in box.edges().group_by(bd.Axis.X)[:-1] for e in g], P.COVE)


def wire_lane(y0):
    """Groove for motor leads in the arm's outer face, inside corners rounded."""
    return sunk(span(P.LANE_X, P.ARM_X1 + 2, y0, P.LANE_Y1, *P.LANE_Z))


def arm_l():
    x, at = -P.BEARING_X, (P.AXIS_Y, P.AXIS_Z)
    a = arm() - rod_x(P.BEARING_RELIEF_R, 0, x + P.BEARING_RELIEF, *at) - rod_x(P.BEARING_OD / 2, 0, x + P.BEARING_W, *at)
    a -= rod_x(P.BEARING_LIP_R, 0, P.FAR, *at)
    a -= wire_lane(P.SPINE_FRONT_Y - 2) + sunk(span(P.LANE_X, P.ARM_X1 + 2, *P.LANE_LOW_Y, P.LANE_LOW_Z, P.LANE_Z[1]))
    return drill(bd.mirror(rounded_inside(a), bd.Plane.YZ), "arm_l", hosts=inserts("ins_arm_l"))


# ------------------------------------------------------------------------------------------------ chassis
MOTOR_BACK = P.MOTOR_FACE_X - 2 * P.MOTOR_HALF_L - P.MOTOR_SIDE
FRONT_BAY = P.WHEEL_YF - P.MOTOR_HALF_W - P.MOTOR_SIDE        # bay limits between the motors
REAR_BAY = P.WHEEL_YR + P.MOTOR_HALF_W + P.MOTOR_SIDE


def pod_cavity(side):
    """Room inside a pod (drawn on the right): motors front and rear, the bay between them, the leads' way behind each motor."""
    x1, z1, half = P.MOTOR_FACE_X + P.MOTOR_SIDE, P.Z_TOP + 1, P.MOTOR_HALF_W + P.MOTOR_SIDE
    zm = P.Z_FLOOR
    cav = sum_of([span(MOTOR_BACK, x1, y - half, y + half, zm, z1) for y in (P.WHEEL_YF, P.WHEEL_YR)])
    cav += span(P.POD_X0 - 1, MOTOR_BACK + 1, P.WHEEL_YF - half, P.WHEEL_YF + half, P.ARM_FOOT_Z, z1)
    if side > 0:
        cav += span(P.POD_X0 - 1, x1, REAR_BAY - EPS, FRONT_BAY + EPS, P.RX_FLOOR, z1)
        cav += span(P.POD_X0 - 1, x1, REAR_BAY - EPS, P.RX_FLOOR_Y, P.Z_FLOOR, z1)
        cav += span(P.POD_X1 - 2, P.BULGE_X - 2 * P.WALL, -P.BULGE_Y0, P.BULGE_Y0, P.RX_FLOOR, P.LID_BOT)
    else:
        cav += span(P.POD_X0 - 1, x1, REAR_BAY - EPS, FRONT_BAY + EPS, P.Z_FLOOR, z1)
        cav += span(P.POD_X1 - 2, P.BULGE_X - 2 * P.WALL, -P.BULGE_Y0, P.BULGE_Y0, P.Z_FLOOR, P.LID_BOT)
    cav += span(P.LEAD_BAY_X, MOTOR_BACK + 1, P.WHEEL_YR - P.LEAD_BAY_Y, P.LEAD_BAY_TOP, P.Z_FLOOR, P.LID_BOT)
    cav -= span(0, P.POD_X0, P.SPINE_FRONT_Y - 1, P.FAR, -P.FAR, P.ARM_FOOT_Z)
    return cav if side > 0 else bd.mirror(cav, bd.Plane.YZ)


def lid_plan(gap=0.0):
    """Lid outline: the pod top, with an ear over the spine for the inner rear screw."""
    x0, x1 = P.POD_X0 + gap, P.POD_X1
    e = P.FRONT_EDGE + P.FRONT_RIM + gap
    (_, yo), (xi, yi), (xs, ys) = P.REAR_EDGE
    ye = ys + (xs - P.EAR_X) * (P.SPINE_REAR_Y - ys) / (xs - P.SPINE_REAR_X)      # the ear ends flush with the spine's rear edge
    return [(x0, P.FRONT_Y_IN - e), (x1, P.FRONT_Y_IN - e + front_slope() * (x1 - P.POD_X0)), (x1, yo), (xi, yi), (xs, ys),
            (P.EAR_X + gap, ye - gap), (P.EAR_X + gap, P.EAR_Y1 - gap), (x0, P.EAR_TOP_Y - gap)]


def lid_block(gap, z0, z1):
    """Lid (or its seat): the plan above with the inside corner of its ear rounded."""
    block = prism(lid_plan(gap), z0, z1)
    ear = [e for e in upright(block) if math.hypot(e.center().X - P.EAR_X - gap, e.center().Y - P.EAR_Y1 + gap) < EPS]
    root = [e for e in upright(block) if math.hypot(e.center().X - P.POD_X0 - gap, e.center().Y - P.EAR_TOP_Y + gap) < EPS]
    return bd.fillet(ear + root, P.COVE)


def ramped(pocket):
    """Shallow pocket whose sides slope out, so no square step is left in the lid."""
    top = pocket.faces().sort_by(bd.Axis.Z)[-1]
    low = bd.Pos(0, 0, -P.LID_POCKET) * top.face()
    return bd.loft([low, bd.Pos(0, 0, 0) * bd.offset(top.face(), -P.LID_POCKET_RAMP)])


def inserts(prefix):
    return [f["thread"] for f in table().values() if str(f["thread"]).startswith(prefix)]


def pod_fittings():
    """Right pod: square blocks for the two outer lid screws, which also stop the gearboxes, and the inner screw's boss."""
    inner, *outer = P.LID_SCREWS
    x1 = P.POD_X1 - 1
    out = []
    for _, y in outer:
        far = FRONT_BAY if y > 0 else REAR_BAY
        out.append(span(P.BLOCK_X, x1, y - math.copysign(P.BLOCK_L / 2, y), far, P.Z_FLOOR - EPS, P.LID_BOT))
    boss = rod_z(P.BOSS, P.LID_BOSS_Z, P.LID_BOT, *inner) & prism(pod_outline(), P.Z_BOT, P.LID_BOT)
    return sum_of([boss, *out])


def chassis():
    b = body() - pod_cavity(1) - pod_cavity(-1)
    y0, y1 = P.SPINE_CAVITY
    b -= span(-P.POD_X0, P.POD_X0, y0, y1, P.RX_FLOOR, P.SPINE_ROOF)
    b -= span(-P.POD_X0, -P.LANE_X, P.EAR_TOP_Y + 1, P.SPINE_FRONT_Y + 1, *P.LANE_Z)       # lane on into the left arm
    lids = lid_block(0.0, P.LID_BOT, P.Z_TOP + 1)
    b -= both(lids)
    _, ear = lid_plan()[4:6]
    b -= both(prism([ear, (ear[0], ear[1] + P.EAR_TRIM), (ear[0] - P.EAR_TRIM, ear[1] + P.EAR_TRIM)], P.LID_BOT, P.Z_TOP + 1))
    _, ear = lid_plan()[4:6]
    b -= both(prism([ear, (ear[0], ear[1] + P.EAR_TRIM), (ear[0] - P.EAR_TRIM, ear[1] + P.EAR_TRIM)], P.LID_BOT, P.Z_TOP + 1))
    slot = span(P.POD_X1 - 1, P.POD_X1 + P.LID_GAP, -P.BULGE_Y1, P.BULGE_Y1, P.LID_BOT, P.Z_TOP + 1)
    slot += span(P.POD_X1, P.FAR, -P.FAR, -P.BULGE_Y0, P.LID_BOT, P.FAR) + span(P.POD_X1, P.FAR, P.BULGE_Y0, P.FAR, P.LID_BOT, P.FAR)
    b += both(pod_fittings())
    for y in (P.WHEEL_YF - P.MOTOR_HALF_W - P.SLIP - P.RIB_T, P.WHEEL_YR + P.MOTOR_HALF_W + P.SLIP):      # battery stops, left pod
        b += span(-P.MOTOR_X - 5, -P.MOTOR_X + 6, y, y + P.RIB_T, P.Z_FLOOR - EPS, P.Z_FLOOR + P.RIB_H_LOW)
    x = P.BAT_AT[0] - P.BAT_SIZE[1] / 2 - P.FIT
    b += sum_of([span(x - P.WALL, x, P.BAT_AT[1] + s * P.BAT_STOP - P.BAT_STOP_L / 2, P.BAT_AT[1] + s * P.BAT_STOP + P.BAT_STOP_L / 2,
                      P.Z_FLOOR - EPS, P.Z_FLOOR + P.RIB_H_LOW) for s in (1, -1)])
    for s in (1, -1):
        x, y = P.SWITCH_AT
        post = rod_z(P.POST_R, P.Z_BOT, P.SWITCH_SEAT_Z, x + s * P.SWITCH_HOLE, y)
        post += span(x, P.POD_X1 - 1, REAR_BAY, P.POST_FRONT, P.Z_BOT, P.SWITCH_SEAT_Z) if s > 0 else post
        b += post & span(-P.FAR, P.FAR, REAR_BAY, P.POST_FRONT, P.Z_BOT, P.Z_TOP)
    (x, y), (w, d) = P.SWITCH_AT, P.SWITCH_BODY
    b -= span(x - P.SWITCH_PINS[0], x + P.SWITCH_PINS[0], REAR_BAY, P.POST_FRONT + 1, P.Z_FLOOR, P.SWITCH_PINS[1])
    w, d = w / 2 + P.SWITCH_SLIP, d / 2 + P.SWITCH_SLIP
    b -= span(x - w, x + w, y - d, y + d, P.Z_FLOOR, P.SWITCH_SEAT_Z + 1)
    r = P.SHAFT_R + P.RUN
    for s in (1, -1):                                   # drive shafts drop in from above
        for y in (P.WHEEL_YF, P.WHEEL_YR):
            b -= rod_x(r, s * (P.MOTOR_FACE_X - 1), s * (P.POD_X1 + 1), y, 0)
            b -= span(s * (P.MOTOR_FACE_X - 1), s * (P.POD_X1 + 1), y - r, y + r, 0, P.LID_BOT + EPS)
    for x in (-P.HOLE_PITCH, 0, P.HOLE_PITCH):
        b -= rod_z(P.HOLE_R, P.Z_TOP - P.HOLE_DEPTH, P.Z_TOP + 1, x, P.HOLE_Y)
    edge = [e for e in b.edges().filter_by(bd.Axis.X) if at_yz(e, P.SPINE_FRONT_Y, P.Z_TOP)]
    b = bd.chamfer(edge, P.LID_BEVEL)              # clears the round under the arm roots
    return drill(rounded_inside(b, bought()), "chassis", hosts=inserts("ins_lid") + inserts("ins_sw"))


def sum_of(items):
    out = items[0]
    for i in items[1:]:
        out += i
    return out


# ------------------------------------------------------------------------------------------------ lids
def lid(side):
    s = lid_block(P.LID_GAP, P.LID_BOT, P.Z_TOP)
    low = s.edges().group_by(bd.Axis.Z)[0]
    s = bd.chamfer([e for e in low if e.center().Y > P.LID_POCKET_Y[1] or e.center().X < P.POD_X0], P.LID_BEVEL)
    pocket = rounded(span(*P.LID_POCKET_X, *P.LID_POCKET_Y, P.LID_BOT, P.LID_BOT + P.LID_POCKET), bd.Axis.Z, P.LID_POCKET_RAMP + P.FILLET)
    s -= ramped(pocket)
    if side > 0:
        s -= rounded(span(*P.SWITCH_WINDOW, P.LID_BOT - 1, P.Z_TOP + 1), bd.Axis.Z)
    else:
        s = bd.mirror(s, bd.Plane.YZ)
    return drill(rounded_inside(s), "lid_r" if side > 0 else "lid_l")


# ------------------------------------------------------------------------------------------------ weapon (disc frame)
def disc_face():
    half = list(P.DISC_HALF)
    pts = half + [(-y, -z) for y, z in half]
    outer = bd.make_face(bd.Polyline(*pts, close=True))
    n, teeth = len(half), {0, 1}
    corner = {i: pts[i] for i in range(2 * n)}
    near = lambda v, i: math.hypot(v.X - corner[i][0], v.Y - corner[i][1]) < EPS
    core = bd.make_face(bd.Polyline(*[q for i, q in enumerate(pts) if i % n not in P.DISC_WINDOW_SKIP], close=True))
    window = bd.offset(core, -P.DISC_BAND, kind=bd.Kind.INTERSECTION)
    window -= bd.Rot(0, 0, P.DISC_WEB_DEG) * bd.Rectangle(P.FAR, P.DISC_WEB) + bd.Circle(P.DISC_HUB_R)
    window = bd.fillet(window.vertices(), P.DISC_ROUND)
    outer = bd.fillet([v for v in outer.vertices() if any(near(v, i) for i in corner if i % n not in teeth and i % n != n - 1)], P.DISC_NOSE)
    outer = bd.fillet([v for v in outer.vertices() if any(near(v, i) for i in (n - 1, 2 * n - 1))], P.DISC_ROUND)
    outer = bd.fillet([v for v in outer.vertices() if any(near(v, i) for i in corner if i % n in teeth)], P.DISC_TOOTH_ROUND)
    return outer - window - bd.Circle(P.DISC_BORE_R)


def plate(outer=False):
    """One disc lamination, x from 0 to its thickness; the outer one is counterbored for the bell screw heads."""
    p = bd.extrude(bd.Plane.YZ * disc_face(), P.PLATE_T)
    for f in table().values():
        if "plate_0" in f["through"]:
            h = tool(f)[1].hole
            x, y, z = 0, f["at"][1] - P.AXIS_Y, f["at"][2] - P.AXIS_Z
            p -= rod_x(h["clearance_d"] / 2, -1, P.PLATE_T + 1, y, z)
            if outer:
                p -= rod_x(h["cbore_d"] / 2, -1, h["cbore_depth"], y, z)
    return p


def rod():
    return rod_x(P.ROD_R, P.ROD_X0, P.ROD_X1, 0, 0)


def collar():
    """Tube on the rod: passes the bell screw heads and ends at the bearing's inner ring, so the rotor cannot leave the motor."""
    head = P.DISC_X1 - P.DISC_T - P.HEAD_CLEAR
    return rod_x(P.COLLAR_R, P.BEARING_X + P.COLLAR_GAP, head, 0, 0) - rod_x(P.ROD_R, -P.FAR, P.FAR, 0, 0)


# ------------------------------------------------------------------------------------------------ wheels (axle frame, right side)
def hub():
    x0, x1 = 0.0, P.WHEEL_X1 - P.WHEEL_X0
    h = rod_x(P.HUB_CORE_R, x0, x1) + rod_x(P.HUB_R, x0, x0 + P.FLANGE_T) + rod_x(P.HUB_R, x1 - P.FLANGE_T, x1)
    h += rod_x(P.BOSS_R, P.POD_X1 + P.BOSS_GAP - P.WHEEL_X0, x0)
    ri, ro, depth = P.HUB_POCKET
    h -= rod_x(ro, -1, depth) - rod_x(ri, -2, depth + 1)
    slot = bd.SlotOverall(P.SPOKE_HOLE_L, P.SPOKE_HOLE_W)
    slot = bd.extrude(bd.Plane.YZ * bd.Pos(0, P.SPOKE_HOLE_R) * slot, P.FAR, both=True)
    for k in range(P.SPOKE_HOLES):
        h -= bd.Rot(P.SPOKE_HOLE_PHASE - 90 + 360 * k / P.SPOKE_HOLES, 0, 0) * slot
    r = P.SHAFT_R + P.PRESS
    end = P.MOTOR_FACE_X + 9 + P.RUN - P.WHEEL_X0
    return h - (rod_x(r, -P.FAR, end) & span(-P.FAR, P.FAR, -P.FAR, P.FAR, -P.FAR, P.SHAFT_FLAT + 0.1))


def tyre():
    x0, x1 = P.FLANGE_T, P.WHEEL_X1 - P.WHEEL_X0 - P.FLANGE_T
    t = rod_x(P.TYRE_R - P.RIB_H, x0, x1)
    w = math.pi * P.TYRE_R / P.RIBS
    rib = span(x0, x1, -w / 2, w / 2, P.TYRE_R - 2 * P.RIB_H, P.TYRE_R)
    for k in range(P.RIBS):
        t += bd.Rot(360 * k / P.RIBS, 0, 0) * rib
    return t - rod_x(P.HUB_CORE_R, -1, x1 + 1)


def mirrored(fn):
    return lambda: bd.mirror(fn(), bd.Plane.YZ)


PARTS = {"chassis": chassis, "lid_r": lambda: lid(1), "lid_l": lambda: lid(-1), "arm_r": arm_r, "arm_l": arm_l, "plate": plate, "plate_outer": lambda: plate(True), "rod": rod, "collar": collar,
         "hub_r": hub, "hub_l": mirrored(hub), "tyre_r": tyre, "tyre_l": mirrored(tyre)}
