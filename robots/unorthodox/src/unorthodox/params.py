"""UnorthodoX masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

PHOTO numbers come from one camera fit (bundle adjustment, mirror symmetry) over 17 points of aws74 and aws76.
The scale is set by the Savox SB-2272MG case length (40.3 mm). CAT numbers are read from robot/catalog.py.
Everything else is a clearance, a wall or a relation.
"""
import math

from robot.catalog import find
from robot.cad.chassis import Gearmotor, Pack
from robot.cad.parts_lib import catalog_size as size

# ------------------------------------------------------------------------------------------------ catalogue picks: swap one here and the tub, its lid and the spec follow (robot/cad/chassis)
MOTOR_ID = "bbb_n10_1000rpm"
BATTERY_ID = "tattu_2s_300_75c_hv"
ESC_ID = "malenki_nano"
SERVO_ID, SWITCH_ID = "servo_sb2272mg", "switch_bbb_ant_rvrn2"
MOT = Gearmotor.of(MOTOR_ID)
BAT_PACK, ESC_PACK = Pack.of(BATTERY_ID, 180), Pack.of(ESC_ID)


# ------------------------------------------------------------------------------------------------ photo masters
TIP_Y, TIP_HW = 55.0, 66.8                            # scoop lip
LIP_Y = 34.7                                          # rear edge of the pale lip strip
RIM_Y, RIM_Z, RIM_HW = 13.2, 20.6, 50.8               # top front edge of the scoop face
FACE_FOOT = (22.0, 8.6)                               # where the face meets the ramp
RAMP_AT_LIP = 5.5                                     # ramp height at LIP_Y
SCOOP_LOW_HW, SCOOP_LOW_Y = 63.0, 17.3                # bottom rear corner of the scoop
FRONT_HW, REAR_HW = 51.6, 47.0                        # half width of the body, front and rear
REAR_TOP_Y, REAR_LOW_Y = -53.0, -60.0                 # sloped rear wall
FENDER_LOW_F, FENDER_LOW_R = (65.0, 16.3), (63.3, -8.0)   # (x, y) of the fender's floor corners
FENDER_NOTCH = (55.3, -8.2, 17.1)                     # corner where the fender's rear edge meets the long strip
ARM_FRONT_Y = 12.0
LID_SCREW_F, LID_SCREW_R = (47.0, 4.7), (20.0, -49.0)
BOX_X0, BOX_X1 = -11.5, 12.7                          # printed clamp in front of the servo
SWITCH_XY = (44.4, -9.6)
HORN_HOLES = (20.3, 26.5, 32.7)                       # hole circle radii of the aluminium horn

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 0.9
FLOOR_T = 0.9
FIT = 0.15
POCKET = 0.3
GAP = 0.5
RUN = 1.0
BLEND = 1.06                                          # inside corners near a joint or thread
EPS = 0.5
TINY = 0.02
RIB = 1.4
STEEP = 1.15                                          # slope of printed undersides; over 1 needs no support

# ------------------------------------------------------------------------------------------------ heights
BELLY_Z = 2.7
DECK_Z = BELLY_Z + FLOOR_T
WHEEL_D, WHEEL_W = 20.0, 7.0
AXLE_Y, AXLE_Z = -34.0, WHEEL_D / 2
MOTOR_W, MOTOR_H = MOT.width, MOT.height
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)            # case length, thickness (stands on this face), height over the spline
SPLINE_L = find(SERVO_ID).shaft["len"]
BAT_L, BAT_W, BAT_H = BAT_PACK.size                    # pouch alone; its lead and plug leave the +Y side
PLUG_HW = 4.4                                         # half width of the way for the battery's plug, which points to the rear under the servo
SERVO_Z0 = DECK_Z + BAT_H + 2 * FIT                   # the servo lies over the battery's rear half and the drive motors
SERVO_Z = SERVO_Z0 + SERVO_W / 2
SERVO_TOP = SERVO_Z0 + SERVO_W
LID_T = 1.0
LID_Z0 = 22.1
TOP_Z = LID_Z0 + LID_T

