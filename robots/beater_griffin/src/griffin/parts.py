"""Every made part, in world coordinates (robot at rest); rotor parts in the beater's own frame."""
import math

import build123d as bd

from . import params as P
from .screws import drill, table, tool


# ---- helpers
def cbox(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def cyl_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def side_face(pts):
    return bd.make_face(bd.Plane.YZ * bd.Polyline(*pts, close=True))


def side_plate(pts, x0, x1):
    """(y, z) outline extruded along x between x0 and x1."""
    x0, x1 = sorted((x0, x1))
    return bd.Pos(x0, 0, 0) * bd.extrude(side_face(pts), x1 - x0, dir=(1, 0, 0))


def plan(pts, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*pts, close=True)), z1 - z0)


def inserts_in(pid):
    return [f for f in table().values() if f["into"] == "insert" and host(f["thread"]) == pid]


def host(ins):
    return "body" if ins.startswith("ins_lid") else f"pod_{ins[-2]}"


def for_side(s, solid):
    return solid if s > 0 else bd.mirror(solid, about=bd.Plane.YZ)


# ---- body
def body_profile(d=0.0):
    """Side view of the tub, inset by d (rear slope offset square to itself)."""
    ys, zs = P.LID_Y0 - P.REAR_Y, P.BODY_TOP - P.REAR_TOP_Z
    k = d * math.hypot(ys, zs)
    f = lambda y: P.REAR_TOP_Z + (y - P.REAR_Y) * zs / ys - k / ys
    y_top = P.REAR_Y + (P.BODY_TOP - P.REAR_TOP_Z) * ys / zs + k / zs
    z0 = P.FLOOR_Z + (P.FLOOR_T if d else 0)
    top = P.BODY_TOP + (1 if d else 0)
    out = [(P.REAR_Y + d, z0), (P.FRONT_Y - d, z0), (P.FRONT_Y - d, top), (y_top, top)]
    return out + ([(y_top, P.BODY_TOP)] if d else []) + [(P.REAR_Y + d, f(P.REAR_Y + d))]


def cheek_face():
    return bd.make_face(bd.Plane.YZ * (
        bd.Polyline((P.CHEEK_BOT_Y, P.CHEEK_BOT_Z), (P.FRONT_Y - P.CHEEK_ROOT, P.FLOOR_Z), (P.FRONT_Y - P.CHEEK_ROOT, P.LID_TOP - P.LID_T),
                    (P.LID_Y1 + P.FIT, P.BODY_TOP), (P.LID_Y1 + P.FIT, P.LID_TOP), (P.CHEEK_TOP_Y, P.LID_TOP))
        + bd.Spline((P.CHEEK_TOP_Y, P.LID_TOP), (P.CHEEK_NOSE_Y, P.AXIS_Z), (P.CHEEK_BOT_Y, P.CHEEK_BOT_Z),
                    tangents=((1, 0), (-1, -0.6)))))


def cheek(seat_r):
    """Right cheek: 5.4 mm plate from the front wall to a round nose. Its outer face is pocketed where the pod covers it;
    a full-thickness seat of radius seat_r carries the motor base or the bearing."""
    f = cheek_face()
    keep = [cyl_x(seat_r, 0, P.FAR, P.AXIS_Y, P.AXIS_Z)] + [cyl_x(P.SCREW_PAD_R, 0, P.FAR, P.POD_SCREW_Y, z) for z in P.POD_SCREW_Z]
    pocket = bd.Pos(P.CHEEK_IN + P.CHEEK_SKIN, 0, 0) * bd.extrude(bd.offset(f, -P.CHEEK_RIM), P.FAR, dir=(1, 0, 0))
    pocket &= cbox(0, 2 * P.FAR, P.FRONT_Y, P.FAR, 0, P.FAR)
    for k in keep:
        pocket -= k
    return bd.Pos(P.CHEEK_IN, 0, 0) * bd.extrude(f, P.BODY_X - P.CHEEK_IN, dir=(1, 0, 0)) - pocket


