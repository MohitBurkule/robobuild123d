"""Infernal manufactured parts, built in world coordinates at rest (floor Z = 0, lifter down)."""
import math
from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.cad.rounding import somewhere

from . import params as P

soften = partial(rounding.soften, refind=True)

BIG = 300.0
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
DOWN, UP = (0, 0, -1), (0, 0, 1)


# ------------------------------------------------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def outline(points, radii=0.0):
    """Closed 2D polygon with rounded corners: one radius or one per point."""
    face = bd.make_face(bd.Polyline(*points, close=True))
    radii = [radii] * len(points) if isinstance(radii, (int, float)) else radii
    for r in sorted(set(radii) - {0.0}):
        own = [p for p, q in zip(points, radii) if q == r]
        face = bd.fillet([v for v in face.vertices() if any(math.dist((v.X, v.Y), p) < P.FIT / 10 for p in own)], r)
    return face


def side_plate(face, x0, x1):
    """Extrude a sketch drawn in (y, z) from x0 to x1."""
    return bd.extrude(bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * face, amount=x1 - x0)


def flip(part):
    return bd.mirror(part, bd.Plane.YZ)


def both(part):
    return part + flip(part)


def rod(at, direction, r, length, back=0.0):
    """Cylinder starting `back` before `at` and running `length` along `direction`."""
    d = bd.Vector(*direction)
    return bd.Plane(origin=bd.Vector(*at) - d * back, z_dir=d) * bd.Cylinder(r, length + back, align=MIN)


def x_rod(x0, x1, yz, r):
    return rod((x0, *yz), (1, 0, 0), r, x1 - x0)


def blind(at, direction, depth, d=P.BORE_D, fil=P.BORE_FIL):
    """Blind bore whose end is rounded so that it is no notch."""
    bore = bd.Cylinder(d / 2, depth + 1, align=MIN)
    bore = bd.fillet(bore.edges().sort_by(bd.Axis.Z)[-1], fil)
    return bd.Plane(origin=at, z_dir=direction) * bd.Pos(0, 0, -1) * bore


def insert_bore(at, direction):
    return blind(at, direction, P.INSERT_L + P.SCREW_ROOM)


def pilot(at, direction, depth):
    return blind(at, direction, depth, P.TAP_D, P.TAP_D / 2 - P.FIT)


def below(solid, a, b, c, drop=0.0):
    """Keep the side of the plane through a, b, c that holds the robot's centre, the plane moved `drop` inwards."""
    a, b, c = (bd.Vector(*p) for p in (a, b, c))
    n = (b - a).cross(c - a).normalized()
    if n.dot(bd.Vector(0, P.WHEEL_Y, P.BELLY_Z) - a) > 0:
        n = n * -1
    return solid - bd.Plane(origin=a - n * drop, z_dir=n) * bd.Box(BIG, BIG, BIG, align=MIN)


# ----------------------------------------------------------------------------------------------------------- tub
def hull(t=0.0):
    """Outer body, all flat facets, moved `t` inwards (top stays)."""
    b, mx, my, nx, ny = P.BELLY_Z, P.BODY_X, P.SIDE_Y, P.NOSE_X, P.NOSE_Y
    h = box(-mx + t, mx - t, P.REAR_Y + t, P.NOSE_BLUNT_Y - t, b if not t else P.FLOOR_Z, P.DECK_Z0 if not t else P.TALL)
    p0, p1, p2 = (P.on_plate(x, v, P.FP_T) for x, v in ((0, 0), (1, 0), (0, P.FP_LEN)))
    h = below(h, p0, p1, p2, t)
    flank = (bd.Vector(nx - P.SIDE_X, ny - my, 0)).normalized()
    inward = bd.Vector(-flank.Y, flank.X, 0) if flank.Y > 0 else bd.Vector(flank.Y, -flank.X, 0)
    crest = bd.Vector(P.SIDE_X, my, P.DECK_Z0) + inward * P.BEVEL_IN
    eave = bd.Vector(P.SIDE_X, my, P.DECK_Z0 - P.BEVEL_DROP)
    lean = (bd.Vector(*P.CORNER) - bd.Vector(nx, ny, b)).cross(bd.Vector(*P.FACET, b) - bd.Vector(nx, ny, b))
    blunt = P.TIP * abs(lean.Z) / math.hypot(lean.X, lean.Y)            # the corner facet's knife edge at the belly, cut upright
    for s in (1, -1):
        m = lambda *q: (s * q[0], q[1], q[2])
        h = below(h, m(P.SIDE_X, my, b), m(nx, ny, b), m(nx, ny, P.TALL), t)
        h = below(h, m(nx, ny, b), m(*P.CORNER), m(*P.FACET, b), t)
        h = below(h, m(nx, ny, b), m(nx, ny, P.TALL), m(*P.FACET, b), t + blunt)
        h = below(h, m(*crest), m(*(crest + flank)), m(*eave), t)
    return h


