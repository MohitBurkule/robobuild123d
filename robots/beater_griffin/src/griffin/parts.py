"""Every made part, in world coordinates (robot at rest); rotor parts in the beater's own frame."""
import math

import build123d as bd

from robot.cad.parts_lib import plan_profile as plan, rod_x as cyl_x, span as cbox

from . import params as P
from .screws import drill, table


# ---- helpers
def side_face(pts):
    return bd.make_face(bd.Plane.YZ * bd.Polyline(*pts, close=True))


def side_plate(pts, x0, x1):
    """(y, z) outline extruded along x between x0 and x1."""
    x0, x1 = sorted((x0, x1))
    return bd.Pos(x0, 0, 0) * bd.extrude(side_face(pts), x1 - x0, dir=(1, 0, 0))


def inserts_in(pid):
    return [f for f in table().values() if f.thread == "insert" and host(f.into) == pid]


def host(ins):
    """Part an insert sits in: the rear lid screws' in the tub, the tongue screws' in the cheeks."""
    _, what, tail = ins.split("_")
    return "body" if what == "lid" else f"{what}_{tail[0]}"


def for_side(s, solid):
    return solid if s > 0 else bd.mirror(solid, about=bd.Plane.YZ)


def notches(solid):
    """Inside corners sharper than CORNER_TURN."""
    faces = {}
    for f in solid.faces():
        for e in f.edges():
            faces.setdefault(e, []).append(f)
    out = []
    for e, pair in faces.items():
        if len(pair) != 2:
            continue
        p = e.position_at(0.5)
        n1, n2 = (f.normal_at(p) for f in pair)
        if n1.get_angle(n2) < P.CORNER_TURN:
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not pair[0].is_inside(p + u * P.EPS, P.EPS / 10):
            u = u * -1
        if u.dot(n2) > P.EPS:
            out.append(e)
    return out


