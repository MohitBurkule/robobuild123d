"""Printed tub (with forks, cheeks and pivot blocks in one print), aluminium top plate and polycarbonate fork strips."""

from __future__ import annotations

import math

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Servo, Shell, Stop, Strap
from robot.cad.rounding import along, at_mid, blend, rounded

from . import params as P
from .shapes import convex, rod_x, rod_z, slab_x, solid, span

SIDES = (-1, 1)


def _sx(side, a, b):
    return tuple(sorted((side * a, side * b)))


def underside(y):
    """The forks and cheeks run down from the belly to the toe line."""
    return P.Z_BELLY + (P.Z_TOE - P.Z_BELLY) * (y - P.IN_FRONT) / (P.SIDE_TOE_Y - P.IN_FRONT)


def fork(x, tip_y, k, toe_y):
    """One ramp: flat on the bed, sloped top from the front wall to the toe."""
    top_y = tip_y - (P.Z_DECK - P.TIP_Z) / k
    prof = [(P.IN_FRONT, P.Z_BELLY), (toe_y, underside(toe_y)), (toe_y, P.ramp(toe_y, tip_y, k))]
    if top_y > P.Y_FRONT:
        prof += [(top_y, P.Z_DECK), (P.IN_FRONT, P.Z_DECK)]
    else:
        prof += [(P.Y_FRONT, P.ramp(P.Y_FRONT, tip_y, k)), (P.IN_FRONT, P.ramp(P.Y_FRONT, tip_y, k))]
    return slab_x(prof, *x)


def fork_pocket(x, tip_y, k, y0, y1):
    """Lightening pocket under the strip."""
    w = P.WALL
    return rounded(span((x[0] + w, x[1] - w), (y0, y1), (P.Z_FLOOR, P.ramp(y0, tip_y, k) + 2)), P.ROOT_R, skip_top=True)


def cheek_points(side):
    """Deflector between the side fork and the floor in front of the wheel (photo: flat faces, sharp outer corner)."""
    x, y0 = P.CHEEK_X0, P.CHEEK_Y0
    tip_x, tip_y = P.CHEEK_TIP

    def under_strip(y):
        return P.ramp(y, P.SIDE_TIP_Y, P.SIDE_K) - P.CHEEK_DROP
    pts = [(x, y0, underside(y0)), (x, y0, under_strip(y0 + P.CHEEK_TOP_LEAD)),
           (x, P.CHEEK_TOE_LOW_Y, underside(P.CHEEK_TOE_LOW_Y)), (x, P.CHEEK_TOE_TOP_Y, under_strip(P.CHEEK_TOE_TOP_Y)),
           (P.CHEEK_BACK_X, y0, underside(y0)), (P.CHEEK_BACK_X, y0, P.Z_TOE + P.CHEEK_BACK_H),
           (tip_x, tip_y, underside(tip_y)), (tip_x, tip_y, P.Z_TOE + P.CHEEK_TIP_H)]
    return [(side * a, b, c) for a, b, c in pts]


def _motor_block(side):
    """(x0, x1, y0, y1) of the solid block each gearmotor sits in."""
    yc, wall = P.MOTOR_Y[side], P.MOTOR_HALF_Y + P.FIT + P.WALL
    rear = P.IN_REAR if yc - wall < P.IN_REAR + 2 * P.ROOT_R else yc - wall        # no gap too narrow for its round corners
    return *_sx(side, P.MOTOR_X - P.MOTOR_TAIL - P.FIT - P.WALL, P.IN_X), rear, yc + wall


def _motor_floor(side):
    """Open floor between the ribs under a gearmotor, and room for its terminals."""
    yc = P.MOTOR_Y[side]
    x_in, over = P.MOTOR_X - P.MOTOR_TAIL, P.Z_DECK + 1
    y0, y1 = yc - P.MOTOR_HALF_Y, yc + P.MOTOR_HALF_Y
    out = [span(_sx(side, x_in + x0, x_in + x1), (y0 + P.SLACK, y1 - P.SLACK), (P.Z_FLOOR, over)) for x0, x1 in P.MOTOR_RIB_SLOTS]
    return out + [span(_sx(side, x_in - P.TERMINAL_L, x_in), (yc - P.TERMINAL_HALF_W, yc + P.TERMINAL_HALF_W), (P.TERMINAL_Z, over))]


