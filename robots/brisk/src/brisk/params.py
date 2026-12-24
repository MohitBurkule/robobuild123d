"""Brisk masters. World frame at rest: X robot right, Y forward, Z up, floor Z = 0, mm.

Outside sizes come from a camera solved on the AWS 76 photo (pose/solve_camera.py), scaled so the wheel trays are 100 mm
across (AWS 76 robots had to fit the old 4 inch cube). Inside sizes are ours: the photos do not show them.
Swap a bought part by its catalogue id: the tub, the tray and the spec follow (robot/cad/chassis).
"""
import math

from robot.cad.chassis import Gearmotor, Pack, Servo

# ---------------------------------------------------------------- bought parts, by catalogue id
MOTOR = "n10_2200rpm_6v"
SERVO = "servo_cs07"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"
QUARTER = 90
MOT, PACK, BOARD = Gearmotor.of(MOTOR, roll=QUARTER), Pack.of(BATTERY, -QUARTER), Pack.of(ESC)
LIFT_SERVO = Servo.of(SERVO, (QUARTER, 0, -QUARTER))       # output along -X

FIT, RUN, SLIDE = 0.1, 0.4, 0.2         # touching, running and drop-in gaps
WALL, FLOOR_T, WALL_OUT = 1.6, 1.3, 1.8
BLEND_UP, BLEND, BLEND_SLACK, BLEND_MIN = 1.15, 1.07, 0.06, 0.35      # inside corners: upright, other, where nothing larger fits
ROOM = 0.4                             # gap of a square bought part to a rounded inside corner
BIG = 80.0                              # past every face of the robot
EPS = 0.01

# ---------------------------------------------------------------- drive
WHEEL_R, WHEEL_W, HUB_R = 8.4, 8.8, 5.4
AXLE_Z = WHEEL_R
REAR_Y, FRONT_Y = -15.0, 13.7
WHEEL_X = 40.2
PULLEY_X0 = 31.1                         # inner face of the belt pulley
BELT_X = (PULLEY_X0 + WHEEL_X - WHEEL_W / 2) / 2
MOTOR_HALF_Y, MOTOR_SIDE, MOTOR_FRONT = MOT.width / 2, 0.25, 0.3
PIN_R = 1.0
BELT_ID, BELT_CS, BELT_STRETCH = 26.0, 1.0, 1.02

# ---------------------------------------------------------------- tub
GROUND = 1.7
FLOOR = GROUND + FLOOR_T
OUT_X, BODY_X = 50.0, 30.5
BAY_X = BODY_X - WALL
REAR = -29.2
FRONT = 37.0
BAY_Y = (REAR + WALL, FRONT - WALL)
DECK_Z, RIM_Z = 26.2, 12.3
TRAY_IN = OUT_X - WALL_OUT
NOSE_Y = 24.9                            # the trays' 45 degree front corners start here
STEP_Y, STEP_Z, STEP_END_Z = 19.6, 17.8, 14.5
REAR_TOP_X = 35.7                        # tray rear wall: full height out to here, then sloping to the rim
REAR_CHAMFER = 2.0
WHEEL_SIDE, WHEEL_REACH, PULLEY_REACH = 0.9, 0.8, 6.4      # tyre openings in the tray floor
BELT_SLOT = 0.9
BIG_HOLE = (-0.4, 7.9, 2.3)              # y, z, radius: the open hole between the wheels
RIB_Y, RIB_Z, RIB_X = -0.4, 9.6, 36.2

# ---------------------------------------------------------------- flipper plate
PLATE_W, PLATE_L, PLATE_T, PLATE_DEG = 94.6, 56.7, 3.0, 32.0
PLATE_FRONT, LIP = 51.9, 0.3
CORNER_U, CORNER_V = 15.9, 17.3
SLOT_X, SLOT_W, SLOT_W_IN, SLOT_L = 3.9, 11.6, 10.4, 21.4
PLATE_SCREWS = ((25.6, 48.2), (25.6, 35.1))      # x, distance up the slope; mirrored
TAN, COS, SIN = (f(math.radians(PLATE_DEG)) for f in (math.tan, math.cos, math.sin))

