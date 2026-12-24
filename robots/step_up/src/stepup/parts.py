"""Step Up parts, one function per made part, in world coordinates with the arm folded up."""
import json
import math
from functools import partial
from functools import partial
from pathlib import Path

import build123d as bd

from robot.cad import rounding
from robot.cad.rounding import closed_mesh, somewhere

from . import params as P

soften = partial(rounding.soften, refind=True, checks=(closed_mesh(0.3, 0.6),))


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits, in any order."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def rod_y(r, y0, y1, x, z):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, abs(y1 - y0))


def side(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def plan(points, z0, z1):
    """Extrude an (x, y) outline along Z."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def bore(x, y, z0, deep=P.INSERT_L + P.CHIP):
    """Blind heat-set bore going up from z0 with a rounded end."""
    z1 = z0 + deep
    rod = rod_z(P.INSERT_R, z0 - P.EPS, z1, x, y).solids()[0]
    return rod.fillet(P.INSERT_R / 2, [e for e in rod.edges().filter_by(bd.GeomType.CIRCLE) if abs(e.center().Z - z1) < P.FIT])


def outline(inset=0.0, z0=0.0, z1=P.FAR):
    """Body in plan: wide beside the motors, a waist between the wheels."""
    wide, waist = P.BODY_HW - inset, P.WAIST_HW - inset
    (a, b), slope = P.WAIST_Y, 1.15 * (P.BODY_HW - P.WAIST_HW)
    y0, y1 = P.REAR_Y - P.PLATE_T, P.FRONT_Y - inset
    right = [(wide, y0), (wide, a), (waist, a + slope), (waist, b - slope), (wide, b), (wide, y1)]
    return plan(right + [(-x, y) for x, y in reversed(right)], z0, z1)


def plate_y(z, back=0.0):
    """Outer face of the leaning rear plate, or `back` behind it."""
    z0, z1 = P.PLATE_Z
    return P.PLATE_Y + P.PLATE_LEAN * (z - z0) / (z1 - z0) + back


def ahead_of_plate(gap=0.0):
    """Everything in front of the rear plate's inner face."""
    b = P.PLATE_T + gap
    return side([(plate_y(0, b), 0), (P.FAR, 0), (P.FAR, P.FAR), (plate_y(P.FAR, b), P.FAR)], -P.FAR, P.FAR)


def under_skin(drop=0.0):
    """Everything below the skin's outer face, less `drop`."""
    y0, y1 = -P.FAR, P.FAR
    return side([(y0, 0), (y1, 0), (y1, P.lid_top(y1) - drop), (y0, P.lid_top(y0) - drop)], -P.FAR, P.FAR)


# ------------------------------------------------------------------------------------------------ tub
def motor_bed(y):
    """Right-hand cradle: pads under the motor, ribs on both sides, a stop behind."""
    half, low = P.MOTOR_W / 2 + P.FIT, P.AXLE_Z + P.RUN
    base, z0 = P.AXLE_Z - P.MOTOR_H / 2 - P.FIT / 2, P.BELLY_Z
    x0, x1 = P.MOTOR_BACK - P.FIT - P.WALL, P.GEAR_X + P.EPS
    out = span(P.BED_X[0], P.BED_X[1], y - P.STOP_W, y + P.STOP_W, z0, base)
    out += span(x0, x0 + 2 * P.WALL, y - P.STOP_W, y + P.STOP_W, z0, base)
    for s in (1, -1):
        out += span(*P.BED_X, y + s * half, y + s * (half + P.WALL), z0, low)
    return out + span(x0, x0 + P.WALL, y - P.STOP_W, y + P.STOP_W, z0, low)


def servo_seat():
    """Slotted posts for both ears; the case stands on two bars."""
    e0, e1 = P.EAR_X - P.SERVO_EAR_T / 2 - P.FIT, P.EAR_X + P.SERVO_EAR_T / 2 + P.FIT
    z0, top = P.BELLY_Z, P.SERVO_Z + P.SERVO_W / 4
    rear, front = (P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.FIT) for s in (-1, 1))
    y0 = P.SERVO_Y - P.SERVO_L / 2 - P.FIT
    out = span(e0 - 2, e0, y0, rear, z0, top) + span(e1, e1 + 2, y0, rear, z0, top)
    bed = P.SERVO_Z - P.SERVO_W / 2 - P.FIT / 2
    for y in (rear + P.STOP_W, front - 2 * P.STOP_W):
        out += span(P.SERVO_X - P.SERVO_W / 2, P.SERVO_X + P.SERVO_W / 2, y, y + P.WALL, z0, bed)
    return out


