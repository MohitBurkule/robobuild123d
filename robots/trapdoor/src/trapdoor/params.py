"""Trapdoor masters and relations (mm, deg). X robot right, Y forward with Y = 0 at the wheel axle, Z up, arena floor Z = 0.

Change the masters in the first block; everything below follows from them, from catalogue sizes (CAT) or from a fit rule.
"""
import math

from robot.cad.parts_lib import catalog_size as size
from robot.catalog import find

# ------------------------------------------------------------------------------------------------ masters
MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID, INSERT_ID = "bbb_malenki_nano", "switch_bbb_ant_rvrn2", "heatset_m2"
WHEEL_D, WHEEL_W = 32.0, 8.0             # taller than the body, so it also drives upside down
PLATE_T = 1.5                            # grade 5 titanium sheet
PLATE_SLOPE = 35.0                       # front plate against the floor
LIFT_DEG = 40.0                          # travel of the lifter
HINGE_Y = -15.0                          # behind the wheel's top arc, so the pin slides out sideways over the lid
REAR_Y = -40.0
HORN_R = 13.0                            # servo shaft to drive pin
HORN_REST = -5.0                         # angle of the horn when the plate is down
TOE_H = 3.2                              # height of the tub's toe under the plate
WALL, FLOOR_T, LID_T, RIB = 1.5, 1.2, 1.3, 1.2

# ------------------------------------------------------------------------------------------------ fits
FIT, SNUG, RUN = 0.15, 0.35, 1.1          # printed part next to a fixed part, next to a square bought part, next to a moving part
RUN_FIT, TOUCH, HALF = 0.12, 0.05, 0.5   # pin in its barrel (radius); two faces that lie on each other
EPS, OVER, FAR = 0.5, 1.0, 200.0         # root of a feature, overrun of a cutter, beyond the robot
BLEND_MIN = 1.02                                        # for corners too tight for the next
BLEND = 1.1                              # radius of the inside corners

# ------------------------------------------------------------------------------------------------ belly: clear of the floor, the robot leans on the plate's lip
BELLY = 1.7
DECK = BELLY + FLOOR_T

# ------------------------------------------------------------------------------------------------ servo and centre bay
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)
SERVO_CASE, SERVO_EAR, SERVO_EAR_T = 23.0, 6.9, 2.5     # CAT: case length, ear plane over the middle, ear thickness
SERVO_OUT = (SERVO_CASE - SERVO_W) / 2                  # CAT: output shaft from the middle of the case
BAY_HW = 14.2                                           # half width of the centre bay
SERVO_X = -BAY_HW + 0.25 + SERVO_H / 2
SERVO_OUT_Y = 2.0
SERVO_Y = SERVO_OUT_Y - SERVO_OUT
SERVO_LIFT = 0.8                                        # keeps the ears off the rounded floor of their socket
SERVO_Z = DECK + SERVO_LIFT + SERVO_W / 2
SERVO_TOP = SERVO_Z + SERVO_W / 2
SERVO_FRONT, SERVO_BACK = SERVO_Y + SERVO_L / 2, SERVO_Y - SERVO_L / 2
EAR_X = SERVO_X + SERVO_EAR
SLIDE = 5.0                                             # the servo moves this far back before it lifts out
HORN_T = 1.5
HORN_X0 = SERVO_X + SERVO_H / 2 + 0.25
HORN_X1 = HORN_X0 + HORN_T
HORN_HUB_R, HORN_END_R, DRIVE_PIN_R = 3.4, 2.4, 1.0
LEG_X0 = HORN_X1 + 0.5                                  # slotted leg of the arm, beside the horn
LEG_X1 = BAY_HW - 0.8

