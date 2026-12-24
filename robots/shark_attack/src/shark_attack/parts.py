"""Shark Attack manufactured parts, built in world coordinates at rest (floor Z = 0).
Tub and lid come from robot.cad.chassis with this robot's own shapes: sloped nose, arm post, screw posts, humps."""
import math
from functools import partial

import build123d as bd

from robot.cad import gears
from robot.cad.parts_lib import (
    BlindBore, both, DShaftWheel, extrude_z, rod_along as rod, side_profile as prism, span as box, x_rod,
)
from robot.cad import rounding
from robot.cad.chassis import Chassis, Cradle, Lid, Plan, Post, Shell, Stop
from robot.cad.chassis.fittings import span as room_box
from robot.cad.rounding import at_mid
from robot.shapes import pair

from . import params as P

soften = partial(rounding.soften, retry=(0.95, 1.35, 1.0), checks=(rounding.closed_mesh(poles_ok=True),))

BIG = 200.0
C, LOW = bd.Align.CENTER, bd.Align.MIN
DOWN = (0, 0, -1)


# ------------------------------------------------------------------------------------------------------- helpers
def bore(at, direction, extra=P.BORE_EXTRA):
    """Insert bore, its blind end rounded so that it is no notch."""
    return BlindBore(P.BORE_D / 2, P.INSERT_L + extra, P.BORE_D / 3).at(at, direction)


# --------------------------------------------------------------------------------------------------- screw tables
def plate_screws():
    """(x, (y, z)) on the plate face: upper right, lower right, upper left, lower left."""
    return [(s * x, P.plate(z)) for s in (1, -1) for x, z in P.PLATE_SCREWS]


def panel_screws(side):
    return [(side * P.PANEL_X, y, z) for y, z in P.PANEL_SCREWS]


def lid_screws():
    """(x, y, seat z): front pair on the raised pads, rear pair on the rim."""
    return ([(s * P.LID_SCREW[0], P.LID_SCREW[1], P.PAD_TOP) for s in (1, -1)]
            + [(s * P.LID_REAR[0], P.LID_REAR[1], P.TUB_TOP + P.LID_T) for s in (1, -1)])


def servo_screws():
    return [(P.SERVO_Y + s * P.EAR_PITCH, P.AXIS_Z) for s in (-1, 1)]


# --------------------------------------------------------------------------------------------------------- tub
def tub_plan(front, corner=0.0):
    """Plan of the tub: straight sides, rear corners folded in like the side panels; `corner` rounds them to sit inside those."""
    x, y, f = P.TUB_X, P.PANEL_CORNER_Y + P.PLAN_CUT, P.PANEL_FOLD
    return Plan(((x - f, y - f, 0.0), (x, y, corner), (x, front, 0.0)))


def behind_nose(depth):
    """Everything on the robot side of the plane `depth` behind the plate face."""
    a, b = P.plate(-P.BIG_Z, depth), P.plate(P.BIG_Z, depth)
    return prism([a, b, (-BIG, b[1]), (-BIG, a[1])], -BIG, BIG)


def knife(z, depth):
    """Cutter that blunts the edge a slab parallel to the plate gets at its rear where it ends level at height z."""
    y = level(z, depth)[0]
    return box(-BIG, BIG, y - P.BLUNT, y + P.BLUNT, z - P.BLUNT * math.tan(P.SLOPE), z + P.BLUNT)


def posts():
    """Screw posts below the lid and servo ear posts, all standing on the floor. The lid's own posts belong to the shell."""
    z0, r = P.BELLY_Z, P.BOSS_R
    t = bd.Part()
    for x, y in P.DECK_SCREWS:      # the outer ones reach the side walls, in line with the panel screws' posts
        t += box(-BIG if x < -P.BAT_X else x - r, BIG if x > P.BAT_X else x + r, y - r, y + r, z0, P.DECK_Z)
    for _, y, z in panel_screws(1):
        t += both(box(P.TUB_X - P.WALL - P.INSERT_L - P.TIP_WALL, P.TUB_X, y - r, y + r, z0, z + r))
    ex, length = P.SERVO_X + P.EAR_X1, P.EAR_POST_L
    for (_, zz), s in zip(servo_screws(), (-1, 1)):
        face = P.SERVO_Y + s * (P.SERVO_L / 2 + P.GAP / 2)
        y0, y1 = (face, BIG) if s > 0 else (face - length, face)      # the front one grows out of the nose wall
        if s > 0:       # top square to the nose wall
            rise = -P.PLATE_IN[2] / -P.PLATE_IN[1]
            t += prism([(y0, z0), (y0, zz + P.BOSS_R - P.FIL), (y1, zz + P.BOSS_R - P.FIL + (y1 - y0) * rise), (y1, z0)], ex, ex + P.EAR_POST)
        else:
            t += box(ex, ex + P.EAR_POST, y0, y1, z0, zz + P.BOSS_R)
    return t


def arm_post():
    """Middle disc of the three on the pivot, on its post with a wider foot."""
    (y, z), z0 = P.HINGE, P.FLOOR_Z - P.FUSE
    m, w, k = P.ARM_MID_X, P.POST_W / 2, P.KNUCKLE_R
    t = prism([(y - k, z0), (y + P.POST_FRONT, z0), (y + P.POST_FRONT, z), (y - k, z)], m - w, m + w) + x_rod(m - w, m + w, (y, z), k)
    return t + box(m + w - 1, P.FOOT_X, y - k, y + P.POST_FRONT, z0, P.FOOT_Z)