def well():
    """Walls that shut the arm's slot off from the inside."""
    x0, x1 = P.WELL_X
    top = P.FAR
    out = span(x0 - P.WALL, x0, P.WELL_Y0 - P.WALL, P.FRONT_Y - P.EPS, P.BELLY_Z, top)
    return out + span(x0 - P.WALL, x1, P.WELL_Y0 - P.WALL, P.WELL_Y0, P.BELLY_Z, top)


def fence(x, y, lx, ly, h):
    """Four corner posts round a box-shaped part standing on the floor."""
    out, leg = bd.Part(), 2.4
    hx, hy = lx / 2 + P.FIT, ly / 2 + P.FIT
    for sx in (1, -1):
        for sy in (1, -1):
            cx, cy = x + sx * hx, y + sy * hy
            out += span(cx, cx + sx * P.RIB, cy + sy * P.RIB, cy - sy * leg, P.BELLY_Z, P.DECK_Z + h)
            out += span(cx + sx * P.RIB, cx - sx * leg, cy, cy + sy * P.RIB, P.BELLY_Z, P.DECK_Z + h)
    return out


def switch_block():
    hx, hy = P.SW_HOLE + P.INSERT_R + 1.0, P.SW_SLOT[1] + 1.6
    return span(P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy, P.BELLY_Z, P.SW_SEAT)


def switch_cut():
    hx, hy = P.SW_SLOT
    slot = span(P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy, 0, P.SW_SEAT + P.EPS).solids()[0]
    out = slot.fillet(P.FIL, slot.edges().filter_by(bd.Axis.Z))
    for s in (1, -1):
        out += rod_z(P.INSERT_R, 0, P.SW_SEAT + P.EPS, P.SW_X + s * P.SW_HOLE, P.SW_Y)
    return out


def loaded(p):
    """Inside corners worth rounding: near a screw, a motor cradle or the servo's posts, above the belly."""
    spots = P.LID_SCREWS + [(x, P.FRONT_Y) for x in P.SCOOP_SCREWS] + [(P.SW_X + s * P.SW_HOLE, P.SW_Y) for s in (1, -1)]
    spots += [(s * P.BED_X[0], t * P.AXLE + u * P.MOTOR_W / 2) for s in (1, -1) for t in (1, -1) for u in (1, -1)]
    spots += [(P.EAR_X, P.SERVO_Y - P.SERVO_CASE / 2)]
    return p.Z > P.BELLY_Z + P.FIT and any(math.hypot(p.X - x, p.Y - y) < P.LOAD_R for x, y in spots)


def soft_pad(x, y, hx, hy, z0, z1):
    """Low pad from its root z0 down to its face z1 with sloped sides."""
    face = bd.Plane((x, y, z1), z_dir=(0, 0, 1)) * bd.Rectangle(2 * hx, 2 * hy)
    return bd.extrude(face, z0 - z1, taper=-(90 - P.SOFT))