# ------------------------------------------------------------------------------------------------ drive
SHAFT = find(MOTOR_ID).shaft
MOTOR_FACE = SHAFT["at"][0]
MOTOR_BACK = -find(MOTOR_ID).ports["terminals"][0]
STAND_REAR, STAND_FRONT, STAND_T, STAND_LIP = 5.0, 5.0, 1.6, 2.0        # stands under the motor: behind its middle, behind its face; thickness; past the axle
STOP_Y = (-4.6, -1.6)                                   # stop behind the can, beside the leads
MOTOR_LEN, MOTOR_W, MOTOR_H = size(MOTOR_ID)
AXLE_Z = WHEEL_D / 2
LEAD_ROOM = 2.5                                         # for the two motor leads behind the can
MOTOR_X = BAY_HW + WALL + LEAD_ROOM + MOTOR_BACK
WELL_X0 = MOTOR_X + MOTOR_FACE + 0.1                    # wall between motor and wheel
WELL_X1 = WELL_X0 + WALL
WHEEL_X0 = WELL_X1 + RUN
WHEEL_X = WHEEL_X0 + WHEEL_W / 2
GUARD_X0 = WHEEL_X0 + WHEEL_W + RUN
BODY_HW = GUARD_X0 + WALL
WELL_R = WHEEL_D / 2 + 1.2
SHAFT_SLOT = 4.8
TYRE_T, RIB_N, RIB_H = 2.4, 26, 0.7
HUB_R = WHEEL_D / 2 - TYRE_T
HUB_RIM, HUB_BOSS_R, HUB_WEB, HUB_WINDOWS, HUB_SPOKE, HUB_BLEND = 1.4, 3.4, 2.0, 5, 1.2, 0.8
FLAT_Z = 1.0                                            # CAT: D flat over the shaft axis
BORE_FIT = -0.02

# ------------------------------------------------------------------------------------------------ heights
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
LID_Z0 = MOTOR_TOP + FIT
LID_Z1 = LID_Z0 + LID_T
PIN_R = 1.0                                             # 2 mm steel hinge pin
HINGE_Z = LID_Z1 + PIN_R + 0.1
KNUCKLE_R = 2.9
PLATE_Z = HINGE_Z + KNUCKLE_R + 0.3                     # underside of the flat part of the plate

# ------------------------------------------------------------------------------------------------ plan
CHAMFER = (12.0, 11.0)                                  # rear corners (x, y)
REAR_IN = REAR_Y + WALL
LID_FRONT = 15.0
BAY_FRONT = 24.0                                        # centre bay reaches further, for the arm's leg
BAY_REAR = HINGE_Y - KNUCKLE_R                    # the bay walls end behind the hinge towers
LID_BACK = SERVO_BACK - 0.7                             # rear edge of the lid's opening
TOWER_FOOT = HINGE_Y - LID_BACK - FIT                   # reach of a tower along its wall

# ------------------------------------------------------------------------------------------------ plate: flat over the lid, bent, then down to the floor
CORNER_INSET = math.tan(math.radians(22.5))              # an inset 45 degree corner moves this much along both walls
TAN = math.tan(math.radians(PLATE_SLOPE))
BEND_Y, BEND_R = LID_FRONT + 1.0, 4.0
LIP_Z = 0.4
LIP_Y = BEND_Y + (PLATE_Z - LIP_Z) / TAN
WIDE_Y = LID_FRONT + 3.5                                # the full width starts past the bend
BEAM_HW, NECK_HW = 14.0, 24.0                           # between the towers; ahead of them
NECK_Y = HINGE_Y + KNUCKLE_R + 3.0
PLATE_REAR = HINGE_Y - 4.0
PLATE_HW = BODY_HW - 0.5
PLATE_CORNER, PLATE_RELIEF = 3.0, 2.0
PLATE_GAP = 0.5                                         # to the ribs of the nose below
NOSE_Y = BEND_Y + (PLATE_Z - PLATE_GAP - BELLY - TOE_H) / TAN
TOE_L = 3.0                                             # solid toe
JOIN = 1.4                                              # flat and slope of the plate are cut to outline up to here past the bend


def plate_under(y):
    """Underside of the sloped front."""
    return PLATE_Z - (y - BEND_Y) * TAN


# ------------------------------------------------------------------------------------------------ lifting gear, in the plane x = 0 round the hinge