def lid_boss(y):
    """Screw boss in the corner under the lid; the cone below it prints without support."""
    x, top = P.LID_SCREW_X, P.BODY_TOP
    b = bd.Pos(x, y, top - P.BOSS_L / 2) * bd.Cylinder(P.BOSS_R, P.BOSS_L)
    return b


def ribs():
    """Low locators round battery, receiver and weapon ESC."""
    out = []
    z0, z1 = P.FLOOR_Z, P.IN_Z + P.RIB
    for c in (P.BAT, P.WESC, P.RX):
        (x, y), (l, w, _) = c["at"], c["size"]
        hx, hy, t = l / 2 + P.FIT, w / 2 + P.FIT, P.WALL
        for sx in (1, -1):
            out.append(cbox(x + sx * hx, x + sx * (hx + t), y - hy / 2, y + hy / 2, z0, z1))
    (x, y), (l, w, _) = P.BAT["at"], P.BAT["size"]
    out.append(cbox(x - l / 3, x + l / 3, y + w / 2 + P.FIT, y + w / 2 + P.FIT + P.WALL, z0, z1))
    return out


def body():
    x = P.BODY_X
    b = side_plate(body_profile(), -x, x) - side_plate(body_profile(P.BODY_WALL), -P.IN_X, P.IN_X)
    for r in ribs():
        b += r
    b += cheek(P.MOTOR_SEAT_R) + for_side(-1, cheek(P.BEARING_SEAT_R))
    for y in P.LID_SCREW_Y:
        boss = lid_boss(y) & cbox(0, P.BODY_X, P.LID_Y0, P.FRONT_Y, 0, P.BODY_TOP)
        b += boss + for_side(-1, boss)
    for s in (1, -1):
        b -= cyl_x(P.BUSH_R, s * (P.IN_X - 1), s * (x + 1), P.WHEEL_Y, P.WHEEL_R)
    # phase leads: slot through the cheek beside the motor base, channel in its outer face, hole into the tub
    y_base, h = P.AXIS_Y - P.WMOTOR_LEAD, P.LEAD_H / 2
    b -= cbox(P.CHEEK_IN - 1, x + 1, y_base - P.LEAD_H, y_base, P.LEAD_Z - h, P.LEAD_Z + h)
    b -= cbox(x - P.LEAD_D, x + 1, P.LEAD_IN_Y, y_base, P.LEAD_Z - h, P.LEAD_Z + h)
    b -= cbox(P.IN_X - P.LEAD_D, x + 1, P.LEAD_IN_Y, P.LEAD_IN_Y + P.LEAD_H, P.LEAD_Z - h, P.LEAD_Z + h)
    # bearing bore through the left cheek
    b -= cyl_x(P.BEARING["od"] / 2, -P.CHEEK_IN + 1, -x - 1, P.AXIS_Y, P.AXIS_Z)
    return drill(b, "body", [f["thread"] for f in inserts_in("body")])


def lid():
    l = cbox(-P.LID_X, P.LID_X, P.LID_Y0, P.LID_Y1, P.BODY_TOP + P.GAP, P.LID_TOP)
    l = bd.fillet(l.edges().filter_by(bd.Axis.Z), P.BOSS_R / 2)
    (x, y), (a, b, _) = P.LINK["at"], P.LINK["size"]
    l -= cbox(x - a / 2 - P.LINK_HOLE, x + a / 2 + P.LINK_HOLE, y - b / 2 - P.LINK_HOLE, y + b / 2 + P.LINK_HOLE, 0, P.FAR)
    return drill(l, "lid")


