"""Orion manufactured parts, built in world coordinates at rest (floor Z = 0)."""
import math
from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.cad.rounding import everywhere, somewhere

from . import params as P

soften = partial(rounding.soften, refind=True, min_turn=rounding.NOTCH_TURN)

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


def plane3(a, b, c):
    """(point, normal) of the plane through three corners, normal pointing up."""
    a, b, c = (bd.Vector(*q) for q in (a, b, c))
    n = (b - a).cross(c - a).normalized()
    return a, n if n.Z > 0 else -n


def under(solid, plane, t=0.0):
    """The part of the solid at least t below the plane."""
    point, n = plane
    return bd.split(solid, bd.Plane(origin=point - n * t, z_dir=n), keep=bd.Keep.BOTTOM)


def below(z):
    return box(-BIG, BIG, -BIG, BIG, -BIG, z)


# -------------------------------------------------------------------------------------------------- outer facets
PANEL = plane3((P.RAIL_OUT, 0, 0), P.P_W, (P.RAIL_OUT, P.CREASE_Y, P.TOP_Z))
RAMP = plane3((0, 0, 0), (1, 0, 0), (0, P.CREASE_Y, P.TOP_Z))
EDGE = (bd.Vector(*P.P_W), bd.Vector(-P.P_W[1], P.P_W[0] - P.RAIL_OUT, 0).normalized())     # upright, over the panel's floor line
POD = plane3((P.RAIL_OUT, P.CREASE_Y, P.TOP_Z), P.POD_A, P.POD_B)


def pod_edge():
    """Upright plane that blunts the pod's lower edge."""
    point, n = POD
    a, b = (bd.Vector(point.X + ((point.Z - P.POD_LOW) * n.Z + (point.Y - y) * n.Y) / n.X, y, 0) for y in (P.CREASE_Y, P.REAR))
    return a, bd.Vector(a.Y - b.Y, b.X - a.X, 0).normalized()


def panel(t=0.0, y0=P.WELL_C[1]):
    """Right side wedge under the sloped panel, faces moved in by t."""
    solid = box(0, P.ARM_IN if t else P.ARM_OUT, y0, P.CROSS, -P.CROSS, P.TOP_Z - t)
    for plane, inset in ((PANEL, t), (RAMP, t), (EDGE, t + P.EDGE_BLUNT)):
        solid = under(solid, plane, inset)
    if t:       # ease the inside corner between the sloped panel and the wheel arm
        point, n = PANEL
        corner = bd.Vector(P.ARM_IN, 0, point.Z - ((P.ARM_IN - point.X) * n.X - point.Y * n.Y + t) / n.Z)
        solid = under(solid, (corner, (n + bd.Vector(1, 0, 0)).normalized()), P.EASE)
    return solid


def well(t=0.0):
    """Round bite for the wheel, open to the rear, seen from above; t = wall round it."""
    x, y = P.WELL_C
    r = P.WELL_R + t
    return post((x, y), r, -P.CROSS, P.TALL) + box(x - r, P.ARM_IN, -BIG, y, -P.CROSS, P.TALL)


def side_room():
    """Hollow of the side wedge ahead of the wheel wall; no cusp where that round wall meets the bay."""
    return panel(P.SKIN) - well(P.SKIN) - box(0, P.WELL_C[0], -BIG, P.WELL_C[1] + P.WELL_R * P.BLEND, -P.CROSS, P.TALL)


def arm():
    """Outer wall beside the wheel."""
    (sy, sz), (ty, tz), (ry, rz) = P.ARM_S, P.ARM_T, P.ARM_R
    side = prism([(P.P_W[1], rz), (P.P_W[1], sz), (sy, sz), (ty, tz), (ry, rz)], P.ARM_IN, P.ARM_OUT)
    return under(under(side, PANEL), EDGE, P.EDGE_BLUNT)


