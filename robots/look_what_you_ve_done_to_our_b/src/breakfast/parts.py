"""One function per made part. Wheels and brackets are in their own frame, all else in world coordinates."""
import math

import build123d as bd
import numpy as np
import trimesh
from scipy.spatial import ConvexHull

from robot import geom

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def rounded(r, z0, z1, x, y):
    """Upright rod with a rounded top end: a blind hole without a sharp bottom."""
    rod = rod_z(r, z0, z1, x, y)
    return rod.solids()[0].fillet(P.BLEND, rod.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[-1:])


def concave(solid):
    """Straight and curved inside edges of a solid."""
    eps = P.EDGE_MATCH
    owner = {}
    for f in solid.faces():
        for e in f.edges():
            key = tuple(round(c, 3) for c in (*(e @ 0.5), *e.bounding_box().size, e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    out = []
    for e, faces in owner.values():
        if len(faces) == 2:
            p = e @ 0.5
            n1, n2 = (f.normal_at(p) for f in faces)
            c = n1.dot(n2)
            # a point just ahead of the first face and just behind the second: in the material only at an inside corner
            if c < P.SMOOTH and solid.is_inside(p + (n1 - n2 * (c + (1 - P.SMOOTH) * 2)) * eps):
                out.append(e)
    return out


def chains(edges):
    """Edges grouped by shared end points."""
    out = []
    for e in edges:
        ends = {tuple(round(c, 2) for c in e @ t) for t in (0, 1)}
        touching = [g for g in out if g[0] & ends]
        out = [g for g in out if g not in touching]
        out.append((ends.union(*(g[0] for g in touching)), sum((g[1] for g in touching), [e])))
    return [g[1] for g in out]


def closed(solid):
    """True when the verifier's mesh of the solid has no open edge."""
    return trimesh.Trimesh(*geom.tessellate(solid, geom.FINE), process=True).is_watertight


def filleted(solid, mids, r):
    """The solid with its edges at `mids` rounded, or None when the kernel or the mesh refuses every radius near r."""
    edges = [e for e in solid.edges() if any((e @ 0.5 - m).length < P.EDGE_MATCH for m in mids)]
    for nudge in P.NUDGES if edges else ():
        try:
            out = solid.fillet(r * nudge, edges)
        except Exception:  # noqa: BLE001 - the kernel gives no reason
            continue
        if out.is_valid and len(out.solids()) == 1 and closed(out.solids()[0]):
            return out.solids()[0]
    return None


def blend(solid, pick, r=None):
    """Round the inside edges that `pick` accepts: chain by chain, halving a chain the kernel refuses."""
    todo = [[e @ 0.5 for e in c] for c in chains([e for e in concave(solid) if pick(e)])]
    while todo:
        mids = todo.pop(0)
        out = filleted(solid, mids, r or P.BLEND)
        if out is not None:
            solid = out
        elif len(mids) > 1:
            todo += [mids[:len(mids) // 2], mids[len(mids) // 2:]]
    return solid


def upright(e):
    return e.geom_type == bd.GeomType.LINE and abs(e.tangent_at(0.5).Z) > 0.99


def planes_of(points):
    """Planes (nx, ny, nz, d), n.p + d <= 0 inside, of the convex hull of `points`, one per flat face."""
    out = []
    for p in ConvexHull(np.asarray(points, float)).equations:
        if not any(np.allclose(p, q, atol=1e-6) for q in out):
            out.append(p)
    return out


def convex(planes):
    """Solid bounded by half spaces."""
    part = bd.Box(*[4 * P.WHEEL_OUT] * 3)
    for *n, d in planes:
        part = bd.split(part, bd.Plane(tuple(-d * c for c in n), z_dir=tuple(n)), keep=bd.Keep.BOTTOM)
    return part


def inset(planes, gaps):
    """The same planes moved inwards by gaps(normal)."""
    return [(*n[:3], n[3] + gaps(n[:3])) for n in planes]


# ------------------------------------------------------------------------------------------------ outer shape
def block_points():
    """Front end block, right and left: deck corners, belly corners."""
    out_x, front_x, front_y = P.BLOCK_TOP
    low_x, mid, tip = P.BLOCK_LOW
    h = P.HALF_H
    ys = (P.NOTCH_Y, P.NOTCH_Y + P.BLUNT)
    right = [(out_x, y, h) for y in ys] + [(low_x, y, -h) for y in ys] + [(front_x, front_y, h), (*mid, -h)]
    # the lip: the ramp ends in a small upright face, not a knife edge
    y0, z0 = P.ramp(1 - P.LIP / (2 * h))
    edge = (y0 - tip[1]) / (mid[1] - tip[1])
    x0 = tip[0] + (mid[0] - tip[0]) * edge
    right += [(x0, y0, -h), (tip[0] + (front_x - tip[0]) * P.LIP / (2 * h), y0, z0)]
    return right + [(-x, y, z) for x, y, z in right]


def is_ramp(n):
    return n[1] > 0.3 and n[2] > 0.3


def end_cavity():
    """Room inside the front end block, open to the belly."""
    def gaps(n):
        if n[2] < -0.9:
            return -P.EPS
        return P.DECK_T if n[2] > 0.9 else P.RAMP_T if is_ramp(n) else P.WALL
    return convex(inset(planes_of(block_points()), gaps))


def ramp_limit():
    """Everything behind the inside of the ramp: keeps the waist cavity and the posts under the skin."""
    y0, z0 = P.ramp(0)
    y1, z1 = P.ramp(1)
    back = P.RAMP_T / math.sin(math.radians(P.RAMP_DEG))
    pts = [(-P.NOTCH_Y, z0), (y0 - back, z0), (y1 - back, z1), (-P.NOTCH_Y, z1)]
    face = bd.Plane.YZ * bd.make_face(bd.Polyline(*pts, close=True))
    return bd.Pos(-P.WHEEL_OUT, 0, 0) * bd.extrude(face, 2 * P.WHEEL_OUT)


def turned(part):
    """The rear end is the front end turned over about the X axis."""
    return bd.Rot(180, 0, 0) * part


def outer():
    h = P.HALF_H
    block = convex(planes_of(block_points()))
    y = P.NOTCH_Y + P.EPS
    return span(-P.WAIST, P.WAIST, -y, y, -h, h) + block + turned(block)


def rear_cavity():
    """Room inside the rear block, closed by the turned-over ramp below."""
    def gaps(n):
        if n[2] < -0.9:                      # becomes the deck
            return P.DECK_T
        return P.WALL if n[2] > 0.9 else P.RAMP_T if is_ramp(n) else P.WALL
    blunt = (0, 1, 0, -P.REAR_IN)             # cuts the sharp corner between deck and ramp square, so it can be rounded
    return turned(convex(inset(planes_of(block_points()), gaps) + [blunt]))


def waist_cavity():
    w, h = P.WAIST - P.WALL, P.HALF_H
    deep = P.NOTCH_Y + P.WALL + P.EPS
    front = span(-w, w, 0, deep, -h - P.EPS, P.DECK_Z) & ramp_limit()
    front += span(-w, w, 0, P.NOTCH_IN, -h - P.EPS, -h + P.EPS)
    rear = turned(span(-w, w, 0, deep, -P.DECK_Z, h) & ramp_limit())
    return front + rear + span(-w, w, -P.NOTCH_IN, 0, -h - P.EPS, 0)


# ------------------------------------------------------------------------------------------------ body
def bracket_screws():
    return [(sx * P.DECK_SCREW_X, sy * P.AXLE_Y + e * P.BRACKET_PITCH / 2)
            for sx in (1, -1) for sy in (1, -1) for e in (1, -1)]


def switch_screws():
    return [(P.SWITCH_X + s * P.SW_PITCH / 2, P.SWITCH_Y) for s in (1, -1)]


def motor_seats():
    """Right-hand side: ribs over each motor and a stop behind it, hanging from the deck."""
    top, seat = P.DECK_Z + P.EPS, P.MOTOR_H / 2 + P.FIT
    out = None
    for y in (P.AXLE_Y, -P.AXLE_Y):
        for x in (P.MOTOR_BACK + 2.75 * P.STOP_W, P.DECK_SCREW_X):          # the outer one joins the two screw bosses
            rib = span(x - P.RIB / 2, x + P.RIB / 2, y - P.MOTOR_W / 2, y + P.MOTOR_W / 2, seat, top)
            out = rib if out is None else out + rib
        x1 = P.MOTOR_BACK - P.FIT
        out += span(x1 - P.RIB, x1, y - P.STOP_W - P.EPS, y, -P.MOTOR_H / 4, top)
    return out


def esc_rack():
    """Hangs from the deck: end posts and side fences round the ESC, which also stop the battery from lifting."""
    top, low, edge = P.DECK_Z + P.EPS, P.BAT_TOP + P.FIT, P.ESC_L / 2 + P.FIT
    side = P.ESC_W / 2 + P.FIT
    out = None
    for s in (1, -1):
        for part in (span(-P.STOP_W / 2, P.STOP_W / 2, s * edge, s * (edge + P.RIB), low, top),
                     span(-P.STOP_W / 2, P.STOP_W / 2, s * (edge - P.RIB), s * (edge + P.EPS), P.ESC_TOP + P.FIT, top),
                     span(s * side, s * (side + P.RIB), -P.STOP_W, P.STOP_W, P.ESC_Z, top)):
            out = part if out is None else out + part
    return out


def body():
    """Deck, walls, ramps and end blocks in one print, deck down on the bed. Open below for the base plate."""
    shell = one(outer() - end_cavity() - rear_cavity() - waist_cavity())
    # the wheel notches, and room for the rounded inside corners of the belly plate
    shell = blend(shell, upright)
    corner = rounded(P.BLEND + P.FIT, -P.HALF_H - P.EPS, P.BASE_Z + P.FIT + P.BLEND, P.WAIST - P.WALL, P.NOTCH_Y + P.WALL)
    shell = one(shell - both(corner))
    room = P.DECK_Z + P.EPS
    inner = both(motor_seats()) + esc_rack()
    for x, y in bracket_screws():
        inner += rod_z(P.BOSS_R, P.LEG_TOP, room, x, y)
    for x, y in P.BASE_SCREWS:
        inner += rod_z(P.BOSS_R, P.BASE_Z, room, x, y)
    half = P.SW_L / 2 + P.EPS
    inner += span(P.SWITCH_X - half, P.SWITCH_X + half, P.SWITCH_Y - P.SW_W / 2 - P.EPS, P.BLOCK_TOP[2], P.SW_SEAT, room)
    shell = one(shell + (inner & outer()))
    shell = blend(shell, upright, P.BLEND_UP)
    shell = blend(shell, lambda e: abs((e @ 0.5).Z - P.DECK_Z) < P.FIT)
    slot = bd.Pos(P.SWITCH_X, P.SWITCH_Y, 0) * bd.extrude(bd.RectangleRounded(*P.SW_SLOT, 1.0), P.HALF_H + P.EPS)
    shell -= slot
    for x, y in bracket_screws() + switch_screws():
        shell -= rod_z(P.M2_CLEAR / 2, 0, P.HALF_H + P.EPS, x, y)
    for x, y in P.BASE_SCREWS:
        shell -= rounded(P.INSERT_R, P.BASE_Z - P.EPS, P.BASE_Z + P.BASE_SCREW_L, x, y)
    for y in (P.AXLE_Y, -P.AXLE_Y):
        w0, w1 = P.WAIST - P.WALL - P.EPS, P.WAIST + P.EPS
        slot = rod_x(P.SHAFT_SLOT / 2, w0, w1, y) + span(w0, w1, y - P.SHAFT_SLOT / 2, y + P.SHAFT_SLOT / 2, -P.HALF_H - P.EPS, 0)
        shell -= both(slot)
    return one(shell)


# ------------------------------------------------------------------------------------------------ base plate
def base():
    """Flat belly plate inside the walls, countersunk M2 screws into the body's posts, ribs either side of the battery."""
    low_x, mid, tip = P.BLOCK_LOW
    w, gap = P.WAIST - P.WALL - P.FIT, P.BASE_INSET
    y0 = P.NOTCH_Y + P.WALL + P.FIT
    far = (low_x - gap, y0)
    turn = (mid[0] - gap, mid[1] - gap / 2)
    cut = far[0] - P.PLATE_CORNER
    slope = (turn[1] - far[1]) / (turn[0] - far[0])
    right = [(w, -P.NOTCH_IN + P.FIT), (w, y0), (cut, y0), (cut, far[1] + slope * (cut - far[0])), turn, (tip[0] - gap, tip[1] - gap)]
    pts = right + [(-x, y) for x, y in reversed(right)]
    plate = bd.Pos(0, 0, -P.HALF_H) * bd.extrude(bd.make_face(bd.Polyline(*pts, close=True)), P.BASE_T)
    plate = blend(plate.solids()[0], upright)
    side = P.BAT_W / 2 + P.FIT
    for s in (1, -1):
        for y in (1, -1):
            plate += span(s * side, s * (side + P.RIB), y * P.STOP_W * 2, y * P.STOP_W * 3.5, P.BASE_Z - P.EPS, P.BAT_Z)
        plate += span(-P.STOP_W, P.STOP_W, s * (P.BAT_L / 2 + P.FIT), s * (P.BAT_L / 2 + P.FIT + P.RIB), P.BASE_Z - P.EPS, P.BAT_Z)
    for x, y in P.BASE_SCREWS:
        plate -= rod_z(P.M2_CLEAR / 2, -P.HALF_H - P.EPS, P.BASE_Z + P.EPS, x, y)
        k = (P.CSK_D - P.M2_CLEAR) / 2
        plate -= bd.Pos(x, y, -P.HALF_H + k / 2) * bd.Cone(P.CSK_D / 2, P.M2_CLEAR / 2, k)
    return one(plate)


# ------------------------------------------------------------------------------------------------ small parts
def bracket():
    """Motor clamp, motor axis at the origin along X: a U under the gearbox, legs up to the deck bosses."""
    low = -P.MOTOR_H / 2 - P.FIT
    leg = None
    for s in (1, -1):
        y = s * P.BRACKET_PITCH / 2
        part = rod_z(P.BOSS_R, low - P.RIB, P.LEG_TOP, 0, y)
        part += span(-P.BOSS_R, P.BOSS_R, s * P.BRACKET_SIDE, y, low - P.RIB, P.LEG_TOP)
        leg = part if leg is None else leg + part
    leg += span(-P.BOSS_R, P.BOSS_R, -P.BRACKET_PITCH / 2, P.BRACKET_PITCH / 2, low - P.RIB, low)
    leg -= span(-P.DECK_SCREW_X, P.DECK_SCREW_X, -P.BRACKET_SIDE, P.BRACKET_SIDE, low, P.HALF_H)
    for s in (1, -1):
        leg -= rod_z(P.INSERT_R, -P.HALF_H, P.LEG_TOP + P.EPS, 0, s * P.BRACKET_PITCH / 2)
    return one(leg)


def ramp_skin():
    """Clear polycarbonate sheet taped on the front ramp."""
    (y0, z0), (y1, z1) = P.ramp(P.SKIN_TOP), P.ramp(1)
    n = (math.sin(math.radians(P.RAMP_DEG)), math.cos(math.radians(P.RAMP_DEG)))
    pts = [(y0, z0), (y1, z1), (y1 + n[0] * P.SKIN_T, z1 + n[1] * P.SKIN_T), (y0 + n[0] * P.SKIN_T, z0 + n[1] * P.SKIN_T)]
    return one(bd.Pos(-P.SKIN_X, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*pts, close=True)), 2 * P.SKIN_X))


# ------------------------------------------------------------------------------------------------ wheels (axle on X, outside at +X)
def hub():
    """Red three-spoke hub, D bore pressed on the motor shaft."""
    half = P.WHEEL_W / 2
    part = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half - P.EPS, half + P.EPS)
    part += rod_x(P.BOSS_HUB_R, -half, half - P.SPOKE_IN)
    x1 = half - P.SPOKE_IN
    spoke = span(x1 - P.SPOKE_T, x1, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, P.HUB_R - P.RIM_T / 2)
    for k in range(3):
        part += bd.Rot(120 * k, 0, 0) * spoke
    part = blend(one(part), lambda e: e.geom_type == bd.GeomType.LINE and abs(e.tangent_at(0.5).X) > 0.99, P.SPOKE_FLARE)
    r = P.SHAFT["dia"] / 2 + P.BORE_FIT
    return one(part - (rod_x(r, -half - P.EPS, half) & span(-half - P.EPS, half, -r, P.FLAT_Z + P.BORE_FIT, -r, r)))


def tyre():
    half = P.WHEEL_W / 2
    return one(rod_x(P.WHEEL_R, -half, half) - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {"body": body, "base": base, "bracket": bracket, "ramp_skin": ramp_skin, "hub_r": hub, "hub_l": mirrored(hub), "tyre": tyre}
