"""Doubletap parts, one function per made part."""
import math

import build123d as bd

from robot.cad.ant_base import DHub, Stands, Tray
from robot.cad.parts_lib import BlindBore, Tyre, both, one, plan_profile, polar, rod_x, rod_z, side_profile, span
from robot.cad.rounding import at_mid, ease_many, soften, soften_chains

from . import params as P

LID_INSERT = BlindBore(P.INSERT_R, P.LID_BORE, P.EPS)
TAPPED = BlindBore(P.TAP_R, P.SWITCH_SCREW_L, P.EPS)
PLATE_TAP = BlindBore(P.TAP_R, P.PLATE_SCREW_L - P.PLATE_T + P.EPS, P.EPS)
TRAY = Tray(P.SNUG, P.RIB, P.TRAY_RUN, P.FOOT_W)
STANDS = Stands(P.MOTOR_W, P.MOTOR_H, P.AXLE_Z, P.SNUG, P.WALL, P.STAND_T, P.STAND_LIP)
WM_AT, AXLE_AT = (P.WM_Y, P.WM_Z), (P.AY, P.AZ)


def half_plan(pts, z0, z1):
    """Right-half (x, y) outline from rear to front, closed with its mirror image."""
    return plan_profile([*pts, *((-x, y) for x, y in reversed(pts))], z0, z1)


def wall(x0, x1, y0, y1, z1=P.LID_Z0):
    return span(x0, x1, y0, y1, P.BELLY, z1)


def outline(inset=0.0, front=0.0):
    """Body between rear corners and front box; `inset` for the inside of its walls."""
    k, x, r = inset * P.CORNER_INSET, P.BODY_HW - inset, P.REAR_Y + inset
    return [(P.BODY_HW - P.CORNER - k, r), (x, P.REAR_Y + P.CORNER + k), (x, P.WELL_Y - inset), (P.BOX_HW - inset, P.WELL_Y - inset),
            (P.BOX_HW - inset, P.FRONT_Y - inset)]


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


def posts():
    """Bosses of the lid screws, each tied to a wall."""
    b, (xa, ya), (xb, yb), (xc, yc) = P.BOSS_R, *P.LID_PAIRS, P.LID_FRONT
    out = both(rod_z(b, P.BELLY, P.LID_Z0, xa, ya) + wall(xa - b, xa + b, ya, -P.WELL_R) + rod_z(b, P.BELLY, P.LID_Z0, xb, yb) + wall(xb, P.WELL_X1, yb - b + P.EPS, yb + b - P.EPS))
    return out + rod_z(b, P.BELLY, P.LID_Z0, xc, yc) + wall(xc - b, xc + b, yc, P.FRONT_Y - P.EPS)


def plate_bosses(screws):
    """Blocks inside the front box's right wall for the side plate's screws."""
    x0, x1, b, out = P.BOX_HW - P.PLATE_BOSS_L, P.BOX_HW - P.EPS, P.PLATE_BOSS_R, None
    for y, z in screws:
        z0, z1 = (z - b, P.LID_Z0) if z > P.WM_Z else (P.BELLY, z + b)
        y0, y1 = (P.WELL_R, y + b) if y < P.WM_Y else (y - b, P.FRONT_Y - P.EPS)       # no narrow gap to the next wall
        block = span(x0, x1, y0, y1, z0, z1)
        out = block if out is None else out + block
    return out


