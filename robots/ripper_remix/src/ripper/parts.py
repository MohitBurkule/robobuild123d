"""Ripper Remix manufactured parts, built in world coordinates at rest (floor Z = 0)."""
import math
from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.cad.rounding import at_mid

from . import params as P

soften = partial(rounding.soften, min_turn=rounding.NOTCH_TURN)

BIG = 300.0
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


# ------------------------------------------------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def prism(yz, x0, x1):
    face = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in yz], close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def rod(at, direction, r, length, back=0.0):
    d = bd.Vector(*direction)
    return bd.Plane(origin=bd.Vector(*at) - d * back, z_dir=d) * bd.Cylinder(r, length + back, align=MIN)


def x_rod(x0, x1, yz, r):
    return rod((x0, *yz), (1, 0, 0), r, x1 - x0)


def post(xy, r, z0, z1):
    return rod((*xy, z0), (0, 0, 1), r, z1 - z0)


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def side(xy, s):
    return (s * xy[0], xy[1])


def plane3(a, b, c):
    """(point, outward normal) of the plane through three corners; outward = away from the middle of the robot."""
    a, b, c = (bd.Vector(*q) for q in (a, b, c))
    n = (b - a).cross(c - a).normalized()
    inside = bd.Vector(0, P.WHEEL_Y if a.Y < P.SC_T[1] - 1 else P.SC_T[1], 0)
    return (a, n if n.dot(a - inside) > 0 else -n)


def convex(planes, t=0.0):
    """Solid bounded by the planes, each moved inwards by t, and by the centre plane (a little across it)."""
    solid = box(-P.FUSE, BIG / 2, -BIG, BIG, -BIG, BIG)
    for point, n in planes:
        solid = bd.split(solid, bd.Plane(origin=bd.Vector(*point) - bd.Vector(*n) * t, z_dir=n), keep=bd.Keep.BOTTOM)
    return solid


# -------------------------------------------------------------------------------------------------- outer facets
def pod_planes():
    """(upper body, lower flare) of the faceted pod. Each is convex; the crease between them is the inside corner of the photo."""
    p6, p8, e = P.PD_6, P.PD_8, P.PD_E
    front = ((0, P.CORE_FRONT, 0), (0, 1, 0))
    rear = ((0, P.PD_REAR, 0), (0, -1, 0))
    top = ((0, 0, P.PD_TOP), (0, 0, 1))
    vent = plane3((P.PD_TOP_X, P.PD_TOP_Y, P.PD_TOP), (P.PD_TOP_X, P.PD_REAR, P.PD_TOP), p6)
    ramp = plane3(p6, (0, *p6[1:]), (0, P.PD_TOP_Y, P.PD_TOP))
    upper = [front, rear, top, vent, ramp, ((P.PD_SIDE, 0, 0), (1, 0, 0)), plane3(p6, p8, e)]
    tail_z, tail_y = P.PD_TAIL
    tail = plane3((0, tail_y, 0), (1, tail_y, 0), (0, P.PD_REAR, tail_z))
    tail = (tail[0], tail[1] if tail[1].Z < 0 else -tail[1])
    lower = [front, rear, top, ramp, vent, tail, plane3(p8, (p8[0], P.PD_REAR, p8[2]), P.PD_12), plane3(e, P.PD_G, P.PD_12)]
    return upper, lower, tail


def below(z):
    return box(-BIG, BIG, -BIG, BIG, -BIG, z)


def rail_profile(y0, y1, down=0.0, z0=0.0):
    ys = [y0, P.FL_CREASE, y1]
    return [(y0, z0), *((y, P.flip_z(y, down)) for y in ys), (y1, z0)]


def pods(t=0.0, tail=True):
    upper, lower, sweep = pod_planes()
    lo = convex([p for p in lower if tail or p is not sweep], t)
    up = convex(upper, t) - below(P.PD_8[2] - P.FUSE - t)
    # the straight upper side runs down inside the flare only where the flare is wider
    return both(up + lo)


