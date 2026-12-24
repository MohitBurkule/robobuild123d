"""Master dimensions of Thwack Attack (hammer-saw: a spinning hooked blade on a gear-driven swinging arm).

Frame: +x = robot's right, +y = forward, +z = up, floor z = 0, y = 0 is midway between the side plate screws.

Outside sizes come from one camera solve over the three AWS photos (pose/cameras.json, landmarks in pose/solve.py). A photo has
no scale: it is set by the 4 mm M2 pan heads on the lids, which puts body plus forks at 145 mm, just inside the 150 mm rule.
Sizes marked (choice) cannot be seen.
"""

from __future__ import annotations

import math

from robot.cad.chassis import Gearmotor, Pack

# --- Bought parts, by catalogue id: swap one here and the tub, the lids and the spec follow (robot/cad/chassis) -----------
DRIVE_ID = "n10_2200rpm_6v"
ARM_MOTOR_ID = "n10_300rpm_6v"
BATTERY_ID = "lipo_2s_180_turnabot"
RX_ID = "malenki_nano"
ESC_ID = "bbb_ant_esc"
SWITCH_ID = "switch_bbb_ant_rvrn2"
DRIVE = Gearmotor.of(DRIVE_ID, roll=90)              # lies on its broad side, shaft flat to the rear
ARM_MOTOR = Gearmotor.of(ARM_MOTOR_ID, lying=False)  # stands on its narrow side
BATTERY, RX, ESC = Pack.of(BATTERY_ID, 90), Pack.of(RX_ID), Pack.of(ESC_ID, 180)

LIMIT = 150.0
# --- Fits ---------------------------------------------------------------------------------------------------------
FIT = 0.15               # snug print clearance per side
SEAT_GAP = 0.05
RUN = 0.12               # radial running clearance
SLACK = 0.4
ROOT_R = 1.05            # inside corner radius of the prints
WALL = 1.2               # (choice) 3 perimeters
FAR = 90.0

# --- Tub ----------------------------------------------------------------------------------------------------------
HALF_W = 40.6
Y_REAR, Y_FRONT = -36.0, 39.0
Z_BELLY = 2.0            # (choice)
FLOOR = 1.0              # (choice)
Z_FLOOR = Z_BELLY + FLOOR
WHEEL_R = 13.1
Z_DECK = WHEEL_R + DRIVE.height / 2 + 0.1                             # the lids clamp the drive motors
LID_T = 1.0
Z_TOP = Z_DECK + LID_T                               # photo: 18.8
IN_X, IN_REAR, IN_FRONT = HALF_W - WALL, Y_REAR + WALL, Y_FRONT - WALL
SIDES = (-1, 1)

# --- Arm channel and gear tower ----------------------------------------------------------------------------------------
PIVOT_Y, PIVOT_Z = 19.4, 23.0
ARM_X0, ARM_X1 = -3.4, 2.4                           # printed arm
CHEEK_L_X, CHEEK_R_X = (-8.0, -5.3), (5.6, 8.2)
CHANNEL_X = (CHEEK_L_X[0] + WALL, CHEEK_R_X[1] - WALL)
CHEEK_Y0 = 9.1
TOWER_ARC_Y, TOWER_ARC_Z, TOWER_ARC_R = 22.4, 26.7, 13.2
TOWER_FOOT_Y, TOWER_FOOT_Z = Y_FRONT - 0.5, 19.5
TOWER_ARC_N = 10
CHEEK_R_Y1 = 25.4                                    # ahead of this the right cheek is a thin skin
CHEEK_R_FRONT_TOP = 30.0                             # its strip ahead of the shaft slot ends here
CREST_X, CREST_Z = (CHEEK_L_X[0], CHEEK_R_X[1] + WALL), 20.6
PIT_Y1, CREST_Y1 = 38.6, 40.0                         # the pinion reaches into the front wall, which bulges round it

