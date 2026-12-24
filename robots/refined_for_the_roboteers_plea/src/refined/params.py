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
CLR = 0.2                               # round a printed pocket
RUN = 0.4                               # beside what turns
SLIP = 0.05                             # a part that drops in
HOLE = 0.1                              # round a pin or an axle
FUSE = 0.1                              # one solid sunk into the next, so that they are one print
LAND = 1.2                              # flat land left where a horizontal cut meets a sloping skin
SOFT = 1.2                              # radius of an inside corner in plan
OVER = 1.0                              # a cutter reaches this far past the face that it opens
HAIR = 0.01                             # keeps two cuts from ending on one plane
FAR = 60.0                              # past the robot, for cutters

# ---- tub and top plate -------------------------------------------------------------------------------------------------
WHEEL_R = 13.3
WHEEL_W = 10.5
WHEEL_IN = 40.0
WHEEL_Y = -36.6
G = -WHEEL_R
WALL = 1.4                              # of the tub
SKIN = 1.8                              # of the plough
RIB = 1.2                               # what fences a part in
THIN = 0.9                              # the least that prints
FLOOR = 2.5                             # underside of the tub above the floor
BED = FLOOR + WALL                      # top of its floor
ROOT = BED - FUSE                       # where the ribs on it start
GRIP = 3.5                              # how high the ribs hold a motor, and the posts the servo above its middle
SW_DEEP = 1.0                           # the switch lies this far below the wall round it
DECK = 18.9                             # underside of the top plate
DECK_T = 2.0
TOP = DECK + DECK_T
BACK = -48.7                            # rear face of the tub
HW = 34.2                               # half width beside the electronics
HW_REAR = 38.5                          # half width at the wheels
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
TAB_HALF = 3.1                          # its half width, and how far it goes in past the screw
TAB_IN = 2.65
RIM_W = 2.0                             # flat on top of the plough
EDGE_Z = 1.0                            # the lip is cut square up to this height
SKID, SKIRT = 9.0, 0.8                  # only this much of the lip skids; the flanks clear the floor by SKIRT
RIM_GAP = 0.3                           # flank rims end above the plate
SEAT_Y, SEAT_DEEP = 8.0, 1.5            # recess round the plate's wide part, ahead of the tab screw
CHAMFER_Y = (7.2, 11.0)                 # the flank slopes from the plate up to its rim, ahead of the tab screw
NOTCH, NOTCH_Z = (7.0, 12.0), 17.0      # V in the plough for the gear: half widths at the bottom and at the rim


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
ADD, ADD_PINION = 1.1, 0.8              # tooth height over the pitch circle, in modules
AX_Y = -12.0                            # axle of gear and arm
AX_Z = 23.9
GEAR_W = 12.0
CD = MOD * (ZG + ZP) / 2
PIN_Z = 11.7
PIN_Y = AX_Y + math.sqrt(CD ** 2 - (AX_Z - PIN_Z) ** 2)
SLOT = GEAR_W / 2 + RUN                 # half width of the slot that the gear turns in
GEAR_BACK = AX_Y - MOD * (ZG / 2 + ADD_PINION) - 1.0
CHEEK_T = 2.8
CHEEK_IN, CHEEK_OUT = SLOT, SLOT + CHEEK_T
CHEEK_TOP = AX_Z + 5.0
CHEEK_FOOT = PIN_Y - 9.5, AX_Y - 11.0   # front and rear of the cheeks at the plate
CHEEK_ROUND = 2.5, 5.0                  # half widths of their chamfered top
NUT_AF, NUT_IN = 5.6, 1.4               # hex trap in the right cheek and its depth
AXLE_D = 3.0
ARM_T, ARM_MAX = 8.0, 85.0
THRUST_R, THRUST_GAP = 4.5, 0.08        # the arm's faces that run on the cheeks
TOOL_R, M2_CLR = 2.1, 1.2               # way of an M2 head and its driver, screw clearance
HUB_R, HUB_IN = 3.8, 1.45               # pinion hub on the servo's output, into the left cheek
PINION_SEAT = 3.0                       # its screw head lies this deep
SPLINE_R = 1.1
HUB_ROOM = 4.2                          # its hole through the left cheek
PINION_ROOM = 7.5                       # half length of the pinion's trough in the floor

# ---- weapon ------------------------------------------------------------------------------------------------------------
SAW_Y = -10.3                           # spin axis
SAW_Z = 104.0
SAW_T = 1.5
MOTOR_L = 12.0
BELL_R = 9.1
MOTOR_BASE_R, BELL_ROOM = 6.3, 0.4      # the fixed base stands on the arm, the bell spins clear of it
STUB_R = 1.6                            # hole for the shaft's rear end
ARM_SKIN = 2.0                          # left at the end of the arm's blind holes
HEAD_SEAT = 1.7                         # depth of the motor screws' heads in the arm
SAW_X = -(ARM_T / 2 + MOTOR_L + SAW_T / 2)
BASE_PCD, BELL_PCD = 9.0, 5.0
BELL_SHAFT_R, BELL_HOLE_R = 1.0, 1.1    # holes in the saw
LOCK, LOCK_R = (-0.5, 106.7), 0.75      # lock pin through the beak
LOCK_OUT, LOCK_TIP = 4.0, 0.2           # it stands out of the saw, and ends above its bore's end
LOCK_WALL = 1.6                         # arm round the pin, and the web from there to the saw's axis
LOCK_WEB = ((0, 2.4), (0, -2.4)), (-4.0, 5.0)
ARM_SOFT, SAW_SOFT, SAW_TIP_R = 1.5, 0.5, 0.4
LEAD_BAY = 2.6                          # room for the motor leads beside the arm
LEAD_X = -ARM_T / 2 - LEAD_BAY / 2
AXE_T, AXE_SWING = 2.0, 32.0
AXE_RIM = 1.9                           # steel round the axe's screws
AXE_ROOM = 1.5                          # bore below its inserts
SHRINK_T = 1.2                          # heat-shrink sleeve
LEADS = (-23.5, -15.0), (40.0, 80.0)    # y and z of the leads beside the arm