def pod(t=0.0):
    """Hollow roof over the wheel: sloped face, flat outer face, curved front edge."""
    pts = [(P.BAY, P.CREASE_Y), (P.BAY, P.POD_FRONT[0][1]), *P.POD_FRONT, (P.POD_X, P.REAR), (P.BAY, P.REAR)]
    plan = bd.make_face(bd.Polyline(*pts[1:], close=True))
    if t:
        plan = bd.offset(plan, -t, kind=bd.Kind.INTERSECTION)
    solid = bd.Pos(0, 0, P.POD_LOW - (P.CROSS if t else 0)) * bd.extrude(plan, amount=P.TALL)
    solid = solid & below(P.TOP_Z - t)
    for plane in (POD, PANEL, RAMP):
        solid = under(solid, plane, t)
    return under(solid, pod_edge(), t + P.EDGE_BLUNT)


def rail_profile(y0, y1, down=0.0, z0=0.0):
    end = max(z0, P.ramp_z(y1, down))
    pts = [(y0, z0), (y0, P.ramp_z(y0, down)), (P.CREASE_Y, P.ramp_z(P.CREASE_Y, down))]
    return pts + ([(y1, end)] if end > z0 else []) + [(y1, z0)]


def vents():
    """Three slots through the sloped face of the pod, along the robot."""
    point, n = POD
    cut = None
    for i in range(P.VENT_N):
        x, y = P.VENT_P0[0] + i * P.VENT_STEP, P.VENT_P0[1]
        z = point.Z - ((x - point.X) * n.X + (y - point.Y) * n.Y) / n.Z
        pl = bd.Plane(origin=(x, y, z), x_dir=bd.Vector(0, 1, 0).cross(n).cross(n), z_dir=n)
        s = bd.extrude(pl * bd.SlotOverall(P.VENT_L, P.VENT_W), amount=2 * P.SKIN, both=True)
        cut = s if cut is None else cut + s
    return cut


# --------------------------------------------------------------------------------------------------------- shell
def shell_screws():
    return [(s * x, y) for x, y in P.BOSSES for s in (1, -1)]


def insert_bore(xy):
    """Heat-set bore from below with a rounded blind end."""
    bore = bd.Cylinder(P.BORE_D / 2, P.INSERT_L + P.BORE_ROOM + P.CROSS, align=MIN)
    bore = bd.fillet(bore.edges().sort_by(bd.Axis.Z)[-1], P.FIL)
    return bd.Pos(*xy, P.FLOOR_Z - P.CROSS) * bore


def shell_half():
    """Right half of the shell without its open bay."""
    # side wedge with a wall round the wheel bite
    s = blunt_rim(panel() - well()) - side_room() + arm()
    s += pod() - pod(P.SKIN)
    # rail with a thinner wall under it
    rail = prism(rail_profile(P.REAR, 0), 0, P.RAIL_OUT)
    s += rail
    s += x_rod(P.LUG_X0, P.LUG_X1, (P.PIN_Y, P.PIN_Z), P.LUG_R)
    return s


def bay():
    """Room between the rails, right half: open on top, under the flipper."""
    y0 = P.REAR + P.SKIN
    # the rails' inner step slopes, so it leaves no notch and prints without support
    wall_y = P.WELL_C[1] + P.WELL_R + P.SKIN
    low = box(-P.CROSS, P.BAY, y0, wall_y, -P.CROSS, P.TALL)
    d, e = P.RAIL_DEEP / P.COS, P.RAIL_DEEP / P.COS + P.RAIL_STEP
    for ya, yb in ((0, P.CREASE_Y), (P.CREASE_Y, y0)):
        low = under(low, plane3((P.RAIL_IN, ya, P.ramp_z(ya, d)), (P.RAIL_IN, yb, P.ramp_z(yb, d)), (P.BAY, ya, P.ramp_z(ya, e))))
    low += prism([(wall_y - P.CROSS, -P.CROSS), (wall_y - P.CROSS, P.ramp_z(wall_y - P.CROSS, d)), (-d / P.SLOPE, 0), (-d / P.SLOPE, -P.CROSS)], -P.CROSS, P.BAY)
    slot = prism([(y0, 0), (y0, P.PIN_Z - P.HINGE_R - P.RUN), (P.REAR - P.TALL, P.PIN_Z - P.HINGE_R - P.RUN), (P.REAR - P.TALL, P.TALL),
                  (P.TALL, P.TALL), (P.TALL, 0)], -P.CROSS, P.RAIL_IN)
    # the side wedge and the bay are one room ahead of the wheel wall
    side = side_room()
    return low + slot + (side - box(0, P.BAY, -BIG, BIG, 0, P.TALL))