def _axle_bores(side):
    """(y, inner end of the boss, bore radius) of every axle boss on one side."""
    out = [(P.IDLER_Y, P.AXLE_IN, P.AXLE_D / 2)]
    if side > 0:
        return out + [(P.FRONT_Y, P.AXLE_IN, P.AXLE_D / 2)]
    return out + [(P.REAR_Y, P.LIVE_AXLE_IN, P.AXLE_D / 2 + P.RUN)]


def _servo_cradle():
    """Two end posts slotted for the servo ears plus floor ribs; the plate closes the top."""
    f, w = P.FIT, P.WALL
    ear_x0, ear_x1 = P.SERVO_X - P.SERVO_EAR_Z1, P.SERVO_X - P.SERVO_EAR_Z0
    y0, y1 = P.SERVO_Y - P.SERVO_HALF_L, P.SERVO_Y + P.SERVO_HALF_L
    e0, e1 = P.SERVO_Y - P.SERVO_EAR, P.SERVO_Y + P.SERVO_EAR
    bottom = P.SERVO_BOTTOM
    out = None
    for a, b in ((e0 + P.SERVO_POST_TRIM, y0 - f), (y1 + f, P.IN_FRONT)):
        post = span((P.SERVO_POST_X0, P.SERVO_POST_X1), (a, b), (P.Z_FLOOR, P.Z_DECK))
        post = post - span((ear_x0 - f, ear_x1 + f), (e0 - f, e1 + f), (bottom, P.Z_DECK))
        out = post if out is None else out + post
    back = P.SERVO_X + P.SERVO_HALF_H + f
    for x in P.SERVO_RIB_X:
        out = out + span((x, x + w), (y0 + P.SERVO_RIB_TRIM[0], y1 - P.SERVO_RIB_TRIM[1]), (P.Z_FLOOR, bottom))
    return out + span((back, back + w), (y0 + P.SERVO_BACK_TRIM[0], y1 - P.SERVO_BACK_TRIM[1]), (P.Z_FLOOR, P.Z_DECK - P.SERVO_BACK_DROP))


def _rx_slot():
    """Two posts that stand the receiver on edge against the servo's back wall; the dip in the floor holds its ends."""
    posts = [span((P.RX_POST_X, P.RX_POST_X + P.WALL), (y, y + P.RX_POST_L), (P.Z_FLOOR, P.RX_AT[2])) for y in P.RX_POST_Y]
    return posts[0] + posts[1]


def _battery():
    """Cross rails under the pack with two stops in front of it, and one at each end; the lid holds it down."""
    body = P.PACK.at(*P.BATTERY_AT[:2], P.BATTERY_AT[2] - P.BATTERY_HALF[2])
    x, hy, up = P.BATTERY_AT[0], P.BATTERY_HALF[1], P.BATTERY_STOP_Z - body.lo[2]
    long, end = (hy + P.SEAT_GAP + P.BATTERY_STOP_Y) / 2, P.BATTERY_END_L / 2
    stops = (Stop(1, long, P.WALL, up, P.FIT, P.BATTERY_STOP_Y - long),
             # the other left end stop is the corner block of the first lid screw
             Stop(-1, end, body.lo[0] - P.FIT + P.IN_X, P.Z_DECK - body.lo[2], P.FIT, end - hy - P.SEAT_GAP))
    return Cradle("battery", body, tuple((x + dx, x + dx + P.WALL) for dx in P.BATTERY_RAILS), P.WALL, up, P.FIT, P.SEAT_GAP, stops)


def _loose():
    """The servo, and what of the standing receiver is above the floor: it stands in a dip."""
    size = [2 * P.RX_HALF[i] for i in (2, 1)]
    rx = Box3((*(c - s / 2 for c, s in zip(P.RX_AT, size)), P.Z_FLOOR), (*(c + s / 2 for c, s in zip(P.RX_AT, size)), P.RX_AT[2] + P.RX_HALF[0]))
    servo = Servo.of(P.SERVO, P.SERVO_ROT).at(P.SERVO_X, P.SERVO_Y, P.SERVO_Z_AXIS)
    return (*((f"servo{part}", b) for part, b in servo.items()), ("receiver", rx))