# ---------------------------------------------------------------- four-bar lift: lid pivot A, servo axis C, bracket pins B, D
A, B = (-6.0, 33.3), (13.0, 17.6)
C, D = (-5.7, 19.6), (2.0, 6.3)
ARM_RANGE = 50.0
LINK_X = (2.5, 5.5)
LINK_R = 2.1
LINK_WAIST, LINK_WAIST_AT = 1.4, 0.37      # the bar is slimmer where it passes over the servo's front edge
PRESS = 0.05                              # interference of the axle pins and the motor shafts
ARM_X = (-3.2, -0.6)
ARM_R, PIN_BOSS = 3.6, 2.6
LUG_A, LUG_A_THIN = (-2.4, 2.1), (-0.2, 2.1)     # by the link, by the arm
LUG_R, LUG_E = (5.9, 7.7), (-5.8, -3.6)
LUG_B_R = 3.0
ELBOW, ELBOW_R = (14.5, 15.0), 2.3         # rear lug E runs D - elbow - web, under the battery's corner
TAIL_BEVEL = 1.8                          # underside of the plate's rear edge, over the battery
LIP_T = 1.0                                # blunt front edge
RIB_HALF, RIB_DEPTH, RIB_V = 2.7, 5.5, (30.0, 50.9)
WEB_V, WEB_T = (28.5, 34.4), 4.0

# ---------------------------------------------------------------- servo, battery, electronics
SERVO_H, SERVO_L, SERVO_WID = LIFT_SERVO.body.size
EAR_LOCAL, EAR_T, SHAFT_OFF = -LIFT_SERVO.ears[0].center[0], LIFT_SERVO.ears[0].size[0], 5.9
SERVO_FRONT_X = 2.85
SERVO_X = SERVO_FRONT_X + SERVO_H / 2
SERVO_Y = C[0] + SHAFT_OFF - SERVO_L / 2
EAR_X = SERVO_X - EAR_LOCAL
SPLINE_GAP, HORN_CBORE = 0.08, 1.5         # the arm's hub sits on the output spline, a hair off the case
BATTERY_SIZE = PACK.size
BATTERY_AT = (-16.5, REAR + WALL + FIT + BATTERY_SIZE[1] / 2, 19.65)       # against the rear wall
ESC_SIZE, ESC_PAD = BOARD.size, 0.15       # on a thin foam pad
ESC_AT = (-0.5, 18.6, FLOOR + ESC_PAD + ESC_SIZE[2] / 2)
SWITCH, SWITCH_AT = "switch_slide_12x4", (-14.0, REAR + 2.0, 8.0)
TRAY_T = 0.9
FIN_Y, FIN_BAR = (-20.0, -11.0), 7.0       # the bars are low: leads pass over them
CRADLE_X, CRADLE_UP = 11.0, 0.6
ESC_RAIL_T, ESC_RAIL_H, ESC_LAP = 1.2, 2.0, 4.0        # rails round the board's corners: thickness, height, reach along each side
SWITCH_SIZE = (11.9, 3.9)

# ---------------------------------------------------------------- lid
LID_T = 1.8
LID_TOP, LID_TIER, LID_REAR_Z = 30.7, 28.3, 27.3
LID_Y, LID_FLAT_Y = (REAR + 0.2, 1.4), -19.0
LID_X, LID_TOP_X = 30.4, 29.4
KNUCKLES = ((8.5, 12.0), (-4.5, -1.0))
KNUCKLE_R = 3.2
NOTCH_Y = -9.4
LID_SCREW = (27.4, -11.5)
SIDE_SCREW = (-24.45, 22.4)               # y, z of the button screw high in the right wheel tray (photo)
BOSS_HALF, BOSS_Z, BOSS_IN, POST_IN = 2.6, 16.5, 1.7, 2.3       # lid screw boss and the lid's post on it: half length, bottom, material inboard
SIDE_WALL, SIDE_DEPTH = 1.55, 6.6                   # material round the side screw, depth of its boss from the bay wall
SCOOP_R, SCOOP_IN, SCOOP_UP = 1.5, 0.6, 0.3      # groove in the bay's rim, clear of the blend round the lid's side boss
TIER_COVE = 1.05                         # step round the lid's top edge
HOLD_DOWN = (-17.5, -10.5)               # y range of the ribs under the lid that press on servo and battery

