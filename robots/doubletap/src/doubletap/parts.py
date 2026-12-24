"""Doubletap parts, one function per made part. Tub and lid come from robot.cad.chassis; the wheel guards, the bosses of the side
plates, the weapon motor's holes and the belt slot are this robot's own."""
import math

import build123d as bd

from robot.cad.ant_base import DHub
from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Press, Shell, Stop
from robot.cad.parts_lib import BlindBore, Tyre, both, one, polar, rod_x, rod_z, span
from robot.cad.rounding import at_mid, ease_many, soften, soften_chains

from . import params as P

LID_INSERT = BlindBore(P.INSERT_R, P.LID_BORE, P.EPS)
TAPPED = BlindBore(P.TAP_R, P.SWITCH_SCREW_L, P.EPS)
PLATE_TAP = BlindBore(P.TAP_R, P.PLATE_SCREW_L - P.PLATE_T + P.EPS, P.EPS)
WM_AT, AXLE_AT = (P.WM_Y, P.WM_Z), (P.AY, P.AZ)


def wall(x0, x1, y0, y1, z1=P.LID_Z0):
    return span(x0, x1, y0, y1, P.BELLY, z1)


def motor_seat():
    """Two notched stands, the wheel's wall in front of the gearbox, and half of the stop that both cans share."""
    m, stand = P.MOTOR, lambda x: (x, x + P.STAND_T)
    return MotorSeat("motor", m, P.MOTOR_X, 0.0, P.AXLE_Z, (stand(P.MOTOR_X - P.STAND_REAR), stand(P.WELL_X0 - P.STAND_FRONT)), P.WALL, P.SNUG,
                     P.MOTOR_PLAY, Stop(-1, P.STOP_HW, P.STOP_X + P.TOUCH, m.height / 2, P.MOTOR_PLAY), slot_gap=P.SLOT_GAP,
                     grip=m.height / 2 + P.STAND_LIP, under=P.SNUG, way=0.0)


def tray(name, body, up):
    """Stops round a box on a foam pad: one on each side, two at each end."""
    half, off = P.TRAY_RUN / 2, P.foot_x(body)
    sides = [Stop(e, half, P.RIB, up, P.SNUG) for e in (-1, 1)]
    ends = [Stop(e, half, P.RIB, up, P.SNUG, o, axis=1) for e in (-1, 1) for o in (-off, off)]
    return Cradle(name, body, (), stops=(*sides, *ends))


# ------------------------------------------------------------------------------------------------ chassis
PLAN = Plan((       # rear bay with 45 degree corners, then the front box as wide as the wheels leave room for
    (P.BODY_HW - P.CORNER, P.REAR_Y, 0), (P.BODY_HW, P.REAR_Y + P.CORNER, 0), (P.BODY_HW, -P.WELL_R, 0), (P.BOX_HW, -P.WELL_R, 0), (P.BOX_HW, P.FRONT_Y, 0)))
LID_PLAN = Plan((   # clear of the wheels
    (P.BODY_HW - P.CORNER, P.REAR_Y, 0), (P.BODY_HW, P.REAR_Y + P.CORNER, 0), (P.BODY_HW, -P.WELL_R - P.FIT, 0), (P.BOX_HW - P.FIT, -P.WELL_R - P.FIT, 0),
    (P.BOX_HW - P.FIT, P.WELL_R, 0), (P.BOX_HW, P.WELL_R + P.EPS, 0), (P.BOX_HW, P.FRONT_Y, 0)))


def posts():
    """Round bosses of the lid screws; `necks` ties each to a wall."""
    pairs = [(s * x, y) for x, y in P.LID_PAIRS for s in (1, -1)]
    return tuple(Post(x, y, P.BOSS_R, min_gap=-P.BOSS_R) for x, y in (*pairs, P.LID_FRONT))


def necks():
    b, e, (xa, ya), (xb, yb), (xc, yc) = P.BOSS_R, P.EPS, *P.LID_PAIRS, P.LID_FRONT
    right = ((xa - b, xa + b, ya, -P.WELL_R), (xb, P.BOX_HW, yb - b + e, yb + b - e))
    return (*right, *((-x1, -x0, y0, y1) for x0, x1, y0, y1 in right), (xc - b, xc + b, yc, P.FRONT_Y))


