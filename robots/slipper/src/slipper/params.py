"""Slipper masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

PHOTO numbers come from a pinhole camera fit of aws62: the 20 window centres of the flap plus 9 body and flap corners
(rms under 2 px on the windows). The fit gives ratios; LENGTH sets the scale (just inside the old 4 inch cube).
CAT numbers are read from robot/catalog.py. Everything else is a clearance, a wall or a relation.
The first two blocks are the masters: another motor, battery or body width is one edit there, and the tray built with
robot.cad.chassis follows, or says what no longer fits.
"""
import math

from robot.catalog import find
from robot.cad.chassis import Gearmotor, Pack, Servo
from robot.cad.parts_lib import catalog_size as size

# ------------------------------------------------------------------------------------------------ catalogue picks
MOTOR_ID = "bbb_n10_1000rpm"
SERVO_ID = "servo_cs07"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "malenki_nano"
SWITCH_ID = "switch_bbb_ant_rvrn2"


# ------------------------------------------------------------------------------------------------ photo masters
LENGTH = 100.0
TOE_Y = 48.0
REAR_Y = TOE_Y - LENGTH
TOE_HW = 27.0                      # half width in plan: the body tapers to the toe
HEEL_HW = 39.5
TOE_Z = 1.9                        # top of the toe edge
SLOPE = math.degrees(math.atan(0.486))
HEEL_R = 16.0                      # radius of the rounded shoulders at the heel, shrinks to nothing at the toe
ROLL_HEEL = 9.0                    # radius of the rolled heel in side view
FLAP_HW = 21.0
FLAP_END_Y = 41.0                  # front edge of the flap
WIN_X, WIN_PITCH = (6.8, 15.3), 12.6  # window columns either side of the centre strip, row pitch
WIN_W, WIN_L, WIN_R = 4.4, 8.4, 0.4
WIN_ROWS, WIN_FIRST = 5, 17.0      # rows, front edge of the flap to the first row
BIG_X, BIG_U = 12.4, 7.6           # two large slotted screws, distance from the front edge
SMALL_X, SMALL_U = 18.1, 10.0      # two small screws
FOAM_R, FOAM_HW, FOAM_Y = 5.2, 32.0, -45.0  # black foam bar behind the hinge
FOAM_RISE = 0.6                    # its axis over the crown of the heel

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 1.8
FIT = 0.15
POCKET = 0.35                      # pocket clearance per side
RUN = 1.0
EPS = 0.5
BLEND = 1.06                       # radius of every inside corner
LIP = 0.3                          # height of the toe edge over the arena floor

# ------------------------------------------------------------------------------------------------ floor and flap plates
FLOOR_T, FLAP_T = 1.5, 1.0
FLOOR_Z0 = 1.8
FLOOR_Z = FLOOR_Z0 + FLOOR_T
FLOOR_END_Y = 39.5                 # floor plate ends inside the toe
PERF_R, PERF_PITCH = 2.0, 8.0      # round holes of the floor plate


def top(y):
    """Height of the sloped top face."""
    return TOE_Z + (TOE_Y - y) * math.tan(math.radians(SLOPE))


def half_width(y):
    return HEEL_HW + (TOE_HW - HEEL_HW) * (y - REAR_Y) / LENGTH


HEEL_CY = REAR_Y + ROLL_HEEL       # axis of the rolled heel: it touches the slope and the rear face
HEEL_CZ = top(HEEL_CY) - ROLL_HEEL / math.cos(math.radians(SLOPE))
FOAM_BOTTOM = HEEL_CZ + math.sqrt(ROLL_HEEL ** 2 - (FOAM_Y - FOAM_R - HEEL_CY) ** 2) + 1.8   # no feather edge at the back

HINGE_Y = -36.0                    # hinge line, measured on the top face


def on_flap(u, n=0.0):
    """(y, z) of a point `u` along the flap from the hinge line and `n` above its top face."""
    a = math.radians(SLOPE)
    return HINGE_Y + u * math.cos(a) + n * math.sin(a), top(HINGE_Y) - u * math.sin(a) + n * math.cos(a)


FLAP_END = (FLAP_END_Y - HINGE_Y) / math.cos(math.radians(SLOPE))
FLAP_START = -1.4
SLOT_HW = FLAP_HW + 1.2
SLOT_BACK = FLAP_START - 2.8
SLOT_R = 0.6                       # rounded rear corners of the slot, clear of the hinge bar

# ------------------------------------------------------------------------------------------------ hinge
PIN_R, PIN_N = 1.0, -3.9           # steel pin, depth under the flap's top face
HINGE_BLOCK = (-3.0, 8.2)          # printed hinge bar along the flap
HINGE_BLOCK_T = 5.4
HINGE_SCREW_X, HINGE_SCREW_U = 15.0, 5.0
LUG_T = 4.0                        # shell rib that carries the pin
LUG_DROP = 5.0
PIN_Y, PIN_Z = on_flap(0, PIN_N)