# ---------------------------------------------------------------- pivot screws (M2 pan heads, ISO 7045)
M2_R, M2_PILOT, M2_RUN = 1.0, 0.8, 1.1
M2_HEAD_R, M2_HEAD_H = 2.0, 1.6
CROSS_W, CROSS_L, CROSS_H = 0.5, 2.0, 1.0
# name -> (head-side face x, length, axis, part it is threaded into)
PIVOTS = {"lid": (KNUCKLES[0][1], 16.0, A, "lid"), "link": (LUG_R[1], 10.0, B, "bracket"), "arm": (LUG_A_THIN[1], 8.0, D, "bracket")}


def under(y, gap=0.0):
    """Height of the plate's underside (less `gap`, measured square to the plate) at y."""
    return (PLATE_FRONT - y) * TAN - (PLATE_T + gap) / COS


def motor_x():
    return BAY_X - MOTOR_FRONT - MOT.face


def motor_out():
    """How far a motor slides inwards before it lifts out: its shaft end is then clear of the lid screw boss."""
    return motor_x() + MOT.tip - (LID_SCREW[0] - BOSS_IN) + ROOM


def fin_x():
    return motor_x() + MOT.back - FIT


def pulley_r():
    """Belt centre-line radius that stretches the stock O-ring by BELT_STRETCH round two equal pulleys."""
    return (BELT_STRETCH * math.pi * (BELT_ID + BELT_CS) - 2 * (FRONT_Y - REAR_Y)) / (2 * math.pi)


def solve(arm_deg):
    """(plate turn in degrees, D, B) of the four-bar with the servo arm `arm_deg` above rest."""
    t = math.radians(arm_deg)
    dy, dz = D[0] - C[0], D[1] - C[1]
    d = (C[0] + dy * math.cos(t) - dz * math.sin(t), C[1] + dy * math.sin(t) + dz * math.cos(t))
    link, side = math.dist(A, B), math.dist(B, D)
    vy, vz = A[0] - d[0], A[1] - d[1]
    span = math.hypot(vy, vz)
    x = (side ** 2 - link ** 2 + span ** 2) / (2 * span)
    h = math.sqrt(side ** 2 - x ** 2)
    uy, uz = vy / span, vz / span
    b = (d[0] + uy * x + uz * h, d[1] + uz * x - uy * h)      # the branch the robot is built on
    turn = math.degrees(math.atan2(b[1] - d[1], b[0] - d[0]) - math.atan2(B[1] - D[1], B[0] - D[0]))
    return turn, d, b


def moved(p, arm_deg):
    """Where point p (y, z) of the plate assembly goes when the arm turns."""
    turn, d, _ = solve(arm_deg)
    t = math.radians(turn)
    y, z = p[0] - D[0], p[1] - D[1]
    return d[0] + y * math.cos(t) - z * math.sin(t), d[1] + y * math.sin(t) + z * math.cos(t)


def plate_turn():
    return solve(ARM_RANGE)[0]


def pole():
    """Fixed pivot whose plain rotation best follows the plate from shut to full lift (spec joints are plain hinges)."""
    y0, z0 = D
    y1, z1 = moved(D, ARM_RANGE)
    half = math.radians(plate_turn()) / 2
    k = 1 / (2 * math.tan(half))
    return (y0 + y1) / 2 - (z1 - z0) * k, (z0 + z1) / 2 + (y1 - y0) * k


def link_turn():
    _, _, b = solve(ARM_RANGE)
    return math.degrees(math.atan2(b[1] - A[1], b[0] - A[0]) - math.atan2(B[1] - A[1], B[0] - A[0]))
