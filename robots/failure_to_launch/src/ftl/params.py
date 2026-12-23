"""Failure to Launch masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

PHOTO numbers come from one pinhole camera fitted to about 30 points of ftl.webp, then refined by at most 5 mm on its
outline. The fit gives ratios; the chassis length sets the scale: it makes the wheels 26 mm and the hinge bolt M3. CAT numbers come from robot/catalog.py. Everything else is a wall, a clearance or a relation.
"""
import math

from robot import shapes
from robot.catalog import find

MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_600rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID, NUT_ID = "malenki_nano", "switch_bbb_ant_rvrn2", "nut_m3_thin"


def size(cid):
    """(x, y, z) size of a catalogue part in its own frame."""
    bb = shapes.to_solid(find(cid).shape).bounding_box()
    return bb.size.X, bb.size.Y, bb.size.Z


# ------------------------------------------------------------------------------------------------ photo masters
POD_HW, POD_Y0, POD_Y1, POD_TOP = 25.9, -27.0, 3.7, 20.0      # yellow motor block
WALL_TOP, WALL_Y1 = 28.0, -22.7                               # rear wall that carries the hinge
HINGE_Y, HINGE_Z = -21.4, 36.0
PLATE_HW, PLATE_Y0, PLATE_Y1, PLATE_TOP = 31.0, 6.4, 42.0, 5.5             # flat front plate
PRONG_Y0, PRONG_Y1 = 23.4, 69.3                               # wedge prongs: root and tip
PRONG_ROOT_X, PRONG_TIP_X = (13.2, 32.5), (10.9, 37.6)        # they flare towards the tip
PRONG_ROOT_Z, PRONG_TIP_Z = 27.8, 1.4
KNUCKLES, KNUCKLE_W = (9.0, 15.0), 3.0                        # yellow hinge knuckles, each side
BARREL_HW = 6.2                                               # black flipper knuckle
AXLE_Y, WHEEL_D, WHEEL_OUT, WHEEL_W = -7.6, 26.0, 35.6, 6.2
BAR_HW, BAR_U0, BAR_U1 = 29.5, 9.0, 34.1                      # flipper cross bar, u = distance from the hinge
STEM_U1, STEM_ROOT_HW, STEM_TIP_HW = 110.0, 12.0, 9.8         # flipper stem, fits between the prongs
FLIP_TOP, FLIP_T = 3.4, 2.5                                   # plate top over the hinge axis, plate thickness
TAPE_U = 94.0                                                 # grey tape from here to the stem tip
EYE_X, EYE_U, EYE_R = 21.5, 22.0, 6.2
EYE_PEG_R, EYE_PEG_FIT = 2.0, 0.05                            # peg pressed into the plate
FLIP_TRAVEL = 40.0                                            # flipper angle over rest in the photo: the top of its stroke

# ------------------------------------------------------------------------------------------------ walls and fits
BELLY_Z = 1.5
FLOOR_T = 1.5
DECK_Z = BELLY_Z + FLOOR_T
TIP_GAP = 0.4                                                 # prong tips and stem over the floor
FIT, POCKET, GAP, RUN, EPS = 0.15, 0.35, 0.5, 1.0, 0.5
BLEND = 1.06                                                  # radius of inside corners
RIB = 1.3

# ------------------------------------------------------------------------------------------------ flipper pose
STEM_LOW = FLIP_TOP - FLIP_T
REST = -math.degrees(math.asin((HINGE_Z - TIP_GAP) / math.hypot(STEM_U1, STEM_LOW)) + math.atan2(STEM_LOW, STEM_U1))
BORE_R, BOLT_D, BOLT_L = 1.7, 3.0, 35.0
LUG_R = 3.1
BARREL_R = FLIP_TOP

# ------------------------------------------------------------------------------------------------ drive
_MOTOR = find(MOTOR_ID)
MOTOR_BACK_L = -_MOTOR.ports["terminals"][0]
MOTOR_FACE_L, SHAFT_L, SHAFT_R = _MOTOR.shaft["at"][0], _MOTOR.shaft["len"], _MOTOR.shaft["dia"] / 2
_, MOTOR_W, MOTOR_H = size(MOTOR_ID)
AXLE_Z = WHEEL_D / 2
WHEEL_IN = WHEEL_OUT - WHEEL_W
MOTOR_FACE = POD_HW + 1.7                                     # the brass gearbox stands proud of the pod
MOTOR_X = MOTOR_FACE - MOTOR_FACE_L
MOTOR_BACK = MOTOR_X - MOTOR_BACK_L
WHEEL_X = (WHEEL_IN + WHEEL_OUT) / 2
TYRE_T, RIB_N, RIB_H = 2.2, 30, 0.6
HUB_R = WHEEL_D / 2 - TYRE_T
HOLES, HOLE_R, HOLE_PCD_R = 3, 2.4, 6.6
FLAT_Z, BORE_FIT = 1.0, -0.02                                 # CAT: D flat height over the shaft axis; press fit