def blunt_top():
    """Cuts that turn the knife edges on top of the sloped front wall and the bevelled flanks into narrow flats."""
    cut = box(-P.CORNER[0] + P.BOSS, P.CORNER[0] - P.BOSS, P.TIP_Y - P.BOSS, P.TIP_Y, P.DECK_Z0 - P.TIP * P.TAN, P.TALL)
    run = bd.Vector(P.NOSE_X - P.SIDE_X, P.NOSE_Y - P.SIDE_Y, 0)            # along the right flank, front to the right of it
    fall = P.BEVEL_DROP / P.BEVEL_IN
    knife = P.BEVEL_IN + P.WALL * math.hypot(1, fall) / fall
    side = bd.Plane(origin=(P.SIDE_X, P.SIDE_Y, P.DECK_Z0 - P.TIP * fall), x_dir=run, z_dir=UP)
    inner = side * bd.Pos(0, knife - P.TIP + P.BOSS / 2, P.TALL / 2) * bd.Box(P.TALL, P.BOSS, P.TALL)
    return cut + both(inner)


def drive_bay():
    """Right rear: gearbox wall, ribs round the motor, wheel well walls and the guard's rear block."""
    z0, zd = P.FLOOR_Z - P.FUSE, P.DECK_Z0
    g0, g1 = P.GEAR_WALL
    y0, y1, w = P.MOT_Y0, P.MOT_Y1, P.RIB
    b = box(g0, g1, P.REAR_Y + P.WALL - P.FUSE, P.WELL_Y1 + P.FUSE, z0, P.MOTOR_TOP - P.FIT)
    for a, c in ((y1, y1 + w), (y0 - w, y0)):
        b += box(P.CAP_X0, g1, a, c, z0, zd) + box(P.SERVO_LEN / 2 + P.MOTOR_RIB_GAP, P.CAP_X0 + P.FUSE, a, c, z0, P.CAN_RIB_Z)
    for x in (P.CAP_X0, g0 - 2 * P.RIB):                # saddles under the gearmotor
        b += box(x, x + P.RIB, y0 - P.FUSE, y1 + P.FUSE, z0, P.AXLE_Z - P.MOTOR_H / 2 - P.FIT / 2)
    b += box(P.MOTOR_X - P.MOTOR_BACK - P.FIT - P.RIB, P.MOTOR_X - P.MOTOR_BACK - P.FIT, P.WHEEL_Y - 1, P.WHEEL_Y + 1, z0, P.AXLE_Z)
    return b


def front_block():
    """Solid corner ahead of the wheel: takes the top plate's screw and the guard's front screw."""
    return box(P.GEAR_WALL[0], P.BODY_X, P.WELL_Y1, P.GUARD[0][0] + P.FUSE, P.BELLY_Z, P.DECK_Z0)


def posts():
    """Two posts for the servo ears and the seat of the idler bracket."""
    z0 = P.FLOOR_Z - P.FUSE
    p = box(P.POST_X0, P.POST_X1, *P.FRONT_POST, z0, P.POST_Z[0]) + box(P.POST_X0, P.POST_X1, *P.REAR_POST, z0, P.POST_Z[1])
    return p + box(P.POST_X1 - P.FUSE, P.ARM_X0 - P.FIT, P.REAR_Y + P.FUSE, P.REAR_POST[1], z0, P.REAR_Z)