PLAN = Plan.rect(P.HALF_W, P.Y_REAR, P.Y_FRONT)
CHASSIS = Chassis(
    # blocks for the lid screws and the gearmotors grow out of the walls
    Shell(PLAN, P.WALL, P.Z_BELLY, P.Z_FLOOR, P.Z_DECK, keep=(*((*x, *y) for x, y in P.PLATE_BLOCKS), *(_motor_block(s) for s in SIDES)),
          corner_r=P.ROOT_R, notch_r=P.ROOT_R, floor_r=P.ROOT_R),
    Lid(Plan.rect(P.HALF_W, P.Y_REAR, P.Y_FRONT - P.LID_FRONT_GAP), P.Z_DECK, P.Z_TOP),
    motors=tuple(MotorSeat(name, P.MOT, P.MOTOR_X, P.MOTOR_Y[s], P.WHEEL_R, (), 0.0, P.FIT, P.FIT, slot_gap=P.SHAFT_SLOT - P.MOT.collar_r,
                           under=P.SEAT_GAP, sides=(s,)) for name, s in (("front motor", -1), ("rear motor", 1))),
    bays=(_battery(), Strap("weapon ESC", P.WESC.at(*P.ESC_AT[:2], P.Z_FLOOR), P.TIE_SLOT_HALF, P.TIE_SLOT_T, P.TIE_OUT, axis=1)),
    loose=_loose(),
)


def _switch_posts():
    x, y, _ = P.SWITCH_AT
    h = P.SWITCH_POST_HALF
    out = None
    for s in SIDES:
        yp = y + s * P.SWITCH_PITCH
        post = span((x - h, P.IN_X), (yp - s * P.SWITCH_POST_IN, yp + s * h), P.SWITCH_POST_Z)
        out = post if out is None else out + post
    return out


def _pivot_block(x, foot_z, back):
    y0, y1, r = P.Y_FRONT - P.WALL, P.BLOCK_Y1, P.BLOCK_CHAMFER
    pts = [(y0, foot_z), (y1 - P.BLOCK_UNDERCUT, foot_z) if back else (y1, foot_z), (y1, foot_z + P.BLOCK_FOOT), (y1, P.BLOCK_Z1 - r),
           (y1 - r, P.BLOCK_Z1), (y0 + r, P.BLOCK_Z1), (y0, P.BLOCK_Z1 - r)]
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    return slab_x(pts, *x)


def _at_cheek(c):
    """Where the sloping cheek runs into the side of its fork."""
    return abs(abs(c.X) - P.SIDE_FORK_X[1]) < P.RUN


def _at_root(c):
    """Where the forks join the front wall, the lid clips stand on the rim and the switch posts meet the side wall."""
    fork_root = abs(c.Y - P.Y_FRONT) < P.RUN and abs(abs(c.X) - P.SIDE_FORK_X[0]) < P.RUN
    clip = abs(abs(c.X) - P.HALF_W) < P.RUN and P.Z_DECK - P.CLIP_DROP - P.RUN < c.Z < P.Z_DECK + P.RUN and not P.REAR_CLIP_Y[1] + 1 < c.Y < P.CLIP_Y[0] - 1
    post = abs(c.X - P.IN_X) < P.RUN and abs(c.Z - P.SWITCH_POST_Z[1]) < P.RUN
    servo_post = abs(c.Y - P.IN_FRONT) < P.RUN and min(abs(c.X - x) for x in (P.SERVO_POST_X0, P.SERVO_POST_X1)) < P.RUN
    block = abs(c.Y - P.IN_FRONT) < P.RUN and min(abs(c.X - x) for x in (P.PLATE_BLOCKS[1][0][1], P.PLATE_BLOCKS[3][0][0])) < P.RUN
    return fork_root or clip or post or servo_post or block


