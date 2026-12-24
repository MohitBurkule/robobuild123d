"""Master numbers of Refined for the Roboteers Pleasure, and what follows from them.

Lengths were solved from the reference photos (../camera_solve.py: about 20 matching points a photo, perspective camera).
Frame while drawing: x = robot's right, y = forward, z = height above the floor; G moves it to the spec's, whose z = 0 is the wheel axle."""
import math

from robot.cad.chassis import Gearmotor, Pack, Servo

# ---- bought parts ------------------------------------------------------------------------------------------------------
MOTOR = "bbb_n10_600rpm"
BATTERY = "lipo_2s_350"
RECEIVER = "bbb_malenki_nano"
SAW_ESC = "bbb_ant_esc"
SWITCH = "switch_slide_12x4"
SERVO = "servo_cs07"
DRIVE = Gearmotor.of(MOTOR)
PACK, BOARD, WESC, SW = Pack.of(BATTERY, 270), Pack.of(RECEIVER, 90), Pack.of(SAW_ESC), Pack.of(SWITCH)
SWING_SERVO = Servo.of(SERVO, (90, 0, 90))      # on its side, output towards the gear, ear to ear along y
SERVO_OUT = 5.9                                 # output shaft from the end of the servo's body

# ---- fits --------------------------------------------------------------------------------------------------------------
# printed pocket, running clearance, a part that drops in
CLR = 0.2
RUN = 0.4
SLIP = 0.05
FUSE = 0.1                              # one solid sunk into the next, so that they are one print
LAND = 1.2                              # flat land left where a horizontal cut meets a sloping skin
SOFT = 1.2                              # radius of an inside corner in plan
FAR = 60.0                              # past the robot, for cutters

# ---- tub and top plate -------------------------------------------------------------------------------------------------
WHEEL_R = 13.3
WHEEL_W = 10.5
WHEEL_IN = 40.0
WHEEL_Y = -36.6
G = -WHEEL_R
# tub wall, plough skin
WALL = 1.4
SKIN = 1.8
# what fences a part in, and the least that prints
RIB = 1.2
THIN = 0.9
FLOOR = 2.5                             # underside of the tub above the floor
BED = FLOOR + WALL                      # top of its floor
ROOT = BED - FUSE                       # where the ribs on it start
GRIP = 3.5                              # how high the ribs hold a motor, and the posts the servo above its middle
SW_DEEP = 1.0                           # the switch lies this far below the wall round it
# underside and thickness of the top plate
DECK = 18.9
DECK_T = 2.0
TOP = DECK + DECK_T
# tub rear face, half widths beside the electronics and at the wheels
BACK = -48.7
HW = 34.2
HW_REAR = 38.5
STEP_Y = -26.0                          # where the tub widens to HW_REAR
TUB_NOSE = 21.6                         # the tub stops here even where the plough cavity is deeper
IN_Y = BACK + WALL                      # inside of the rear wall
FLOOR_R = 1.0                           # between floor and walls

# ---- plough: truncated pyramid (half width, y, z) ----------------------------------------------------------------------
LIP, HIP, RIM = (33.6, 45.5, 0.15), (45.2, 25.2, 10.4), (36.3, 14.8, 25.7)
PL_BACK, PL_BOT = -22.6, LIP[2]
NOSE_GAP, RIB_T, RIB_X = 0.2, 2.4, (-28.0, -15.0, 15.0, 28.0)   # plough ribs that lean on the tub nose
TOE = 14.0                              # the plough is solid this far back from the lip edge
BEHIND = SKIN + RUN                     # from the plough's face to the tub's nose
TAB_T = 2.0                             # plough tab between top plate and tub post


def slope_y(z, inset=0.0):
    """y of the plough's front face at height z, moved inward (normal to the face) by `inset`."""
    run = (LIP[1] - RIM[1]) / (RIM[2] - LIP[2])
    return RIM[1] + (RIM[2] - z) * run - inset * math.hypot(1, run)