CHASSIS = Chassis(
    # `rounded` rounds all inside corners together, so the plan leaves them square
    Shell(PLAN, P.WALL, P.BELLY, P.DECK, P.LID_Z0, posts(), necks(), corner_r=0.0, notch_r=0.0),
    Lid(LID_PLAN, P.LID_Z0, P.LID_Z1),
    motors=(motor_seat(),),
    bays=(tray("battery", P.BAT_BOX, P.BAT_BOX.size[2] / 2), tray("rx_esc", P.ESC_BOX, P.ESC_BOX.size[2] / 2 + P.OVER),
          tray("wesc", P.WESC_BOX, P.WESC_BOX.size[2] / 2 + P.OVER)),
    presses=(Press("battery", P.BAT_BOX, P.RIB, P.HOLD_L, P.FIT),))


def motor_holes(x0, x1):
    out = None
    for y, z in P.ring(4, P.WM_PCD / 2, 45):
        hole = rod_x(P.M2_CLEAR / 2, x0, x1, P.WM_Y + y, P.WM_Z + z)
        out = hole if out is None else out + hole
    return out


# ------------------------------------------------------------------------------------------------ tub
def belt_slot(y0):
    """Gap for the belt from y0 forward, open at the top."""
    hw = P.RING_CS / 2 + P.BELT_ROOM
    return span(P.BELT_X - hw, P.BELT_X + hw, y0, P.FRONT_Y + P.OVER, P.DECK + P.BLEND, P.FAR)


def plate_bosses(screws):
    """Blocks inside the front box's right wall for the side plate's screws."""
    x0, x1, b, out = P.BOX_HW - P.PLATE_BOSS_L, P.BOX_HW - P.EPS, P.PLATE_BOSS_R, None
    for y, z in screws:
        z0, z1 = (z - b, P.LID_Z0) if z > P.WM_Z else (P.BELLY, z + b)
        y0, y1 = (P.WELL_R, y + b) if y < P.WM_Y else (y - b, P.FRONT_Y - P.EPS)       # no narrow gap to the next wall
        block = span(x0, x1, y0, y1, z0, z1)
        out = block if out is None else out + block
    return out


def guard():
    """Wall round the outside and the front of the right wheel."""
    return wall(P.GUARD_X0, P.BODY_HW, -P.WELL_R - P.EPS, P.WELL_Y) + wall(P.BOX_HW - P.EPS, P.BODY_HW, P.WELL_R, P.WELL_Y)


def feet(body):
    """Two bars under a box; the foam pad lies between them."""
    x, y, _ = body.center
    half, run = P.FOOT_W / 2, (body.size[1] / 2 + P.SNUG) / 2
    return [wall(c - half, c + half, y - run, y + run, body.lo[2] - P.TOUCH) for c in (x - P.foot_x(body), x + P.foot_x(body))]


def rounded(body):
    inside = at_mid(lambda p: p.Z > P.BELLY + P.FIT)
    return ease_many(soften_chains(one(body), P.BLEND, inside), (P.BLEND_MIN,), inside)


def tub():
    adds = [both(guard()), both(plate_bosses(P.PLATE_SCREWS)), plate_bosses((P.PLATE_TOP,))]
    for body in (P.BAT_BOX, P.ESC_BOX, P.WESC_BOX):
        adds += feet(body)
    x0, x1 = -P.BOX_HW - 1, -P.BOX_HW + P.WALL + 1
    cuts = [PLATE_TAP.at((P.BOX_HW, *P.PLATE_TOP), (-1, 0, 0)), belt_slot(P.FRONT_Y - P.WALL - P.OVER), rod_x(P.WM_BORE, x0, x1, *WM_AT), motor_holes(x0, x1)]
    cuts += [both(PLATE_TAP.at((P.BOX_HW, y, z), (-1, 0, 0))) for y, z in P.PLATE_SCREWS]
    cuts += [LID_INSERT.at((p.x, p.y, P.LID_Z0), (0, 0, -1)) for p in CHASSIS.shell.posts]
    return CHASSIS.tub(adds, cuts, finish=rounded)


# ------------------------------------------------------------------------------------------------ lid
def lid():
    (sx, sy), low = (P.SWITCH_X, P.SWITCH_Y), P.LID_Z0 + P.EPS
    ears = [sx + s * P.SW_HOLE for s in (1, -1)]
    bosses = [rod_z(P.SW_HOLE - P.SW_BODY[0] / 2 - P.WINDOW - P.TOUCH, P.LID_Z1 - P.SWITCH_SCREW_L - P.WALL, low, x, sy) for x in ears]
    bx, by = (v / 2 + P.WINDOW for v in P.SW_BODY)
    window, slot = span(sx - bx, sx + bx, sy - by, sy + by, 0, P.FAR), belt_slot(P.LID_SLOT_Y)
    cuts = [bd.fillet(c.edges().filter_by(bd.Axis.Z), P.BLEND) for c in (window, slot)]
    cuts += [TAPPED.at((x, sy, P.LID_Z1), (0, 0, -1)) for x in ears]
    cuts += [rod_z(P.M2_CLEAR / 2, 0, P.FAR, p.x, p.y) for p in CHASSIS.shell.posts]
    return CHASSIS.lid(bosses, cuts, lambda b: soften(one(b), P.BLEND, at_mid(lambda p: p.Z < P.LID_Z1 - P.FIT), passes=2))