def motor_bay(side):
    """Cradle of one motor: saddles, ribs front and rear of the gearbox, stops behind the can and under the shaft."""
    half, x, m = P.MOTOR_W / 2, side * P.MOTOR_X, P.MOT
    body = room_box(x + side * m.tail, x + side * m.face, P.WHEEL_Y - half, P.WHEEL_Y + half, P.AXLE_Z - P.MOTOR_H / 2, P.AXLE_Z + P.MOTOR_H / 2)
    mid, up, play = side * body.center[0], P.MOTOR_H / 2, P.GAP / 2
    back, end = P.MOTOR_X + m.tail - P.GAP, P.MOTOR_FACE_X + P.SNUG + P.NECK_T
    saddles = tuple(tuple(sorted((side * (back + a), side * (back + a + P.RIB)))) for a in P.SADDLES)

    def rib(where, x0, x1, t):
        return Stop(where, (x1 - x0) / 2, t, up, play, side * ((x0 + x1) / 2 - mid), axis=1)

    return Cradle(f"motor {side}", body, saddles, under=P.SNUG, stops=(
        rib(-1, back - P.CRADLE_RIB, end, P.RIB), rib(1, P.MOTOR_FACE_X - P.CRADLE_FRONT, end, P.CRADLE_RIB),
        Stop(-side, half + play, P.CRADLE_RIB, up - P.TAB_DROP, P.GAP), Stop(side, half + play + P.FUSE, P.NECK_T, up - P.SHAFT_D, P.SNUG)))


def servo_room():
    """The servo's body with a slip gap, cut out of everything near it."""
    l, w, g = P.SERVO_L / 2, P.SERVO_W / 2, P.GAP / 2
    y, z = P.SERVO_Y, P.AXIS_Z
    room = box(P.SERVO_X - P.SERVO_H / 2 - g, P.SERVO_TOP_X, y - l - g, y + l + g, P.FLOOR_Z, z + w + g)
    ears = P.EAR_PITCH + P.EAR_POST_L / 2 + g
    x0, x1 = P.SERVO_X + P.EAR_X0 - P.RUN, P.SERVO_X + P.EAR_X1
    room += box(x0, x1, y - ears - 2 * P.FIL, y + ears, P.FLOOR_Z, z + w + g)       # past the rounding at the rear post's foot
    # the front ear stands in a window of the nose wall, covered by the plate
    low, high = P.WINDOW_Z
    window = slot((x0 + x1) / 2, x1 - x0, high, P.FIL, low) & behind_nose(P.STACK - P.SNUG)
    # the side along the ear post stays flush with it
    return room + bd.fillet([e for e in deep_end(window).edges() if (e @ 0.5).X < x1 - P.SNUG], P.FIL)


def battery_bay():
    """Fence round the pack: open in the middle of its inner side for the leads, beside the wheel and behind the switch."""
    (x0, y0, _), (x1, y1, _) = BATTERY.lo, BATTERY.hi
    (xm, ym, _), g = BATTERY.center, P.GAP
    third = (y1 - y0 + 2 * g) / 3

    def wall(end, a, b, axis=0):
        return Stop(end, (b - a) / 2, P.FENCE_T, P.FENCE_H, g, (a + b) / 2 - (xm if axis else ym), axis=axis)

    return Cradle("battery", BATTERY, (), stops=(
        wall(-1, y0 - g, y0 - g + third), wall(-1, y1 + g - third, y1 + g), wall(1, P.FENCE_Y0, y1 + g),
        wall(1, P.SW_X + P.SW_L / 2 + P.SNUG, x1 + g + P.FENCE_T, axis=1)))


def deep_end(cutter):
    """Face of a cutter through the plate or nose wall that lies farthest inside the robot."""
    return max(cutter.faces(), key=lambda f: f.center().dot(bd.Vector(*P.PLATE_IN)))


def level(z, depth):
    """Point `depth` behind the plate face at world height z."""
    return P.plate(z - depth * P.PLATE_IN[2], depth)


def tang():
    """Tail of a barbed fork behind the plate: taller than the plate's slot, so the plate locks it in."""
    d0, d1, t = P.STACK + P.SNUG, P.STACK + P.TANG_D, P.BARB_T / 2
    z0, z1 = P.TANG_Z
    return prism([P.plate(z1, d0), P.plate(z0, d0), P.plate(z0, d1), P.plate(z1, d1)], P.BARB_X - t, P.BARB_X + t)


def tang_pocket():
    """Press-fit slot in the tub's nose for the tang, round at its ends and along its bottom, beyond the square tang."""
    t = P.BARB_T / 2 - P.PRESS       # the metal tang is pressed into the plastic
    r = t - P.PRESS
    more = t
    solid = slot(P.BARB_X, 2 * t, P.TANG_Z[1] + more * math.sin(P.SLOPE), r, P.TANG_Z[0] - more * math.sin(P.SLOPE)) - behind_nose(P.STACK + P.TANG_D + P.TANG_END)
    return bd.fillet(deep_end(solid).edges(), r - P.SNUG)


class Slid(Cradle):
    """A part that slides out along the floor from under what stands over it: its place is checked, no way up is cut."""

    def ways(self, top):
        return []