def tub():
    """Green tub: floor, side and front walls, cradles, posts for the skin's screws."""
    body = outline(0, P.BELLY_Z) - outline(P.WALL, P.DECK_Z)
    body += both(motor_bed(P.AXLE) + motor_bed(-P.AXLE)) + well() + servo_seat() + switch_block()
    for x, y in P.LID_SCREWS:
        body += rod_z(P.BOSS_R, P.BELLY_Z, P.POST_Z, x, y)
    hw, deep = P.SCOOP_BOSS
    for x in P.SCOOP_SCREWS:
        body += span(x - hw, x + hw, P.FRONT_Y - deep, P.FRONT_Y, P.BELLY_Z, P.SCOOP_SCREW_Z + hw)
    x, y = P.LID_SCREWS[1]                                                  # this post and the block behind it are one
    body += span(-P.BODY_HW, x + hw, y - hw, P.FRONT_Y, P.BELLY_Z, P.POST_Z)
    body = body & outline(0)
    (x0, y0), (x1, y1), z1 = P.EAR
    body += both(plan([(x0 - P.EPS, y0 - P.EPS), (x1, y1), (x1, P.FRONT_Y), (x0 - P.EPS, P.FRONT_Y)], P.BELLY_Z, z1))
    body = body & ahead_of_plate(-P.KEY) & under_skin(P.LID_T)
    # the case and the front ear reach through the front wall, the arm swings down through it
    x0, x1 = P.SERVO_X - P.SERVO_H / 2 - P.FIT, P.SERVO_X + P.SERVO_H / 2 + P.GAP
    body -= span(x0, x1, P.FRONT_Y - 2 * P.WALL, P.FAR, P.SERVO_Z - P.SERVO_W / 2 - P.RUN, P.FAR)
    body -= span(P.SCOOP_NOTCH[0], P.SERVO_X, P.FRONT_Y - 2 * P.WALL, P.FAR, P.NOTCH_Z, P.FAR)
    body = soften(body, P.FIL, somewhere(loaded))
    body += fence(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, 4.0) + fence(P.ESC_X, P.ESC_Y, P.ESC_L, P.ESC_W, 3.4)
    body -= switch_cut()
    for x, y in P.LID_SCREWS:
        body -= rod_z(P.M2_CLEAR / 2, 0, P.FAR, x, y) + rod_z(P.HEAD_R, 0, P.POST_Z - P.POST_WEB, x, y)
    for x in P.SCOOP_SCREWS:                                                # a bore from the front: turn the upright one
        body -= bd.Pos(x, P.FRONT_Y, P.SCOOP_SCREW_Z) * bd.Rot(90, 0, 0) * bore(0, 0, 0, P.SCOOP_TIP)
    # room for the rounded corner inside the scoop's heel
    y1, z0, c = P.FRONT_Y, P.BELLY_Z, P.FIL + P.FIT
    body -= side([(y1 - c, z0 - P.EPS), (y1 - c, z0), (y1, z0 + c), (y1 + P.EPS, z0 + c), (y1 + P.EPS, z0 - P.EPS)], -P.FAR, P.FAR)
    slots = bd.Part()
    for y in (P.AXLE, -P.AXLE):
        r = P.SHAFT_SLOT
        slots += rod_x(r, P.GEAR_X - P.EPS, P.FAR, y, P.AXLE_Z) + span(P.GEAR_X - P.EPS, P.FAR, y - r, y + r, P.AXLE_Z, P.FAR)
    return one(body - both(slots))


# ------------------------------------------------------------------------------------------------ white plastic
def rear_plate():
    """White plate across the back, leaning forward a little."""
    z0, z1 = P.PLATE_Z
    t = P.PLATE_T
    body = side([(plate_y(z0), z0), (plate_y(z0, t), z0), (plate_y(z1, t), z1), (plate_y(z1), z1)], -P.PLATE_HW, P.PLATE_HW)
    return one(one(body).fillet(P.RUN, [e for e in body.edges() if abs(abs(e.center().X) - P.PLATE_HW) < P.FIT and e.length > 9]))


def scoop():
    """White half-pipe scoop across the front, with the notch that lets the arm and the servo's ear through."""
    y0, top, low = P.FRONT_Y, P.SCOOP_TOP, P.SCOOP_LOW
    (y_top, _), mid, (y_lip, _) = P.scoop_arc()
    heel = y0 - P.SCOOP_HEEL[0]
    face = bd.make_face(bd.Curve() + [bd.ThreePointArc((y_top, top), mid, (y_lip, low + P.RUN)),
                                      bd.Polyline((y_lip, low + P.RUN), (y_lip - P.RUN, low), (heel + P.RUN, low), (heel, low + P.RUN), (heel, P.BELLY_Z), (y0, P.BELLY_Z), (y0, top), (y_top, top))])
    body = bd.Pos(-P.SCOOP_HW, 0, 0) * bd.extrude(bd.Plane.YZ * face, 2 * P.SCOOP_HW)
    x0, x1 = P.SCOOP_NOTCH
    body -= both(span(P.SCOOP_HEEL[1], P.FAR, 0, y0, 0, P.FAR))
    block = span(-P.SCOOP_HW, P.SCOOP_HW, heel - P.RUN, y_lip, 0, P.FAR).solids()[0]
    body = body & block.fillet(P.SCOOP_END_R, [e for e in block.edges().filter_by(bd.Axis.Z) if e.center().Y > y0 + P.FIT])
    body = one(body - span(x0, x1, 0, P.FAR, P.NOTCH_Z, P.FAR))
    body = soften(body, P.FIL)
    for x in P.SCOOP_SCREWS:
        seat = bd.Pos(x, P.scoop_face(P.SCOOP_SCREW_Z), P.SCOOP_SCREW_Z) * bd.Rot(90, 0, 0)       # local +z points back into the tub
        r0, r1 = P.CSK_D / 2 + P.FIT, P.M2_CLEAR / 2
        body -= rod_y(r1, 0, P.FAR, x, P.SCOOP_SCREW_Z) + seat * bd.Pos(0, 0, (r0 - r1) / 2) * bd.Cone(r0, r1, r0 - r1)
        body -= seat * bd.Pos(0, 0, -P.RUN) * bd.Cylinder(r0, 2 * P.RUN)
    return one(body)