def vents():
    """Three parallel slots through the pod's upper outer facet, running down the slope."""
    (_, n) = pod_planes()[0][3]
    mid_x = (P.PD_TOP_X + P.PD_SIDE) / 2
    mid_z = P.PD_TOP - (mid_x - P.PD_TOP_X) * n.X / n.Z
    cut = None
    for i in range(P.VENT_N):
        pl = bd.Plane(origin=(mid_x, P.VENT_Y - i * P.VENT_PITCH, mid_z), x_dir=(n.Z, 0, -n.X), z_dir=n)
        s = bd.extrude(pl * bd.SlotOverall(P.VENT_L, P.VENT_W), amount=P.VENT_THROUGH, both=True)
        cut = s if cut is None else cut + s
    return both(cut)


# --------------------------------------------------------------------------------------------------------- shell
def shell_screws():
    return [side(xy, s) for xy in (P.FRONT_BOSS, P.MID_BOSS, P.REAR_BOSS) for s in (1, -1)]


def scoop_screws():
    return [(x * P.SCOOP_BOSS_X, P.SCOOP_BOSS_Y) for x in (0, 1, -1)]


def insert_bore(xy):
    """Heat-set bore from below with a rounded blind end."""
    bore = bd.Cylinder(P.BORE_D / 2, P.INSERT_L + P.BORE_ROOM + P.CROSS, align=MIN)
    bore = bd.fillet(bore.edges().sort_by(bd.Axis.Z)[-1], P.FIL)
    return bd.Pos(*xy, P.FLOOR_Z - P.CROSS) * bore


def shell():
    """One printed shell: faceted pods, two rails with the hinge knuckles, rear and front wall; open below and over the bay."""
    y0, y1 = P.CORE_REAR, P.CORE_FRONT
    rail = prism(rail_profile(y0, y1), 0, P.RAIL_OUT) + x_rod(0, P.RAIL_OUT, (P.PIN_Y, P.PIN_Z), P.HINGE_R + P.KNUCKLE)
    s = pods() + both(rail)
    # hollow: pods, room under the rails, and the open bay between them
    room = pods(P.SKIN, tail=False)
    w = P.RAIL_OUT - P.SKIN
    room += box(-w, w, y0 + P.SKIN, P.WHEEL_Y, 0, P.PD_TOP - P.SKIN - P.ROOF_DROP)
    s -= room
    s -= prism([(y0 + P.SKIN, -1), (y0 + P.SKIN, P.PIN_Z - P.HINGE_R - P.RUN), (y0 - P.TALL, P.PIN_Z - P.HINGE_R - P.RUN),
                (y0 - P.TALL, P.TALL), (y1 + P.TALL, P.TALL), (y1 + P.TALL, P.flip_z(y1, P.FL_T + 2 * P.GAP)),
                (y1 - P.SKIN, P.flip_z(y1 - P.SKIN, P.FL_T + 2 * P.GAP)), (y1 - P.SKIN, -1)], -P.BAY, P.BAY)
    s -= below(P.BELLY_Z)
    # walls stand on the floor plate where it runs out under them
    sill = y1 - P.SKIN - P.PIN_RUN
    s -= prism([(sill - P.SILL_RUN, 0), (sill, P.FLOOR_Z), (y1 + P.CROSS, P.FLOOR_Z), (y1 + P.CROSS, 0)], -BIG, BIG)
    s -= box(-P.RAIL_OUT - P.CROSS, P.RAIL_OUT + P.CROSS, -BIG, P.PD_REAR + P.SKIN, 0, P.FLOOR_Z)
    # screw posts, hold-downs on the motors, strap over the battery
    inner = pods() + both(rail)
    add = None
    for xy, r in ((P.FRONT_BOSS, P.BOSS_R), (P.MID_BOSS, P.BOSS_R)):
        q = post(xy, r, P.FLOOR_Z, P.TALL)
        add = q if add is None else add + q
    xr, yr = P.REAR_BOSS
    add += box(xr - P.BOSS_R, P.RAIL_OUT, y0, yr + P.BOSS_R, P.FLOOR_Z, P.FLOOR_Z + P.REAR_BLOCK_H)
    hold = P.AXLE_Z + P.MOTOR_H / 2 + P.HOLD_CLEAR
    add += box(P.BAY + P.FUSE, P.RAIL_OUT - P.FUSE, P.WHEEL_Y - P.HOLD_L / 2, P.WHEEL_Y + P.HOLD_L / 2, hold, P.PD_TOP)
    # strap over the battery, hung from the rails
    xf, yf = P.FRONT_BOSS
    add += box(xf - P.STRAP_T, xf + P.STRAP_T, P.BAT_Y - P.STRAP_W / 2, yf, P.STRAP_Z, P.TALL)
    add += box(-P.FUSE, xf, P.BAT_Y - P.STRAP_W / 2, P.BAT_Y + P.STRAP_W / 2, P.STRAP_Z, P.STRAP_Z + P.STRAP_T)
    s += both(add & inner)
    s = soften(s, P.FIL)
    for xy in shell_screws():
        s -= insert_bore(xy)
    s -= x_rod(-BIG / 2, BIG / 2, (P.PIN_Y, P.PIN_Z), P.HINGE_D / 2 - P.PIN_PRESS)
    return s - vents()