# ------------------------------------------------------------------------------------------------ servo and pivot line
SERVO_Y1 = -2.0                                       # front end of the case
SERVO_Y0 = SERVO_Y1 - SERVO_L
SERVO_Y = (SERVO_Y0 + SERVO_Y1) / 2
SERVO_BASE_X = 15.2                                   # flat end of the case, robot's right
SERVO_X = SERVO_BASE_X - SERVO_H / 2
SERVO_FACE_X = SERVO_BASE_X - SERVO_H + SPLINE_L      # gear end of the case, robot's left
SPLINE_X = SERVO_BASE_X - SERVO_H
PIVOT_Y = SERVO_Y - find(SERVO_ID).shaft["at"][0]
PIVOT_Z = SERVO_Z
SCOOP_R = 43.0                                        # everything of the scoop outside the arms stays beyond this radius
LIFT = 85.0

# ------------------------------------------------------------------------------------------------ fasteners
M2_CLEAR, M2_TAP = 2.4, 1.6
M2_HEAD_D = 3.5
COL_FLARE = 4.2                                       # half width of a column where it meets the wall
COL_FLARE_R = 8.6                                     # same at the sloped rear wall
COL_ZONE = 16.0                                       # square round a column that is worked on in plan
COL_R = 2.4                                           # printed column round an M2 pilot
LID_SCREW_L, BRACKET_SCREW_L, SWITCH_SCREW_L = 6.0, 8.0, 6.0
PIVOT_SCREW_L, HORN_SCREW_L, HORN_BOLT_L = 10.0, 10.0, 6.0
HORN_SEAT = 0.9                                       # counterbore of the horn's screw heads
INSERT_R, INSERT_L = 1.45, 3.0                        # bore for a 3.2 mm heat-set insert
M25_CLEAR, M25_TAP = 2.9, 2.1

# ------------------------------------------------------------------------------------------------ arms and horn
ARM_T, ARM_R_T = 3.4, 2.6
ARM_L_X1 = SERVO_FACE_X - RUN                         # left arm runs beside the gear end of the servo
ARM_L_X0 = ARM_L_X1 - ARM_T
ARM_L_Y0 = -14.0                                      # rear end of the left arm
HORN_T = 3.3
HORN_X1, HORN_X0 = ARM_L_X0, ARM_L_X0 - HORN_T
HORN_R = PIVOT_Z - LID_Z0 - EPS / 10                    # just clears the tub's side, so the horn slides off sideways
HORN_TIP_R, HORN_HUB_R = 3.6, HORN_R
HORN_TILT = 0.0                                       # deg, slope of the horn at rest; level keeps its screw heads above the lid
SPLINE_R = find(SERVO_ID).shaft["dia"] / 2
BRACKET_T = 1.4
BRACKET_X0 = SERVO_BASE_X + FIT
BRACKET_X1 = BRACKET_X0 + BRACKET_T
ARM_R_X0 = 21.7
ARM_R_X1 = ARM_R_X0 + ARM_R_T
BUSH_R, BUSH_FLANGE_R, BUSH_FLANGE_T = 3.3, 4.6, 0.9   # loose bush the right arm turns on; slides out sideways
BOSS_R = 4.4                                          # bracket boss the bush is screwed against
ARM_R = 8.6                                           # round rear end of the right arm
ARM_TOP_Z = PIVOT_Z + ARM_R
ARM_LOW_Z = 19.6                                      # underside of both arms
ARM_KNEE_Y = 5.8                                      # ahead of this the arms run down into the scoop face
ARM_FOOT_Z = 18.4                                     # keeps 3 mm between the arms and the battery
ARM_RIB = (14.9, 18.9, 11.6)                          # (rear y, front y, z) where each arm ends as a rib under the scoop face
FLANGE = 2.2                                          # width of the front flange each side of an arm

# ------------------------------------------------------------------------------------------------ scoop
SKIN = 0.92
RIM_T = 1.9
LIP_T, LIP_Z0 = 0.95, 0.4
WEB, WEB_Z0 = 0.92, 0.9
SCOOP_RIBS = (0.0, 33.0)
FACE_R = 9.0                                          # concave radius between face and ramp
SCOOP_CHEEK = (61.0, 8.5)                             # (half width, z) where the flared cheek meets the ramp's edge