# ------------------------------------------------------------------------------------------------ green skin
def skin():
    """Green top skin: sloping sheet with a box over the servo, bosses for the screws from below, bars that press on the motors."""
    (h0, h1), t = P.HOOD_X, P.LID_T
    hood_y0 = P.LID_LEN[0] + (P.HOOD_TOP - P.LID_REAR) / (P.LID_FRONT - P.LID_REAR) * (P.LID_LEN[1] - P.LID_LEN[0])
    solid = outline(0) & ahead_of_plate(P.FIT)
    sheet = solid & (under_skin() - under_skin(t))
    f, drop = P.HOOD_FLARE, P.HOOD_FLARE * math.tan(math.radians(P.SOFT))

    def tent(x0, x1, top):
        """Box over the servo with sides that slope out."""
        foot = [(x1 + f, 0), (x1 + f, top - drop), (x1, top), (x0, top), (x0 - f, top - drop), (x0 - f, 0)]
        long = bd.extrude(bd.Plane.XZ * bd.make_face(bd.Polyline(*foot, close=True)), P.FAR, both=True)
        return long & span(-P.FAR, P.FAR, hood_y0 - P.HOOD_BACK, P.FAR, 0, P.FAR)
    hood = tent(h0, h1, P.HOOD_TOP) & span(-P.FAR, P.FAR, -P.FAR, P.HOOD_Y1, 0, P.FAR)
    room = tent(h0, h1 - P.WALL, P.HOOD_TOP - t)
    walls = (hood - room) - under_skin(t)
    body = sheet - room + walls
    # bosses
    for x, y in P.LID_SCREWS:
        body += rod_z(P.BOSS_R, P.POST_Z, P.FAR, x, y) & under_skin(t / 2) & outline(P.WALL + P.FIT * 2) & ahead_of_plate(P.FIT)
    # bars over the motors
    bars = (P.MOTOR_X + P.BAR_IN, P.MOTOR_BACK + P.BAR_BACK)
    for x in bars:
        body += both(span(x - P.RIB / 2, x + P.RIB / 2, -P.AXLE - P.BAR_HL, P.BAR_HL - P.AXLE, P.MOTOR_TOP + P.FIT, P.FAR)) & under_skin(t / 2)
    body = one(body)
    x0, x1 = P.WELL_X
    body -= span(x0, x1, P.WELL_Y0, P.FAR, 0, P.FAR)
    body = soften(body, P.FIL)
    for x in bars:
        body += both(soft_pad(x, P.AXLE, P.RIB, P.BAR_HL / 2, P.lid_top(P.AXLE) - t / 2, P.MOTOR_TOP + P.FIT))
    for dx in (P.BAT_L / 4, -P.BAT_L / 4):
        x = P.BAT_X + dx
        body += span(x - P.RIB / 2, x + P.RIB / 2, P.BAT_Y - P.BAR_HL, P.BAT_Y + P.BAR_HL, P.BAT_Z + P.BAT_H / 2 + P.FIT, P.FAR) & under_skin(t / 2)
    for x, y in P.LID_SCREWS:
        body -= bore(x, y, P.POST_Z)
    return one(body)


# ------------------------------------------------------------------------------------------------ arm and paddle
def arm_frame(x=0.0):
    """Plane with x = along the arm, y = ahead of it, z = to the robot's left or right, at world x."""
    a = math.radians(P.REST)
    return bd.Plane(origin=(x, *P.PIVOT), x_dir=(0, math.cos(a), math.sin(a)), z_dir=(-1, 0, 0))


def in_arm(points, x0, x1):
    """Extrude a (u, v) outline from world x0 to x1."""
    pl = arm_frame(x1)
    probe = pl.from_local_coords((0, 1, 0)) - pl.origin
    s = 1 if abs(probe.Y - math.sin(math.radians(P.REST))) < 1e-6 else -1
    return bd.extrude(pl * bd.make_face(bd.Polyline(*[(u, s * v) for u, v in points], close=True)), x1 - x0)