def soften(part, loads=(), r=P.CORNER_R):
    """Round every inside corner of a print in one kernel call; edges the kernel refuses together are found by halving, those
    nearest the loaded points first."""
    solid = part.solids()[0]
    far = lambda e: min(((e.center() - bd.Vector(*q)).length for q in loads), default=0)

    def rounded(group):
        try:
            new = solid.fillet(r, group)
        except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
            return None
        return new if new.is_valid and len(new.solids()) == 1 else None

    best, taken, queue = solid, [], [sorted(notches(solid), key=far)]
    while queue:
        group = queue.pop(0)
        new = rounded(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
        elif group:
            LEFT.append((r, tuple(round(c, 1) for c in group[0].position_at(0.5))))
    return best if r < P.CORNER_R else soften(best, loads, r * P.CORNER_RETRY)


LEFT = []          # corners the kernel would not round, for debugging


# ---- body
def back_line(depth):
    """z of the sloped back `depth` below its outer face, as a function of y; the lid's tail and the tub share it."""
    ys, zs = P.LID_Y0 - P.REAR_Y, P.BODY_TOP - P.REAR_TOP_Z
    return lambda y: P.REAR_TOP_Z + ((y - P.REAR_Y) * zs - depth * math.hypot(ys, zs)) / ys


def back_y(depth, z):
    line = back_line(depth)
    return P.REAR_Y + (z - line(P.REAR_Y)) / (line(1) - line(0))


def back_normal():
    """Unit (y, z) square to the sloped back, pointing into the robot."""
    ys, zs = P.LID_Y0 - P.REAR_Y, P.BODY_TOP - P.REAR_TOP_Z
    return zs / math.hypot(ys, zs), -ys / math.hypot(ys, zs)


def body_profile():
    """Side view of the tub; its walls stop under the lid and its tail."""
    d = P.LID_T + P.GAP
    return [(P.REAR_Y, P.FLOOR_Z), (P.FRONT_Y, P.FLOOR_Z), (P.FRONT_Y, P.BODY_TOP), (back_y(d, P.BODY_TOP), P.BODY_TOP),
            (P.REAR_Y, back_line(d)(P.REAR_Y))]


def lid_profile():
    """Side view of the lid: flat plate, then the tail that follows the back, cut off square."""
    z0, (ny, nz) = P.BODY_TOP + P.GAP, back_normal()
    return [(P.LID_Y1, z0), (P.LID_Y1, P.LID_TOP), (P.LID_Y0, P.LID_TOP), (P.LID_Y0, P.BODY_TOP), (P.REAR_Y, P.REAR_TOP_Z),
            (P.REAR_Y + P.LID_T * ny, P.REAR_TOP_Z + P.LID_T * nz), (back_y(P.LID_T, z0), z0)]


def cheek_face():
    """Side view of the part of the cheek in front of the tub."""
    y0 = P.FRONT_Y + P.GAP
    return bd.make_face(bd.Plane.YZ * (
        bd.Polyline((P.CHEEK_BOT_Y, P.CHEEK_BOT_Z), (y0, P.FLOOR_Z), (y0, P.LID_TOP), (P.CHEEK_TOP_Y, P.LID_TOP))
        + bd.Spline((P.CHEEK_TOP_Y, P.LID_TOP), (P.CHEEK_NOSE_Y, P.AXIS_Z), (P.CHEEK_BOT_Y, P.CHEEK_BOT_Z),
                    tangents=((1, 0), (-1, -0.6)))))


def milled(y0, y1, z0, z1, x0):
    """Cutter for a pocket from depth x0 outwards, its upright corners and floor edge rounded."""
    face = bd.Pos((y0 + y1) / 2, (z0 + z1) / 2) * bd.RectangleRounded(y1 - y0, z1 - z0, P.UPRIGHT_R)
    t = bd.extrude(bd.Plane.YZ.offset(x0) * face, P.FAR).solids()[0]
    return t.fillet(P.CORNER_R, [e for e in t.edges() if abs(e.center().X - x0) < P.EPS])


def cheek(s, pid):
    """Cheek plate, printed flat on its inner face so the layers lie square to the axle, with a tongue that bolts inside the tub."""
    c = bd.Pos(P.CHEEK_IN, 0, 0) * bd.extrude(cheek_face(), P.CHEEK_T, dir=(1, 0, 0))
    c = soften(c + cbox(P.CHEEK_IN, P.TONGUE_X1, P.TONGUE_Y0, P.FRONT_Y + 1, P.IN_Z + P.TONGUE_LIFT, P.BODY_TOP))
    if s > 0:
        # phase leads: slot beside the motor base, channel in the outer face, window into the tub
        y1, zz = P.AXIS_Y - P.WMOTOR_LEAD, (P.LEAD_Z - P.LEAD_H / 2, P.LEAD_Z + P.LEAD_H / 2)
        for ya, yb, x in ((y1 - P.LEAD_H, y1, 0), (P.LEAD_IN_Y[0], y1, P.CHEEK_IN + P.LEAD_SKIN), (*P.LEAD_IN_Y, 0)):
            c -= milled(ya, yb, *zz, x)
    else:
        for box in P.CHEEK_POCKETS:
            c -= milled(*box, P.CHEEK_IN + P.CHEEK_SKIN)
        c -= cyl_x(P.BEARING_LIP_R, 0, P.FAR, P.AXIS_Y, P.AXIS_Z)
        c -= cyl_x(P.BEARING["od"] / 2, 0, P.CHEEK_IN + P.BEARING["w"], P.AXIS_Y, P.AXIS_Z)
    return drill(for_side(s, c), pid, [f.into for f in inserts_in(pid)])


def lid_boss(y):
    """Block in the rear corner under the lid; it runs into the side wall."""
    return cbox(P.LID_SCREW_X - P.BOSS_R, P.BODY_X, y - P.BOSS_R, y + P.BOSS_R, P.BODY_TOP - P.BOSS_L, P.BODY_TOP)


def ribs():
    """Low locators round battery, receiver and weapon ESC."""
    out = []
    z0, z1 = P.FLOOR_Z, P.IN_Z + P.RIB
    for c, sides in ((P.BAT, (1, -1)), (P.WESC, (-1,)), (P.RX, (1, -1))):
        (x, y), (l, w, _) = c["at"], c["size"]
        hx, hy, t = l / 2 + P.FIT, w / 2 + P.FIT, P.WALL
        for sx in sides:
            out.append(cbox(x + sx * hx, x + sx * (hx + t), y - hy / 2, y + hy / 2, z0, z1))
    (x, y), (l, w, _) = P.BAT["at"], P.BAT["size"]
    out.append(cbox(x - l / 3, x + l / 3, y + w / 2 + P.FIT, y + w / 2 + P.FIT + P.WALL, z0, z1))
    return out


def body():
    x = P.BODY_X
    b = side_plate(body_profile(), -x, x)
    knee = [e for e in b.edges().filter_by(bd.Axis.X) if abs(e.center().Z - P.BODY_TOP) < P.EPS and e.center().Y < 0]
    b = bd.fillet(knee, P.UPRIGHT_R + P.FIT)      # clears the rounded inside of the lid's bend
    b = b \
        - cbox(-P.IN_X, P.IN_X, P.REAR_Y + P.BODY_WALL, P.FRONT_Y - P.BODY_WALL, P.IN_Z, P.FAR)
    y, (ny, nz) = P.REAR_Y + P.REAR_LAND, back_normal()      # blunt the thin inner edge of the rear wall's sloped top
    z = back_line(P.LID_T + P.GAP)(y)
    b -= side_plate([(y, z), (y + 2 * P.BODY_WALL * ny, z + 2 * P.BODY_WALL * nz), (y + 2 * P.BODY_WALL * ny, P.BODY_TOP)], -P.IN_X, P.IN_X)
    for r in ribs():
        b += r
    y = P.LID_SCREW_Y[1]
    boss = lid_boss(y) & side_plate(body_profile(), 0, P.BODY_X)
    b += boss + for_side(-1, boss)
    tx, ty = P.TONGUE_X1 + P.GAP, P.TONGUE_Y0 - P.FIT
    pad = plan([(P.IN_X + P.EPS, ty - P.TONGUE_RAMP), (tx, ty), (tx, P.FRONT_Y), (P.IN_X + P.EPS, P.FRONT_Y)], P.FLOOR_Z, P.BODY_TOP)
    b += pad + for_side(-1, pad)
    for s in (1, -1):
        b -= cbox(s * (P.CHEEK_IN - P.GAP), s * tx, P.FRONT_Y - 2 * P.BODY_WALL, P.FRONT_Y + 1, P.IN_Z, P.FAR)
        b -= cbox(s * (tx - P.EPS), s * P.FAR, P.FRONT_Y - P.WALL_STEP, P.FAR, P.IN_Z, P.FAR)
    b = soften(b)
    for s in (1, -1):              # open slot: the gearmotor drops in from above with its shaft through the wall
        x = (s * (P.IN_X - 1), s * (P.BODY_X + 1))
        b -= cyl_x(P.BUSH_R, *x, P.WHEEL_Y, P.WHEEL_R)
        b -= cbox(*x, P.WHEEL_Y - P.BUSH_R, P.WHEEL_Y + P.BUSH_R, P.WHEEL_R, P.FAR)
        w, z = P.BUSH_R + P.WALL_STEP, P.BODY_TOP      # flare for the rounded roots of the lid's shutters
        b -= side_plate([(P.WHEEL_Y - w, z), (P.WHEEL_Y + w, z), (P.WHEEL_Y, z - w)], *x)
    return drill(b, "body", [f.into for f in inserts_in("body")])


def lid():
    l = side_plate(lid_profile(), -P.LID_X, P.LID_X)
    x, z, w = P.BODY_X - P.BODY_WALL, P.SHUTTER_Z, P.BUSH_R - P.FIT
    for s in (1, -1):              # shutters: close the slots the gearmotors drop in through and hold the motors down
        l += cbox(s * x, s * P.BODY_X, P.WHEEL_Y - w, P.WHEEL_Y + w, z, P.LID_TOP)
    for s in (1, -1):              # room for the cheeks' rounded shoulders
        l -= cbox(s * (P.CHEEK_IN - P.FIT), s * P.FAR, P.LID_Y1 - P.WALL_STEP, P.FAR, 0, P.FAR)
    (x, y), (a, b) = P.LINK["at"], P.LINK["size"]
    l -= bd.Pos(x, y, 0) * bd.extrude(bd.RectangleRounded(a + 2 * P.LINK_HOLE, b + 2 * P.LINK_HOLE, P.CORNER_R - P.EPS), P.FAR)
    return drill(soften(l), "lid")


# ---- pods
def pod_solid(d=0.0):
    """Right pod without its pocket: plan outline x side outline, long bevels on the outer edges. d > 0 gives its hollow: skin d
    outside, open below behind the nose and towards the cheek."""
    x0, x1 = (0 if d else P.POD_X0), P.POD_X1 - d
    taper = [(x - d, y - (d if i == len(P.POD_TAPER) - 1 else 0)) for i, (y, x) in enumerate(P.POD_TAPER)]
    p = plan([(x0, P.POD_REAR + d), (x1, P.POD_REAR + d)] + taper + [(x0, taper[-1][1])], -1, P.FAR)
    corner = [e for e in p.edges().filter_by(bd.Axis.Z) if (e.center() - bd.Vector(x1, P.POD_REAR + d, e.center().Z)).length < P.EPS]
    p = p.solids()[0].fillet(P.POD_REAR_R - d, corner)
    f = bd.make_face(bd.Polyline(*P.POD_TOP, *P.POD_NOSE, *P.POD_BOT, close=True))
    if d:
        far, back = 2 * P.FAR, P.POD_REAR + d
        f = bd.offset(f, -d)
        f -= bd.Pos(P.POD_OPEN_Y + far / 2, P.POD_FILL_Z - far / 2) * bd.Rectangle(far, far)
        f += bd.Pos((P.POD_OPEN_Y + back) / 2, P.POD_FILL_Z / 2) * bd.Rectangle(P.POD_OPEN_Y - back, P.POD_FILL_Z + 2)
        f = bd.offset(bd.offset(f, -P.UPRIGHT_R), P.UPRIGHT_R)
    p &= bd.extrude(bd.Plane.YZ * bd.Sketch(f.faces()), P.FAR)
    for (w, h), rear, edge, up in ((P.POD_CH_TOP, 1, P.pod_top, 1), (P.POD_CH_BOT, P.POD_CH_BOT_REAR, lambda y: P.POD_BOT[-1][1], -1)):
        p -= long_bevel(w, h, rear, P.POD_X1 - d, lambda y: edge(y) - up * d, up)
    return p


def long_bevel(w, h, rear, x, edge, up):
    """Wedge that cuts the edge where the outer face x meets the top (up = 1) or bottom (-1) line edge(y): w across, h down
    at the nose tip, `rear` times that at the rear end."""
    ends, nose = [], P.POD_TAPER[-1][0]
    for y in (P.POD_REAR - 1, P.FAR):
        z, share = edge(y), 1 + (rear - 1) * (nose - y) / (nose - P.POD_REAR)
        a, b = share * w, share * h
        tri = [(x + a, y, z - up * 2 * b), (x + a, y, z + up * 2 * b), (x - 2 * a, y, z + up * b)]
        ends.append(bd.Wire.make_polygon([bd.Vector(*q) for q in tri], close=True))
    return bd.Solid.make_loft(ends, True)


def leg():
    return side_plate(P.LEG, *P.LEG_X)


def pod(s, pid):
    py0, py1 = P.POD_POCKET
    t = P.POD_SKIN
    hollow = pod_solid(t)
    nose = hollow & cbox(0, P.FAR, py1 + t, P.FAR, -1, P.FAR)
    for z, top in zip(P.POD_SCREW_Z, (P.POD_SCREW_Z[0] + P.BOSS_R, P.FAR)):      # screw blocks; the upper one runs into the top skin
        nose -= cbox(0, P.FAR, 0, P.POD_SCREW_Y + P.BOSS_R, z - P.BOSS_R, top)
    wheel = (hollow & cbox(P.POD_WALL_X - 1, P.FAR, py0, py1, -1, P.FAR)) + cbox(P.POD_X0 - 1, P.POD_WALL_X, py0, py1, -1, P.FAR)
    q = pod_solid() - nose - wheel + leg()
    q = soften(q, [(P.POD_X0, P.POD_SCREW_Y, z) for z in P.POD_SCREW_Z] + [(P.POD_X0, *P.POD_REAR_SCREW)])
    q = for_side(s, q)
    return drill(q, pid, [f.into for f in inserts_in(pid)])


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
        if pid in f.through or pid == f.into:
            solid -= bd.Rot(-P.BEATER_POSE, 0, 0) * (bd.Pos(0, -P.AXIS_Y, -P.AXIS_Z) * f.cutter())
    return solid


def axle():
    """Turned stub, fitted from outside: head on the bearing's inner race, 4 mm journal, end screwed and locked into the beater's web."""
    r, l = P.AXLE_HEAD
    x_head = -P.CHEEK_IN - P.BEARING["w"] - P.GAP
    return cyl_x(P.AXLE_R, x_head, P.BEATER_X0 + P.WEB_T, 0, 0) + cyl_x(r, x_head - l, x_head, 0, 0)


def spacer():
    x0, x1 = -P.CHEEK_IN + P.GAP, P.BEATER_X0 - P.GAP
    return cyl_x(P.SPACER_R, x0, x1, 0, 0) - cyl_x(P.AXLE_R + P.GAP, x0 - 1, x1 + 1, 0, 0)


def band():
    """Label: a strip wrapped once round the motor bell."""
    r, (x0, x1) = P.BELL_R + P.GAP / 2, P.BAND_X
    return cyl_x(r + P.BAND_T, x0, x1, 0, 0) - cyl_x(r, x0 - 1, x1 + 1, 0, 0) - cbox(x0 - 1, x1 + 1, 0, 2 * r, -P.BAND_SEAM / 2, P.BAND_SEAM / 2)


def bearing():
    b, x1 = P.BEARING, -P.CHEEK_IN
    x0 = x1 - b["w"]
    return cyl_x(b["od"] / 2, x0, x1, P.AXIS_Y, P.AXIS_Z) - cyl_x(b["bore"] / 2, x0 - 1, x1 + 1, P.AXIS_Y, P.AXIS_Z)


PARTS = {
    "body": body, "lid": lid, "beater": beater, "axle": axle, "spacer": spacer, "band": band, "bearing": bearing,
    "cheek_r": lambda: cheek(1, "cheek_r"), "cheek_l": lambda: cheek(-1, "cheek_l"),
    "pod_r": lambda: pod(1, "pod_r"), "pod_l": lambda: pod(-1, "pod_l"),
    "hub_r": hub, "hub_l": lambda: for_side(-1, hub()), "wheel_r": tyre, "wheel_l": lambda: for_side(-1, tyre()),
}
