"""Every made part. Chassis, lids and rod are drawn in world coordinates at rest, the disc plates and hubs in their own frame."""
import math

import build123d as bd

from . import params as P
from .rounding import round_inside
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
                   (P.POD_X1, P.BULGE_Y1), (P.POD_X1 - 1, P.BULGE_Y1)], P.Z_BOT, P.Z_TOP)
    top = bulge.faces().sort_by(bd.Axis.Z)[-1]
    bulge = bd.chamfer(top.edges().filter_by(lambda e: e.center().X > P.POD_X1 + EPS), P.BULGE_EDGE)
    pod = bd.chamfer(pod.edges().filter_by(lambda e: e.center().Y > P.FRONT_Y_IN + EPS and e.center().Z > P.Z_TOP - EPS
                                           and e.center().X < P.POD_X1 - EPS), P.FRONT_EDGE)
    foot = span(P.ARM_X0, P.POD_X0 + EPS, P.SPINE_FRONT_Y - EPS, P.FRONT_Y_IN, P.Z_BOT, P.ARM_FOOT_Z)
    return both(pod + bulge + foot)


# ------------------------------------------------------------------------------------------------ weapon arms
def arm():
    """Right weapon arm, before its bores: stands on the chassis strip, its root reaches back over the spine."""
    g, foot, back = P.FIT, P.ARM_FOOT_Z + P.FIT / 2, P.SPINE_FRONT_Y + P.FIT
    front, deck, tip = P.ARM_TOP[-1][0], P.Z_TOP + P.FIT / 2, P.ARM_TOP[0][0]
    a = side_profile([*P.ARM_TOP, (front, foot), (back, foot), (back, deck), (tip, deck)], P.ARM_X0, P.ARM_X1 - g / 2)
    x = (P.ARM_X0 + P.ARM_X1) / 2
    nose = a.edges().filter_by(lambda e: e.center().Y > P.ARM_TOP[1][0] and e.center().Z > P.ARM_TOP[-1][1] + 1 and abs(e.center().X - x) > 1)
    return bd.chamfer(nose, P.ARM_EDGE)


def lead_point(r):
    """(y, z) at radius r from the weapon axis, in the direction the motor leads leave."""
    a = P.rad(P.LEAD_DEG)
    return P.AXIS_Y - r * math.sin(a), P.AXIS_Z - r * math.cos(a)


def arm_r():
    a = arm() - rod_x(P.BELL_R + P.BELL_GAP, P.ARM_X0 - 1, P.MOTOR_BASE_X, P.AXIS_Y, P.AXIS_Z)
    (y0, z0), (y1, z1) = lead_point(P.BELL_R + P.LEAD_R), P.LEAD_EXIT
    n = math.hypot(y1 - y0, z1 - z0)
    d = bd.Vector(0, (y1 - y0) / n, (z1 - z0) / n)
    lead = bd.Plane(origin=(P.LEAD_X, (y0 + y1) / 2, (z0 + z1) / 2), z_dir=d) * bd.Cylinder(P.LEAD_R, n)
    slot = span(P.ARM_X0 - 1, P.MOTOR_BASE_X, -P.LEAD_SPREAD, P.LEAD_SPREAD, -P.BELL_R - 2 * P.LEAD_R, -P.BELL_R)
    slot = bd.fillet(slot.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0], P.FILLET)
    lead += bd.Pos(0, P.AXIS_Y, P.AXIS_Z) * bd.Rot(-P.LEAD_DEG, 0, 0) * slot
    lead += wire_lane(P.LANE_R_Y0)
    return drill(a - lead, "arm_r", hosts=inserts("ins_arm_r"))


def wire_lane(y0):
    """Groove for motor leads in the arm's outer face, inside corners rounded."""
    lane = span(P.LANE_X, P.ARM_X1 + 2, y0, P.LANE_Y1, *P.LANE_Z)
    return bd.fillet(lane.edges().group_by(bd.Axis.X)[0] + upright(lane).group_by(bd.Axis.X)[0], P.FILLET)


def arm_l():
    x, at = -P.BEARING_X, (P.AXIS_Y, P.AXIS_Z)
    a = arm() - rod_x(P.BEARING_RELIEF_R, 0, x + P.BEARING_RELIEF, *at) - rod_x(P.BEARING_OD / 2, 0, x + P.BEARING_W, *at)
    a -= rod_x(P.BEARING_LIP_R, 0, P.FAR, *at)
    a -= wire_lane(P.SPINE_FRONT_Y - 2)
    return drill(bd.mirror(a, bd.Plane.YZ), "arm_l", hosts=inserts("ins_arm_l"))