# --- Gears --------------------------------------------------------------------------------------------------------------
GEAR_M = 1.0
ARM_TEETH, PINION_TEETH = 26, 10
GEAR_C = GEAR_M * (ARM_TEETH + PINION_TEETH) / 2
AM_LIFT = 0.8                                        # keeps the pinion off the floor
AM_Z = Z_FLOOR + AM_LIFT + SEAT_GAP + ARM_MOTOR.height / 2
AM_Y = PIVOT_Y + math.sqrt(GEAR_C ** 2 - (PIVOT_Z - AM_Z) ** 2)
CONTACT = math.degrees(math.atan2(AM_Z - PIVOT_Z, AM_Y - PIVOT_Y))
AM_FACE_X = CHEEK_R_X[1] + 1.85
AM_X = AM_FACE_X + ARM_MOTOR.face
PINION_X1 = 5.4
PINION_HUB_R = 3.7
STOW = 90.0                                          # arm turned up from the photo pose for the size check
STRIKE = 82.0                                        # further forward from there
ARM_PITCH = 360.0 / ARM_TEETH
SECTOR = (CONTACT - 1.5 * ARM_PITCH, CONTACT + (math.ceil((STOW + STRIKE) / ARM_PITCH) + 1.5) * ARM_PITCH)      # in the photo pose
HUB_R = 9.0
HUB_BOSS = (4.2, (-5.1, 5.4))                         # radius and x of the boss that fills the slot between the cheeks
PIN_D = 3.0

# --- Drive -----------------------------------------------------------------------------------------------------------------
FRONT_Y, REAR_Y = 31.2, -28.0
MOTOR_X = IN_X - FIT - DRIVE.face
TERMINAL_L, TERMINAL_HALF_W = 3.0, 3.3
SHAFT_SLOT = 1.9
RIB_SLOTS = ((1.8, 9.4), (11.2, 18.8))               # open floor under the motor, from its tail
PULLEY_X = (HALF_W + 1.4, HALF_W + 4.8)
BELT_ID, BELT_CS, BELT_STRETCH = 45.0, 1.5, 1.08
GROOVE_R = (math.pi * BELT_ID * BELT_STRETCH - 2 * (FRONT_Y - REAR_Y)) / (2 * math.pi)
BELT_X = (PULLEY_X[0] + PULLEY_X[1]) / 2
BELT_R = GROOVE_R + BELT_CS / 2
FLANGE_R = BELT_R + 0.7
GROOVE_CLEAR = 0.04
WHEEL_X = (45.4, 54.4)
RIM_R = 10.9
RIM_T, WEB_T = 1.2, 1.4
TYRE_X0 = WHEEL_X[0] + 0.2
TREAD_H, TREAD_N, TREAD_FILL, TREAD_DRAFT = 0.7, 40, 0.27, 0.03
HUB_BOSS_R = 4.1
KEY_R, KEY_FLAT = 2.9, 2.4                          # pulley sleeve inside the wheel hub: round with two flats
D_FLAT = 1.0
SHAFT_END = MOTOR_X + DRIVE.tip + 0.2
AXLE_D = 3.0
AXLE_IN, AXLE_BOSS_R = 35.4, 3.2
AXLE_BORE_IN = 33.6                                  # runs out into the tub, so the axle can be pushed out again
AXLE_SEAT = 49.0                                     # underside of the axle head
AXLE_HEAD_R, AXLE_HEAD_T = 2.6, 1.2
HUB_SPACER = 1.0

# --- Side plates -----------------------------------------------------------------------------------------------------------
PLATE_X = (55.7, 57.2)
HUMP_R, HUMP_Z = 13.0, 10.6
PLATE_TOP, PLATE_BOTTOM, PLATE_FOOT = 19.4, 1.2, 4.0
HUMP_STEPS = 14
PLATE_EDGE_R = 0.9
POST_Y, POST_Z, POST_R, PEG_R = (-11.8, 11.8), 12.1, 2.6, 3.1
POST_X1 = 52.3