# ------------------------------------------------------------------------------------------------ body
FRONT_Y = PIVOT_Y + math.sqrt((SCOOP_R - RUN) ** 2 - (PIVOT_Z - TOP_Z) ** 2)   # lid corner inside the scoop's circle
SLOT_X0, SLOT_X1, SLOT_Y0 = HORN_X0 - 1.6, ARM_R_X1 + 2.4, SERVO_Y0 - RIB - 3 * FIT     # opening of the lid
WINDOW_Z = 14.0                                       # front wall height between the arms
MOTOR_FACE_X = 34.0
MOTOR_X = MOTOR_FACE_X - MOT.face
MOTOR_BACK = MOTOR_X + MOT.tail                # end of the can; the solder tabs stand out each side of the stop
SHAFT_R = MOT.shaft_r
SEAT = 0.08                                           # end play of the motors, at the wall and at the stop between them
SPACER_W = 3.0
SHAFT_SLOT = 4.8
WELL_X0 = MOTOR_FACE_X + SEAT + WALL
WHEEL_X = WELL_X0 + RUN + WHEEL_W / 2
WELL_X1 = WHEEL_X + WHEEL_W / 2 + RUN
WELL_HY = WHEEL_D / 2 + RUN
HUB_R, TYRE_T = 7.0, WHEEL_D / 2 - 7.0
FLAT_Z, BORE_FIT = MOT.flat, -0.02                    # CAT: D flat height over the shaft axis; press fit

# ------------------------------------------------------------------------------------------------ servo bracket (front clamp and pivot wall in one print)
LIP, LIP_REACH = 0.8, 1.6                             # lips over the servo's top edge
BOX_Y1 = SERVO_Y1 + FIT + 1.6
FOOT_Z0, FOOT_T = DECK_Z + BAT_H + FIT, 1.5
FOOT_SCREWS = ((-29.6, 2.0), (26.4, 2.0), (19.5, -22.0))
FOOT_HY = 2.9
REAR_WALL = (-12.0, 7.0)                              # tub wall behind the servo, beside its lead
LEAD_X1, LEAD_GAP = 11.6, 2.6                         # hood round the servo lead: right end, room behind the case

# ------------------------------------------------------------------------------------------------ packing
GUARD_T = BLEND - FIT + TINY                          # low walls round the corners of battery and board; the battery's front pair just reaches the front wall
GUARD_LAP = 2 * RIB
BAT_X, BAT_Y = 0.0, FRONT_Y - WALL - BLEND - BAT_W / 2   # clear of the round corner at the floor
BAT_Z = DECK_Z + BAT_H / 2
ESC_L, ESC_W, ESC_H = ESC_PACK.size
ESC_X, ESC_Y = 0.0, BAT_Y - BAT_W / 2 - GUARD_T - 2 * FIT - ESC_W / 2     # one guard between them
ESC_Z = SERVO_Z0 - FIT - ESC_H / 2
BAT_BOX, ESC_BOX = BAT_PACK.at(BAT_X, BAT_Y, DECK_Z), ESC_PACK.at(ESC_X, ESC_Y, ESC_Z - ESC_H / 2)
SW_L, SW_W, _ = size(SWITCH_ID)
SW_LEVER, SW_FLANGE_Z, SW_FLANGE_T, SW_HOLE, SW_BODY_L = 5.45, 1.75, 0.5, 7.5, 10.6    # CAT, switch frame
SW_Z = TOP_Z - 0.6 - SW_LEVER                         # lever recessed under the lid's top
SW_SEAT = SW_Z + SW_FLANGE_Z            # posts carry the flange from below

GREEN, DARK, LIP_GREEN = "#1f5a45", "#26343a", "#7fb39c"
PURPLE, BLACK, HUB = "#5b3a8c", "#17181a", "#d8dadd"
SWITCH_SLOT = (4.4, 7.4)                              # lid opening over the lever
SEAM = 0.3