def _both_sides(name, x0, x1, *rest):
    """A named room on the right and its mirror image on the left, for `Chassis.loose`."""
    return ((f"{name} right", room_box(x0, x1, *rest)), (f"{name} left", room_box(-x0, -x1, *rest)))


def _build_chassis():
    z0, zf, top, r = P.BELLY_Z, P.FLOOR_Z, P.TUB_TOP, P.BOSS_R
    (fx, fy), (rx, _) = P.LID_SCREW, P.LID_REAR
    front, rear = level(z0, P.STACK)[0] - P.BLUNT, P.PANEL_CORNER_Y + P.PLAN_CUT - P.PANEL_FOLD
    # the lid's screw posts are longer than round their screws: the front ones along the wall, the rear ones up to the cradles
    long = ((fx - r, P.TUB_X, fy - 2 * r, P.LID_FRONT_Y + r), (rx - r, rx + r, rear, P.WHEEL_Y - P.MOTOR_W / 2 - P.RIB))
    servo = P.SERVO_BOX.at(P.SERVO_X, P.SERVO_Y, P.AXIS_Z)
    del servo[" ear high"]                  # stands in a window of the nose wall, see servo_room()
    m, half, tab = P.MOT, P.WHEEL_W / 2, P.MOT.tab_t / 2 + P.SNUG
    return Chassis(
        # `soften` rounds the inside corners all together, so the plan leaves them square
        Shell(tub_plan(front), P.WALL, z0, zf, top, tuple(Post(s * x, y, r, square=True) for x, y in (P.LID_SCREW, P.LID_REAR) for s in (1, -1)),
              keep=(*long, *((-x1, -x0, *ys) for x0, x1, *ys in long)), corner_r=0.0, notch_r=0.0),
        Lid(tub_plan(P.LID_FRONT_Y, P.CORNER_R), top, top + P.LID_T),
        bays=(motor_bay(1), motor_bay(-1), battery_bay(), Slid("switch", SWITCH, ())),
        loose=(*((f"servo{part}", b) for part, b in servo.items()), ("receiver", RECEIVER), *P.PACK.leads("battery", BATTERY),
               *_both_sides("solder tabs", P.MOTOR_X + m.back, P.MOTOR_X + m.tail, P.WHEEL_Y - m.tab_out, P.WHEEL_Y + m.tab_out, P.AXLE_Z - tab, P.AXLE_Z + tab),
               # the wheels stand in wells of the floor: from the axle up their room is free
               *_both_sides("wheel", P.WHEEL_X - half, P.WHEEL_X + half, P.WHEEL_Y - P.WHEEL_D / 2, P.WHEEL_Y + P.WHEEL_D / 2, P.AXLE_Z, P.WHEEL_D)))


BATTERY = P.PACK.at(P.BAT_X, P.BAT_Y, P.FLOOR_Z)
RECEIVER = P.BOARD.at(P.ESC_X, P.ESC_Y, P.ESC_Z - P.ESC_H / 2)
SWITCH = P.SLIDE.at(P.SW_X, P.SW_Y, P.FLOOR_Z + P.SW_LIFT)
CHASSIS = _build_chassis()


def nose_room():
    """What bounds the hollow of the tub in front: the inside of the sloped nose, upright in its lowest part."""
    d = P.STACK + P.NOSE_T
    y = level(P.NOSE_FOOT_Z, d)[0]
    bay = behind_nose(d) & box(-BIG, BIG, -BIG, y, 0, BIG)
    bend = [e for e in bay.edges().filter_by(bd.Axis.X) if abs((e @ 0.5).Y - y) < P.SNUG and abs((e @ 0.5).Z - P.NOSE_FOOT_Z) < P.SNUG]
    return bd.fillet(bend, P.NOSE_R)


def above_nose():
    """The nose wall ends above the plate screws."""
    return slot(0, 2 * P.NOSE_X, P.BIG_Z, P.FIL, P.NOSE_TOP)


def outside():
    """The tub as one block: corners rounded inside the side panels, sloped nose, arm channel at the rear."""
    shell, slack = CHASSIS.shell, P.CHANNEL_X + 2 * P.HUMP_T
    front = shell.plan.half[-1][1]
    block = extrude_z(tub_plan(front, P.CORNER_R).sketch(), shell.bottom, shell.top) & behind_nose(P.STACK)
    return block - above_nose() - box(-slack, slack, -BIG, P.BRIDGE[0] + P.GAP, P.BRIDGE[1] - P.GAP, BIG)


def rounded_corners(body):
    """All inside corners but those of the fittings, whose roots stay clear of the bought parts, then the rear posts against the cradles."""
    walls = [b.grown(P.SNUG) for b in CHASSIS.fitted()]

    def free(p):
        return not any(all(lo <= c <= hi for lo, c, hi in zip(b.lo, p, b.hi)) for b in walls)

    y = P.WHEEL_Y - P.MOTOR_W / 2 - P.RIB
    body = soften(body, P.FIL, at_mid(free))
    return soften(body, P.FIL, at_mid(lambda p: p.Y < y and p.Z > P.FLOOR_Z + P.SNUG)) + switch_pad()