def bulkhead():
    """Low wall between the servo and the bay with two wire lanes at the floor."""
    y1 = P.FRONT_POST[1]
    b = box(-P.BULK_X, P.POST_X0 + P.RUN, y1 - P.BULK_T, y1, P.FLOOR_Z - P.FUSE, P.SERVO_Z - P.SERVO_W / 2 - P.FUSE)     # low beside the servo's ear screw
    b += box(P.POST_X0 + P.RUN, P.BULK_X, y1 - P.BULK_T, y1, P.FLOOR_Z - P.FUSE, P.DECK_Z0 - P.FIT)
    for x in P.LANE_X:
        b -= box(x - P.LANE_W / 2, x + P.LANE_W / 2, -BIG, BIG, P.FLOOR_Z, P.FLOOR_Z + P.LANE_H)
    return b


def rear_wall():
    """Rear wall with raised, chamfered ends that carry the guard plates."""
    x0 = P.GEAR_WALL[0]
    w = box(-P.BODY_X, P.BODY_X, P.REAR_Y, P.REAR_Y + P.WALL, P.BELLY_Z, P.REAR_Z)
    end = box(x0, P.BODY_X, P.REAR_Y, P.WELL_Y0, P.BELLY_Z, P.REAR_CORNER_Z)
    (xa, za), (xb, zb) = P.REAR_CUT
    slope = (za - zb) / (xa - xb)
    end -= bd.extrude(bd.Plane.XZ.offset(-P.REAR_Y + 1) * bd.make_face(bd.Polyline((xb, zb), (P.SIDE_X, zb + (P.SIDE_X - xb) * slope), (P.SIDE_X, P.TALL), (xb, P.TALL), close=True)),
                      amount=-BIG)
    return w + both(end)


def tray(x, y, sx, sy, h):
    """Corner fences on the floor round a flat component."""
    a, b = sx + 2 * P.FENCE_GAP, sy + 2 * P.FENCE_GAP
    frame = bd.Rectangle(a + 2 * P.FENCE_T, b + 2 * P.FENCE_T) - bd.Rectangle(a, b)
    keep = bd.Rectangle(P.FENCE_RUN, BIG) + bd.Rectangle(BIG, P.FENCE_RUN)
    return bd.extrude(bd.Pos(x, y, P.FLOOR_Z - P.FUSE) * (frame & keep), amount=h + P.FUSE)


def loaded(p):
    """Corners in a load path: round the screws."""
    spots = [(*P.DECK_SCREW, None), (P.FP_SCREW[0], P.on_plate(*P.FP_SCREW)[1], None), *((P.BODY_X, y, None) for y, _ in P.GUARD_SCREWS)]
    near = min(math.hypot(abs(p.X) - x, p.Y - y) for x, y, _ in spots) < P.LOAD_R
    ears = [((P.POST_X0 + P.POST_X1) / 2, P.SERVO_Y + s * P.EAR_PITCH) for s in (1, -1)] + [(x, P.FOOT_SCREW_Y) for x in P.FOOT_SCREWS]
    ears += [(P.SW_X, P.SW_Y + s * P.SW_HOLE) for s in (1, -1)]
    return near or min(math.hypot(p.X - x, p.Y - y) for x, y in ears) < P.LOAD_R