# ------------------------------------------------------------------------------------------------ chassis
MOTOR_BACK = P.MOTOR_FACE_X - 2 * P.MOTOR_HALF_L - P.SLIP
FRONT_BAY = P.WHEEL_YF - P.MOTOR_HALF_W - P.SLIP        # bay limits between the motors
REAR_BAY = P.WHEEL_YR + P.MOTOR_HALF_W + P.SLIP


def pod_cavity():
    """Room inside the right pod: motors front and rear, bay between them, side pocket behind the rear motor's leads."""
    x1, z1, half = P.MOTOR_FACE_X + P.SLIP, P.Z_TOP + 1, P.MOTOR_HALF_W + P.SLIP
    zm = -P.MOTOR_HALF_H - 2 * P.FIT / 2
    cav = span(P.POD_X0 - 1, x1, P.WHEEL_YF - half, P.WHEEL_YF + half, zm, z1) + span(MOTOR_BACK, x1, P.WHEEL_YR - half, P.WHEEL_YR + half, zm, z1)
    cav += span(P.POD_X0 - 1, x1, REAR_BAY - EPS, FRONT_BAY + EPS, P.Z_FLOOR, z1)
    cav += span(P.POD_X1 - 2, P.BULGE_X - 2 * P.WALL, -P.BULGE_Y0, P.BULGE_Y0, P.Z_FLOOR, P.LID_BOT)
    cav += span(P.POD_X0 - 1, MOTOR_BACK + 1, P.WHEEL_YR - P.LANE_HALF, REAR_BAY, P.Z_FLOOR, P.LID_BOT)
    return cav - span(0, P.POD_X0 + 1, P.SPINE_FRONT_Y - 1, P.FAR, -P.FAR, P.ARM_FOOT_Z)


def lid_plan(gap=0.0):
    """Lid outline: the pod top, with an ear over the spine for the inner rear screw."""
    x0, x1 = P.POD_X0 + gap, P.POD_X1
    e = P.FRONT_EDGE + gap
    (_, yo), (xi, yi), (xs, ys) = P.REAR_EDGE
    ye = ys + (xs - P.EAR_X) * (P.SPINE_REAR_Y - ys) / (xs - P.SPINE_REAR_X)      # the ear ends flush with the spine's rear edge
    return [(x0, P.FRONT_Y_IN - e), (x1, P.FRONT_Y_IN - e + front_slope() * (x1 - P.POD_X0)), (x1, yo), (xi, yi), (xs, ys),
            (P.EAR_X + gap, ye - gap), (P.EAR_X + gap, P.EAR_Y1 - gap), (x0, P.EAR_TOP_Y - gap)]


def inserts(prefix):
    return [f["thread"] for f in table().values() if str(f["thread"]).startswith(prefix)]


def pod_fittings():
    """Right pod: ribs between the motors and the bay, heels behind the motors, lip beside the arm, lid screw bosses."""
    z0, z1 = P.Z_FLOOR - EPS, P.Z_FLOOR + P.RIB_H_LOW
    heel = span(P.POD_X0, MOTOR_BACK, P.WHEEL_YF - P.HEEL_HALF, P.WHEEL_YF + P.HEEL_HALF, z0, P.HEEL_Z)
    heel += span(P.REAR_EDGE[-1][0], MOTOR_BACK, *P.HEEL_R_Y, z0, P.HEEL_R_Z) & prism(pod_outline(), P.Z_BOT, P.LID_BOT)
    toes = [span(P.TOE_X, P.MOTOR_FACE_X + 1, y, y + d * P.RIB_T, z0, z1) for y, d in ((FRONT_BAY, -1), (REAR_BAY, 1))]
    inside = prism(pod_outline(), P.Z_BOT, P.LID_BOT) + span(P.POD_X1 - 1, P.BULGE_X - 1, -P.BULGE_Y0 - 4, P.BULGE_Y0 + 4, P.Z_BOT, P.LID_BOT)
    bosses = sum_of([rod_z(P.BOSS, P.LID_BOSS_Z, P.LID_BOT, x, y) for x, y in P.LID_SCREWS]) & inside
    return sum_of([heel, *toes, bosses])