# ------------------------------------------------------------------------------------------------ side plates and drum
def lock_holes(x0, x1):
    """Two opposite holes for the lock pin; the one behind the axle lines up with the hole in the side plate."""
    return rod_x(P.LOCK_R, x0, x1, -P.DISC_PCR, 0) + rod_x(P.LOCK_R, x0, x1, P.DISC_PCR, 0)


def notches(face):
    """Inside corners of a flat outline."""
    def solid_round(v):
        spot = bd.Pos(v.X, v.Y) * bd.Circle(P.TOUCH)
        return (spot & face).area > spot.area * (0.5 + P.TOUCH)
    return [v for v in face.vertices() if solid_round(v)]


def side_plate():
    """Right side plate without its own holes, one flat carbon part: bolted along the front box, with the eye for the axle."""
    x0, x1 = P.BOX_HW, P.BOX_HW + P.PLATE_T
    foot = bd.Pos(P.SKID_Y, P.AZ) * bd.RectangleRounded(2 * P.SKID_HW, 2 * (P.AZ - P.SKID_Z), P.SKID_R)
    face = bd.make_face(bd.Polyline(*P.PLATE, close=True)) + bd.Pos(*AXLE_AT) * bd.Circle(P.EYE_R) + foot
    face = bd.fillet(notches(face), P.PLATE_ROOT)
    body = bd.extrude(bd.Plane.YZ.offset(x0) * face, P.PLATE_T)
    a, b = x0 - 1, x1 + 1
    body -= rod_x(P.AXLE_R + P.SHAFT_FIT, a, b, *AXLE_AT) + rod_x(P.LOCK_R, a, b, P.AY - P.DISC_PCR, P.AZ)
    for y, z in P.PLATE_SCREWS:
        body -= rod_x(P.M2_CLEAR / 2, a, b, y, z)
    return one(body)


def plate_r():
    x0, x1 = P.BOX_HW - 1, P.BOX_HW + P.PLATE_T + 1
    return one(side_plate() - rod_x(P.M2_CLEAR / 2, x0, x1, *P.PLATE_TOP) - rod_x(P.PLATE_WINDOW_R, x0, x1, *WM_AT))


def plate_l():
    """The motor's four screws run through this one."""
    return one(bd.mirror(side_plate(), bd.Plane.YZ) - motor_holes(-P.BOX_HW - P.PLATE_T - 1, -P.BOX_HW + 1))


def disc():
    """Right disc round the X axis, flat steel with two opposite teeth, on the core's spigot."""
    x0, x1 = P.DISC_X, P.DISC_X + P.DISC_T
    face = bd.Circle(P.DISC_HUB) + (bd.Rectangle(2 * P.DISC_R, 2 * P.TOOTH_HW) & bd.Circle(P.DISC_R))
    root = [v for v in face.vertices() if math.hypot(v.X, v.Y) < P.DISC_HUB + P.TOUCH]
    face = bd.fillet(root, P.TOOTH_ROOT)
    body = bd.extrude(bd.Plane.YZ.offset(x0) * face, P.DISC_T) - rod_x(P.SPIGOT_R + P.TOUCH, x0 - 1, x1 + 1) - lock_holes(x0 - 1, x1 + 1)
    for y, z in P.ring(P.DISC_SCREWS, P.DISC_PCR, 45):
        body -= rod_x(P.M2_CLEAR / 2, x0 - 1, x1 + 1, y, z)
    return one(body)


def disc_l():
    """The left disc stands a quarter turn on, so a tooth comes round every 90 degrees."""
    return bd.mirror(disc(), bd.Plane.YZ).rotate(bd.Axis.X, 90)


def groove(x, r):
    """O-ring groove: the ring's centre runs at radius r."""
    y0 = bd.Pos(x, 0, 0) * bd.Rot(0, 90, 0)
    return y0 * bd.Torus(r + P.TOUCH, P.RING_CS / 2 + P.TOUCH)


