"""Jiggy Sawdust masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

PHOTO numbers come from one camera fit (bundle adjustment, about 1.5 px residual) over 40 points seen in aws62 and aws63:
both photos solve to the same robot. Bought parts are measured from the catalogue by robot.cad.chassis. The rest is walls, fits and relations.
Swap a part by its catalogue id or move the box by its masters: tub, lid and spec follow (src/jiggy_sawdust/chassis.py).
"""
import math

from robot.cad.chassis import Gearmotor, Pack, Servo

# ------------------------------------------------------------------------------------------------ catalogue picks
MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_cs07", "lipo_2s_180_turnabot"
ESC_ID, SWITCH_ID = "malenki_nano", "switch_bbb_ant_rvrn2"
SERVO_ROT = (-90, 0, 90)                              # output to the robot's left, ears front and rear
MOT, SERVO, BATTERY, ESC = Gearmotor.of(MOTOR_ID), Servo.of(SERVO_ID, SERVO_ROT), Pack.of(BATTERY_ID), Pack.of(ESC_ID)


# ------------------------------------------------------------------------------------------------ photo masters
BODY_HW = 41.0                                        # outer face of the clear side walls
AXLE_Y, WHEEL_D, WHEEL_W = 17.5, 30.0, 7.0
PIVOT_Y, PIVOT_Z = 22.0, 52.0                         # bolt the blades swing on, seen through both side walls
WALL_TOP = 58.0
REAR_TOP = -20.0                                      # rear edge of the box at the top
BLADE_LEN = 55.0                                      # pivot to tip
BLADE_H, BLADE_T = 7.5, 1.2                           # a wood jigsaw blade
BLADE_PARK, BLADE_UP = -53.0, 40.0                    # blade angle: folded down (aws62), fully raised
NOSE_TIP, NOSE_RIDGE, NOSE_CORNER = (0.0, 75.6, 1.7), (0.0, 45.0, 17.6), (16.0, 50.0, 1.7)
ALU_TOP, ALU_LOW = (38.7, 18.5), (50.0, 1.2)          # (y, z) of the aluminium plate's outer face, top and floor edge
PC_TOP, PC_LOW = (33.5, 31.0), (51.0, 1.3)            # same for the taller clear plate
# plate outlines: (x, distance down the slope)
ALU_OUTLINE = [(-10.0, 0.0), (-39.5, 0.0), (-48.0, 13.5), (-47.0, None), (-20.0, None)]
PC_OUTLINE = [(15.0, 5.0), (33.0, 0.0), (46.5, 27.0), (46.5, None), (19.5, None)]
FIN_X0, FIN_X1, FIN_TOP = -39.0, -31.0, 66.0          # clear tab on the rear edge

# ------------------------------------------------------------------------------------------------ walls and fits
WALL, RIB = 1.8, 1.4
REAR_WALL = 1.3                                       # thin: weight at the back tips the robot over
FIT, POCKET, GAP, RUN, EPS = 0.15, 0.4, 0.5, 1.0, 0.5
BIG = 200.0                                           # larger than the robot: half spaces and cutters
PROBE, FLAT_COS = 0.02, 0.9                            # inside-edge finder: probe step, faces flatter than this are one
BLEND = 1.1                                           # radius of inside corners: no notch to crack from
BELLY_Z = 2.4
HATCH_T = 1.5                                         # clear floor plate, comes off to reach the motors
DECK_Z = BELLY_Z + HATCH_T + FIT                      # side walls stand on the plate
INNER_HW = BODY_HW - WALL

# ------------------------------------------------------------------------------------------------ box side view
FRONT_Y = 31.0                                        # front face of the box, behind the plates
FRONT_TOP = 30.0                                      # the box is open above this: the yoke swings there
REAR_LOW = 0.5                                        # rear edge at the belly
SIDE = [(REAR_LOW, BELLY_Z), (FRONT_Y, BELLY_Z), (FRONT_Y, FRONT_TOP), (PIVOT_Y + 6.0, PIVOT_Z - 5.0),
        (PIVOT_Y + 5.0, PIVOT_Z + 2.0), (PIVOT_Y - 4.0, WALL_TOP), (REAR_TOP, WALL_TOP), (REAR_TOP, WALL_TOP - 6.0)]
BULK_Y, BULK_T = 14.2, 1.4                            # cross wall: battery and electronics behind, drive and servo ahead

# ------------------------------------------------------------------------------------------------ drive
AXLE_Z = WHEEL_D / 2
MOTOR_X = INNER_HW - MOT.face                         # gearbox face against the side wall
MOTOR_HOLE = MOT.mounts[0][0]                         # M1.6 holes ahead of and behind the shaft
M16_CLEAR, M16_LEN = 1.9, 4.0
COLLAR_GAP = 0.3
COLLAR_R = MOT.collar_r + COLLAR_GAP                  # U slot in the side wall, open downward: the motors go in from below
MOTOR_END = MOTOR_X + MOT.back
NOTCH_CORNER = 2.0
MOTOR_NOTCH = GAP + FIT                               # room round the motor in the cross wall
WHEEL_GAP = 1.6                                       # room for the M1.6 heads behind the wheel
WHEEL_X = BODY_HW + WHEEL_GAP + WHEEL_W / 2
TYRE_T, TREAD_H, TREAD_N = 3.0, 0.8, 24
HUB_R = WHEEL_D / 2 - TYRE_T
RIM_T, BOSS_R, SPOKES, SPOKE_W = 1.6, 3.1, 4, 2.3
SHAFT_R, FLAT_Z, BORE_FIT = MOT.shaft_r, MOT.flat, -0.02