# ---- pods
def pod_solid(d=0.0):
    """Right pod without its pocket: plan outline x side outline, long bevels on the outer edges. d insets the outside."""
    x0, x1 = P.POD_X0 - (1 if d else 0), P.POD_X1 - d
    taper = [(x - d, y - (d if i == len(P.POD_TAPER) - 1 else 0)) for i, (y, x) in enumerate(P.POD_TAPER)]
    p = plan([(x0, P.POD_REAR + d), (x1, P.POD_REAR + d)] + taper + [(x0, taper[-1][1])], -1, P.FAR)
    side = list(P.POD_TOP) + list(P.POD_NOSE) + list(P.POD_BOT)
    f = side_face(side)
    if d:
        f = bd.offset(f, -d)
    p &= bd.extrude(f, P.FAR, dir=(1, 0, 0))
    for (w, h), edge, up in ((P.POD_CH_TOP, P.pod_top, 1), (P.POD_CH_BOT, lambda y: P.POD_BOT[-1][1], -1)):
        p -= long_bevel(w, h, P.POD_X1 - d, lambda y: edge(y) - up * d, up)
    return p


def long_bevel(w, h, x, edge, up):
    """Wedge that cuts the edge where the outer face x meets the top (up = 1) or bottom (-1) line edge(y): w across, h down."""
    ends = []
    for y in (P.POD_REAR - 1, P.FAR):
        z = edge(y)
        tri = [(x + w, y, z - up * 2 * h), (x + w, y, z + up * 2 * h), (x - 2 * w, y, z + up * h)]
        ends.append(bd.Wire.make_polygon([bd.Vector(*q) for q in tri], close=True))
    return bd.Solid.make_loft(ends, True)


def leg():
    return side_plate(P.LEG, *P.LEG_X)


def pod(s, pid):
    o = pod_solid()
    py0, py1 = P.POD_POCKET
    t = P.POD_SKIN
    o -= cbox(P.POD_X0 - 1, P.POD_WALL_X, py0, py1, -1, P.FAR)
    core = pod_solid(t)
    lo = P.POD_X0 + t
    # hollow from below: nose block, rear block, and the outer wall behind its skin
    o -= core & cbox(lo, P.FAR, py1 + t, P.FAR, -1, P.FAR)
    o -= core & cbox(P.POD_WALL_X - 1, P.FAR, py0, py1, -1, P.FAR)
    q = o + leg()
    for z in P.POD_SCREW_Z:
        q += cyl_x(P.BOSS_R, P.POD_X0, P.POD_X0 + P.BOSS_L, P.POD_SCREW_Y, z)
    q = for_side(s, q)
    return drill(q, pid, [f["thread"] for f in inserts_in(pid)])


# ---- wheels
def hub():
    """Right hub: rim, web near the body, boss on the motor's D-shaft."""
    x0, x1, y, z = P.WHEEL_X0, P.WHEEL_X1, P.WHEEL_Y, P.WHEEL_R
    r = P.WHEEL_R - P.TYRE_T
    mid = (x0 + x1) / 2
    h = cyl_x(r, x0, x1, y, z) - cyl_x(r - P.HUB_RIM_T, x0 - 1, mid - P.HUB_WEB_T / 2, y, z) \
        - cyl_x(r - P.HUB_RIM_T, mid + P.HUB_WEB_T / 2, x1 + 1, y, z)
    h += cyl_x(P.HUB_BOSS_R, x0, x1, y, z)
    pitch = (r + P.HUB_BOSS_R) / 2
    for k in range(P.HUB_HOLES):
        a = 2 * math.pi * k / P.HUB_HOLES
        h -= cyl_x(P.HUB_HOLE_R, x0, x1, y + pitch * math.cos(a), z + pitch * math.sin(a))
    bore = cyl_x(P.SHAFT_R, x0 - 1, x1 + 1, y, z) - cbox(x0 - 1, x1 + 1, y - P.SHAFT_R, y + P.SHAFT_R, z + P.SHAFT_FLAT, z + P.WHEEL_R)
    return h - bore