def switch_pad():
    """Pocket for the switch, open to the rear, its front corners round."""
    zf = P.FLOOR_Z
    l, w = P.SW_L / 2 + P.SW_PLAY, P.SW_W / 2 + P.SNUG
    pocket = box(-l, l, -BIG, w, zf + P.SW_LIFT, BIG)
    pocket = bd.fillet(pocket.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1], P.FIL)
    u, v = P.SW_L / 2 - P.GAP + P.SW_END[0] / 2 + P.CRADLE_RIB, P.SW_END[1] / 2 + P.CRADLE_RIB        # a full wall around the slot's wide ends
    rear = max(-v, P.BAT_Y + P.BAT_L / 2 + P.SNUG - P.SW_Y)         # clear of the pack
    return bd.Pos(P.SW_X, P.SW_Y, 0) * (box(-u, u, rear, v, zf - P.FUSE, zf + P.SW_LIFT + 2) - pocket)


def switch_slot():
    """Slot in the belly for the slider, with wider ends."""
    top = P.FLOOR_Z + P.SW_LIFT + 1
    opening = box(-P.SW_SLOT[0] / 2, P.SW_SLOT[0] / 2, -P.SW_SLOT[1] / 2, P.SW_SLOT[1] / 2, 0, top)
    ends = box(-P.SW_END[0] / 2, P.SW_END[0] / 2, -P.SW_END[1] / 2, P.SW_END[1] / 2, 0, top)
    ends = bd.fillet(ends.edges().filter_by(bd.Axis.Z), P.FIL)
    return bd.Pos(P.SW_X, P.SW_Y, 0) * (opening + [bd.Pos(s * (P.SW_L / 2 - P.GAP), 0) * ends for s in (1, -1)])


def sector_well():
    """Room for the servo's gear sector in the floor and through the nose wall."""
    x0, x1 = P.SECTOR_X[0] - P.RUN / 2, P.ARM_MID_X - P.POST_W / 2
    well = x_rod(x0, x1, (P.AXIS_Y, P.AXIS_Z), P.MODULE * (P.Z_SERVO / 2 + 1) + P.RUN) & box(-BIG, BIG, -BIG, BIG, P.FLOOR_Z, BIG)
    return (well & behind_nose(P.STACK + P.NOSE_T)) + slot((x0 + x1) / 2, x1 - x0, P.BIG_Z, P.FIL, P.GEAR_SLOT_Z)


def bores():
    """Every insert bore, screw pilot and pin bore of the tub."""
    top, ex = P.TUB_TOP, P.SERVO_X + P.EAR_X1
    out = [bore((x, *P.plate(yz[1], P.STACK)), P.PLATE_IN) for x, yz in plate_screws()]
    out += [bore((x, y, top), DOWN, P.BORE_LONG if z == P.PAD_TOP else P.BORE_EXTRA) for x, y, z in lid_screws()]
    out += [bore((x, y, P.DECK_Z), DOWN) for x, y in P.DECK_SCREWS]
    out += [half for _, y, z in panel_screws(1) for half in pair(bore((P.TUB_X, y, z), (-1, 0, 0)))]
    out += [x_rod(ex - 1, ex + P.EAR_POST + 1, yz, P.TAP_D / 2) for yz in servo_screws()]
    out.append(x_rod(P.SERVO_TOP_X, P.FOOT_X + 1, (P.AXIS_Y, P.AXIS_Z), P.DRIVER_R))
    return [*out, x_rod(P.ARM_MID_X - P.POST_W, P.ARM_MID_X + P.POST_W, P.HINGE, P.PIN_D / 2 - P.PRESS)]


def tub():
    shell, half = CHASSIS.shell, P.WHEEL_W / 2 + P.RUN
    inside = (extrude_z(shell.plan.sketch(P.WALL / 2), shell.bottom, shell.top) & behind_nose(P.STACK + P.NOSE_T / 2)) - above_nose()
    well = box(P.MOTOR_FACE_X + P.SNUG + P.NECK_T, P.WHEEL_X + half, P.WHEEL_Y - P.WELL, P.WHEEL_Y + P.WELL, 0, P.FLOOR_Z + P.FUSE)
    wells = pair(bd.fillet(well.edges().filter_by(bd.Axis.Z), P.FIL))
    cuts = [switch_slot(), *pair(tang_pocket()), *wells, sector_well(), servo_room(), *bores()]
    return CHASSIS.tub([posts() & inside, arm_post()], cuts, outside(), nose_room(), rounded_corners)


