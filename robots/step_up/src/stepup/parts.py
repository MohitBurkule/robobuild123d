"""Step Up parts, one function per made part, in world coordinates with the arm folded up. The tub comes from robot.cad.chassis
with this robot's arm well, servo posts and short screw posts; the tape skin is its own sloping lid with the chassis's ribs."""
import json
import math
from functools import partial
from pathlib import Path

import build123d as bd

from robot.cad.bay import Box3, Face
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Press, Rails, Shell, Stop
from robot.cad.parts_lib import both, extrude_z, one, plan_profile as plan, rod_x, rod_y, rod_z, side_profile as side, span
from robot.cad import rounding
from robot.cad.rounding import closed_mesh, somewhere

from . import params as P

soften = partial(rounding.soften, refind=True, checks=(closed_mesh(0.3, 0.6),))


# ------------------------------------------------------------------------------------------------ helpers
def bore(x, y, z0, deep=P.INSERT_L + P.CHIP):
    """Blind heat-set bore going up from z0 with a rounded end."""
    z1 = z0 + deep
    rod = rod_z(P.INSERT_R, z0 - P.EPS, z1, x, y).solids()[0]
    return rod.fillet(P.INSERT_R / 2, [e for e in rod.edges().filter_by(bd.GeomType.CIRCLE) if abs(e.center().Z - z1) < P.FIT])


def _plan():
    """Body in plan: wide beside the motors, a waist between the wheels. The rear plate cuts off its rear wall."""
    wide, waist, (a, b), slope = P.BODY_HW, P.WAIST_HW, P.WAIST_Y, 1.15 * (P.BODY_HW - P.WAIST_HW)
    right = [(wide, P.PLATE_Y - P.WALL), (wide, a), (waist, a + slope), (waist, b - slope), (wide, b), (wide, P.FRONT_Y)]
    return Plan(tuple((*p, 0.0) for p in right))


PLAN = _plan()


def outline(inset=0.0, z0=0.0, z1=P.FAR):
    """The body's outline, moved in by `inset`, from z0 to z1."""
    return extrude_z(PLAN.sketch(inset), z0, z1)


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
def tent(x0, x1, top):
    """Box over the servo with sides that slope out."""
    f, drop = P.HOOD_FLARE, P.HOOD_FLARE * math.tan(math.radians(P.SOFT))
    foot = [(x1 + f, 0), (x1 + f, top - drop), (x1, top), (x0, top), (x0 - f, top - drop), (x0 - f, 0)]
    long = bd.extrude(bd.Plane.XZ * bd.make_face(bd.Polyline(*foot, close=True)), P.FAR, both=True)
    y0 = P.LID_LEN[0] + (P.HOOD_TOP - P.LID_REAR) / (P.LID_FRONT - P.LID_REAR) * (P.LID_LEN[1] - P.LID_LEN[0])
    return long & span(-P.FAR, P.FAR, y0 - P.HOOD_BACK, P.FAR, 0, P.FAR)


def hood_room():
    return tent(P.HOOD_X[0], P.HOOD_X[1] - P.WALL, P.HOOD_TOP - P.LID_T)


def _loose():
    """Servo and switch stand in posts of this robot's own: their room, as far as it lies behind the front wall."""
    case, ear, _ = P.SERVO_BODY.at(P.SERVO_X, P.SERVO_Y, P.SERVO_Z).values()
    s, x, y = P.SW_BODY, P.SW_X, P.SW_Y
    switch = Box3((x + s.lo[0], y + s.lo[1], P.SW_SEAT), (x + s.hi[0], y + s.hi[1], P.SW_Z - s.lo[2]))
    return ("servo", case.with_coord(Face(1, 1), P.FRONT_Y - P.WALL)), ("servo ear", ear), ("switch", switch)


def _seat(name, y):
    stop = Stop(-1, P.MOT.tab_gap / 2 - 2 * P.FIT, P.WALL, P.MOT.height / 2, P.FIT)
    return MotorSeat(name, P.MOT, P.MOTOR_X, y, P.AXLE_Z, P.MOTOR_RIBS, P.RIB, P.FIT, stop=stop, slot_gap=P.FIT,
                     grip=P.MOT.height / 2 + P.RUN, under=P.FIT / 2, way=0.0)