def tub():
    ix = P.GEAR_WALL[0]
    t = hull() - hull(P.WALL) - blunt_top()
    r = P.BOSS / 2                      # boss of the front plate's screw, square under the slope
    fx, fy, _ = P.on_plate(*P.FP_SCREW, P.FP_T)
    boss = box(fx - r, P.SIDE_X, P.TIP_Y, fy + r, P.BELLY_Z, P.DECK_Z0)
    t += both(boss & hull())
    # behind the front bay the body is only a low rear wall and the two drive bays
    t -= box(-BIG, BIG, -BIG, P.WELL_Y1, P.FLOOR_Z, P.TALL)
    t += rear_wall() + both(front_block() & hull()) + both(drive_bay()) + posts() + bulkhead()
    t += box(P.SW_X - P.SW_PAD, P.SW_X + P.SW_PAD, P.WELL_Y1 + P.WALL, P.TIP_Y + P.FUSE, P.BELLY_Z, P.SW_SEAT)     # switch seat, runs from block to boss
    t -= both(box(P.GEAR_WALL[1], P.SIDE_X, P.WELL_Y0, P.WELL_Y1, 0, P.TALL))
    t = soften(t, P.FIL, somewhere(loaded))
    t += tray(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, P.FENCE_BAT) + tray(P.ESC_X, P.ESC_Y, P.ESC_L, P.ESC_W, P.FENCE_ESC)
    # holes
    s = P.SHAFT_D / 2 + 0.85
    t -= both(x_rod(ix - 1, P.GEAR_WALL[1] + P.FIT, (P.WHEEL_Y, P.AXLE_Z), s) + box(ix - 1, P.GEAR_WALL[1] + P.FIT, P.WHEEL_Y - s, P.WHEEL_Y + s, P.AXLE_Z, P.TALL))
    e0, e1, d = P.CAP_EAR
    t -= both(box(e0 - P.FIT, e1 + P.FIT, P.MOT_Y0 - d, P.MOT_Y1 + d, P.MOTOR_TOP - P.FIT, P.TALL))
    t -= both(insert_bore((*P.DECK_SCREW, P.DECK_Z0), DOWN) + insert_bore(P.on_plate(*P.FP_SCREW, P.FP_T), P.IN_PLATE))
    (y0, z0), (y1, z1) = P.GUARD_SCREWS
    t -= both(insert_bore((P.BODY_X, y0, z0), (-1, 0, 0)) + pilot((P.BODY_X, y1, z1), (-1, 0, 0), 7.4))
    for k in (1, -1):
        t -= pilot((P.POST_X0, P.SERVO_Y + k * P.EAR_PITCH, P.SERVO_Z), (1, 0, 0), 6.0)
        t -= insert_bore((P.SW_X, P.SW_Y + k * P.SW_HOLE, P.SW_SEAT), DOWN) if P.SW_SEAT - P.INSERT_L - P.SCREW_ROOM > P.BELLY_Z else \
            rod((P.SW_X, P.SW_Y + k * P.SW_HOLE, 0), UP, P.BORE_D / 2, P.TALL)
    for x in P.FOOT_SCREWS:
        t -= insert_bore((x, P.FOOT_SCREW_Y, P.REAR_Z), DOWN)
    return t - bd.extrude(bd.Pos(P.SW_X, P.SW_Y) * bd.RectangleRounded(2 * P.SW_SLOT[0], 2 * P.SW_SLOT[1], P.SW_SLOT_R), amount=P.SW_SEAT + 1)


# -------------------------------------------------------------------------------------------------------- plates
def deck():
    """1 mm aluminium top plate: front edge under the front plate, tabs over both motors, window for the servo."""
    half = [(0, P.DECK_FRONT_Y), (P.DECK_SIDE[0][0] - 1, P.DECK_FRONT_Y), *P.DECK_SIDE, (P.TAB_X1, P.TAB_Y), (P.TAB_X0, P.TAB_Y), (P.TAB_X0, P.NOTCH[0][1]), *P.NOTCH[1:], (0, P.NOTCH[2][1])]
    face = outline(half, P.DECK_R)
    face += bd.mirror(face, bd.Plane.YZ)
    x0, x1 = P.EAR_FACE - P.FP_T, P.POST_X1 + P.RUN
    face -= bd.fillet((bd.Pos((x0 + x1) / 2, P.FRONT_POST[1] + P.GAP) * bd.Rectangle(x1 - x0, 2 * P.BOSS, align=(bd.Align.CENTER, bd.Align.MAX))).vertices(), P.RUN)
    p = bd.extrude(bd.Pos(0, 0, P.DECK_Z0) * face, amount=P.DECK_T)
    x, y = P.DECK_SCREW
    return p - both(rod((x, y, 0), UP, P.CLEAR_D / 2, P.TALL))


def slope_plane(up=0.0):
    """Sketch plane on the front plate's face: x across, y up the slope, normal into the plate."""
    return bd.Plane(origin=P.on_plate(0, 0, -up), x_dir=(1, 0, 0), z_dir=P.IN_PLATE)