def tyre():
    x0, x1, y, z = P.WHEEL_X0, P.WHEEL_X1, P.WHEEL_Y, P.WHEEL_R
    r = P.WHEEL_R - P.RIB_H
    t = cyl_x(P.WHEEL_R, x0, x1, y, z)
    slot = 2 * math.pi * P.WHEEL_R / P.RIB_N - P.RIB_W
    face = bd.Sketch() + bd.PolarLocations(r + P.RIB_H, P.RIB_N, start_angle=180 / P.RIB_N) * bd.Rectangle(2 * P.RIB_H, slot)
    t -= bd.Pos(x0, y, z) * bd.Rot(0, 90, 0) * bd.extrude(face, x1 - x0)
    return t - cyl_x(P.WHEEL_R - P.TYRE_T, x0 - 1, x1 + 1, y, z)


# ---- beater, drawn flat: x along the axle, z towards the bars, thickness along y
def beater():
    x0, x1, h, w, t = P.BEATER_X0, P.BEATER_X1, P.BEATER_H / 2, P.BAR_W, P.BEATER_T
    web1 = P.BELL_TOP - P.GAP
    far = x0 + P.WEB_T
    g = bd.Rectangle(x1 - x0, 2 * h)
    g = bd.Pos((x0 + x1) / 2, 0) * g
    win = bd.Pos((far + web1 - P.WEB_T) / 2, 0) * bd.RectangleRounded(web1 - P.WEB_T - far, 2 * (h - w), P.WINDOW_R)
    notch = bd.Pos(web1 + P.FAR / 2, 0) * bd.RectangleRounded(P.FAR, 2 * (h - w), P.NOTCH_R)
    b = bd.extrude(bd.Plane.XZ * (g - win - notch), t / 2, both=True)
    e = P.BEVEL
    for k in (1, -1):              # relief behind each striking edge; half-turn symmetric, so it stays balanced
        b -= side_plate([(-k * t / 2, k * h), (-k * (t / 2 - e), k * h), (-k * t / 2, k * (h - e))], x0 - 1, x1 + 1)
    b -= cyl_x(P.AXLE_R, x0 - 1, far + 1, 0, 0)
    return drill_rotor(b, "beater")


def drill_rotor(solid, pid):
    for f in table().values():
        if pid in f["through"] or pid == f["thread"]:
            solid -= bd.Rot(-P.BEATER_POSE, 0, 0) * (bd.Pos(0, -P.AXIS_Y, -P.AXIS_Z) * tool(f)[0])
    return solid


def axle():
    """Turned stub: head outside the bearing, 4 mm journal, end screwed and locked into the beater's web."""
    r, l = P.AXLE_HEAD
    x_head = -P.CHEEK_IN - P.BEARING["w"] - P.GAP
    return cyl_x(P.AXLE_R, x_head, P.BEATER_X0 + P.WEB_T, 0, 0) + cyl_x(r, x_head - l, x_head, 0, 0)


def spacer():
    x0, x1 = -P.CHEEK_IN + P.GAP, P.BEATER_X0 - P.GAP
    return cyl_x(P.SPACER_R, x0, x1, 0, 0) - cyl_x(P.AXLE_R + P.GAP, x0 - 1, x1 + 1, 0, 0)


def bearing():
    b = P.BEARING
    x0, x1 = -P.CHEEK_IN - b["w"], -P.CHEEK_IN
    return cyl_x(b["od"] / 2, x0, x1, P.AXIS_Y, P.AXIS_Z) - cyl_x(b["bore"] / 2, x0 - 1, x1 + 1, P.AXIS_Y, P.AXIS_Z)


def link():
    (x, y), (a, b, h) = P.LINK["at"], P.LINK["size"]
    z = P.LINK["z0"]
    step = 1.0
    return cbox(x - a / 2, x + a / 2, y - b / 2, y + b / 2, z, z + h) - \
        cbox(x - a, x + a, y + b / 2 - step, y + b, z + h * 0.65, z + h + 1)


PARTS = {
    "body": body, "lid": lid, "beater": beater, "axle": axle, "spacer": spacer, "bearing": bearing, "link": link,
    "pod_r": lambda: pod(1, "pod_r"), "pod_l": lambda: pod(-1, "pod_l"),
    "hub_r": hub, "hub_l": lambda: for_side(-1, hub()), "tyre_r": tyre, "tyre_l": lambda: for_side(-1, tyre()),
}