SEAM = P.LID_REAR - P.LID_T             # the skin's highest inner face; `inside` has its slope
CHASSIS = Chassis(
    # `soften` rounds the loaded inside corners, so the plan leaves them square
    Shell(PLAN, P.WALL, P.BELLY_Z, P.DECK_Z, SEAM, tuple(Post(x, y, P.BOSS_R) for x, y in P.LID_SCREWS), corner_r=0.0, notch_r=0.0),
    Lid(PLAN, SEAM, P.LID_REAR),
    motors=(_seat("front motor", P.AXLE), _seat("rear motor", -P.AXLE)),
    bays=tuple(Rails(name, body, P.RIB, P.FENCE_UP, P.FIT, lap=P.FENCE_LEG) for name, body in (("battery", P.BATTERY_BOX), ("receiver", P.RECEIVER_BOX))),
    presses=(Press("battery", P.BATTERY_BOX, P.RIB, 2 * P.BAR_HL, P.FIT),),
    loose=_loose(),
)


def servo_seat():
    """Slotted posts for both ears; the case stands on two bars."""
    e0, e1 = P.EAR_X - P.SERVO_EAR_T / 2 - P.FIT, P.EAR_X + P.SERVO_EAR_T / 2 + P.FIT
    z0, top = P.BELLY_Z, P.SERVO_Z + P.SERVO_W / 4
    rear, front = (P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.FIT) for s in (-1, 1))
    y0 = P.EAR_BACK - P.FIT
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


FENCED = [b.grown(P.FIT + 2 * P.RIB) for b in (P.BATTERY_BOX, P.RECEIVER_BOX)]


def loaded(p):
    """Inside corners worth rounding: near a screw, a motor cradle or the servo's posts, above the belly."""
    spots = P.LID_SCREWS + [(x, P.FRONT_Y) for x in P.SCOOP_SCREWS] + [(P.SW_X + s * P.SW_HOLE, P.SW_Y) for s in (1, -1)]
    spots += [(s * P.MOTOR_RIBS[1][0], t * P.AXLE + u * P.MOT.width / 2) for s in (1, -1) for t in (1, -1) for u in (1, -1)]
    spots += [(P.EAR_X, P.SERVO_Y - P.SERVO_CASE / 2)]
    if any(all(lo < v < hi for lo, v, hi in zip(b.lo[:2], (p.X, p.Y), b.hi[:2])) for b in FENCED):
        return False
    return p.Z > P.BELLY_Z + P.FIT and any(math.hypot(p.X - x, p.Y - y) < P.LOAD_R for x, y in spots)


def soft_pad(x, y, hx, hy, z0, z1):
    """Low pad from its root z0 down to its face z1 with sloped sides."""
    face = bd.Plane((x, y, z1), z_dir=(0, 0, 1)) * bd.Rectangle(2 * hx, 2 * hy)
    return bd.extrude(face, z0 - z1, taper=-(90 - P.SOFT))


def inside():
    """What the rear plate and the skin leave free for the parts."""
    return (under_skin(P.LID_T) + hood_room()) & ahead_of_plate()


def outside():
    """The plain tub up to the skin, open at the rear where the plate closes it, with the blocks that back the scoop's ends."""
    (x0, y0), (x1, y1), z1 = P.EAR
    ear = plan([(x0 - P.EPS, y0 - P.EPS), (x1, y1), (x1, P.FRONT_Y), (x0 - P.EPS, P.FRONT_Y)], P.BELLY_Z, z1)
    body = (outline(0, P.BELLY_Z) & under_skin(P.LID_T)) + both(ear)
    return (body - (outline(P.WALL, P.DECK_Z) - ahead_of_plate())) & ahead_of_plate(-P.KEY)


def screw_blocks():
    """Blocks behind the front wall for the scoop's inserts; the left one is one with the skin's post there."""
    hw, deep = P.SCOOP_BOSS
    out = bd.Part()
    for x in P.SCOOP_SCREWS:
        out += span(x - hw, x + hw, P.FRONT_Y - deep, P.FRONT_Y, P.BELLY_Z, P.SCOOP_SCREW_Z + hw)
    x, y = P.LID_SCREWS[1]
    return (out + span(-P.BODY_HW, x + hw, y - hw, P.FRONT_Y, P.BELLY_Z, P.POST_Z)) & outline()