def tub():
    w, y0, y1, hw = P.WALL, P.WELL_R, P.WELL_Y, P.BODY_HW - P.EPS
    room = half_plan(outline(w), P.DECK, P.FAR)
    rear = [e for e in room.edges().filter_by(bd.Axis.Z) if e.center().Y < -P.WELL_Y]
    body = half_plan(outline(), P.BELLY, P.LID_Z0) - bd.fillet(rear, P.BLEND)
    wells = wall(P.WELL_X0, P.WELL_X1, -y1, y1) + wall(P.WELL_X0, hw, y0, y1) + wall(P.WELL_X0, hw, -y1, -y0)
    stands = STANDS.at((P.MOTOR_X - P.STAND_REAR, P.WELL_X0 - P.STAND_FRONT), P.MOTOR_X - P.MOTOR_BACK, P.WELL_X0)
    body += both(wells + stands) + posts() + both(plate_bosses(P.PLATE_SCREWS)) + plate_bosses((P.PLATE_TOP,))
    body += wall(-P.STOP_X, P.STOP_X, -P.STOP_HW, P.STOP_HW, P.AXLE_Z)
    for box in ((P.BAT_X, P.BAT_Y, P.BAT_W, P.BAT_L, P.BAT_Z - P.BAT_H / 2, P.BAT_Z), (P.ESC_X, P.ESC_Y, P.ESC_W, P.ESC_L, P.ESC_Z - P.ESC_H / 2, P.ESC_Z + P.OVER),
                (P.WESC_X, P.WESC_Y, P.WESC_L, P.WESC_W, P.WESC_Z - P.WESC_H / 2, P.WESC_Z + P.OVER)):
        body += TRAY.at(*box)
    body = body & half_plan(outline(), P.BELLY, P.LID_Z0)
    body -= both(span(P.WELL_X1, P.GUARD_X0, -P.WELL_R, P.WELL_R, 0, P.FAR))
    inside = at_mid(lambda p: p.Z > P.BELLY + P.FIT)
    body = ease_many(soften_chains(one(body), P.BLEND, inside), (P.BLEND_MIN,), inside)
    half = P.SHAFT_SLOT / 2
    cut = rod_x(half, P.WELL_X0 - 1, P.WELL_X1 + 1, 0, P.AXLE_Z) + span(P.WELL_X0 - 1, P.WELL_X1 + 1, -half, half, P.AXLE_Z, P.FAR)
    for x, y in P.LID_PAIRS:
        cut += LID_INSERT.at((x, y, P.LID_Z0), (0, 0, -1))
    for y, z in P.PLATE_SCREWS:
        cut += PLATE_TAP.at((P.BOX_HW, y, z), (-1, 0, 0))
    body -= both(cut) + PLATE_TAP.at((P.BOX_HW, *P.PLATE_TOP), (-1, 0, 0)) + LID_INSERT.at((*P.LID_FRONT, P.LID_Z0), (0, 0, -1)) + belt_slot(P.FRONT_Y - P.WALL - P.OVER)
    x0, x1 = -P.BOX_HW - 1, -P.BOX_HW + w + 1
    body -= rod_x(P.WM_BORE, x0, x1, *WM_AT) + motor_holes(x0, x1)
    return one(body)


# ------------------------------------------------------------------------------------------------ lid
def lid():
    f, k = P.FIT, P.BODY_HW
    pts = [(k - P.CORNER, P.REAR_Y), (k, P.REAR_Y + P.CORNER), (k, -P.WELL_R - f), (P.WELL_X1 - f, -P.WELL_R - f), (P.WELL_X1 - f, P.WELL_R), (P.BOX_HW, P.WELL_R + P.EPS), (P.BOX_HW, P.FRONT_Y)]
    body = half_plan(pts, P.LID_Z0, P.LID_Z1)
    low = P.LID_Z0 + P.EPS
    for s in (P.EPS, -P.EPS):
        y = P.BAT_Y + s * P.BAT_L / 2
        body += span(P.BAT_X - P.HOLD_HW, P.BAT_X + P.HOLD_HW, y - P.RIB / 2, y + P.RIB / 2, P.BAT_Z + P.BAT_H / 2 + f, low)
    x, y = P.SWITCH_X, P.SWITCH_Y
    for s in (1, -1):
        body += rod_z(P.SW_HOLE - P.SW_BODY[0] / 2 - P.WINDOW - P.TOUCH, P.LID_Z1 - P.SWITCH_SCREW_L - P.WALL, low, x + s * P.SW_HOLE, y)
    body = soften(one(body), P.BLEND, at_mid(lambda p: p.Z < P.LID_Z1 - f), passes=2)
    bx, by = (v / 2 + P.WINDOW for v in P.SW_BODY)
    window = span(x - bx, x + bx, y - by, y + by, 0, P.FAR)
    slot = belt_slot(P.LID_SLOT_Y)
    body -= bd.fillet(window.edges().filter_by(bd.Axis.Z), P.BLEND) + bd.fillet(slot.edges().filter_by(bd.Axis.Z), P.BLEND)
    for s in (1, -1):
        body -= TAPPED.at((x + s * P.SW_HOLE, y, P.LID_Z1), (0, 0, -1))
    for sx, sy in P.LID_PAIRS:
        body -= both(rod_z(P.M2_CLEAR / 2, 0, P.FAR, sx, sy))
    return one(body - rod_z(P.M2_CLEAR / 2, 0, P.FAR, *P.LID_FRONT))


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
    return DHub(P.HUB_R, P.WHEEL_W, P.SHAFT["dia"] / 2 + P.BORE_FIT, P.FLAT_Z).build()


def tyre():
    return Tyre(P.WHEEL_D / 2, P.WHEEL_W, P.HUB_R, rib_h=P.RIB_H, ribs=P.RIB_N).build()


def left(build):
    return lambda: one(bd.mirror(build(), bd.Plane.YZ))


PARTS = {f.__name__: f for f in (tub, lid, core, cup, belt, axle, bearing, spacer, washer, tyre)}
PARTS |= {"plate_r": plate_r, "plate_l": plate_l, "disc_r": disc, "disc_l": disc_l, "hub_r": hub, "hub_l": left(hub)}