def skin_x(y, z):
    """Half width of the outer skin at height `z`, rounded shoulder included."""
    r = HEEL_R * top(y) / top(REAR_Y)
    up = max(z - (top(y) - r), 0.0)
    return half_width(y) - r + math.sqrt(r * r - up * up)


PIN_HW = skin_x(PIN_Y, PIN_Z + PIN_R) - 0.4

# ------------------------------------------------------------------------------------------------ drive
MOTOR = Gearmotor.of(MOTOR_ID, upright=True, roll=90)   # its broad side stands upright
MOTOR_LEN, MOTOR_H, MOTOR_W = size(MOTOR_ID)[0], MOTOR.height, MOTOR.width
WHEEL_D = 22.0
WHEEL_W = 6.0
AXLE_Y = -37.0
AXLE_Z = WHEEL_D / 2
WHEEL_SIDE, HUB_GAP = 1.25, 2.45   # wheel to the inside of the silver wall where that is narrowest, gearbox to hub
WHEEL_IN = half_width(AXLE_Y + WHEEL_D / 2) - WALL - WHEEL_SIDE - WHEEL_W
WHEEL_X = WHEEL_IN + WHEEL_W / 2
GEARBOX_FACE = WHEEL_IN - HUB_GAP
MOTOR_X = GEARBOX_FACE - MOTOR.face
MOTOR_BACK = MOTOR_X + MOTOR.back
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
DIVIDER = 2 * (MOTOR_BACK - FIT)    # wall between the two motors
TYRE_T, RIM_T, HUB_BOSS_R = 2.4, 1.6, 3.4
SPOKES, SPOKE_W = 4, 2.6
SHAFT_R, FLAT_Z, BORE_FIT = MOTOR.shaft_r, MOTOR.flat, -0.02
COLLAR_SLOT = 4.8                  # slot for the gearbox collar
WHEEL_CLEAR_Y = AXLE_Y + WHEEL_D / 2 + 1.2   # nothing beside the wheels behind this line
WHEEL_GAP = 1.6                    # floor slot round the wheel

# ------------------------------------------------------------------------------------------------ tray (white print)
BASE_T = 1.0
BASE_Z = FLOOR_Z + BASE_T
RIB = 1.4
SIDE_RIB = 1.2                     # wall outside the ESC
TWO_FEET = 2 * BLEND + 0.1          # gap between two walls with a fillet at each foot
TOE_ROOM = 1.15                    # base left in front of a wall, for the fillet at its foot
POST = 6.2                         # square screw posts
STRAP_T = 1.6
BATTERY = Pack.of(BATTERY_ID, 90)
BAT_W, BAT_L, BAT_H = BATTERY.size
ESC_L, ESC_W, ESC_H = size(ESC_ID)
LIFT = 0.45                        # parts stand on pads, clear of the floor fillets
MOTOR_FRONT, MOTOR_REAR = AXLE_Y + MOTOR_W / 2 + POCKET, AXLE_Y - MOTOR_W / 2 - POCKET
BAY_GAP = 3.25                     # screw post ahead of the motor to the battery
BAT_X0, BAT_Y0 = 6.0, MOTOR_FRONT + POST + BAY_GAP
BAT_X, BAT_Y, BAT_Z = BAT_X0 + BAT_W / 2, BAT_Y0 + BAT_L / 2, BASE_Z + LIFT + BAT_H / 2
BAT_TOP = BAT_Z + BAT_H / 2
ESC_X0 = BAT_X0 + BAT_W + 0.4
ESC_STOP = 3.0                     # low stop behind the ESC, under its wires
ESC_X, ESC_Y, ESC_Z = ESC_X0 + ESC_H / 2, BAT_Y0 + ESC_L / 2, BASE_Z + LIFT + ESC_W / 2
ESC_TOP = ESC_Z + ESC_W / 2
STRAP_Z = ESC_TOP + FIT
WING_X = -5.0                      # left edge of the cover ahead of the horn
COVER_N = -FLAP_T - 0.9            # top of the sloped cover under the flap
COVER_END_Y = 15.6
STRAP_REAR = -49.8
ESC_PAD = ESC_H - 2 * BLEND        # pad under the ESC, clear of the rounded corners
STRAP_POST_Z = STRAP_Z - FIT / 3   # posts end a hair under the strap, so its screws pull it down
POST_X = 19.0
STRAP_SCREWS = ((POST_X, -46.6), (-POST_X, -46.6), (POST_X, MOTOR_FRONT + POST / 2))

