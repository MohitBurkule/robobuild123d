"""Shoveron (AWS 71 build) dimensions, mm.

Frame: +X robot right, +Y forward (shovel lip), +Z up, floor at Z = 0, Y = 0 at the lower front edge of the fork
blocks. PHOTO values come from a pinhole camera fitted to 13 left/right pairs of points in the AWS 71 photo
(tools/photo_cal.py, about 6 px rms on a 1789 px wide photo), scaled so the body is 98 mm wide; that makes the rear
wheels 28 mm, a stock size. GUESS values are hidden in the photo. Everything under RELATIONS follows from the masters.
"""
import math

from robot.cad.chassis import Gearmotor, MotorSeat, Pack, Servo
from robot.catalog import find

# ================================================================================================= MASTERS
# --- shovel: bent aluminium sheet, side line of its underside (y, z) from the lip to the rear clamp
SHOVEL_LINE = ((15.0, 0.4), (0.0, 5.0), (-10.0, 18.6), (-28.5, 33.2), (-43.0, 40.0), (-70.0, 41.6))   # PHOTO
SHOVEL_W = 26.8        # PHOTO
SHOVEL_LIP_W = 25.4    # PHOTO
SHOVEL_T = 0.8         # PHOTO: hemmed sheet
BEND_R = 3.0           # PHOTO: soft bends
LIP_CORNER_R = 2.5     # PHOTO

# --- cheeks (orange top cover)
CHEEK_X0 = 16.4        # PHOTO: inner wall
CHEEK_X1 = 28.2        # PHOTO: outer edge, white chassis rim outside it
CHEEK_LINE = ((-7.0, 1.6), (-10.0, 19.6), (-47.0, 38.6), (-60.0, 39.6), (-75.0, 37.2))   # PHOTO: (y, z) inner edge
FRONT_DROP = 0.83      # PHOTO: outward slope of the front facet (z per x)
REAR_DROP = 0.45       # PHOTO: outward slope of the rear facet
REAR_TOP = 40.0        # PHOTO: rear facet height at the inner edge
COVER_SCREWS = ((22.0, -39.5), (23.6, -68.5))   # PHOTO: black button screws

# --- chassis (white)
HALF_W = 30.4          # PHOTO: outer face of the white side walls
REAR_Y = -99.0         # GUESS: behind the wheel axle
BELLY_Z = 2.0          # PHOTO: gap under the blocks
FLOOR_T = 1.2          # GUESS
WALL = 1.6             # STD: 4 perimeters
REAR_H = 22.4          # GUESS: chassis height behind the cheeks

# --- wheels and belts
REAR_AXLE_Y = -88.0    # PHOTO
REAR_D, REAR_W = 28.0, 9.4      # PHOTO
REAR_X0 = 34.0         # PHOTO: inner face of the tyre
FRONT_AXLE_Y = -19.5   # PHOTO
FRONT_D, FRONT_W = 16.6, 6.0    # PHOTO
FRONT_X0 = 33.9        # PHOTO
BELT_X = 32.85         # PHOTO: belt runs between chassis and tyre
BELT_CS = 1.0          # STD O-ring
FRONT_PITCH_R = 4.3    # GUESS: belt centre line on the front hub
BELT_ID = 50.0         # STD O-ring

# --- pods (orange fork block + front wheel shell + side guard)
BLOCK_X = (19.0, 40.0)          # PHOTO
BLOCK_TOP = 14.0                # PHOTO
BLOCK_LEAN = 0.55               # PHOTO: front face leans back (y per z)
BLOCK_REAR_Y = -10.2            # RELATION to the front tyre: 1 mm clear
POD_OUT_X = 49.0                # PHOTO
POD_TOP_LINE = ((0.0, 14.0), (-27.0, 14.0), (-43.0, 21.0), (-58.0, 21.5), (-70.0, 25.0), (-83.0, 25.0), (-90.0, 22.0))  # PHOTO
GUARD_T = 2.4                   # PHOTO
WAIST_X = 33.9                  # PHOTO: inner face where the guard comes in to the chassis
# param: organic outer plan line of the pod, read off the photo (x, y)
POD_OUTER = ((43.0, -1.2), (47.8, -6.0), (49.0, -13.0), (49.0, -24.0), (46.4, -30.0), (38.6, -37.0), (36.3, -43.0),
             (37.6, -50.0), (43.0, -59.0), (47.6, -68.0), (48.8, -78.0), (48.8, -89.0))