# --------------------------------------------------------------------------------------------------------- floor
def servo_frame():
    """Window frame the servo slides into along X; both ears screw on to its face."""
    x1 = P.SERVO_X + P.EAR_X0 - P.PIN_PRESS
    x0 = x1 - P.FRAME_T
    y0, y1 = P.SERVO_Y - P.SERVO_W / 2 - P.FRAME_GAP, P.SERVO_Y + P.SERVO_W / 2 + P.FRAME_GAP
    half = P.SERVO_L / 2 + P.FRAME_GAP
    f = box(x0, x1, y0 - P.FRAME_REAR, y1 + P.FRAME_FRONT, P.FLOOR_Z - P.FUSE, P.SERVO_Z + P.EAR_L / 2)
    window = box(x0 - P.CROSS, x1 + P.CROSS, y0, y1, P.SERVO_Z - half, P.SERVO_Z + half)
    f -= bd.fillet(window.edges().filter_by(bd.Axis.X), P.FRAME_FIL)
    # the flipper's hinge bar passes over the frame
    return f - x_rod(x0 - P.CROSS, x1 + P.CROSS, (P.PIN_Y, P.PIN_Z), P.HINGE_R + P.RUN)


def servo_screws():
    return [(P.SERVO_X + P.EAR_X1, P.SERVO_Y, P.SERVO_Z + s * P.EAR_PITCH) for s in (1, -1)]


def cradle():
    """Right gearmotor cradle: two side walls, shaft-end wall, tail stop; open on top."""
    w, x, y = P.CRADLE_T, P.MOTOR_X, P.WHEEL_Y
    a, b = x - P.MOTOR_BACK - P.PIN_RUN, x + P.MOTOR_FACE + P.PIN_RUN
    half = P.MOTOR_W / 2 + P.POCKET_GAP
    z0, bed = P.FLOOR_Z - P.FUSE, P.AXLE_Z - P.MOTOR_H / 2
    c = box(b - P.CRADLE_BLOCK, b + w, y - half - w, y + half + w, z0, P.AXLE_Z + P.CRADLE_RISE)
    c += box(a - w, b, y - half - w, y + half + w, z0, bed)
    c += box(a - w, a, y - half, y + half, z0, P.AXLE_Z - P.TAIL_DROP)
    c -= box(a, b, y - half, y + half, bed, P.TALL)
    tail, face, edge = P.SADDLE
    c -= box(a + tail, b - face, y - half + edge, y + half - edge, P.FLOOR_Z, P.AXLE_Z)
    end = b + w + P.CROSS
    return c - x_rod(b - P.CROSS, end, (y, P.AXLE_Z), P.NECK) - box(b - P.CROSS, end, y - P.NECK, y + P.NECK, P.AXLE_Z, P.TALL)