# ------------------------------------------------------------------------------------------------ servo in the well
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)                    # L includes the ears
SERVO_CASE, SERVO_EAR_X, SERVO_EAR_T = 23.0, 6.9, 2.5         # CAT: case length, ear plane, ear thickness
SLOT_R, SLOT_EASE = 1.25, 0.66                                             # a round slot end needs this to clear a square ear
BED, ROOM = 0.5, 0.55                                         # glue bed under the case, room round it for round pocket edges
SERVO_X = 1.6
SERVO_Y = POD_Y1 + 1.2 + SERVO_CASE / 2
SERVO_Z = DECK_Z + SERVO_W / 2
SERVO_OUT_Y = SERVO_Y - (SERVO_CASE - SERVO_W) / 2            # output shaft at the rear end
EAR_X = SERVO_X - SERVO_EAR_X
HORN_T, HORN_HUB_R, HORN_R, ROLL_R = 2.0, 3.4, 15.5, 2.0
HORN_X1 = SERVO_X - SERVO_H / 2 - 0.2
HORN_X0 = HORN_X1 - HORN_T
HORN_REST = -8.0                                              # deg, almost level forward
CAM_GAP = 0.1
CAM_SLOPE = 0.0                                               # deg, sliding face of the cam fin at rest
CAM_BACK, CAM_FRONT = 17.5, 2.0                               # length of the face behind / ahead of the roller at rest


def polar(y, z, r, deg):
    a = math.radians(deg)
    return y + r * math.cos(a), z + r * math.sin(a)


def to_flipper(y, z, angle=REST):
    """World (y, z) seen in the flipper frame when the plate stands at `angle`."""
    a, dy, dz = math.radians(angle), y - HINGE_Y, z - HINGE_Z
    return dy * math.cos(a) + dz * math.sin(a), dz * math.cos(a) - dy * math.sin(a)


def lift(horn_travel):
    """Flipper angle over rest when the horn has turned `horn_travel` deg: roller tangent to the cam face."""
    ry, rz = polar(SERVO_OUT_Y, SERVO_Z, HORN_R, HORN_REST)
    b = math.radians(CAM_SLOPE)
    off = -(ry - HINGE_Y) * math.sin(b) + (rz - HINGE_Z) * math.cos(b)          # signed distance hinge -> roller, rest
    y, z = polar(SERVO_OUT_Y, SERVO_Z, HORN_R, HORN_REST + horn_travel)
    dy, dz = y - HINGE_Y, z - HINGE_Z
    # -dy sin(c) + dz cos(c) = off
    r, p = math.hypot(dy, dz), math.atan2(dz, dy)
    return math.degrees(p - math.asin(off / r) - b)


def horn_for(angle):
    lo, hi = 0.0, 120.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lift(mid) < angle else (lo, mid)
    return lo


HORN_TRAVEL = horn_for(FLIP_TRAVEL)

# ------------------------------------------------------------------------------------------------ battery, ESC, switch
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
HATCH_T, HATCH_LIP = 2.5, 0.8                                 # belly cover under motors and battery
HATCH_Y1 = AXLE_Y + MOTOR_W / 2                               # front edge: under the front of the motors
EAR_AT, EAR_HX, EAR_Y1 = 14.0, 4.4, 3.3                       # an ear each side carries the front screw, between servo and switch
HATCH_SCREWS = ((19.0, -20.2), (EAR_AT, 0.3))                 # right-hand pair
SQUEEZE = 0.05                                                # the blocks press the motors against the tunnel roof
PAD_HY = 3.6                                                  # blocks on the cover that press the gearmotors up
BAT_ROOM, BAT_WALL = 0.32, 1.0                                # room round the pack for round bay corners; wall behind the motors
BAT_Y1 = AXLE_Y - MOTOR_W / 2 - FIT - BAT_WALL                # front of the bay
BAT_Y0 = BAT_Y1 - BAT_H - 2 * BAT_ROOM
BAT_Y = (BAT_Y0 + BAT_Y1) / 2                                 # the pack stands on its long edge
BAT_Z0 = BELLY_Z + HATCH_T
BAT_Z = BAT_Z0 + FIT + BAT_W / 2
BAT_Z1 = BAT_Z + BAT_W / 2 + FIT
BAT_ROOF = BAT_Z1 + RIB
LEAD_HX = 5.0                                                 # hole in the roof for the leads
ESC_L, ESC_W, ESC_H = size(ESC_ID)
ESC_X = -POD_HW + RIB + ESC_L / 2
ESC_Y = BAT_Y1 + RIB + BLEND + FIT + ESC_W / 2
ESC_Z = POD_TOP + ESC_H / 2
SW_L, SW_W, _ = size(SWITCH_ID)
SW_FLANGE_Z, SW_FLANGE_T = 1.75, 0.5                          # CAT, switch frame
SW_LEVER, SW_PINS, SW_BODY_L, SW_HOLE = 5.45, 5.75, 10.6, 7.5 # CAT, switch frame
SW_X, SW_Y = 23.0, 15.9
HOUSE_X = SERVO_X + SERVO_H / 2 + ROOM - SLOT_R              # the servo pocket cuts its round corner into the housing
SW_Z = BELLY_Z + 0.6 + SW_LEVER                               # lever down, recessed 0.6 mm
SW_SEAT = SW_Z - SW_FLANGE_Z
SW_HX, SW_TOP = 5.2, SW_Z + SW_PINS + 1.0                     # housing half width beside the wheel, and top
NAIL_HY = 6.0
M2_TAP, M2_CLEAR, SW_SCREW_L, HATCH_SCREW_L = 1.6, 2.4, 6.0, 8.0
M2_CSK_R, M2_CSK = 2.2, 1.2                                   # ISO 10642 M2 head
LEAD_W = 3.6                                                  # room for the servo lead
PLUG = (7.0, 12.0, 6.0)                                       # red battery plug seen beside the right wheel
PLUG_AT = (21.5, -4.5, POD_TOP + PLUG[2] / 2)

YELLOW, BLACK, GREY, WHITE, RED = "#f3d90b", "#16171b", "#6d7278", "#e9eef2", "#c9281e"