# ---- wheels ------------------------------------------------------------------------------------------------------------
TREAD_N, TREAD, TREAD_H = 30, (1.2, 1.1), 0.7       # ribs, each this wide and deep, and the tyre's step below them
TYRE_IN = 9.2                                       # tyre inside, on a disc CLR larger
EDGE = 0.9                                          # chamfer of the tyre
DISC_T, WHEEL_HUB_R = 3.0, 3.6
WINDOWS = 3
WINDOW_R, WINDOW_DEG, WINDOW_N = (5.2, 8.2), (30, 38), (3, 4)       # inner and outer arc: radius, half angle, steps
D_FIT = 0.025                                       # the D bore is this much under the shaft

# ---- screws of the top plate -------------------------------------------------------------------------------------------
INS_R = 1.6                             # bore of a heat-set insert
INS_L = 3.0
INS_ROOM = 2.0                          # bore below it
BOSS_R = 3.0
S1, S2, S3 = (34.1, -3.0), (36.0, -20.4), (33.6, -45.7)     # S2 also holds the plough's tab
S1_DEEP = INS_L + INS_ROOM + 1.3        # height of the boss that hangs outside the wall
EAR_Y = (S2[1] - 5.0, S2[1] + 6.5)      # the plate is wide here, over the plough's tabs
EAR_X = S2[0] + 4.5
EAR_CUT = 1.0, 3.0                      # its corners, rear and front
PLATE_FRONT = slope_y(RIM[2]) - RIM_W - RUN
CHEEK_ROOM, CHEEK_ROOM_Y = 3.0, 6.0     # the plate's opening is wider beside the cheeks, this far each way from the axle
VENT, VENT_DEG = (12.5, 2.6), 20        # chevron slots in the plate
VENT_X, VENT_Y, VENT_PITCH, VENTS = 23.0, 8.0, 7.0, 4

# ---- where the bought parts lie (middle of each) -----------------------------------------------------------------------
DRIVE_RIBS = -7.0, 6.0                  # the motors lie on a saddle from here to here, from their middle
DRIVE_X = HW_REAR - WALL - SLIP - DRIVE.face
SERVO_AT = (-(SLOT + RIB + 0.3) - SWING_SERVO.body.hi[0], PIN_Y - (SWING_SERVO.body.hi[1] - SERVO_OUT), PIN_Z)
SERVO_BED = PIN_Z + SWING_SERVO.body.lo[2] - SLIP
BAT_AT = (CHEEK_OUT + 2.8 + PACK.size[0] / 2, -10.8, BED + SLIP + PACK.size[2] / 2)
BAT_TOP = BAT_AT[2] + PACK.size[2] / 2
BOARD_AT = (*BAT_AT[:2], BAT_TOP + SLIP + BOARD.size[2] / 2)
WESC_AT = (-21.0, -20.5, BED + SLIP + WESC.size[2] / 2)
SW_AT = (0, IN_Y + FUSE + SW.size[1] / 2, BED + SW.size[2] / 2)
SLIDER = (3.5, 1.0)                     # half opening in the floor for the switch's slider
FORK_Y = IN_Y + 3.6                     # transport fork that the arm is strapped into
FORK_X, FORK_T, FORK_H, FORK_R = 7.9, 1.9, 6.0, 4.6     # half width, half thickness, height over the plate, radius of the U
FORK_GAP = 0.3
FLANGE_X, FLANGE_L, FLANGE_T = 9.3, 6.6, 2.5            # clamped between the plate and two shelves in the tub
SHELF_X, SHELF_T = (6.5, 9.5), 2.0
KEEPER_X = 2.0                          # post under the flange that holds the switch down
SLOT_LOW = 0.3                          # the walls beside the gear end below the plate
PRESS_T = 2.0                           # ribs under the plate that hold the parts down, and their lengths
PRESS_L = {"board": 26.0, "servo": 16.0, "saw esc": 8.0}
SHARE_BAT, SHARE_ESC = (0.55, 0.35), (0.25, 0.8)        # of the parts' sides across x and y that have a wall
UP_BAT, UP_ESC = 0.45, 0.75             # height of these walls, as a share of the part's
SERVO_PAD = 9.0                         # half width of the bed under the servo
BOARD_RIB = 0.15, 3.0                   # ribs round the receiver board: gap, half length
BOARD_RIB_Y = (-4.0,), (-9.0, 9.0)      # their places along its right and left side

# ---- for the record ----------------------------------------------------------------------------------------------------
ARM_FILL = 0.6                          # share of the arm that is plastic
AXLE_NUT_Z = 0.9                        # middle of the thin M3 nut
PINION_GRIP, MOTOR_GRIP = 12.5, 6.0     # what the pinion screw and the motor screws clamp
LIMIT_G = 150.0
PRESS = 2 * D_FIT                       # interference of a press fit on a shaft
SHRINK_GRIP = 0.3                       # of the heat-shrink on the arm
OVERLAP = {"bore": 0.3, "heads": 0.15, "shrink": 0.2, "teeth": 2.5}     # drawn overlaps, each with its reason in record.py
SAW_WEB = 0.35                          # least steel between two of the bell's holes
SAW_TEETH, CELLS = 6, 2