def polar(r, deg):
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def drive_pin(deg):
    """Drive pin (y, z) with the horn at `deg`."""
    y, z = polar(HORN_R, deg)
    return SERVO_OUT_Y + y, SERVO_Z + z


SLOT_Z = drive_pin(HORN_REST)[1]                        # the slot is level when the plate is down
SLOT_DROP = HINGE_Z - SLOT_Z


def arm_angle(deg):
    y, z = drive_pin(deg)
    y, z = y - HINGE_Y, z - HINGE_Z
    return math.degrees(math.atan2(z, y) + math.asin(SLOT_DROP / math.hypot(y, z)))


def slot_place(deg):
    """How far along the slot (from the hinge) the pin sits."""
    y, z = drive_pin(deg)
    return math.sqrt((y - HINGE_Y) ** 2 + (z - HINGE_Z) ** 2 - SLOT_DROP ** 2)


def horn_for(lift):
    lo, hi = HORN_REST, 90.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if arm_angle(mid) < lift else (lo, mid)
    return lo


HORN_TOP = horn_for(LIFT_DEG)
HORN_TRAVEL = HORN_TOP - HORN_REST
SLOT_R = DRIVE_PIN_R + 0.2
SLOT_Y = (HINGE_Y + slot_place(HORN_TOP) - 0.5, HINGE_Y + slot_place(HORN_REST) + 0.3)
LEG_WALL = 1.8
RATIO = HORN_TRAVEL / LIFT_DEG

# ------------------------------------------------------------------------------------------------ boxes for the electronics
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
PAD = 1.3                                               # foam under pack and board
BAT_X, BAT_Y = 28.5, REAR_IN + SNUG + BAT_W / 2
BAT_Z = DECK + PAD + BAT_H / 2
ESC_L, ESC_W, ESC_H = size(ESC_ID)
ESC_X, ESC_Y = -28.5, REAR_IN + SNUG + ESC_W / 2
ESC_Z = DECK + PAD + ESC_H / 2
SW_FLANGE_Z, SW_FLANGE_T, SW_HOLE = 1.75, 0.5, 7.5      # CAT
TRAY_RUN, FOOT_W = 6.0, 1.6                             # length of the stops round pack and board; bars under them
FINGER_HW, FINGER_T, FINGER_LAP = 5.0, 1.8, 3.0         # the lid's finger behind the servo and its lap over the rear ear
REST = (-6.0, 3.0)                                      # rest under the servo (x from its middle)
HOLD_HW = 9.0                                           # ribs of the lid over the pack
WINDOW = 0.35                                           # round the switch body
SW_BODY = (10.6, 5.8)                                   # CAT
SWITCH_X, SWITCH_Y = -1.0, REAR_Y + 10.0
TAP_R = 0.8                                             # M2 cut straight into nylon
SWITCH_Z = LID_Z1 - SW_FLANGE_Z

# ------------------------------------------------------------------------------------------------ screws: M2 into heat-set inserts
M2_CLEAR, M2_HEAD_R, M2_HEAD_H = 2.4, 1.75, 1.3
INSERT_R, INSERT_L, BOSS_R = 1.45, 3.0, 3.2
LID_SCREWS = ((48.4, -22.2), (30.0, 11.6))              # right side; the left is the mirror image
LID_SCREW_L, ARM_SCREW_L, SWITCH_SCREW_L = 5.0, 5.0, 6.0
LID_BORE = LID_SCREW_L - LID_T + 0.5
ARM_SCREWS = ((5.5, HINGE_Y + KNUCKLE_R + 2.0), (5.5, 10.0))      # inboard of the horn, which passes beside them
FLANGE, LEG_TOE, LEG_HEEL, WEB = 1.8, 1.0, 5.0, 2.5     # flange between the bosses; leg: front corner, open end of the slot, web over the slot
WIND_GAP = 3.0                                          # window of the leg, ahead of the barrel
FLANGE_T = 3.6                                          # printed block under the plate

# ------------------------------------------------------------------------------------------------ looks
BODY, DARK, TITAN, STEEL, TYRE = "#22262b", "#3a4048", "#b9bfc6", "#9a9da1", "#e2622b"