def screw_holes(r):
    out = bd.Part()
    for u in P.SCREW_U:
        y, z = P.on_arm(u, 0)
        out += rod_x(r, -P.FAR, P.HORN_X1 + P.EPS, y, z)
    return out


def horn():
    """Milky servo arm: hub on the output spline, long strip with two screws."""
    x0, x1, h = P.PAD_X[0] + P.FLANGE_T, P.HORN_X1, P.ARM_HW
    tip = P.HORN_U - h
    body = in_arm([(0, -h), (tip, -h), (tip, h), (0, h)], x0, x1) + rod_x(h, x0, x1, *P.on_arm(tip, 0))
    body += rod_x(P.HUB_R, x0, P.SERVO_FACE - 2 * P.FIT, *P.PIVOT)
    return one(body - screw_holes(P.M2_TAP / 2))


def paddle():
    """White angle section: a plate that meets the other robot and a flange screwed to the servo arm."""
    (x0, x1), (u0, u1), t = P.PAD_X, P.PAD_U, P.FLANGE_T
    v0, v1, h = P.PAD_V, P.PAD_V + P.PAD_T, P.ARM_HW
    rise = (x1 - x0) * math.tan(math.radians(P.PAD_SKEW))
    y0, z0 = P.on_arm(0, v1)
    face = bd.Plane(origin=(0, y0, z0), x_dir=(1, 0, 0), z_dir=(bd.Vector(0, *P.on_arm(0, 0)) - bd.Vector(0, y0, z0)).normalized())
    s = 1 if face.y_dir.Z > 0 else -1
    body = bd.extrude(face * bd.make_face(bd.Polyline((x0, s * u0), (x1, s * (u0 + rise)), (x1, s * (u1 + rise)), (x0, s * u1), close=True)), P.PAD_T)
    body += in_arm([(P.FLANGE_U, -h), (u1 * P.FLANGE_TAPER, -P.FLANGE_BACK), (u1, P.FLANGE_LIP), (u1, v1), (u0, v1), (u0 - P.FLANGE_STEP, h), (P.FLANGE_U, h)], x0, x0 + t)
    body = soften(one(body), P.CORNER_R)
    return one(body - screw_holes(P.M2_CLEAR / 2))


STROKES = json.loads((Path(__file__).with_name("lettering.json")).read_text(encoding="utf-8"))


def letter(name):
    """One hand-written letter of "Step up", printed into the skin in black."""
    ink, r = bd.Part(), P.INK_W / 2
    for line in STROKES[name]:
        for (xa, ya), (xb, yb) in zip(line, line[1:]):
            n = math.hypot(xb - xa, yb - ya)
            dx, dy = -(yb - ya) / n * r, (xb - xa) / n * r
            ink += plan([(xa + dx, ya + dy), (xb + dx, yb + dy), (xb - dx, yb - dy), (xa - dx, ya - dy)], 0, P.FAR)
        for x, y in line:
            ink += rod_z(r, 0, P.FAR, x, y)
    return one(ink & (under_skin(-P.INK_UP) - under_skin(P.INK_DOWN)))


def tape():
    """Green tape across the back of the paddle's lower edge."""
    (x0, x1), (u0, _) = P.PAD_X, P.PAD_U
    high, t = P.TAPE
    rise = math.tan(math.radians(P.PAD_SKEW))
    xa, xb = x0 + P.PAD_T + P.CORNER_R + P.RUN, x1 - P.CORNER_R
    back = bd.Vector(0, *P.on_arm(0, 0)) - bd.Vector(0, *P.on_arm(0, 1))
    face = bd.Plane(origin=(0, *P.on_arm(0, P.PAD_V + P.PAD_T / 2)), x_dir=(1, 0, 0), z_dir=back.normalized())
    s = 1 if face.y_dir.Z > 0 else -1
    low = [(x, u0 + (x - x0) * rise + P.FIT) for x in (xa, xb)]
    pts = low + [(x, u + high) for x, u in reversed(low)]
    return one(bd.extrude(face * bd.make_face(bd.Polyline(*[(x, s * u) for x, u in pts], close=True)), P.PAD_T / 2 + t))


PARTS = {
    **{f"letter_{n}": partial(letter, n) for n in STROKES}, "tape": tape,
    "tub": tub, "rear_plate": rear_plate, "scoop": scoop, "skin": skin, "horn": horn, "paddle": paddle}