def pockets():
    """Rooms of the bought parts: no fillet may reach into them."""
    g = P.POCKET_KEEP
    out = [(s * P.MOTOR_X, P.WHEEL_Y, 2 * P.MOTOR_TAIL, P.MOTOR_W, g) for s in (1, -1)]
    return out + [(0, P.BAT_Y, P.BAT_L, P.BAT_W, g), (0, P.ESC_Y, P.ESC_L, P.ESC_W, P.ESC_KEEP), (P.SW_X, P.SW_Y, P.SW_L, P.SW_W, g)]


def clear_of_pockets(p):
    return not any(abs(p.X - x) < lx / 2 + g and abs(p.Y - y) < ly / 2 + g for x, y, lx, ly, g in pockets())


def fence(x, y, lx, ly, size):
    """Low wall round a bought part; `size` = height, width of the gap for wires in the two long walls."""
    h, gap = size
    ax, ay = lx / 2 + P.FENCE_GAP, ly / 2 + P.FENCE_GAP
    f = box(x - ax - P.FENCE_T, x + ax + P.FENCE_T, y - ay - P.FENCE_T, y + ay + P.FENCE_T, P.FLOOR_Z - P.FUSE, P.FLOOR_Z + h)
    f -= box(x - ax, x + ax, y - ay, y + ay, 0, P.TALL)
    return f - box(x - gap / 2, x + gap / 2, -BIG, BIG, P.FLOOR_Z, P.TALL) if gap else f


def battery_rails():
    """Side walls of the pack; the ESC fence stops its rear, the shell's front wall its front."""
    x0, y0 = P.BAT_L / 2 + P.FENCE_GAP, P.BAT_Y - P.BAT_W / 2 - P.FENCE_GAP - P.FENCE_T
    return both(box(x0, x0 + P.FENCE_T, y0, y0 + P.BAT_FENCE_L, P.FLOOR_Z - P.FUSE, P.FLOOR_Z + P.BAT_FENCE))


def switch_window():
    """Slot for the slider and thumbnail relief at the switch end."""
    end, back, m = P.SW_X + P.SW_L / 2, *P.SW_RELIEF
    slot = bd.Pos(P.SW_X, P.SW_Y, 0) * bd.extrude(bd.Rectangle(*P.SW_SLOT), amount=P.TALL)
    half = P.SW_W / 2 + m
    return slot + box(end + m - back, end + m, P.SW_Y - half, P.SW_Y + half, 0, P.TALL)


def csk(xy):
    r0, r1 = P.CSK_SEAT_D / 2, P.CLEAR_D / 2
    over = P.CSK_OVER
    cone = bd.Cone(r0 + over, r1, r0 - r1 + over, align=MIN)
    return bd.Pos(*xy, P.BELLY_Z - over) * cone + post(xy, r1, 0, P.TALL / 2)