def blunt_rim(s):
    """Takes the knife edge off the rim where the round wheel wall cuts the sloped panel."""
    point, n = PANEL
    (cx, cy), out = P.WELL_C, []
    for e in s.edges():
        p = e @ 0.5
        if abs((p - point).dot(n)) < P.TOUCH and abs(math.hypot(p.X - cx, p.Y - cy) - P.WELL_R) < P.TOUCH and p.Y > cy:
            out.append(e)
    return bd.chamfer(out, P.RIM)


def loaded(p):
    """Leaves out the light creases where pod, side panel and rail meet: no load path, and too short to round."""
    crown = p.Y < P.CREASE_Y and p.Z > P.PIN_Z - P.HINGE_R and p.X > P.RAIL_OUT - P.GAP
    front = abs(p.Y - P.POD_FRONT[0][1]) < P.FOLD_REACH and P.BAY - P.GAP < p.X < P.POD_FRONT[1][0] and p.Z > P.POD_LOW - P.GAP
    return not (crown or front)


def shell():
    """One printed shell: side wedges with wheel arms, pods, rails with the hinge lugs and the rear wall; open below."""
    s = shell_half() - bay()
    # motors pass under the wall between bay and wheel; its edge holds them down
    half = P.MOTOR_W / 2 + P.POCKET_GAP + P.CRADLE_T + P.GAP + P.FIL
    s -= box(P.RAIL_IN - P.CROSS, P.RAIL_OUT + P.CROSS, P.WHEEL_Y - half, P.WHEEL_Y + half, -P.CROSS, P.AXLE_Z + P.MOTOR_H / 2 + P.HOLD_CLEAR)
    # the floor plate runs out under the rear and the walls beside the motors
    s -= box(0, P.RAIL_OUT + P.CROSS, P.REAR - P.CROSS, P.FLOOR_SIDE_REAR, -P.CROSS, P.FLOOR_Z)
    add = None
    for xy in (P.FRONT_BOSS, P.MID_BOSS):
        q = post(xy, P.BOSS_R, P.FLOOR_Z, P.TALL)
        add = q if add is None else add + q
    xr, yr = P.REAR_BOSS
    add += box(xr - P.BOSS_R, P.BAY + P.FUSE, P.REAR + P.FUSE, yr + P.BOSS_R, P.FLOOR_Z, P.FLOOR_Z + P.REAR_BLOCK_H)
    # strap over the battery, hung from the side panels behind the middle screws
    x, y = P.MID_BOSS
    add += box(x - P.BOSS_R, x + P.BOSS_R, y, P.STRAP_Y1, P.STRAP_Z, P.TALL)
    add += box(0, x, y + 1.5 * P.FIL, P.STRAP_Y1 - 1.5 * P.FIL, P.STRAP_Z, P.STRAP_Z + P.STRAP_T)
    s += add & (panel() + prism(rail_profile(P.REAR, 0), 0, P.RAIL_OUT))
    s = s - below(P.LIP_GROUND) - box(-BIG, BIG, P.TIP_Y, BIG, -BIG, BIG)
    s = both(soften(s & box(0, BIG, -BIG, BIG, -BIG, BIG), P.FIL, everywhere(loaded)))
    for xy in shell_screws():
        s -= insert_bore(xy)
    s -= x_rod(-BIG / 2, BIG / 2, (P.PIN_Y, P.PIN_Z), P.HINGE_D / 2 - P.PIN_PRESS)
    return s - both(vents())


# --------------------------------------------------------------------------------------------------------- floor
def servo_frame():
    """Plate between the two motors with a window the servo slides into along X; both ears screw on to its face."""
    x0, x1 = P.FRAME_X - P.FRAME_T / 2, P.FRAME_X + P.FRAME_T / 2
    half = P.SERVO_L / 2 + P.FRAME_GAP
    z0, z1 = P.SERVO_Z - P.SERVO_W / 2 - P.FRAME_GAP, P.SERVO_Z + P.SERVO_W / 2 + P.FRAME_GAP
    f = box(x0, x1, P.SERVO_Y - P.EAR_L / 2, P.SERVO_Y + P.EAR_L / 2, P.FLOOR_Z - P.FUSE, z1)
    window = box(x0 - P.CROSS, x1 + P.CROSS, P.SERVO_Y - half, P.SERVO_Y + half, z0, P.TALL)
    low = [e for e in window.edges().filter_by(bd.Axis.X) if e.center().Z < P.SERVO_Z]
    return f - bd.fillet(low, P.FRAME_FIL)