def front_plate():
    a, b, n, v0 = P.FP_TOE_HALF, P.FP_TOP_HALF, P.FP_LEN, P.FP_TOE_V
    face = outline([(-a, v0), (a, v0), (b, n), (-b, n)], [P.FP_TOE_R, P.FP_TOE_R, P.FP_TOP_R, P.FP_TOP_R])
    x, v = P.FP_SCREW
    hx, hv, hd = P.FP_HOLE
    face -= bd.Pos(x, v) * bd.Circle(P.CLEAR_D / 2) + bd.Pos(-x, v) * bd.Circle(P.CLEAR_D / 2) + bd.Pos(hx, hv) * bd.Circle(hd / 2)
    return bd.extrude(slope_plane() * face, amount=P.FP_T)


def patch():
    """Black area of the vinyl sticker on the front plate, without the red eyes."""
    face = outline(P.PATCH, P.RUN) - outline(P.EYE_R, P.EYE_FIL) - outline(P.EYE_L, P.EYE_FIL)
    return bd.extrude(slope_plane() * face, amount=-P.PATCH_T)


def eye(points):
    """Red flame eye, traced from aws69; lies in its own gap of the black area."""
    return bd.extrude(slope_plane() * outline(points, P.EYE_FIL), amount=-P.PATCH_T)


def guard(side):
    """Clear polycarbonate plate outside the wheel."""
    p = side_plate(outline(P.GUARD, P.GUARD_R), P.BODY_X, P.BODY_X + P.GUARD_T)
    for yz in (*P.GUARD_SCREWS, P.GUARD_HOLE):
        p -= x_rod(P.BODY_X - 1, P.SIDE_X + P.GUARD_T, yz, P.CLEAR_D / 2)
    return p if side > 0 else flip(p)


def washer():
    return bd.Cylinder(P.WASHER_D / 2, P.WASHER_T, align=MIN) - bd.Cylinder(P.CLEAR_D / 2, P.TALL)


# -------------------------------------------------------------------------------------------------------- lifter
def up(yz):
    """A photo reading on the fin, moved up with the pivot."""
    return yz[0], yz[1] + P.RAISE


def stadium(length, width):
    return bd.SlotOverall(length, width)


def fin(side):
    """2 mm clear polycarbonate fin; the left one is cut open round the servo horn's hub."""
    face = outline([up(q) for q in P.FIN], list(P.FIN_R))
    for q in (*P.FIN_HOLES, P.FIN_BEAM):
        face -= bd.Pos(*up(q)) * bd.Circle(P.CLEAR_D / 2)
    face -= bd.Pos(*up(P.FIN_SLOT)) * stadium(P.SLOT_L, P.SLOT_W)
    if side < 0:
        y, z = P.PIVOT
        face -= bd.Pos(y, z) * bd.Circle(P.HUB_WINDOW_R) + bd.Pos(y + P.HUB_WINDOW_R - P.TALL / 2, z + P.BOSS - P.TALL / 2) * bd.Rectangle(P.TALL, P.TALL)
    else:
        face -= bd.Pos(*P.PIVOT) * bd.Circle(P.CLEAR_D / 2)
    return side_plate(face, *((P.FIN_X0, P.FIN_X1) if side > 0 else (-P.FIN_X1, -P.FIN_X0)))


def beam():
    """Printed cross beam, held by a screw at each end; the slots of the fins stay empty, as in aws71."""
    by, bz = up(P.FIN_BEAM)
    b = side_plate(outline([(by + y, bz + z) for y, z in P.BEAM], P.FUSE), -P.FIN_X0, P.FIN_X0)
    return b - both(insert_bore((P.FIN_X0, by, bz), (-1, 0, 0)))


def horn():
    """White servo horn: hub on the spline, arm bolted on the outside of the left fin."""
    y, z = P.PIVOT
    h0, h1 = (up(q) for q in P.FIN_HOLES)
    dy, dz = h1[0] - y, h1[1] - z
    arm = bd.Pos((y + h1[0]) / 2, (z + h1[1]) / 2) * bd.Rot(0, 0, math.degrees(math.atan2(dz, dy))) * bd.SlotCenterToCenter(math.hypot(dy, dz), 2 * P.HORN_ARM_R)
    h = side_plate(arm, -P.HORN_X1, -P.FIN_X1) + x_rod(-P.HORN_X1, -P.HORN_X0, P.PIVOT, P.HORN_HUB_R)
    h -= x_rod(-P.SERVO_LEN / 2 - P.SPLINE_L - P.FIT, 0, P.PIVOT, P.SPLINE_R - P.SPLINE_FIT)
    h -= x_rod(-BIG / 2, 0, P.PIVOT, P.CLEAR_D / 2)
    for q in (h0, h1):
        h -= x_rod(-BIG / 2, 0, q, P.CLEAR_D / 2)
    return h