def floor():
    """Flat printed floor plate; every inner part stands on it and the shell and scoop bolt down to it from below."""
    slab = box(-BIG, BIG, -BIG, BIG, P.BELLY_Z, P.FLOOR_Z)
    w = P.RAIL_OUT - P.SKIN - P.GAP
    plan = pods(P.SKIN + P.GAP) & slab
    plan -= box(-BIG, BIG, -BIG, P.WHEEL_Y, 0, P.TALL)
    plan += box(-w, w, P.CORE_REAR + P.SKIN + P.GAP, P.WHEEL_Y + P.CROSS, P.BELLY_Z, P.FLOOR_Z)
    plan += box(-P.RAIL_OUT, P.RAIL_OUT, P.CORE_REAR, P.PD_REAR + P.SKIN - P.GAP, P.BELLY_Z, P.FLOOR_Z)
    plan += box(-P.PAD_X, P.PAD_X, P.PAD_Y, P.TONGUE_Y, P.BELLY_Z, P.FLOOR_Z)
    plan += box(-P.TONGUE_X, P.TONGUE_X, P.CORE_FRONT - P.BAT_W / 2, P.TONGUE_Y, P.BELLY_Z, P.FLOOR_Z)
    c, z1 = P.PAD_BEVEL, P.FLOOR_Z
    plan -= prism([(P.TONGUE_Y - c, z1), (P.TONGUE_Y + c, z1 + c), (P.TONGUE_Y + c, z1 - c), (P.TONGUE_Y, z1 - c)], -BIG, BIG)
    half = P.MOTOR_W / 2 + P.POCKET_GAP + P.CRADLE_T
    x_end = P.MOTOR_X + P.MOTOR_FACE + P.PIN_RUN + P.CRADLE_T
    plan += both(box(w - P.CROSS, x_end, P.WHEEL_Y - half, P.WHEEL_Y + half, P.BELLY_Z, P.FLOOR_Z))
    r = P.WHEEL_D / 2 + P.RUN
    plan -= both(box(x_end, BIG / 2, P.WHEEL_Y - r, P.WHEEL_Y + r, 0, P.TALL))
    f = plan + both(cradle()) + servo_frame() + fence(P.SW_X, P.SW_Y, P.SW_L, P.SW_W, P.SW_FENCE)
    f += battery_rails() + fence(0, P.ESC_Y, P.ESC_L, P.ESC_W, P.ESC_FENCE)
    f += box(P.SW_X - P.SW_L / 2, P.SW_X + P.SW_L / 2, P.SW_Y - P.SW_W / 2, P.SW_Y + P.SW_W / 2, P.FLOOR_Z - P.FUSE, P.FLOOR_Z + P.SW_LIFT)
    f = soften(f, P.FIL, at_mid(clear_of_pockets)) - switch_window()
    for x, y, z in servo_screws():
        f -= rod((x, y, z), (-1, 0, 0), P.TAP_D / 2, P.TAP_DEEP)
    for xy in shell_screws() + scoop_screws():
        f -= csk(xy)
    return f


# --------------------------------------------------------------------------------------------------------- scoop
def scoop():
    """Full-width hollow scoop: ramp, steeper-lit lip, angled ends (photos AWS70 / 72 / 77)."""
    t, uu, v, c, b = P.SC_T, P.SC_U, P.SC_V, P.SC_C, P.SC_B
    along = bd.Vector(*b) - bd.Vector(*v)
    flank = bd.Vector(-along.Y, along.X, 0).normalized()
    flank = flank if flank.X > 0 else -flank
    ends = [plane3(t, uu, v), (bd.Vector(*v) - flank * P.END_BLUNT, flank), ((uu[0], 0, 0), bd.Vector(1, 0, 0)), ((0, 0, 0), bd.Vector(0, 1, 0)), ((0, t[1], 0), bd.Vector(0, -1, 0)),
            ((0, 0, t[2] - P.EDGE_BLUNT), bd.Vector(0, 0, 1))]
    ramp, lip = plane3(t, (0, *t[1:]), c), plane3(c, (0, *c[1:]), b)
    # the lip is flatter than the ramp, so the crease between them is an inside corner: two convex bodies
    outer = both(convex([ramp, *ends])) + both(convex([lip, *ends])) - below(P.LIP_GROUND)
    hollow = both(convex([ramp, *ends], P.SCOOP_SKIN)) & box(-BIG, BIG, -BIG, P.NOSE_Y, -P.CROSS, P.TALL)
    for x, y in scoop_screws():     # broad webs from the rear wall to the solid nose carry the screws
        hollow -= box(x - P.BOSS_R, x + P.BOSS_R, -BIG, P.NOSE_Y + P.CROSS, P.FLOOR_Z, P.TALL)
    neck = P.TONGUE_X + P.GAP + P.FIL
    hollow += box(-neck, neck, t[1] - P.CROSS, P.NOSE_Y, -P.CROSS, P.FLOOR_Z)
    s = soften(outer - hollow, P.FIL)
    for xy in scoop_screws():
        s -= insert_bore(xy)
    return s