def motor_block():
    """Joins the tail stops of both cradles and the foot of the servo frame."""
    half, x = P.MOTOR_W / 2 + P.POCKET_GAP + P.CRADLE_T, P.MOTOR_X - P.MOTOR_BACK - P.PIN_RUN - P.CRADLE_T / 2
    return box(-x, x, P.WHEEL_Y - half, P.WHEEL_Y + half, P.FLOOR_Z - P.FUSE, P.AXLE_Z - P.TAIL_DROP)


def servo_screws():
    return [(P.SERVO_X + P.EAR_X1, P.SERVO_Y + s * P.EAR_PITCH, P.SERVO_Z) for s in (1, -1)]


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
    g, bed = P.POCKET_KEEP, P.AXLE_Z - P.MOTOR_H / 2 - P.POCKET_KEEP
    out = [(s * P.MOTOR_X, P.WHEEL_Y, 2 * P.MOTOR_TAIL, P.MOTOR_W, g, bed) for s in (1, -1)]
    return out + [(0, P.BAT_Y, P.BAT_L, P.BAT_W, g, 0), (0, P.ESC_Y, P.ESC_L, P.ESC_W, P.ESC_KEEP, 0), (P.SW_X, P.SW_Y, P.SW_L, P.SW_W, g, 0)]


def clear_of_pockets(p):
    return not any(abs(p.X - x) < lx / 2 + g and abs(p.Y - y) < ly / 2 + g and p.Z > z for x, y, lx, ly, g, z in pockets())


def fence(x, y, lx, ly, size):
    """Low wall round a bought part; `size` = height, width of the gap for wires in the two long walls."""
    h, gap = size
    ax, ay = lx / 2 + P.FENCE_GAP, ly / 2 + P.FENCE_GAP
    f = box(x - ax - P.FENCE_T, x + ax + P.FENCE_T, y - ay - P.FENCE_T, y + ay + P.FENCE_T, P.FLOOR_Z - P.FUSE, P.FLOOR_Z + h)
    f -= box(x - ax, x + ax, y - ay, y + ay, 0, P.TALL)
    return f - box(x - gap / 2, x + gap / 2, -BIG, BIG, P.FLOOR_Z, P.TALL) if gap else f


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
    """Flat printed floor plate; every inner part stands on it and the shell bolts down to it from below."""
    z0, z1 = P.BELLY_Z, P.FLOOR_Z
    w = P.RAIL_OUT - P.SKIN - P.GAP
    plan = under(panel(P.SKIN + P.GAP, P.FLOOR_SIDE_REAR), EDGE, P.FLOOR_INSET) & box(0, BIG, P.FLOOR_SIDE_REAR, P.FLOOR_FRONT, z0, z1)
    plan += box(0, P.RAIL_OUT, P.REAR, P.FLOOR_SIDE_REAR, z0, z1)
    half = P.MOTOR_W / 2 + P.POCKET_GAP + P.CRADLE_T
    x_end = P.MOTOR_X + P.MOTOR_FACE + P.PIN_RUN + P.CRADLE_T
    plan += box(w - P.CROSS, x_end, P.WHEEL_Y - half, P.WHEEL_Y + half, z0, z1)
    f = both(plan) + both(cradle()) + servo_frame() + motor_block() + fence(P.SW_X, P.SW_Y, P.SW_L, P.SW_W, P.SW_FENCE)
    f += fence(0, P.BAT_Y, P.BAT_L, P.BAT_W, P.BAT_FENCE) + fence(0, P.ESC_Y, P.ESC_L, P.ESC_W, P.ESC_FENCE)
    lx, ly = P.SW_L / 2 + P.FENCE_T, P.SW_W / 2 + P.FENCE_T
    f += box(P.SW_X - lx, P.SW_X + lx, P.SW_Y - ly, P.SW_Y + ly, z1 - P.FUSE, z1 + P.SW_LIFT)
    f = soften(f, P.FIL, somewhere(clear_of_pockets)) - switch_window()
    for at in servo_screws():
        f -= rod(at, (-1, 0, 0), P.TAP_D / 2, P.TAP_DEEP)
    for xy in shell_screws():
        f -= csk(xy)
    return f