# param: end
HOLE_D = 7.8                    # PHOTO: round holes in the front shell
HOLE2_AT, HOLE2_DEG = (46.4, -6.8, 7.3), 45.0     # PHOTO: second hole, points out between front and side

# --- forks: 2.5 mm aluminium plates on edge
FORK_X = 27.1          # PHOTO
FORK_T = 2.5           # PHOTO
FORK_TIP = (17.6, 0.4)          # PHOTO: (y, z)
FORK_TOP = (-4.9, 10.0)         # PHOTO: top edge meets the block face
FORK_SCREW = (-6.3, 6.1)        # GUESS: (y, z) cross screw through block and fork

# --- lifter
PIVOT_Y, PIVOT_Z = -75.0, 29.6  # PHOTO y (rod end); GUESS z
LIFT_DEG = 50.0                 # GUESS
ARM_T = 1.6                     # GUESS: skin under the shovel
RIB_W, RIB_H = 2.4, 2.6         # GUESS: side ribs of the arm
ARM_FRONT_Y = -9.0              # PHOTO: black edge ends just above the lip bend
CLAMP_Y = (-69.6, -61.6)        # PHOTO: black clamp bar on the shovel's rear end
CLAMP_H = 5.0                   # PHOTO
CLAMP_SCREW_X = 9.4

# --- bought parts, by catalogue id: swap one here and the tub and the spec follow (robot/cad/chassis)
MOTOR_ID = "n10_2200rpm_spicy"
SERVO_ID = "servo_cs07"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "malenki_nano"
SWITCH_ID = "switch_slide_12x4"
INSERT_ID = "heatset_m2"
AXLE_INSERT_ID = "heatset_m2_4"
ORANGE, WHITE, BLACK, RUBBER, ALU, RED = "#f08a24", "#ece9e2", "#1d1e20", "#26282b", "#b9bec4", "#c8322b"

# ================================================================================================ RELATIONS
FIT = 0.15             # STD: snug printed gap per side
RUN = 1.0              # RULE: running clearance
IN_X = HALF_W - WALL
FLOOR_Z = BELLY_Z + FLOOR_T
M2_CLEAR = 2.4
INSERT_D, INSERT_L, INSERT_BORE = 3.2, 3.0, 2.9
POST_R = 3.2
M2_HEAD_D, M2_HEAD_K = 3.5, 1.3
COVER_T = 1.4          # cover skin
COVER_WALL = 1.2
EDGE_T = 1.0                                    # skin's free edges end square, at least this thick
MATE_GAP = 3.0                                  # RULE: faces further apart than this do not bear on each other

REAR_AXLE_Z = REAR_D / 2
FRONT_AXLE_Z = FRONT_D / 2
REAR_X = REAR_X0 + REAR_W / 2
FRONT_X = FRONT_X0 + FRONT_W / 2
RATIO = REAR_D / FRONT_D
REAR_PITCH_R = FRONT_PITCH_R * RATIO           # same rim speed front and rear
AXLE_DIST = math.hypot(REAR_AXLE_Y - FRONT_AXLE_Y, REAR_AXLE_Z - FRONT_AXLE_Z)
BELT_LEN = 2 * AXLE_DIST + math.pi * (FRONT_PITCH_R + REAR_PITCH_R) + (REAR_PITCH_R - FRONT_PITCH_R) ** 2 / AXLE_DIST
GROOVE_R = 1.02                                 # round groove, the ring lies in its bottom
GROOVE_W = 2 * GROOVE_R
FLANGE_T = 0.9
FLANGE_H = 1.2                                  # flange over the belt's centre line

_motor = find(MOTOR_ID)
SHAFT_AT, SHAFT_L, SHAFT_D = _motor.shaft["at"][0], _motor.shaft["len"], _motor.shaft["dia"]
MOTOR = Gearmotor.of(MOTOR_ID, upright=True)    # on its narrow side, between two ribs
MOTOR_HALF_Y, MOTOR_HALF_Z = MOTOR.width / 2, MOTOR.height / 2
RIB_ABOVE = 3.0                                 # ribs reach this far over the motor axis
PAD_H, PAD_R, PAD_RUN = 0.75, 2.9, 0.95         # low pad round the shaft that the gearbox bears on, sides under 45 degrees
MOTOR_GAP = 0.9                                 # off the wall, clear of its rounded corner
MOTOR_X = MotorSeat.x_at_wall(MOTOR, HALF_W, WALL, MOTOR_GAP)
SADDLE_W = 1.4                                  # two ribs across, under the gearbox and under the can
STOP_UP = 1.2                                   # stop at the end bell, over the shaft axis