# --- Lids ---------------------------------------------------------------------------------------------------------------------
LID_IN_L, LID_IN_R = -6.8, 7.0
LID_NOTCH_L, LID_NOTCH_R = (-9.2, 7.6), (17.5, 6.0)  # x limit and the y from which it applies
LID_REAR, LID_FRONT = Y_REAR, Y_FRONT - 0.1
LID_CORNER_R = 1.05
SHELF_X, SHELF_Y, SHELF_Z = (8.4, 19.1), (4.6, 25.0), (15.2, 16.2)      # sunk floor of the lid beside the tower
LEAD_HOLE = (12.4, 21.0, 2.0)                        # x, y, radius: weapon leads come out here
FIN_T, FIN_Y, FIN_H, FIN_ROUND = 1.6, (6.0, 31.0), 8.0, 5.0
BATTERY_X0 = -33.8                                   # left side of the pack's pocket, in line with the front screw block
LID_SCREWS_L = ((-36.5, 34.6), (-36.5, 0.6), (-36.4, -18.4), (-10.0, -32.4))
LID_SCREWS_R = ((37.0, 34.9), (36.5, 0.6), (36.4, -18.4), (10.2, -32.4))
RIB_T, RIB_X, RIB_DROP_GAP = 1.6, (19.0, 30.0), 0.05
SCREW_WALL = 2.15                                    # print left round a lid screw, from its axis
SCREW_BLOCKS_L = tuple(((-IN_X, x + SCREW_WALL), (y - SCREW_WALL, min(y + SCREW_WALL + SLACK, IN_FRONT))) for x, y in LID_SCREWS_L[1:3]) + (
    ((-IN_X, BATTERY_X0), (FRONT_Y - AXLE_BOSS_R, IN_FRONT)), ((CHEEK_L_X[0], -12.4), (IN_REAR, -29.8)))
SCREW_BLOCKS_R = tuple(((x - SCREW_WALL, IN_X), (y - SCREW_WALL, min(y + SCREW_WALL + SLACK, IN_FRONT))) for x, y in LID_SCREWS_R[1:3]) + (
    ((LID_SCREWS_R[0][0] - SCREW_WALL, IN_X), (FRONT_Y - AXLE_BOSS_R, IN_FRONT)), ((CHEEK_R_X[1], 12.6), (IN_REAR, -29.8)))

# --- Electronics ----------------------------------------------------------------------------------------------------------------
BATTERY_FIT = 0.34                                   # room for the rounded pocket corners
BATTERY_AT = [BATTERY_X0 + BATTERY_FIT + BATTERY.size[0] / 2, IN_FRONT - BATTERY_FIT - BATTERY.size[1] / 2,
              Z_DECK - SEAT_GAP - BATTERY.size[2] / 2]
BATTERY_WINDOW = ((-31.5, -19.0), (Z_FLOOR, 9.2))    # x, z of the lead window under the pack
BATTERY_RAILS = (6.0, 30.0)
RX_AT = [22.0, 13.6, Z_FLOOR + RX.size[2] / 2 + SEAT_GAP]
ESC_AT = [21.5, -9.0, Z_FLOOR + ESC.size[2] / 2 + SEAT_GAP]
TIE_HALF, TIE_T, TIE_OUT = 1.5, 1.6, 0.6             # cable tie: half width, slot, how far beside the board
SWITCH_AT = [-26.0, -10.5, Z_DECK - 1.45 - 2.25]
SWITCH_PITCH, SWITCH_EAR_Z, SWITCH_EAR_T = 7.5, 2.25, 0.5
SWITCH_POST = (1.9, 2.4, 2.7)                        # toward the body, away from it, half depth
SWITCH_HOLE = (-3.9, 3.6, 2.2)                       # lever window in the lid: x from, x to, half y
WINDOW_Y, WINDOW_Z = (-9.0, -2.0), (Z_FLOOR + 1.0, 9.4)
AWG_POWER, AWG_MOTOR, AWG_SIGNAL = 22, 26, 28
LEAD_SLACK, SWING_SLACK = 8, 40