def chassis():
    b = body() - both(pod_cavity())
    y0, y1 = P.SPINE_CAVITY
    b -= span(-P.POD_X0 - 1, P.POD_X0 + 1, y0, y1, P.Z_FLOOR, P.SPINE_ROOF)
    b -= span(-P.POD_X0, -P.LANE_X, y1 - 1, P.SPINE_FRONT_Y + 1, P.LANE_Z[0], P.SPINE_ROOF)       # lane on into the left arm
    lids = prism(lid_plan(), P.LID_BOT, P.Z_TOP + 1)
    b -= both(lids)
    slot = span(P.POD_X1 - 1, P.POD_X1 + P.LID_GAP, -P.BULGE_Y1, P.BULGE_Y1, P.LID_BOT, P.Z_TOP + 1)
    slot += span(P.POD_X1, P.FAR, -P.FAR, -P.BULGE_Y0, P.LID_BOT, P.FAR) + span(P.POD_X1, P.FAR, P.BULGE_Y0, P.FAR, P.LID_BOT, P.FAR)
    b -= both(slot + span(P.POD_X1, P.FAR, -P.FAR, P.FAR, P.RIM_Z, P.FAR))      # a thick rim only where the bulge is full width
    b += both(pod_fittings())
    for y, d in ((FRONT_BAY, -1), (REAR_BAY, 1)):                                                 # battery stops, left pod
        b += span(-P.MOTOR_X - 5, -P.MOTOR_X + 6, y, y + d * P.RIB_T, P.Z_FLOOR - EPS, P.Z_FLOOR + P.RIB_H_LOW)
    x = P.BAT_AT[0] - P.BAT_SIZE[1] / 2 - P.FIT
    b += sum_of([span(x - P.WALL, x, P.BAT_AT[1] + s * P.BAT_STOP - P.BAT_STOP_L / 2, P.BAT_AT[1] + s * P.BAT_STOP + P.BAT_STOP_L / 2,
                      P.Z_FLOOR - EPS, P.Z_FLOOR + P.RIB_H_LOW) for s in (1, -1)])
    for s in (1, -1):
        x, y = P.SWITCH_AT
        post = rod_z(P.POST_R, P.Z_BOT, P.SWITCH_SEAT_Z, x + s * P.SWITCH_HOLE, y)
        b += post & span(-P.FAR, P.FAR, REAR_BAY, P.POST_FRONT, P.Z_BOT, P.Z_TOP)
    (x, y), (w, d) = P.SWITCH_AT, P.SWITCH_BODY
    w, d = w / 2 + P.SWITCH_SLIP, d / 2 + P.SWITCH_SLIP
    b -= span(x - w, x + w, y - d, y + d, P.Z_FLOOR, P.SWITCH_SEAT_Z + 1)
    r = P.SHAFT_R + P.RUN
    for s in (1, -1):                                   # drive shafts drop in from above
        for y in (P.WHEEL_YF, P.WHEEL_YR):
            b -= rod_x(r, s * (P.MOTOR_FACE_X - 1), s * (P.POD_X1 + 1), y, 0)
            b -= span(s * (P.MOTOR_FACE_X - 1), s * (P.POD_X1 + 1), y - r, y + r, 0, P.LID_BOT + EPS)
    for x in (-P.HOLE_PITCH, 0, P.HOLE_PITCH):
        b -= rod_z(P.HOLE_R, P.Z_TOP - P.HOLE_DEPTH, P.Z_TOP + 1, x, P.HOLE_Y)
    return drill(b, "chassis", hosts=inserts("ins_lid") + inserts("ins_sw"))


def sum_of(items):
    out = items[0]
    for i in items[1:]:
        out += i
    return out


# ------------------------------------------------------------------------------------------------ lids
def lid(side):
    s = prism(lid_plan(P.LID_GAP), P.LID_BOT, P.Z_TOP)
    s -= span(*P.LID_POCKET_X, *P.LID_POCKET_Y, P.LID_BOT - 1, P.LID_BOT + P.LID_POCKET)      # thinned over the battery
    if side > 0:
        s -= span(*P.SWITCH_WINDOW, P.LID_BOT - 1, P.Z_TOP + 1)
    else:
        s = bd.mirror(s, bd.Plane.YZ)
    return drill(s, "lid_r" if side > 0 else "lid_l")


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