SPACER_D, AXLE_D = 5.0, 2.0
SHELL_X = 41.5                                  # inner face of the front shell = spacer end
SHELL_T = 2.5
AXLE_HEAD_X = SHELL_X + SHELL_T
AXLE_SCREW_L = 20.0
AXLE_INSERT_D, AXLE_INSERT_L, AXLE_INSERT_BORE = 3.5, 4.0, 3.2      # CAT; the 5 mm spacer sits on it, so it cannot pull out
AXLE_BOSS_X = HALF_W - AXLE_INSERT_L
AXLE_BOSS_R = AXLE_INSERT_D / 2 + WALL

SERVO_ROT = (90, 0, 90)                         # lies across the robot, output to the right
SERVO = Servo.of(SERVO_ID, SERVO_ROT)
SERVO_H, SERVO_L, SERVO_W = SERVO.body.size
EAR_Z, EAR_T = SERVO.ears[0].lo[0], SERVO.ears[0].size[0]       # lower ear face over the case centre
EAR_HOLE = 13.75
SPLINE_OFF = 5.6                                # CAT: spline to case centre
SERVO_X = 1.0                                   # case centre
SERVO_Y = PIVOT_Y + SPLINE_OFF
SERVO_FACE = SERVO_X + SERVO_H / 2
SERVO_BASE = SERVO_X - SERVO_H / 2
EAR_X = SERVO_X + EAR_Z
SERVO_WALL_T = 2.6

HORN_X0, HORN_T = SERVO_FACE + 0.2, 2.4
HORN_R, HORN_L = 3.2, 6.0                       # aluminium servo arm with a tapped M1.6 hole
HORN_SCREW, HORN_TAP, HORN_CLEAR = 1.6, 1.25, 1.8  # STD
LEG_X0 = HORN_X0 + HORN_T                       # right leg, screwed flat on the servo arm
LEG_X1 = LEG_X0 + 1.6
LEFT_LEG = (-15.7, -13.5)                       # left leg, on the pivot pin
LEG_R = 5.0
LEG_REAR_Y, LEG_FRONT_Y = -72.0, -59.0          # where the legs meet the arm skin
ARM_HALF = SHOVEL_W / 2 - 0.3
JOURNAL = (LEFT_LEG[1] + 0.3, SERVO_BASE - 0.3)
PIN_D, PIN_HEAD_D, PIN_HEAD_T = 3.0, 6.0, 1.0
SWING_R = 9.5                                   # arm underside clears the servo hood by turning inside this
HOOD_GAP, HOOD_T = 0.4, 1.2
HOOD_ROOM = 0.6                                 # hood's front edge to the turning arm
RELIEF_X = 18.6                                 # cheek inner wall beside the pivot
RELIEF_Y = -66.0

DECK_T = 1.8
DECK_Z = REAR_AXLE_Z + MOTOR_HALF_Z + FIT       # bracket underside holds the motors down

TONGUE_T = 2.0
TONGUE_TOP = BELLY_Z + TONGUE_T

# --- bracket (black): holds the drive motors down and carries the servo
CORNER_GAP = 1.4                                # room for the rounded corner of the wall beside a seat
BRACKET_X = IN_X - CORNER_GAP
WING_X = IN_X - 2 * FIT                         # the plate reaches the wall over the motor's front face
BRACKET_Y = (REAR_Y + WALL + CORNER_GAP, -75.8)
BRIDGE_X, BRIDGE_Y1 = 16.7, -51.0               # tongue under the servo
BRACKET_SCREWS = ((22.0, -79.0), (-22.0, -79.0), (13.4, -54.2), (-13.4, -54.2))

# --- cover
ROOF_D = ARM_T + RIB_H + RUN                    # roof under the arm's ribs
ROOF_T = 1.4
ROOF_REAR_Y = -49.0
LIP_DROP = 0.9                                  # cheeks end in a flat strip this far under the sharp edge
BOSS_BACK = 3.9                                 # front screw boss, behind its screw
ROOF_LEVEL = 0.5
SEAT_DROP = 3.0                                 # cover screw heads sit this far below the skin's low side
SEAT_T = 2.0
POST_IN = 2.7                                   # insert axis to the inner face of its block
MOUTH_R = 0.5                                   # screw pocket mouths on the cover
BACK_LEAN = 0.5                                 # back of the cover's front boss
NOSE_Z = 6.2                                    # roof ends square here at the front
RIM_R = 0.6                                     # PHOTO: worn hole mouths
HORN_TIP_R = 1.9
CHASSIS_FRONT_Y = -13.4
FORK_REAR_Y = CHASSIS_FRONT_Y + 0.3             # fork ends butt on the front wall, which takes the push
CHASSIS_NOSE_H, CHASSIS_FRONT_H = 6.0, 13.0     # under the arm, beside it
CHASSIS_TOP = REAR_TOP                          # above the rim, which slopes under the cheeks