# --- Wedge plate ----------------------------------------------------------------------------------------------------------------
WP_TOP = (49.4, 18.9)
WP_BOTTOM = (57.0, 4.1)
WP_LEN = math.dist(WP_TOP, WP_BOTTOM)
WP_DY, WP_DZ = (WP_BOTTOM[0] - WP_TOP[0]) / WP_LEN, (WP_BOTTOM[1] - WP_TOP[1]) / WP_LEN
WP_T = 1.0
WP_FLAT = 45.0
WP_BEND, WP_BEND_R = 25.0, 1.5
WING = ((-1.0, 0.0), (3.6, 0.5), (8.0, 6.0), (9.4, 12.2), (3.0, WP_LEN), (-1.0, WP_LEN))      # (out, down) from the crease
WING_REACH = 12.0
WP_NOTCHES = ((-32.2, 2.2, 1.8), (0.0, 1.8, 1.6), (32.2, 2.2, 1.8))      # x, half width, height
WP_SCREWS = ((21.3, 2.9), (23.1, 10.9))              # x, down from the top edge
BLOCK_X = (18.6, 31.2)
BLOCK_TOP = 16.6
BLOCK_POCKET = ((19.8, 29.6), (40.2, 44.2), (0.0, 14.6))          # open below

# --- Forks ----------------------------------------------------------------------------------------------------------------------------
FORK_T = 2.0                                         # titanium (choice: steel would put it over 150 g)
FORK_X = (BLOCK_X[1], BLOCK_X[1] + FORK_T)
FORK_Z0, FORK_Z1 = 0.8, 3.2
FORK_TIP_Y, BARB_Y, BARB_Z = 102.9, 88.8, 5.2
FORK_HEEL_Y = 43.3
FORK_TAIL = ((FORK_HEEL_Y, FORK_Z0), (FORK_HEEL_Y, 14.7), (49.4, 14.7), (53.4, 6.6), (54.4, FORK_Z1))
FORK_NOSE = 0.8                                      # blunt height of the tip
FORK_SCREWS = ((46.2, 3.9), (46.2, 12.0), (49.5, 8.2))
FORK_R = 0.6

# --- Arm, photo pose --------------------------------------------------------------------------------------------------------------------
HEAD_Y, HEAD_Z = -72.8, 32.2
HP_T = 1.0
HP_X = (ARM_X1, ARM_X1 + HP_T)
HP_HEAD_R = 12.4
ARM_OUTLINE = ((11.0, 28.0), (-11.0, 22.0), (-38.0, 21.4), (-52.0, 17.6), (-60.0, 15.4), (-84.0, 11.4), (-86.6, 4.6),
               (-40.0, 8.4), (-12.0, 13.0), (11.0, 17.0))
HP_OUTLINE = ((-106.0, 2.4), (-97.0, 1.2), (-52.0, 6.4), (-39.4, 8.2), (-38.0, 12.4), (-40.4, 16.0), (-57.0, 17.4),
              (-61.4, 25.0), (-61.4, 34.0), (-84.2, 34.0), (-82.4, 25.0), (-81.6, 16.0), (-83.6, 10.6), (-96.0, 7.2))
ARM_EDGE_R = 1.2
HP_SCREWS = ((-42.4, 12.4), (-62.0, 9.6), (-82.6, 7.8))
HP_SCREW_D = 2.0
ARM_RIM, ARM_WEB = 1.5, 1.0                          # the beam is a one-sided channel: rim and web
ARM_BOSS_R = 3.2
ARM_BAY_Y1, ARM_RIB_Y, ARM_RIB_T = 3.0, -18.0, 1.6    # pockets stop here before the hub; one cross rib
LOCK_DEG, LOCK_AXIS_R = 310.0, 10.95                 # through the hammer plate, past the motor, into a blade window
LOCK_AT = (HEAD_Y + LOCK_AXIS_R * math.cos(math.radians(LOCK_DEG)), HEAD_Z + LOCK_AXIS_R * math.sin(math.radians(LOCK_DEG)))
LOCK_R, LOCK_HEAD_R, LOCK_HEAD_T = 1.5, 3.0, 2.0
LOCK_DEPTH = 0.8                                     # how far the pin enters the blade, clear of the cap's pegs