def deck():
    """Inner deck: holds motors and battery down and carries the receiver / speed controller."""
    z0, z1, r = P.DECK_Z, P.DECK_Z + P.DECK_T, P.BOSS_R
    reach, half = P.MOTOR_FACE_X - P.DECK_PLAY, P.MOTOR_W / 2
    rear = P.HUMP_Y[1] + P.HUMP_T + P.RUN / 2
    d = box(-reach, reach, rear, P.WHEEL_Y + half + P.DECK_PLAY, z0, z1)
    (x, y), (lx, ly), (rx, ry) = P.DECK_SCREWS
    d += box(-P.CURTAIN_X - P.CURTAIN_T, x + r, y - r + P.FIL, rear + P.FUSE, z0, z1)         # hides the leads below the arm
    # left: carries the ESC, with a wall towards the open side of the hump; right: covers the battery
    front = P.ESC_Y + P.ESC_L / 2 - P.DECK_PLAY
    inner = -(P.WHEEL_X - P.WHEEL_W / 2 - P.RUN)          # beside the wheel
    d += box(inner, -P.CURTAIN_X, rear, front, z0, z1) + box(lx - r, inner + P.FUSE, ly - r, ly + r, z0, z1)
    for s in (-1, 1):
        x = P.ESC_X + s * (P.ESC_W / 2 - P.RAIL_IN)
        d += box(x - P.RIB / 2, x + P.RIB / 2, P.ESC_Y - P.ESC_L / 2 + 2 * r, P.ESC_Y + P.ESC_L / 2 - 2 * r, z0, z1 + P.ESC_FOOT)
    play, gap = P.HUMP_T + P.RUN / 2, P.STACK + P.NOSE_T + P.RUN / 2
    wall = prism([(P.HUMP_Y[0] + play, z0), level(z0, gap), level(P.TUB_TOP, P.STACK + P.RUN),
                  (P.HUMP_Y[2] - P.HUMP_T - P.RUN, P.CURTAIN_Z),
                  (P.HUMP_Y[1] + play, P.CURTAIN_Z),
                  (P.HUMP_Y[0] + play, P.TUB_TOP)], -P.CURTAIN_X - P.CURTAIN_T, -P.CURTAIN_X)
    d += wall
    over = P.plate(P.NOSE_TOP, P.STACK + P.NOSE_T)[0] + P.GAP          # just over the nose wall's rear edge
    d += box(P.DECK_RIGHT_X, -inner, rear, over, z0, z1) + box(-inner - P.FUSE, rx + r, ry - r, ry + r, z0, z1)
    # closes the view down to the pack behind the arm post and the sector
    tips = P.MODULE * (P.Z_SERVO / 2 + 1) + P.RUN
    d += box(-P.CURTAIN_X, P.DECK_RIGHT_X + P.FUSE, rear, P.AXIS_Y - tips, z0, z1)
    d = soften(d, P.FIL)
    for yy in (P.BAT_Y - P.PAD_Y, P.BAT_Y + P.PAD_Y):          # pads that reach down to the pack
        d += box(P.BAT_X - P.PAD_Y / 2, P.BAT_X + P.PAD_Y, yy - P.PAD_OUT / 2, yy + P.PAD_OUT / 2, P.FLOOR_Z + P.BAT_H + P.SNUG, z0 + P.FUSE)
    top = P.AXLE_Z + P.MOTOR_H / 2 + P.SNUG
    d += both(box(P.MOTOR_X, reach, -half / 2, half / 2, top, z0 + P.FUSE))          # and onto the gearboxes
    for x, y in P.DECK_SCREWS:
        d -= rod((x, y, z1), DOWN, P.CLEAR_D / 2, P.DECK_T + 1, back=1)
    return d


# --------------------------------------------------------------------------------------------------------- lid
def hump(shrink=0.0):
    """Right hump: sloping front, outer side and rear; upright inner face."""
    xi, xt, xf = P.HUMP_X
    yr, yrt, yft, yf = P.HUMP_Y
    s = shrink
    low = [(xi, yr + s), (xf - s, yr + s), (xf - s, yf - s), (xi, yf - s)]
    high = [(xi, yrt + s), (xt - s, yrt + s), (xt - s, yft - s), (xi, yft - s)]
    faces = [bd.Pos(0, 0, z) * bd.make_face(bd.Polyline(*q, close=True)) for q, z in ((low, P.TUB_TOP), (high, P.HUMP_Z))]
    solid = bd.loft(faces, ruled=True)
    # the front corner dies into the screw pad and stays sharp
    outer = solid.edges().filter_by(lambda e: abs((e % 0.5).Z) > 0.5).group_by(bd.Axis.X)[-1].sort_by(bd.Axis.Y)[:1]
    return bd.fillet(outer, P.HUMP_R)


def humps():
    """Right hump and the raised pad of the front lid screw."""
    z0, (px, py), r = P.TUB_TOP, P.LID_SCREW, P.BOSS_R
    foot = py - r - P.SNUG
    return hump() + prism([(P.LID_FRONT_Y, z0), (P.LID_FRONT_Y, P.PAD_TOP), (foot, P.PAD_TOP), (foot - P.PAD_TOP + z0, z0)], px - r - P.FUSE, P.TUB_X)


def lid_shape(plate_and_humps):
    """The lid's plate opened between and under the humps, with the strip under the arm and one sloping front, corners round."""
    z0, z1, t, xi, roof = P.TUB_TOP, P.TUB_TOP + P.LID_T, P.HUMP_T, P.HUMP_X[0], P.HUMP_Z - P.HUMP_T
    hollow = hump(t) - box(0, BIG, -BIG, BIG, roof, BIG)
    solid = plate_and_humps - box(-xi, xi, -BIG, BIG, 0, BIG)
    solid -= both(hollow + box(xi - 1, xi + 1, P.HUMP_Y[1] + t, P.HUMP_Y[2] - t, z0 - 1, roof))
    # strip under the arm joins the two halves and is the arm's rest
    y0, (y1, b0, b1) = -BIG, P.BRIDGE
    join = box(-xi - t, xi + t, y0, y1, b0, b1) + both(box(xi, xi + t, y0, y1, b0, z1))
    rest = box(P.ARM_MID_X - P.REST_W, P.ARM_MID_X + P.REST_W, P.LID_REAR[1], y1, b1 - P.FUSE, P.CHEEK_LOW - P.SNUG)
    rest -= box(P.ARM_MID_X - P.SLOT_W, P.ARM_MID_X + P.SLOT_W, y0 - 1, y1 + 1, b1, BIG)     # the blade reaches below the arm
    solid += join & extrude_z(CHASSIS.shell.plan.sketch(), 0, BIG)
    # one sloping front for humps, pads and rim
    solid &= prism([(P.HUMP_Y[3], z0), (P.HUMP_Y[2], P.HUMP_Z), (-BIG, P.HUMP_Z), (-BIG, 0), (P.HUMP_Y[3], 0)], -BIG, BIG)
    return soften(both(soften(solid & box(0, BIG, -BIG, BIG, 0, BIG), P.FIL)) + rest, P.FIL)