# --- feet that carry the pods, and their screws from below
BLOCK_FOOT_X = (FORK_X + FORK_T / 2 + 0.6, 40.4)
FOOT_ROOT_Y = -9.6                              # behind the fork's step the foot is as wide as the block
FOOT_ROOT_X = 32.5                              # inboard of the front tyre
FOOT_TYRE_Y = FRONT_AXLE_Y + math.sqrt((FRONT_D / 2) ** 2 - (FRONT_AXLE_Z - TONGUE_TOP) ** 2) + RUN
FORK_STEP_Y = FOOT_ROOT_Y + 2 * FIT + 0.2
BLOCK_FOOT_Y1 = -2.4
BLOCK_SCREW = (37.4, -6.4)
WAIST_SCREW = (37.4, -43.0)
WAIST_BOSS_H = 6.8
FOOT_SCREW_L, HEAD_SINK = 6.0, 1.4

# --- electronics
BATTERY, ESC = Pack.of(BATTERY_ID), Pack.of(ESC_ID)
BATTERY_Y = -37.0
ESC_Y = -68.0
PAD = 0.3                                       # foam tape
TRAY_T, TRAY_H = 1.4, 4.0
TRAY_FIT = 0.4                                  # the ribs' rounded feet end clear of the part on its tape
BATTERY_SHARE, ESC_SHARE = (0.6, 1.0), (0.5, 0.65)      # of each side that has a rib: across, along; the corners stay open

# --- power switch, in the right side wall
SWITCH_SIZE = Pack.of(SWITCH_ID).size           # along the wall, height, depth
SWITCH_YZ = (-55.5, 22.5)
SWITCH_X = HALF_W - SWITCH_SIZE[2] / 2          # face flush with the wall
SLEEVE_T = 1.4                                  # printed sleeve round the glued switch
M2_TAP = 1.6

# --- inside corners
SHALLOW = 38.0                                  # RULE: corners turning less than 45 degrees need no fillet
R_UP, R_FLOOR = 1.25, 1.1                       # RULE: loaded printed inside corners r >= 1
EAR_BOSS_L = 5.6                                # thread length for the servo's ear screws
WAIST_ROOM = 1.0                                # room in the guard round the waist foot
CSK_D = 4.4                                     # flush countersunk heads in the 2 mm feet
PIN_ACCESS_R = PIN_HEAD_D / 2 + 0.3             # holes in line with the pivot: pin and horn screw go in through them
HOOD_Y1 = PIVOT_Y + math.sqrt((SWING_R - HOOD_ROOM) ** 2 - (SERVO_W / 2 + HOOD_GAP + HOOD_T) ** 2)      # hood reaches forward to the arm
COWL_Y, COWL_TOP = -86.9, PIVOT_Z + SERVO_W / 2  # rear wall behind the servo
FORK_SCREW_L = 16.0
POD_RIM_R = 3.0                                 # PHOTO: soft top edge of the front shell
PAD_HALF, PAD_TAPER, PAD_STEEP = 2.8, 0.2, 1.8   # waist pad: half width, how its flanks and top run into the guard
FORK_TIP_H = 0.8                                # PHOTO
HOLE2_R = 3.2
HOLE2_FLAT = -0.3                               # flat round that hole, along its axis from HOLE2_AT, so its mouth has no thin edge
HOLE2_DEPTH = 4.0
FRONT_TYRE_T, REAR_TYRE_T, TYRE_EDGE_R = 2.8, 3.5, 1.0
HUB_R = 3.6
SHAFT_ROOM = 0.4                                # side wall round the turning shaft
LIP_H = 1.1                                     # hub flange outside the front tyre
HUB_GAP = 0.3                                   # front hub to pod shell
HUB_RIM_T, HUB_WEB_T, HUB_NOSE_T = 1.6, 2.0, 1.2
SHAFT_END = 0.4                                 # bore past the shaft's end
PRESS = 0.05                                    # per side
D_FLAT = 1.0                                    # CAT: shaft centre to its flat