def flank_x(z, inset=0.0):
    """Half width of the plough's sloping flank at height z >= the hip."""
    run = (HIP[0] - RIM[0]) / (RIM[2] - HIP[2])
    return min(HIP[0] - inset, RIM[0] + (RIM[2] - z) * run - inset * math.hypot(1, run))


# ---- gear train --------------------------------------------------------------------------------------------------------
MOD, PA, ZG, ZP, SHIFT, BACKLASH = 1.9, 25.0, 18, 7, 0.3, 0.25
AX_Y = -12.0
AX_Z = 23.9
GEAR_W = 12.0
CD = MOD * (ZG + ZP) / 2
PIN_Z = 11.7
PIN_Y = AX_Y + math.sqrt(CD ** 2 - (AX_Z - PIN_Z) ** 2)
SLOT = GEAR_W / 2 + RUN                 # half width of the slot that the gear turns in
GEAR_BACK = AX_Y - MOD * (ZG / 2 + 0.8) - 1.0
CHEEK_T = 2.8
CHEEK_IN, CHEEK_OUT = SLOT, SLOT + CHEEK_T
CHEEK_TOP = AX_Z + 5.0
NUT_AF, NUT_IN = 5.6, 1.4               # hex trap in the right cheek and its depth
AXLE_D = 3.0
ARM_T, ARM_MAX = 8.0, 85.0
TOOL_R, M2_CLR = 2.1, 1.2               # way of an M2 head and its driver, screw clearance

# ---- weapon ------------------------------------------------------------------------------------------------------------
SAW_Y = -10.3
SAW_Z = 104.0
SAW_T = 1.5
MOTOR_L = 12.0
BELL_R = 9.1
SAW_X = -(ARM_T / 2 + MOTOR_L + SAW_T / 2)
BASE_PCD, BELL_PCD = 9.0, 5.0
LOCK, LOCK_R = (-0.5, 106.7), 0.75
LEAD_BAY = 2.6                          # room for the motor leads beside the arm
LEAD_X = -ARM_T / 2 - LEAD_BAY / 2
AXE_T, AXE_SWING = 2.0, 32.0

# ---- screws of the top plate -------------------------------------------------------------------------------------------
# heat-set insert and the bore below it
INS_R = 1.6
INS_L = 3.0
INS_ROOM = 2.0
BOSS_R = 3.0
S1, S2, S3 = (34.1, -3.0), (36.0, -20.4), (33.6, -45.7)     # S2 also holds the plough's tab
S1_DEEP = INS_L + INS_ROOM + 1.3        # height of the boss that hangs outside the wall
EAR_Y = (S2[1] - 5.0, S2[1] + 6.5)      # the plate is wide here, over the plough's tabs
PLATE_FRONT = slope_y(RIM[2]) - 2.0 - RUN

# ---- where the bought parts lie (middle of each) -----------------------------------------------------------------------
DRIVE_X = HW_REAR - WALL - SLIP - DRIVE.face
SERVO_AT = (-(SLOT + RIB + 0.3) - SWING_SERVO.body.hi[0], PIN_Y - (SWING_SERVO.body.hi[1] - SERVO_OUT), PIN_Z)
SERVO_BED = PIN_Z + SWING_SERVO.body.lo[2] - SLIP
BAT_AT = (CHEEK_OUT + 2.8 + PACK.size[0] / 2, -10.8, BED + SLIP + PACK.size[2] / 2)
BAT_TOP = BAT_AT[2] + PACK.size[2] / 2
BOARD_AT = (*BAT_AT[:2], BAT_TOP + SLIP + BOARD.size[2] / 2)
WESC_AT = (-21.0, -20.5, BED + SLIP + WESC.size[2] / 2)
SW_AT = (0, IN_Y + FUSE + SW.size[1] / 2, BED + SW.size[2] / 2)
FORK_Y = IN_Y + 3.6