# ------------------------------------------------------------------------------------------------------- flipper
# param: organic stencil lettering traced from photo AWS72, strokes on a 4 x 5 grid
GLYPHS = {
    "O": [((1.1, 5), (0.1, 3.9)), ((0.1, 3.9), (0.1, 1.1)), ((0.1, 1.1), (1.1, 0)), ((2.7, 5), (3.7, 3.9)), ((3.7, 3.9), (3.7, 1.1)), ((3.7, 1.1), (2.7, 0))],
    "R": [((0, 5), (3.2, 5)), ((3.2, 5), (3.2, 2.6)), ((3.2, 2.6), (0, 2.6)), ((0, 2.6), (0, 0)), ((1.8, 2.6), (3.4, 0))],
    "I": [((0, 5), (0, 0))],
    "N": [((0, 0), (0, 5)), ((0, 5), (3.4, 0)), ((3.4, 0), (3.4, 5))],
}
# param: end


def lettering(text, width, h, stroke):
    """Rounded strokes centred on the origin, reading left to right for someone in front of the robot."""
    k = h / 5
    wide = [max(q[0] for st in GLYPHS[c] for q in st) * k for c in text]
    gap = (width - sum(wide)) / (len(text) - 1)
    x, out = -width / 2, None
    for ch, w in zip(text, wide):
        for a, b in GLYPHS[ch]:
            pa, pb = ((x + q[0] * k, q[1] * k - h / 2) for q in (a, b))
            ang = math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))
            s = bd.Pos((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2) * bd.Rot(0, 0, ang) * bd.SlotCenterToCenter(math.dist(pa, pb), stroke)
            out = s if out is None else out + s
        x += w + gap
    return out


def face_plane(y):
    """Drawing plane on the upper leaf at y; x runs towards robot left, so text reads from the front."""
    return bd.Plane(origin=(0, y, P.ramp_z(y)), x_dir=(-1, 0, 0), z_dir=bd.Vector(0, P.SLOPE, 1).normalized())


def logo():
    """ORION across a thin moon."""
    moon = bd.Circle(P.MOON_R) - bd.Pos(-P.MOON_SHIFT[0], P.MOON_SHIFT[1]) * bd.Circle(P.MOON_CUT)
    moon -= bd.Rectangle(P.TALL, P.TEXT_H + 2 * P.TEXT_STROKE)
    word = lettering("ORION", P.TEXT_W, P.TEXT_H, P.TEXT_STROKE)
    # close gaps too narrow to print
    word = bd.offset(bd.offset(word, P.TEXT_GAP / 2), -P.TEXT_GAP / 2)
    return bd.extrude(face_plane(P.DISC_Y) * (word + moon), amount=-P.TEXT_DEPTH)


def flipper():
    half, leaf, t = P.FL_HALF, P.LEAF_T / P.COS, P.FL_T
    y0, y1 = P.PIN_Y, P.FLIP_FRONT
    down = leaf + t / P.COS
    foot = -(down + P.LIP_GROUND) / P.SLOPE             # underside reaches the floor here
    plate = [(y0, P.TOP_Z), (P.CREASE_Y, P.TOP_Z), (P.CREASE_Y, P.ramp_z(P.CREASE_Y, leaf)), (y1, P.LIP_GROUND + P.LIP_T),
             (y1, P.LIP_GROUND), (foot, P.LIP_GROUND), (P.CREASE_Y, P.ramp_z(P.CREASE_Y, down)),
             (P.CREASE_Y - P.FL_T, P.TOP_Z - P.LEVEL_T), (y0, P.TOP_Z - P.LEVEL_T)]
    f = prism(plate, -half, half)
    # upper leaf ends in a half circle on the ramp
    up = face_plane(P.DISC_Y)
    run = (P.DISC_Y - P.CREASE_Y) / P.COS
    sk = bd.Circle(P.DISC_R) + bd.Pos(0, run / 2) * bd.Rectangle(2 * P.DISC_R, run)
    f += bd.extrude(up * sk, amount=-P.LEAF_T - P.FUSE) & box(-BIG, BIG, P.CREASE_Y, BIG, -BIG, BIG)
    f += x_rod(-half, half, (P.PIN_Y, P.PIN_Z), P.HINGE_R)
    lug = (P.PIN_Y + P.CRANK[0], P.PIN_Z + P.CRANK[1])
    x0, x1 = P.LINK_X - P.LUG_GAP, P.LINK_X + P.LINK_T + P.LUG_GAP
    for a, b in ((x0 - P.LUG_T, x0), (x1, x1 + P.LUG_T)):
        f += x_rod(a, b, lug, P.EYE_R) + box(a, b, lug[0] - P.EYE_R, lug[0] + P.EYE_R, lug[1], P.TOP_Z - t / 2)
    f = soften(f, P.FIL)
    f -= x_rod(-half - P.CROSS, half + P.CROSS, (P.PIN_Y, P.PIN_Z), P.HINGE_D / 2 + P.PIN_RUN)
    f -= x_rod(x0 - P.LUG_T - P.CROSS, x1 + P.LUG_T + P.CROSS, lug, P.LUG_D / 2 - P.PIN_PRESS)
    return f - logo()


# -------------------------------------------------------------------------------------------------- small parts
def cone(s):
    """Ribbed thruster glued along the outer face of the pod."""
    a, b = bd.Vector(*P.CONE_A), bd.Vector(*P.CONE_B)
    d = b - a
    pl = bd.Plane(origin=a, z_dir=d)
    c = pl * bd.Cone(P.CONE_RA, P.CONE_RB, d.length, align=MIN)
    step = d.length / P.CONE_RINGS
    for i in range(P.CONE_RINGS):
        z = (i + 1) * step - P.RING_W
        r = P.CONE_RA + (P.CONE_RB - P.CONE_RA) * z / d.length + P.RING_H
        c += pl * bd.Pos(0, 0, z) * bd.Cylinder(r, P.RING_W, align=MIN)
    c -= box(-BIG, BIG, P.CONE_CUT_Y, BIG, -BIG, P.WHEEL_D + P.RUN)
    c -= under(box(-BIG, BIG, -BIG, BIG, -BIG, BIG), POD)
    return c if s > 0 else bd.mirror(c, bd.Plane.YZ)


def horn():
    a, b = (P.OUT_Y, P.SERVO_Z), (P.OUT_Y + P.CRANK[0], P.SERVO_Z + P.CRANK[1])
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
    a = (P.OUT_Y + P.CRANK[0], P.SERVO_Z + P.CRANK[1])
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
    return x_rod(P.HORN_X, P.LINK_X + P.LINK_T + P.LINK_END, (P.OUT_Y + P.CRANK[0], P.SERVO_Z + P.CRANK[1]), P.CRANK_D / 2)


def lug_pin():
    return x_rod(P.LINK_X - P.LUG_GAP - P.LUG_T, P.LINK_X + P.LINK_T + P.LUG_GAP + P.LUG_T, (P.PIN_Y + P.CRANK[0], P.PIN_Z + P.CRANK[1]), P.LUG_D / 2)


def wheel(s):
    r, d = P.WHEEL_D / 2, P.SHAFT_D
    sk = bd.Circle(r) - bd.PolarLocations(P.SPOKE_PCR, P.SPOKE_HOLES) * bd.Circle(P.SPOKE_R)
    sk -= bd.Circle(d / 2 + P.PIN_PRESS) & bd.Pos(0, -P.SHAFT_FLAT) * bd.Rectangle(2 * d, d)
    x0 = P.WHEEL_X0 if s > 0 else -P.WHEEL_X1
    return bd.Pos(x0, P.WHEEL_Y, P.AXLE_Z) * bd.extrude(bd.Plane.YZ * sk, amount=P.WHEEL_W)


PARTS = {"shell": shell, "floor": floor, "flipper": flipper, "horn": horn, "link": link, "hinge_pin": hinge_pin,
         "crank_pin": crank_pin, "lug_pin": lug_pin, "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
         "cone_r": lambda: cone(1), "cone_l": lambda: cone(-1)}


def local(name):
    return PARTS[name]()