def lid():
    return CHASSIS.lid(pair(humps()), [rod(at, DOWN, P.CLEAR_D / 2, BIG / 4, back=BIG / 4) for at in lid_screws()], lid_shape)


# ------------------------------------------------------------------------------------------------- front plate
def slot(x, w, z, r, z0=-P.BIG_Z):
    """Cutter for a slot of width w between the heights z0 and z on the plate's face, square to the plate."""
    sk = bd.Pos(x, 0) * bd.Rectangle(w, (z - z0) / math.sin(P.SLOPE), align=(C, bd.Align.MAX))
    sk = bd.fillet(sk.vertices(), r)
    return bd.Plane(origin=(0, *P.plate(z)), x_dir=(1, 0, 0), z_dir=P.PLATE_IN) * bd.extrude(sk, amount=P.STACK + P.NOSE_T + 2, both=True)


def plate(barbs=False):
    (xb, _, zb), (xt, _, zt) = P.PLATE_BOT, P.PLATE_TOP
    thick = P.PLATE_T / math.sin(P.SLOPE)
    (yb, _), (yt, _), c = P.plate(zb), P.plate(zt), P.BLUNT
    rise = c * math.tan(P.SLOPE)
    band = prism([(yb - c, zb), (yb - c, zb + rise), (yt, zt), (yt - thick + c, zt), (yt - thick + c, zt - rise), (yb - thick, zb)], -BIG, BIG)
    wt, wb, zn = P.NOTCH
    right = [(xb, zb), (xt, zt), (wt, zt), (wb, zn)]
    front = bd.Plane.XZ * bd.make_face(bd.Polyline(*right, *[(-x, z) for x, z in reversed(right)], close=True))
    p = band & bd.extrude(front, amount=BIG, both=True)
    if barbs:
        # thicker behind the screws: takes the place of the comb sheet
        flat, deep = P.PLATE_T - P.FUSE, P.STACK
        back = prism([level(zb, flat), P.plate(zt, flat), P.plate(zt, deep), level(zb, deep)], -P.BACK_X, P.BACK_X)
        p = soften(p + (back & bd.extrude(front, amount=BIG, both=True)), P.FIL)
        t = P.BARB_T / 2 + P.SNUG
        p -= both(slot(P.BARB_X, 2 * t, P.BARB_SLOT_Z, t - P.SNUG / 10))
    else:
        w = P.TINE_W / 2 + P.GAP
        for x in P.TINE_X:
            p -= both(slot(x, 2 * w, P.TINE_SLOT_Z, P.FIL))
    for x, yz in plate_screws():
        p -= rod((x, *yz), P.PLATE_IN, P.CLEAR_D / 2, P.STACK + 1, back=1)
    return p - (box(-wb, wb, -BIG, BIG, 0, BIG) & knife(zn, P.STACK if barbs else P.PLATE_T))


def sheet(points, t, line_r, side_ref):
    """Bent sheet profile: polyline along one face with bends of radius line_r, thickness t towards side_ref."""
    line = bd.Polyline(*points)
    knees = line.vertices().sort_by(lambda v: min((bd.Vector(v) - bd.Vector(*p)).length for p in points[1:-1]))[:len(points) - 2]
    line = bd.fillet(knees, line_r)
    faces = [bd.make_face(bd.offset(line, t, side=s)) for s in (bd.Side.LEFT, bd.Side.RIGHT)]
    return min(faces, key=lambda f: (f.center() - bd.Vector(*side_ref)).length)


def comb():
    """Clear polycarbonate fork sheet: a band clamped behind the plate, folded out into four tines."""
    top, foot = P.plate(P.COMB_TOP_Z, P.PLATE_T), P.plate(0, P.PLATE_T)
    tip = (P.TINE_TIP_Y, P.TINE_TIP_Z + P.COMB_T)
    # knee: the tine's top line, drawn back from the tip, meets the back of the plate
    slope, tine = math.tan(P.SLOPE), math.tan(P.TINE_A)
    y = (foot[1] + slope * foot[0] - tip[1] - tine * tip[0]) / (slope - tine)
    knee = (y, tip[1] + tine * (tip[0] - y))
    face = sheet([(0, *top), (0, *knee), (0, *tip)], P.COMB_T, P.BEND_R, (0, 0, 0))
    solid = bd.extrude(face, amount=BIG / 2, dir=(1, 0, 0), both=True)
    half, edge, band = P.TINE_X[1] + P.TINE_W / 2 - P.FUSE, P.BAND_BACK, P.BAND_BACK + P.COMB_BAND
    # outline of the band, drawn in the plane of the plate with its origin on the knee
    sk = bd.Pos(0, (edge + band) / 2) * bd.Rectangle(2 * half, band - edge)
    for x in (*P.TINE_X, *(-a for a in P.TINE_X)):
        sk += bd.Pos(x, edge + 1) * bd.Rectangle(P.TINE_W - 2 * P.SNUG, BIG, align=(C, bd.Align.MAX))
    for s in (1, -1):
        sk += bd.Pos(s * P.PLATE_SCREWS[1][0], band - 1) * bd.Rectangle(P.COMB_TAB_W, BIG, align=(C, LOW))
    corners = [v for v in sk.vertices() if min(abs(v.Y - edge), abs(v.Y - band)) < P.SNUG and abs(v.X) < half - 1]
    solid &= bd.Plane(origin=(0, *knee), x_dir=(1, 0, 0), z_dir=P.PLATE_IN) * bd.extrude(bd.fillet(corners, P.COMB_FIL), amount=BIG, both=True)
    for x, yz in plate_screws():
        solid -= rod((x, *yz), P.PLATE_IN, P.CLEAR_D / 2, P.STACK + 1, back=1)
    return solid