def core():
    """Printed core round the X axis: cheeks that carry the discs, belt ring, bearing seats in both ends."""
    c, e, half, r = P.DISC_X - P.CHEEK_T, P.CORE_END, P.RING_W / 2, P.BLEND_MIN
    body = rod_x(P.CORE_R, -c - 1, c + 1) + both(rod_x(P.CHEEK_R, c, P.DISC_X) + rod_x(P.SPIGOT_R, P.DISC_X - 1, e))
    body += rod_x(P.R_BIG, P.BELT_X - half, P.BELT_X + half)
    body = soften(one(body), r, at_mid(lambda p: abs(p.X) < P.DISC_X - P.TOUCH))
    relief = bd.Pos(P.DISC_X, 0, 0) * bd.Rot(0, 90, 0) * bd.Torus(P.SPIGOT_R + r, r)            # no notch where the spigot meets the cheek
    relief &= rod_x(P.FAR, P.DISC_X - 2 * r, P.DISC_X)
    body -= rod_x(P.BEARING["ro"], -e - 1, e + 1) + both(relief + rod_x(P.BEARING["flange_r"] + P.FLANGE_ROOM, P.BEARING_X - P.BEARING["flange_t"], e + 1)) + groove(P.BELT_X, P.R_BIG)
    for y, z in P.ring(P.DISC_SCREWS, P.DISC_PCR, 45):
        body -= both(rod_x(P.TAP_R, P.DISC_X - P.CHEEK_T - 1, P.DISC_X + 1, y, z))
    return one(body)


def cup():
    """Motor pulley, screwed on the bell; x = 0 at the bell's face, motor axis at the origin."""
    body = soften(one(rod_x(P.R_SMALL, 0, P.CUP_L) - rod_x(P.CUP_BORE, P.CUP_WEB, P.CUP_L + 1)), P.BLEND_MIN)
    body -= rod_x(P.BELL_BORE, -1, P.CUP_L) + groove(P.CUP_BELT, P.R_SMALL)
    for y, z in P.ring(4, P.BELL_PCD / 2, 45):
        body -= rod_x(P.M2_CLEAR / 2, -1, P.CUP_L, y, z)
    return one(body)


def belt():
    """O-ring stretched round both pulleys."""
    turn = math.degrees(math.atan2(P.AZ - P.WM_Z, P.AY - P.WM_Y))
    off = math.degrees(math.asin((P.R_BIG - P.R_SMALL) / P.BELT_C))

    def on(centre, r, a):
        y, z = polar(r, a)
        return centre[0] + y, centre[1] + z
    up, down = turn + 90 + off, turn - 90 - off
    small, big = (WM_AT, P.R_SMALL), (AXLE_AT, P.R_BIG)
    path = bd.Wire([bd.Line(on(*small, up), on(*big, up)), bd.ThreePointArc(on(*big, up), on(*big, turn), on(*big, down)),
                    bd.Line(on(*big, down), on(*small, down)), bd.ThreePointArc(on(*small, down), on(*small, turn + 180), on(*small, up))])
    path = bd.Plane.YZ.offset(P.BELT_X) * path
    return bd.sweep(bd.Plane(path @ 0, z_dir=path % 0) * bd.Circle(P.RING_CS / 2), path=path)


def axle():
    x = P.BOX_HW + P.PLATE_T - P.TOUCH
    return one(rod_x(P.AXLE_R, -x, x) - both(rod_x(P.M3_TAP_R, x - P.AXLE_TAP, x + 1)))


def bearing():
    """x = 0 at the outer face of the flange, body towards -x."""
    b = P.BEARING
    return rod_x(b["flange_r"], -b["flange_t"], 0) + rod_x(b["ro"], -b["w"], 0) - rod_x(b["ri"], -P.FAR, P.FAR)


def spacer():
    return rod_x(P.SPACER_R, 0, P.SPACER_T) - rod_x(P.AXLE_R + P.SHAFT_FIT, -1, P.SPACER_T + 1)


def washer():
    return rod_x(P.WASHER_R, 0, P.WASHER_T) - rod_x(P.M3_CLEAR / 2, -1, 2)


# ------------------------------------------------------------------------------------------------ wheels
def hub():
    return DHub(P.HUB_R, P.WHEEL_W, P.MOTOR.shaft_r + P.BORE_FIT, P.MOTOR.flat).build()


def tyre():
    return Tyre(P.WHEEL_D / 2, P.WHEEL_W, P.HUB_R, rib_h=P.RIB_H, ribs=P.RIB_N).build()


def left(build):
    return lambda: one(bd.mirror(build(), bd.Plane.YZ))


PARTS = {f.__name__: f for f in (tub, lid, core, cup, belt, axle, bearing, spacer, washer, tyre)}
PARTS |= {"plate_r": plate_r, "plate_l": plate_l, "disc_r": disc, "disc_l": disc_l, "hub_r": hub, "hub_l": left(hub)}