# ------------------------------------------------------------------------------------------------ servo and horn
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)     # L includes the ears
SERVO, (_, SERVO_EAR) = Servo.of(SERVO_ID), Servo.of(SERVO_ID).ears            # servo frame
SERVO_CASE, SERVO_EAR_Z, SERVO_EAR_T = SERVO.body.size[0], SERVO_EAR.center[2], round(SERVO_EAR.size[2], 4)
SERVO_HOLE = SERVO_EAR.center[0]
SERVO_OUT = (SERVO_CASE - SERVO_W) / 2                                     # output shaft off the case centre
AXIS_U, AXIS_N = 20.0, -FLAP_T - 7.4                                       # servo axis in the flap frame
SERVO_U = AXIS_U + SERVO_OUT
SERVO_FACE = -3.6
SERVO_X = SERVO_FACE - SERVO_H / 2
SERVO_Y, SERVO_Z = on_flap(SERVO_U, AXIS_N)
OUT_Y, OUT_Z = on_flap(AXIS_U, AXIS_N)
EAR_X0 = SERVO_X + SERVO_EAR_Z - SERVO_EAR_T / 2                           # side of the ears that meets the posts
EAR_POST_T = 7.5
HORN_X0 = SERVO_FACE + 0.2
HORN_T, HORN_HUB_R, ROLL_R, HORN_R = 2.6, 3.6, 2.0, 20.0
ROLL_GAP = 0.15
HORN_REST = math.degrees(math.asin((-AXIS_N - FLAP_T - ROLL_R - ROLL_GAP) / HORN_R))   # over the flap's own direction
HORN_TRAVEL = 100.0


def flap_angle(horn):
    """Flap opening (deg) when the horn has turned `horn` degrees and its round end touches the flap."""
    a = math.radians(HORN_REST + horn)
    u, n = AXIS_U + HORN_R * math.cos(a), AXIS_N + HORN_R * math.sin(a) - PIN_N
    d = math.hypot(u, n)
    return math.degrees(math.atan2(n, u) + math.asin((ROLL_R - (-FLAP_T - PIN_N)) / d))


FLAP_TRAVEL = float(math.floor(flap_angle(HORN_TRAVEL) - flap_angle(0)))
ROLL_Y, ROLL_Z = on_flap(AXIS_U + HORN_R * math.cos(math.radians(HORN_REST)), AXIS_N + HORN_R * math.sin(math.radians(HORN_REST)))

# ------------------------------------------------------------------------------------------------ switch
CRADLE_Z = AXLE_Z + MOTOR_H / 4     # cradles hold the motors to above mid height
SW_L, SW_W, _ = size(SWITCH_ID)
SW_X = 7.5
SW_FLANGE_Z, SW_FLANGE_T, SW_LEVER, SW_PINS, SW_BODY_L, SW_HOLE = 1.75, 0.5, 5.45, 5.75, 10.6, 7.5   # CAT
SW_CLEAR = 1.1                     # round the flange: leaves room for the rounded corner of its seat
SW_Y = BAT_Y + BAT_L / 2 + POCKET + RIB + WALL + SW_CLEAR + SW_W / 2       # its block shares the battery's front wall
SW_Z = FLOOR_Z0 + 0.4 + SW_LEVER
SW_SEAT = SW_Z - SW_FLANGE_Z
SW_BLOCK_Z = SW_SEAT + 7.2

# ------------------------------------------------------------------------------------------------ screws
M2_CLEAR, M2_TAP = 2.4, 1.6
CSK_R = 2.3                       # M2 countersunk head
M3_CLEAR, M3_CSK_R = 3.4, 3.2
M2_SHEET, M3_SHEET = 3.6, 5.4      # wider holes in the 1 mm flap, so its countersinks keep a flat rim
TRAY_SCREWS = (*STRAP_SCREWS, (EAR_X0 - EAR_POST_T / 2, on_flap(SERVO_U + SERVO_HOLE, AXIS_N)[0]))   # the last one under the front servo post
SHELL_REAR = 8.0, -47.2            # columns on the rear wall
SHELL_MID_Y = 14.6
COLUMN = 6.4
COLUMN_TOP = FLOOR_Z + 8.6
TOE_BACK = 27.4                    # joint between shell and toe
SHELL_FRONT_Y = TOE_BACK - COLUMN / 2
ARM_X = SLOT_HW + COLUMN / 2       # screw line in the shell's arms
TOE_SCREWS = (24.6, 31.4)
FLOOR_SCREW_L = 8.0

STRIP_U = (FLAP_END - 13.4, FLAP_END - 3.9)   # white strip under the front of the flap
STRIP_T, STRIP_HW = 3.2, 20.6     # thickness at the big screws, head side to nut face
STRIP_ROOM = 1.0
NUT_ROOM = BLEND + FIT / 3          # flat seat round the nut
STRIP_Z = FLOOR_Z + 0.4             # flat underside of the strip

SILVER, ALU, WHITE, BLACK, STEEL, GREY = "#8f9196", "#b4b6ba", "#ecebe4", "#1b1b1d", "#8a8c90", "#77797e"
STRAP_SCREW_L, SERVO_SCREW_L, SWITCH_SCREW_L = 8.0, 8.0, 6.0
HINGE_SCREW_L, SMALL_L, BIG_L, TOE_SCREW_L = 6.0, 6.0, 4.0, 8.0
SERVO_ROT = (90.0, SLOPE, 90.0)
ESC_ROT = (90.0, 0.0, -90.0)