# param: organic barb outline read off photo aws76 through the solved camera (y, z)
def barb_outline():
    return [(55.4, 0.3), (85.6, 0.3), (86.3, 1.2), (74.9, 7.4), (73.1, 6.7), (73.1, 2.9), (55.6, 4.9)]


def barb(side):
    """Grey barbed fork: tang behind the plate, web in the slot, arm along the floor with its barb."""
    t, back = P.BARB_T / 2, P.STACK + P.SNUG
    slot = P.BARB_SLOT_Z - P.BARB_T / 2         # square corners below the round end of the plate's slot
    low, high = barb_outline()[0], barb_outline()[-1]
    x0, x1 = P.BARB_X - t, P.BARB_X + t
    foot = P.BARB_FOOT_Z
    b = prism(barb_outline(), x0, x1) + tang()
    b += prism([P.plate(slot), P.plate(high[1] + 1), high, low, P.plate(foot), level(foot, back), P.plate(slot, back)], x0, x1)
    b = soften(b, P.BARB_FIL)
    return b if side > 0 else bd.mirror(b, bd.Plane.YZ)


# --------------------------------------------------------------------------------------------------- side panels
def panel(side):
    """1.5 mm clear polycarbonate, folded in by 45 degrees at the rear corner."""
    x, y, f = P.PANEL_X, P.PANEL_CORNER_Y, P.PANEL_FOLD
    face = sheet([(x, P.PLATE_BOT[1]), (x, y), (x - f, y - f)], P.PANEL_T, P.BEND_R + P.PANEL_T, (0, 0, 0))
    s = bd.Pos(0, 0, P.PANEL_BOT) * bd.extrude(face, amount=P.PANEL_TOP - P.PANEL_BOT, dir=(0, 0, 1))
    # front edge runs down the back of the front plate; upper corner cut off (photo aws72)
    d = P.STACK + P.SNUG
    s &= prism([P.plate(-1, d), P.plate(P.PANEL_CHAMFER_Z, d), (P.PANEL_CHAMFER_Y, P.PANEL_TOP), (-BIG, P.PANEL_TOP), (-BIG, -1)], 0, BIG)
    for at in panel_screws(1):
        s -= rod(at, (-1, 0, 0), P.CLEAR_D / 2, P.PANEL_T + 1, back=1)
    return s if side > 0 else bd.mirror(s, bd.Plane.YZ)


# ----------------------------------------------------------------------------------------------------------- arm
def mesh_deg():
    """Angle (degrees, y to z) from the arm pivot to the servo axis."""
    return math.degrees(math.atan2(P.AXIS_Z - P.HINGE[1], P.AXIS_Y - P.HINGE[0]))