# ------------------------------------------------------------------------------------------------------- flipper
# param: organic stencil lettering traced from photo AWS70, strokes on a 4 x 5 grid
GLYPHS = {
    "R": [((0, 5), (3.4, 5)), ((3.4, 5), (3.4, 2.8)), ((3.4, 2.6), (0, 2.6)), ((0, 2.6), (0, 0)), ((2.0, 2.6), (3.6, 0))],
    "I": [((0, 5), (0, 0))],
    "P": [((0, 5), (3.4, 5)), ((3.4, 5), (3.4, 2.6)), ((3.4, 2.6), (0, 2.6)), ((0, 2.6), (0, 0))],
    "E": [((0, 5), (3.4, 5)), ((0, 2.5), (3.4, 2.5)), ((0, 0), (3.4, 0))],
    "M": [((0, 0), (0, 5)), ((0, 5), (1.8, 2)), ((1.8, 2), (3.6, 5)), ((3.6, 5), (3.6, 0))],
    "X": [((0, 5), (3.4, 0)), ((3.4, 5), (0, 0))],
}
# param: end


def lettering(text, x0, y0, h, stroke, gap):
    """Rounded strokes in the plane of the lower panel, reading left to right for someone in front of the robot."""
    k, x, out = h / P.GLYPH_H, x0, None
    for ch in text:
        for a, b in GLYPHS[ch]:
            pa, pb = ((x + q[0] * k, y0 + q[1] * k) for q in (a, b))
            mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
            ang = math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))
            s = bd.Pos(*mid) * bd.Rot(0, 0, ang) * bd.SlotCenterToCenter(math.dist(pa, pb), stroke)
            out = s if out is None else out + s
        x += (max(q[0] for st in GLYPHS[ch] for q in st) + gap) * k
    return out


def flipper():
    y0, y1, t, half = P.PIN_Y, P.CORE_FRONT - P.FLIP_SHORT, P.FL_T, P.FL_HALF
    top = [(y, P.flip_z(y)) for y in (y0, P.FL_CREASE, y1)]
    bottom = [(y, P.flip_z(y, t)) for y in (y1, P.FL_CREASE - P.CREASE_SHIFT, y0)]
    hinge, lug = (P.PIN_Y, P.PIN_Z), (P.PIN_Y + P.CRANK[0], P.PIN_Z + P.CRANK[1])
    f = prism(top + bottom, -half, half) + x_rod(-half, half, hinge, P.HINGE_R)
    # two ears that carry the link pin
    x0, x1 = P.LINK_X - P.LUG_GAP, P.LINK_X + P.LINK_T + P.LUG_GAP
    for a, b in ((x0 - P.LUG_T, x0), (x1, x1 + P.LUG_T)):
        f += x_rod(a, b, lug, P.EYE_R) + box(a, b, lug[0] - P.EYE_R, lug[0] + P.EYE_R, lug[1], P.FL_TOP - t / 2)
    f = soften(f, P.FIL)
    f -= x_rod(-half - P.CROSS, half + P.CROSS, hinge, P.HINGE_D / 2 + P.PIN_RUN)
    f -= x_rod(x0 - P.LUG_T - P.CROSS, x1 + P.LUG_T + P.CROSS, lug, P.LUG_D / 2 - P.PIN_PRESS)
    f -= bd.Pos(0, y0 + P.HINGE_R + P.GRIP_BACK, P.FL_TOP) * bd.extrude(bd.SlotOverall(P.GRIP_W, P.GRIP_SLOT), amount=-P.GRIP_DEPTH)
    # engraved name; letters read from the front, so the drawing's x runs towards robot left
    face = bd.Plane(origin=(0, P.TEXT_Y, P.flip_z(P.TEXT_Y)), x_dir=(-1, 0, 0), z_dir=bd.Vector(0, P.FL_SLOPE, 1).normalized())
    for word in P.WORDS:
        f -= bd.extrude(face * lettering(*word), amount=-P.TEXT_DEPTH)
    return f