def _at_blocks(c):
    """Foot of each pivot block: on the tub rim, and where the centre ramp runs into the right block."""
    on_rim = P.Y_FRONT - P.WALL < c.Y < P.Y_FRONT and abs(c.Z - P.Z_DECK) < P.RUN and P.BLOCK_L_X[0] - 1 < c.X < P.BLOCK_R_X[1] + 1
    on_ramp = abs(c.Y - P.BLOCK_Y1) < P.RUN and P.BLOCK_R_X[0] < c.X < P.BLOCK_R_X[1] and c.Z < P.Z_DECK
    under_left = abs(c.Y - P.Y_FRONT) < P.RUN and abs(c.Z - P.Z_BELLY - P.BLOCK_L_LIFT) < P.RUN and c.X < P.BLOCK_L_X[1]
    beside = abs(c.Y - P.Y_FRONT) < P.RUN and min(abs(c.X - x) for x in P.BLOCK_L_X + P.BLOCK_R_X) < P.RUN
    return on_rim or on_ramp or under_left or beside


def build_tub():
    tub = CHASSIS.tub(cuts=[c for s in SIDES for c in _motor_floor(s)])
    for s in SIDES:
        for y, x_in, _ in _axle_bores(s):
            tub = tub + rod_x(P.AXLE_BOSS_R, s * x_in, s * P.HALF_W, y, P.WHEEL_R)
        for ys in (P.CLIP_Y, P.REAR_CLIP_Y):
            tub = tub + span(_sx(s, *P.CLIP_X), ys, (P.Z_DECK - P.CLIP_DROP, P.CLIP_Z))
    keel = ((P.SERVO_BACK_X - P.WALL, P.RX_POST_X + P.WALL), [P.RX_AT[1] + s * (P.RX_HALF[1] + P.FIT + P.WALL) for s in SIDES])
    ys, zs = P.SERVO_Y_AXIS, P.SERVO_Z_AXIS
    dip = (P.PINION_KEEL, (ys - P.PINION_CLEAR_R, ys + P.PINION_CLEAR_R))
    for box in (keel, dip):
        tub = tub + span(*box, (P.RX_KEEL_Z, P.Z_FLOOR))
    tub = blend(tub, P.ROOT_R, at_mid(lambda c: abs(c.Z - P.Z_BELLY) < P.RUN and abs(c.X) < P.SIDE_FORK_X[0] and P.IN_REAR < c.Y < P.IN_FRONT))
    tub = tub - rod_x(P.PINION_CLEAR_R, P.PINION_KEEL[0] + P.FIT * 2, P.PINION_KEEL[1], ys, zs)
    tub = tub - span((P.SERVO_BACK_X, P.RX_POST_X), [P.RX_AT[1] + s * (P.RX_HALF[1] + P.FIT) for s in SIDES], (P.RX_KEEL_Z + P.FLOOR, P.Z_DECK))
    tub = tub + _servo_cradle() + _rx_slot()

    side = fork(_sx(-1, *P.SIDE_FORK_X), P.SIDE_TIP_Y, P.SIDE_K, P.SIDE_TOE_Y) + convex(cheek_points(-1))
    side = blend(side, P.ROOT_R, at_mid(_at_cheek))
    tub = tub + side + side.mirror(bd.Plane.YZ)
    tub = blend(tub + _switch_posts(), P.ROOT_R, at_mid(_at_root))
    for s in SIDES:
        x = _sx(s, *P.SIDE_FORK_X)
        for ys in P.SIDE_POCKETS:
            tub = tub - fork_pocket(x, P.SIDE_TIP_Y, P.SIDE_K, *ys)
        tub = tub - rounded(convex(cheek_points(s), wall=P.WALL, bottom=-P.CHEEK_OPEN), P.ROOT_R)
    tub = tub + fork(P.MID_FORK_X, P.MID_TIP_Y, P.MID_K, P.MID_TOE_Y)

    # pivot blocks in front of the front wall; the right one is hollowed from the front as in the photo
    tub = tub + _pivot_block(P.BLOCK_R_X, P.Z_BELLY, False) + _pivot_block(P.BLOCK_L_X, P.Z_BELLY + P.BLOCK_L_LIFT, True)
    tub = blend(tub, P.ROOT_R, at_mid(_at_blocks))
    px, py, top = P.BLOCK_R_POCKET
    tub = tub - span(px, py, (P.ramp(P.BLOCK_R_POCKET_Y, P.MID_TIP_Y, P.MID_K) + P.SLACK, top))
    # slot for the arm gear sector through the front wall
    tub = tub - (rounded(rod_x(P.ARM_GEAR_CLEAR_R, P.ARM_X1 - P.GEAR_RUN, P.BLOCK_R_X[0], P.PIVOT_Y, P.PIVOT_Z), P.ROOT_R + P.FIT)
                 & span((-P.FAR, 0), (P.IN_FRONT - 1, P.FAR), (0, P.FAR)))
    # bores
    tub = tub - rod_x(P.AXLE_D / 2, P.PIN_X0, P.PIN_X1, P.PIVOT_Y, P.PIVOT_Z)
    for s in SIDES:
        for y, x_in, r in _axle_bores(s):
            tub = tub - rod_x(r, s * (x_in + (P.AXLE_BORE_STEP if x_in == P.AXLE_IN else -1)), s * (P.HALF_W + 2), y, P.WHEEL_R)
    return solid(tub)