def x_gear(z, x0, x1, yz, turn, gap=False):
    """Spur gear on an X axis with a tooth (or a gap) pointing at `turn` degrees in the y-z plane."""
    g = gears.spur(P.MODULE, z, x1 - x0, backlash=P.BACKLASH, gap=gap)
    here = bd.Plane(origin=((x0 + x1) / 2, *yz), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return here * bd.Rot(0, 0, turn) * g


def servo_gear():
    """Sector on the servo spline: only the teeth that meet the arm are there, so it clears the floor."""
    (x0, x1), yz, up = P.SECTOR_X, (P.AXIS_Y, P.AXIS_Z), mesh_deg() + 180
    n, (d0, d1) = P.Z_SERVO, P.SECTOR_DEG
    turns = [math.radians(up + d0 + (d1 - d0) * i / n) for i in range(n + 1)]
    fan = prism([yz] + [(yz[0] + P.FAN_R * math.cos(a), yz[1] + P.FAN_R * math.sin(a)) for a in turns], x0, x1)
    web = fan & x_rod(x0, x1, yz, P.MODULE * (n / 2 - gears.DEDENDUM))
    g = soften(web + x_rod(P.SERVO_TOP_X + P.SHAFT_FIT, x1 - P.HEAD_SINK, yz, P.HUB_R), P.FIL) + (x_gear(n, x0, x1, yz, up) & fan)
    sink = x_rod(x1 - P.HEAD_SINK, x1 + P.HEAD_SINK, yz, P.SINK_R)
    g -= bd.fillet(sink.edges().sort_by(bd.Axis.X)[0], P.FIL)
    return g - x_rod(P.SERVO_TOP_X - 1, x1 + 1, yz, P.CLEAR_D / 2)


def arm():
    (hy, hz), (my, _), (ry, _), x, k = P.HINGE, P.MID, P.REAR, P.ARM_X, P.KNUCKLE_R
    a = prism([(hy, hz + k - P.SNUG), (hy - k, P.ARM_TOP), (my, P.ARM_TOP), (my, P.CHEEK_TOP), (ry, P.CHEEK_TOP),
               (ry, P.CHEEK_LOW), (my, P.CHEEK_LOW), (my, P.ARM_LOW), (hy - k, P.ARM_LOW), (hy, hz - P.WEB)], -x, x)
    a += x_rod(-x, x, P.MID, P.MID_R) + x_rod(-x, x, P.REAR, P.REAR_R) + x_rod(-x, x, P.HINGE, k)
    w = P.POST_W / 2 + P.SIDE_PLAY
    a -= x_rod(-w, w, P.HINGE, k + P.RUN)
    a -= box(-P.SLOT_W / 2, P.SLOT_W / 2, -BIG, P.SLOT_Y, 0, BIG)
    # the gear side: root circle only ahead of the beam, and room for the sector's teeth under it
    tips = P.MODULE * (P.Z_SERVO / 2 + 1) + P.GAP
    root = P.MODULE * (P.Z_ARM / 2 - gears.DEDENDUM)
    a -= x_rod(-x - 1, -w + P.SNUG, (P.AXIS_Y, P.AXIS_Z), tips) - x_rod(-x - 1, 0, P.HINGE, root)
    a -= box(-x - 1, -w + P.SNUG, hy - P.GEAR_FACE, hy + BIG, 0, BIG) - x_rod(-x - 1, 0, P.HINGE, root)
    a = soften(a, P.FIL)
    a += x_gear(P.Z_ARM, -x, -w, P.HINGE, mesh_deg(), gap=True)
    # behind the pivot no tooth ever meshes: solid up to the tooth tips, from tooth centre to tooth centre
    ends = [math.radians(mesh_deg() + (k + 0.5) * 360 / P.Z_ARM) for k in P.IDLE_TEETH]
    far = P.KNUCKLE_R * 4
    fan = prism([(hy, hz)] + [(hy + far * math.cos(q), hz + far * math.sin(q)) for q in (ends[0], sum(ends) / 2, ends[1])], -x, -w)
    a += x_rod(-x, -w, P.HINGE, P.MODULE * (P.Z_ARM / 2 + 1)) & fan
    a -= x_rod(-x - 1, x + 1, P.HINGE, P.PIN_D / 2 + P.PIN_PLAY)
    for yz in (P.MID, P.REAR):
        a -= x_rod(0, x + 1, yz, P.CLEAR_D / 2) + x_rod(-x - 1, 0, yz, P.BORE_D / 2)
    return bd.Pos(P.ARM_MID_X, 0, 0) * a


# param: organic shark fin read off photos aws72 / aws74 through the solved cameras (y, z)
def blade():
    """Fin blade: clear polycarbonate (aws72 / aws74) or a blue print (aws76), same outline."""
    back = [(-28.2, 40.4), (-31.6, 38.9), (-34.4, 35.2), (-35.4, 30.5), (-34.6, 25.5), (-31.4, 21.6)]
    front = [(-21.0, 22.0), (-0.2, 22.2), (-0.2, 28.2), (-3.6, 29.3), (-7.0, 28.6), (-9.0, 27.0), (-13.5, 28.3), (-20.0, 27.6), (-25.4, 28.6), (-26.6, 40.2)]
    wire = bd.Spline(*[(0, *p) for p in back]) + bd.Polyline((0, *back[-1]), *[(0, *p) for p in front], (0, *back[0]))
    face = bd.make_face(wire)
    dips = [front[i] for i in (5, 7, 8)]
    bends = [v for v in face.vertices() if any((bd.Vector(v) - bd.Vector(0, *q)).length < P.SNUG for q in dips)]
    face = bd.fillet(bends, P.FIL)
    b = bd.extrude(face, amount=P.BLADE_T / 2, dir=(1, 0, 0), both=True)
    for yz in (P.MID, P.REAR):
        b -= x_rod(-P.BLADE_T, P.BLADE_T, yz, P.CLEAR_D / 2)
    return bd.Pos(P.ARM_MID_X, 0, 0) * b


def pin():
    return x_rod(*P.PIN_X, P.HINGE, P.PIN_D / 2)


# ------------------------------------------------------------------------------------------------------- wheels
def wheel(side):
    """One-piece TPU wheel, D-bore on the 3 mm shaft."""
    w = DShaftWheel(P.WHEEL_D / 2, P.WHEEL_W, P.SHAFT_D, P.SHAFT_FLAT, P.SHAFT_FIT, P.WHEEL_HOLES, P.WHEEL_HOLE_R,
                    P.WHEEL_HOLE_PCR, P.TEETH, P.TOOTH_GAP / 2, P.TOOTH_D)
    return bd.Pos(side * P.WHEEL_X - P.WHEEL_W / 2, P.WHEEL_Y, P.AXLE_Z) * w.build()


PARTS = {
    "tub": tub, "deck": deck, "lid": lid, "plate": plate, "plate_barb": lambda: plate(True), "comb": comb,
    "barb_r": lambda: barb(1), "barb_l": lambda: barb(-1), "panel_r": lambda: panel(1), "panel_l": lambda: panel(-1),
    "arm": arm, "blade": blade, "pin": pin, "servo_gear": servo_gear,
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