def finished(body):
    """Short screw posts under the skin's bosses, room for case, ear and arm in the front wall, then the loaded corners round."""
    for x, y in P.LID_SCREWS:
        body -= rod_z(P.BOSS_R + P.FIT, P.POST_Z, P.FAR, x, y)
    # the case and the front ear reach through the front wall, the arm swings down through it
    x0, x1 = P.SERVO_X - P.SERVO_H / 2 - P.FIT, P.SERVO_X + P.SERVO_H / 2 + P.GAP
    body -= span(x0, x1, P.FRONT_Y - 2 * P.WALL, P.FAR, P.SERVO_Z - P.SERVO_W / 2 - P.RUN, P.FAR)
    body -= span(P.SCOOP_NOTCH[0], P.SERVO_X, P.FRONT_Y - 2 * P.WALL, P.FAR, P.NOTCH_Z, P.FAR)
    return soften(body, P.FIL, somewhere(loaded))


def tub():
    """Green tub: floor, side and front walls, cradles, posts for the skin's screws."""
    adds = [(well() + servo_seat()) & under_skin(P.LID_T), switch_block(), screw_blocks()]
    cuts = [switch_cut()]
    for x, y in P.LID_SCREWS:
        cuts += [rod_z(P.M2_CLEAR / 2, 0, P.FAR, x, y), rod_z(P.HEAD_R, 0, P.POST_Z - P.POST_WEB, x, y)]
    for x in P.SCOOP_SCREWS:                                                # a bore from the front: turn the upright one
        cuts.append(bd.Pos(x, P.FRONT_Y, P.SCOOP_SCREW_Z) * bd.Rot(90, 0, 0) * bore(0, 0, 0, P.SCOOP_TIP))
    # room for the rounded corner inside the scoop's heel
    y1, z0, c = P.FRONT_Y, P.BELLY_Z, P.FIL + P.FIT
    cuts.append(side([(y1 - c, z0 - P.EPS), (y1 - c, z0), (y1, z0 + c), (y1 + P.EPS, z0 + c), (y1 + P.EPS, z0 - P.EPS)], -P.FAR, P.FAR))
    return CHASSIS.tub(adds, cuts, outside(), inside(), finished)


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
    t = P.LID_T
    solid = outline(0) & ahead_of_plate(P.FIT)
    sheet = solid & (under_skin() - under_skin(t))
    hood = tent(*P.HOOD_X, P.HOOD_TOP) & span(-P.FAR, P.FAR, -P.FAR, P.HOOD_Y1, 0, P.FAR)
    room = hood_room()
    walls = (hood - room) - under_skin(t)
    body = sheet - room + walls
    # bosses
    for x, y in P.LID_SCREWS:
        body += rod_z(P.BOSS_R, P.POST_Z, P.FAR, x, y) & under_skin(t / 2) & outline(P.WALL + P.FIT * 2) & ahead_of_plate(P.FIT)
    # bars over the motors
    bars = (P.MOTOR_X + P.BAR_IN, P.MOTOR_X + P.MOT.back + P.BAR_BACK)
    for x in bars:
        body += both(span(x - P.RIB / 2, x + P.RIB / 2, -P.AXLE - P.BAR_HL, P.BAR_HL - P.AXLE, P.MOTOR_TOP + P.FIT, P.FAR)) & under_skin(t / 2)
    body = one(body)
    x0, x1 = P.WELL_X
    body -= span(x0, x1, P.WELL_Y0, P.FAR, 0, P.FAR)
    body = soften(body, P.FIL)
    for x in bars:
        body += both(soft_pad(x, P.AXLE, P.RIB, P.BAR_HL / 2, P.lid_top(P.AXLE) - t / 2, P.MOTOR_TOP + P.FIT))
    for press in CHASSIS.presses:
        for rib in press.blocks(CHASSIS.lid_plate):
            body += rib.solid() & under_skin(t / 2)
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