# --- Weapon motor (BrotherHobby TC1404), blade, cap ---------------------------------------------------------------------------------------
MOTOR_HALF = 6.0
WM_X = ARM_X1 - MOTOR_HALF
BLADE_T = 2.0
BLADE_X1 = WM_X - MOTOR_HALF - 0.03
BLADE_X0 = BLADE_X1 - BLADE_T
CAP_T = 1.9
PHASE_PORT = [-5.0, -12.2, 0.0]                      # motor frame: its own leads run flat on the plate until past the bell's rim
LEAD_LIFT = 1.2                                      # lead centre off the face it is taped to
LEAD_EYE_R = 1.6                                     # hole in the hammer plate the leads pass through, beside the bell
# weapon lead up the arm: x lane, y from the motor's lead end, z (stowed pose); it passes the lock pin's head on the spike side
ARM_LEAD = (("hole", 4.6, Z_TOP + 1.0), ("cheek", 4.6, 42.0), ("side", 2.6, 52.0), ("side", 0.6, 80.0), ("side", -1.6, 92.0),
            ("side", -1.6, 111.0), ("side", 0.0, PIVOT_Z + PIVOT_Y - HEAD_Y))
CAP_SLOT_R, BELL_PHASE = 1.25, 45.0
STATOR_BC_R, BELL_BC_R = 4.5, 2.5
MOTOR_SHAFT_R = 1.6
EAR_R, EAR_BOSS_R, EAR_N, EAR_PHASE = 12.1, 2.6, 4, -5.0
PEG = (1.3, 0.1, 0.8)                                # cap pegs in the blade: radius, radial fit, length
CAP_R = 9.0
BLADE_REACH = 30.4
# outline about the spin axis (y, z), arm in the photo pose, traced from AWS76; the hidden parts (behind the cap) and the
# windows were fitted so the mass centre lies on the axis
BLADE_OUTLINE = ((14.63, 26.65), (9.78, 28.2), (3.0, 22.4), (-9.6, 7.4), (-14.0, 3.0), (-16.73, -4.0), (-14.53, -14.93), (-6.0, -18.93),
                 (0.4, -18.6), (8.0, -18.4), (10.91, -14.4), (13.51, -6.0), (13.71, 2.6), (11.71, 9.0), (8.11, 15.4), (10.8, 20.4), (11.6, 24.0))
BLADE_EDGE_R = 0.8
BLADE_WINDOWS = ((40.0, 12.55, 19.0), (310.0, 12.61, 23.0), (220.0, 9.56, 23.0), (130.0, 10.26, 27.0))      # direction, outer radius, half angle
WINDOW_R0, WINDOW_N = 5.6, 6
WINDOW_EDGE_R = 0.6

BLUE, PURPLE, ORANGE, RED, BLACK = "#1f5fd0", "#3a22b0", "#ff9a5a", "#f4522a", "#1c1d21"
GREY, STEEL, TYRE = "#8d9196", "#9aa09c", "#9a9cc4"


def stow(y, z):
    """Photo pose (y, z) to the stowed pose the spec is written in: a quarter turn about the pivot, head up."""
    a = -math.radians(STOW)
    dy, dz = y - PIVOT_Y, z - PIVOT_Z
    return PIVOT_Y + dy * math.cos(a) - dz * math.sin(a), PIVOT_Z + dy * math.sin(a) + dz * math.cos(a)


def on_plate(down, back=0.0):
    """(y, z) of a point `down` the wedge plate from its top edge, `back` mm behind its front face."""
    return WP_TOP[0] + WP_DY * down + WP_DZ * back, WP_TOP[1] + WP_DZ * down - WP_DY * back


HEAD_S = stow(HEAD_Y, HEAD_Z)


def arm_lead():
    """Weapon lead from the lid hole up the arm: clear of the cheek, along the hammer plate, then through its eye to the motor."""
    y0 = HEAD_S[0] + PHASE_PORT[1]
    x = {"hole": LEAD_HOLE[0], "cheek": CHEEK_R_X[1] + 2 * LEAD_LIFT, "side": HP_X[1] + LEAD_LIFT}
    return [[x[lane], y0 + dy, z] for lane, dy, z in ARM_LEAD]