def horn():
    a, b = (P.SERVO_Y, P.OUT_Z), (P.SERVO_Y + P.CRANK[0], P.OUT_Z + P.CRANK[1])
    x0, x1 = P.HORN_X, P.HORN_X + P.HORN_T
    return bar(a, b, P.HORN_HUB, P.HORN_TIP, x0, x1) - x_rod(x0 - P.CROSS, x1 + P.CROSS, b, P.CRANK_D / 2 - P.PIN_PRESS)


def bar(a, b, ra, rb, x0, x1):
    """Flat link with round ends."""
    d = math.dist(a, b)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    sk = bd.make_hull(bd.Circle(ra).edges() + (bd.Pos(d, 0) * bd.Circle(rb)).edges())
    return bd.extrude(bd.Plane((x0, *a), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.Rot(0, 0, ang) * sk, amount=x1 - x0)


def link():
    """Crank pin to lug pin; the upper eye is open on top so the flipper unclips upwards."""
    a = (P.SERVO_Y + P.CRANK[0], P.OUT_Z + P.CRANK[1])
    b = (P.PIN_Y + P.CRANK[0], P.PIN_Z + P.CRANK[1])
    x0, x1 = P.LINK_X, P.LINK_X + P.LINK_T
    c0, c1 = x0 - P.CROSS, x1 + P.CROSS
    k = bar(a, b, P.LINK_R, P.LINK_R, x0, x1)
    k -= x_rod(c0, c1, a, P.CRANK_D / 2 + P.PIN_RUN) + x_rod(c0, c1, b, P.LUG_D / 2 + P.PIN_RUN)
    neck = P.LUG_D / 2 - P.LINK_NECK
    # lips cut flat above the pin so they keep their thickness
    return k - box(c0, c1, b[0] - neck, b[0] + neck, b[1], P.TALL) - box(c0, c1, -BIG, BIG, b[1] + P.LINK_LIP, P.TALL)


def hinge_pin():
    return x_rod(-P.PIN_END, P.PIN_END, (P.PIN_Y, P.PIN_Z), P.HINGE_D / 2)


def crank_pin():
    return x_rod(P.HORN_X, P.LINK_X + P.LINK_T + P.LINK_END, (P.SERVO_Y + P.CRANK[0], P.OUT_Z + P.CRANK[1]), P.CRANK_D / 2)


def lug_pin():
    return x_rod(P.LINK_X - P.LUG_GAP - P.LUG_T, P.LINK_X + P.LINK_T + P.LUG_GAP + P.LUG_T, (P.PIN_Y + P.CRANK[0], P.PIN_Z + P.CRANK[1]), P.LUG_D / 2)


def wheel(s):
    r, d = P.WHEEL_D / 2, P.SHAFT_D
    sk = bd.Circle(r) - bd.PolarLocations(P.SPOKE_PCR, P.SPOKE_HOLES) * bd.Circle(P.SPOKE_R)
    sk -= bd.Circle(d / 2 + P.PIN_PRESS) & bd.Pos(0, -P.SHAFT_FLAT) * bd.Rectangle(2 * d, d)
    x0 = P.WHEEL_X0 if s > 0 else -P.WHEEL_X1
    return bd.Pos(x0, P.WHEEL_Y, P.AXLE_Z) * bd.extrude(bd.Plane.YZ * sk, amount=P.WHEEL_W)


PARTS = {"shell": shell, "floor": floor, "scoop": scoop, "flipper": flipper, "horn": horn, "link": link, "hinge_pin": hinge_pin,
         "crank_pin": crank_pin, "lug_pin": lug_pin, "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1)}


def local(name):
    return PARTS[name]()