def build_top_plate():
    """0.8 mm aluminium lid: front corner tabs, side notches, switch notch, arm gear slot, lead hole."""
    def rect(x, y):
        return span(x, y, (P.Z_DECK, P.Z_TOP))
    tabs = [rect(x, (P.LID_TAB_Y0, P.Y_FRONT + P.LID_TAB_OUT)) for x in P.LID_TABS]
    cuts = [rect(*P.LID_LEFT_NOTCH),
            rect(*P.LID_SWITCH_NOTCH),
            rod_z(P.LID_DRIVER_R, P.SWITCH_AT[0], P.SWITCH_AT[1] - P.SWITCH_PITCH, 0, P.FAR),
            rect((P.ARM_X1 - P.GEAR_RUN, P.SERVO_FACE_X + P.SLACK), (P.LID_GEAR_SLOT_Y0, P.FAR)),
            rect(P.LEAD_HOLE[:2], P.LEAD_HOLE[2:])]
    cuts += [rect((b[0] - P.LID_BLOCK_GAP, b[1] + P.LID_BLOCK_GAP), (P.IN_FRONT - P.FIT, P.FAR)) for b in (P.BLOCK_L_X, P.BLOCK_R_X)]
    cuts += [rect(_sx(s, P.CLIP_X[0] - P.LID_BLOCK_GAP, P.FAR), (P.CLIP_Y[0] - P.LID_BLOCK_GAP, P.FAR)) for s in SIDES]
    cuts += [rect(_sx(s, P.CLIP_X[0] - P.LID_BLOCK_GAP, P.FAR), (-P.FAR, P.REAR_CLIP_Y[1] + P.LID_BLOCK_GAP)) for s in SIDES]
    return blend(solid(CHASSIS.lid(tabs, cuts)), P.LID_CORNER_R, along("Z"))


def build_strip(which):
    """Clear polycarbonate strip: lies on the ramp, its free end is the floor lip."""
    if which == "mid":
        x, tip, k, y0 = P.MID_FORK_X, P.MID_TIP_Y, P.MID_K, P.MID_STRIP_Y0
    else:
        x, tip, k, y0 = _sx(-1 if which == "l" else 1, *P.SIDE_FORK_X), P.SIDE_TIP_Y, P.SIDE_K, P.SIDE_STRIP_Y0
    n = 1 / math.hypot(1, k)
    dy, dz = P.STRIP_T * k * n, P.STRIP_T * n
    return slab_x([(y0, P.ramp(y0, tip, k)), (tip, P.TIP_Z), (tip + dy, P.TIP_Z + dz), (y0 + dy, P.ramp(y0, tip, k) + dz)],
                  x[0] + P.STRIP_INSET, x[1] - P.STRIP_INSET)