def idler():
    """Bracket behind the servo: its arm carries the pivot screw of the right fin."""
    y, z = P.PIVOT
    r, lo = P.IDLER_R, P.FOOT_Z0
    arm = side_plate(bd.make_face(bd.Polyline((P.REAR_Y + P.FUSE, lo), (P.FOOT_Y1, lo), (P.FOOT_Y1, z - r), (y, z - r), (y, z + r), (P.REAR_Y + P.FUSE + 2 * r, z + r), (P.REAR_Y + P.FUSE, P.FOOT_Z1), close=True))
                     + bd.Pos(y, z) * bd.Circle(r), P.ARM_X0, P.ARM_X1)
    b = arm + box(P.FOOT_X0, P.ARM_X1, P.REAR_Y + P.FUSE, P.FOOT_Y1, lo, P.FOOT_Z1)
    b = soften(b, P.FIL)
    b -= x_rod(0, BIG, P.PIVOT, P.BORE_D / 2)
    for x in P.FOOT_SCREWS:
        b -= rod((x, P.FOOT_SCREW_Y, 0), UP, P.CLEAR_D / 2, P.TALL)
    return b


# --------------------------------------------------------------------------------------------------- drive, packing
def motor_cap(side):
    """White block on the gearmotor, keyed in both ribs and shut in by the top plate's tab."""
    e0, e1, d = P.CAP_EAR
    y0, y1 = P.MOT_Y0 + P.FIT, P.MOT_Y1 - P.FIT
    z0, z1 = P.MOTOR_TOP + P.SHAFT_FIT, P.DECK_Z0 - P.SHAFT_FIT
    c = box(P.CAP_X0, P.CAP_X1, y0, y1, z0, z1) + box(e0, e1, y0 - d, y1 + d, z0, z1)
    return c if side > 0 else flip(c)


def pad():
    """Soft block under the top plate, presses on the battery."""
    z = P.FLOOR_Z + P.BAT_H
    return box(P.BAT_X - P.PAD_X / 2, P.BAT_X + P.PAD_X / 2, P.BAT_Y - P.PAD_Y, P.BAT_Y, z, P.DECK_Z0)


def wheel(side):
    """TPU wheel with fine ribbed tread, blind D-bore on the 3 mm shaft."""
    d = P.SHAFT_D
    sk = bd.Circle(P.WHEEL_D / 2) - bd.PolarLocations(P.WHEEL_D / 2, P.TEETH) * bd.Rectangle(2 * P.TOOTH_D, P.TOOTH_GAP)
    bore = bd.Circle(d / 2 - P.SHAFT_FIT) & bd.Pos(0, -P.SHAFT_FLAT - P.SHAFT_FIT) * bd.Rectangle(2 * d, d)
    w = bd.extrude(bd.Plane.YZ * sk, amount=P.WHEEL_W) - bd.extrude(bd.Plane.YZ * bore, amount=P.WHEEL_W - P.FACE_SKIN)
    w = bd.Pos(P.WHEEL_X0, P.WHEEL_Y, P.AXLE_Z) * w
    return w if side > 0 else flip(w)


# Parts that lie on the slope are handed to the spec in a flat frame.
TILT = {n: -P.PLATE_DEG for n in ("front_plate", "patch", "eye_r", "eye_l")}


def local(name):
    """The part in its own flat frame; the spec turns it back by TILT about X."""
    return bd.Rot(-TILT.get(name, 0.0), 0, 0) * PARTS[name]()


PARTS = {
    "tub": tub, "deck": deck, "front_plate": front_plate, "patch": patch, "washer": washer, "beam": beam, "horn": horn, "idler": idler, "pad": pad,
    "eye_r": lambda: eye(P.EYE_R), "eye_l": lambda: eye(P.EYE_L),
    **{f"{n}_{t}": (lambda f=f, s=s: f(s)) for n, f in (("guard", guard), ("fin", fin), ("motor_cap", motor_cap), ("wheel", wheel)) for t, s in (("r", 1), ("l", -1))},
}