# ------------------------------------------------------------------------------------------------ servo and yoke
SERVO_H, SERVO_CASE, SERVO_W = SERVO.body.size        # as it lies in the robot: along X, Y and Z, without the ears
SERVO_EAR = SERVO.ears[0]                             # the rear one, held in a slotted rib
SERVO_FACE = -2.0                                     # output side
SERVO_X = SERVO_FACE + SERVO_H / 2
SERVO_Y = PIVOT_Y - (SERVO_CASE - SERVO_W) / 2
SERVO_Z = PIVOT_Z
EAR_X = SERVO_X + SERVO_EAR.center[0]
EAR_Y1 = SERVO_Y - SERVO_CASE / 2 - FIT               # posts stop at the case
WEB_X1 = SERVO_FACE - 0.4
WEB_T, HUB_YOKE_R, SPLINE_R = 3.6, 5.0, 2.4
ARM_X0, ARM_T, ARM_W, ARM_R = 30.5, 3.2, 9.0, 20.0    # side arms that carry the blades
ARM_X1 = ARM_X0 + ARM_T
BOSS_T = 0.8                                          # pivot boss inside the side wall
HUB_X1 = INNER_HW - BOSS_T - RUN
BAR_R0, BAR_T, BAR_H = 12.6, 2.2, 10.0                # clear cross bar ahead of the servo
PIN_R = 1.5
PIN_RUN = 1.6                                         # bore in the side wall
BLADE_X0 = ARM_X1
BLADE_R0 = HUB_YOKE_R + 0.8                           # blade starts beside the hub
BLADE_SCREWS = (9.4, 17.4)
BLADE_SCREW_L, NUT_T = 6.0, 1.6
TEETH_R0, TOOTH_P, TOOTH_D, TOOTH_RAKE, GULLET_R = 23.0, 3.0, 1.7, 0.35, 0.3
BLADE_NOSE = 3.0

# ------------------------------------------------------------------------------------------------ packing
BAT_L, BAT_W, BAT_H = BATTERY.size                    # stands upright, as in the photos
BAT_X, BAT_Z0 = -18.5, WALL_TOP - 0.3 - BAT_L
BAT_Y = BULK_Y - POCKET - BAT_H / 2
BAT_Z = BAT_Z0 + BAT_L / 2
ESC_L, ESC_W, ESC_H = ESC.size
ESC_X, ESC_Z = 20.0, 31.0
TAPE_T = 0.4
ESC_Y = BULK_Y - TAPE_T - ESC_H / 2
SW_X, SW_Y, SW_FLANGE = 24.0, -2.0, 2.25              # flange top over the switch centre
SW_Z = WALL_TOP - SW_FLANGE
SW_HOLE, SW_LEVER_X, SW_LEVER_HX, SW_TRAVEL = 7.5, 1.75, 2.0, 3.2
SHELF_HX, SHELF_Y1, SHELF_Z, SHELF_T = 20.0, 21.0, 24.0, 1.2   # roof over the motor wires
WINDOW_HX, WINDOW_Z1 = 9.0, 19.0                      # wire window through the cross wall
HATCH_Y0, HATCH_Y1 = REAR_LOW, FRONT_Y - WALL - BLEND - FIT
HATCH_BOSS_H, HATCH_BOSS_HW = 7.7, 2.4
POST_X0, POST_X1 = WINDOW_HX, MOTOR_END - RUN          # cross wall between wire window and motor opening
HATCH_SCREWS = [(32.0, 8.4), ((POST_X0 + POST_X1) / 2, 18.4)]            # (x, y): behind the motors, and between them on the cross wall
LID_SCREW_L, SMALL_SCREW_L = 10.0, 8.0                 # M2.5 lid screws, M2 floor screws

# ------------------------------------------------------------------------------------------------ lid
LID_T = 1.5
LID_Y0, LID_Y1 = REAR_TOP, PIVOT_Y - HUB_YOKE_R - RUN
LID_SCREW_X, LID_SCREW_Y = 36.0, (-14.0, 9.0)
BOSS_W = 7.0
LID_COLUMNS = [(REAR_TOP + WALL - 0.5, LID_SCREW_Y[0] + BOSS_W / 2), (LID_SCREW_Y[1] - BOSS_W / 2, BULK_Y + BULK_T)]
M25_CLEAR, M25_TAP, M3_CLEAR, M3_TAP, M2_CLEAR, M2_TAP = 2.9, 2.1, 3.4, 2.5, 2.4, 1.6

CSK_R, CSK_K = 1.9, 1.2                               # M2 countersunk head (ISO 14581)

# ------------------------------------------------------------------------------------------------ plough
SHEET_T, PC_T = 1.5, 2.0
BEND_R = 2.25
PLATE_SCREW_L, PLOUGH_BOSS_R = 10.0, 3.3
ALU_SCREWS = [(-25.0, 10.5), (-38.0, 10.5)]           # (x, distance down the slope)
PC_SCREWS = [(24.0, 20.0), (38.0, 20.0)]
NOSE_SCREWS = [(7.0, 49.9), (5.8, 53.8)]             # (x, y) on the right face: M2 into heat-set inserts
INSERT_R, INSERT_L, INSERT_FIT, NOSE_SCREW_L = 1.45, 3.0, 0.15, 5.0
SKID_T, NOSE_EDGE = 1.5, 1.0                         # steel plate under the nose: brings the balance ahead of the axle
SKID_SCREWS = [(9.0, 36.5), (0.0, 44.0)]


def polar(r, deg, at=(PIVOT_Y, PIVOT_Z)):
    a = math.radians(deg)
    return at[0] + r * math.cos(a), at[1] + r * math.sin(a)
