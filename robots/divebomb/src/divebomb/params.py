"""Master dimensions of DiveBomb.

Frame: +x = robot's right, +y = forward, +z = up, floor z = 0, y = 0 is the middle of the top plate.

Outside sizes come from a perspective camera solve of reference/divebomb.aws67.webp, scaled by the weapon motor (its can
is printed "1404 3700KV", an 18.2 mm bell). Sizes marked (choice) cannot be seen in the photo.
Swap MOTOR, BATTERY, RECEIVER or WEAPON_ESC by catalogue id: tub and spec follow (robot/cad/chassis).
"""

from __future__ import annotations

import math

from robot.cad.chassis import Gearmotor, Pack

# --- Bought parts, by catalogue id ------------------------------------------------------------------------------------
MOTOR = "n10_2200rpm_6v"
BATTERY = "tattu_2s_300_75c_hv"
RECEIVER = "malenki_nano"
WEAPON_ESC = "bbb_ant_esc"
SERVO = "servo_cs07"
SERVO_ROT = (90, 0, -90)
MOT, PACK, BOARD, WESC = Gearmotor.of(MOTOR, upright=True), Pack.of(BATTERY), Pack.of(RECEIVER), Pack.of(WEAPON_ESC)

# --- Shared fits ----------------------------------------------------------------------------------------------------
RUN = 0.12               # radial running clearance of a bore on its axle
SEAT_GAP = 0.05          # a seat stops this far short of the part it carries
SLACK = 0.4              # loose clearance round things that only pass through
ROOT_R = 1.05                             # blend where forks, cheeks and bosses meet the walls
GEAR_RUN = 0.8           # gear teeth to a fixed wall, along the axle

# --- Chassis tub -----------------------------------------------------------------------------------------------------
LIMIT = 150.0            # antweight rules: grams, and mm square
HALF_W = 43.5            # plate / tub half width
Y_REAR = -29.6
Y_FRONT = 28.9
WALL = 1.6               # (choice) 4 perimeters
FLOOR = 1.4              # (choice)
Z_BELLY = 2.8            # ground clearance (photo)
Z_TOE = 1.2              # forks and cheeks reach lower than the belly (photo)
Z_FLOOR = Z_BELLY + FLOOR
IN_X = HALF_W - WALL
IN_REAR, IN_FRONT = Y_REAR + WALL, Y_FRONT - WALL

# --- Drive: one N10 per side, an idler gear carries it to the other wheel --------------------------------------------
# The photo shows a bare shaft in the open left front wheel and a closed left rear wheel. The left motor therefore sits in
# front (which frees the rear for the battery) and the right one at the rear, under the switch.
WHEEL_R = 12.5
WHEEL_W = 6.7
WHEEL_X1 = 56.8          # outer face
WHEEL_X0 = WHEEL_X1 - WHEEL_W
GEAR_M = 1.0
DRIVE_Z = 18             # teeth: wheel gears and idler are equal, so wheelbase = 2 x pitch diameter = 36 (photo: 35.8)
REAR_Y = -22.0
IDLER_Y = REAR_Y + GEAR_M * DRIVE_Z
FRONT_Y = IDLER_Y + GEAR_M * DRIVE_Z
MOTOR_Y = {-1: FRONT_Y, 1: REAR_Y}
GEAR_X0 = HALF_W + 1.4   # running gap to the side wall
GEAR_W = 4.0
GEAR_X1 = GEAR_X0 + GEAR_W
RIM_R = 9.4              # tyre seat on the hub
TREAD_H = 1.1
TREAD_N = 30
AXLE_D = 3.0
AXLE_BOSS_R = 3.2
AXLE_IN = 37.0           # inner end of the axle bosses
LIVE_AXLE_IN = 40.6      # left rear: short boss, the axle turns in it and is headed on the inside
MOTOR_NOSE, MOTOR_TAIL = MOT.face, -MOT.tail        # from the motor's origin
MOTOR_HALF_Y, MOTOR_HALF_Z = MOT.width / 2, MOT.height / 2
MOTOR_X = IN_X - 0.15 - MOTOR_NOSE
FIT = 0.15               # snug print clearance per side

# --- Top plate ------------------------------------------------------------------------------------------------------
Z_DECK = WHEEL_R + MOTOR_HALF_Z + FIT     # tub rim: the plate clamps the gearmotors
PLATE_T = 0.8
Z_TOP = Z_DECK + PLATE_T                  # photo: 19.3
PLATE_SCREWS = [(-41.2, -13.4), (-38.6, 24.3), (39.5, -12.8), (38.6, 24.0)]
CLIP_X, CLIP_Y, CLIP_Z = (HALF_W, 44.7), (24.9, 28.9), 21.2      # raised corner blocks that locate the lid (photo)
REAR_CLIP_Y = (Y_REAR, Y_REAR + 3.0)

# --- Arm pivot, swing and gear pair ---------------------------------------------------------------------------------
PIVOT_Y, PIVOT_Z = 32.5, 26.0
PIN_X0, PIN_X1 = -30.0, 7.0
STATOR_GRIP = 5.6                         # arm slab: M2x8 through it leaves 2.4 mm in the motor base
ARM_X1 = -11.8
ARM_X0 = ARM_X1 - STATOR_GRIP
ARM_GEAR_X0, ARM_GEAR_X1 = -10.9, -7.0    # gear sector beside it
SERVO_Z_AXIS = Z_DECK - FIT - 6.0         # servo lies on its 12 mm side, clamped by the plate
SERVO_TEETH, ARM_TEETH = 17, 25
GEAR_C = GEAR_M * (SERVO_TEETH + ARM_TEETH) / 2
SERVO_Y_AXIS = PIVOT_Y - math.sqrt(GEAR_C ** 2 - (PIVOT_Z - SERVO_Z_AXIS) ** 2)
SERVO_SHAFT_OFF = 5.5                     # CS07 output shaft, off its body centre
SERVO_Y = SERVO_Y_AXIS - SERVO_SHAFT_OFF
SERVO_HALF_L, SERVO_HALF_T, SERVO_HALF_H = 11.5, 6.0, 11.35
SERVO_EAR = 16.0
SERVO_EAR_Z0, SERVO_EAR_Z1 = 5.65, 8.15   # ear slab along the shaft axis
SERVO_FACE_X = -6.0                       # output face
SERVO_X = SERVO_FACE_X + SERVO_HALF_H
SWING = 112.0                             # degrees forward from the parked pose
HUB_R = 7.0
BLOCK_R_X = (-6.2, 4.8)                   # right pivot block, standing on the centre fork root
BLOCK_L_X = (-24.2, -18.0)
BLOCK_Y1 = PIVOT_Y + 5.0
BLOCK_Z1 = PIVOT_Z + 5.0

# --- Arm head and hooked blade --------------------------------------------------------------------------------------
HEAD_Y, HEAD_Z = 7.2, 68.9
HEAD_R = 9.0
MOTOR_BASE = 6.0                          # catalog tc1404: base face / bell face from its origin
WM_X = ARM_X1 + MOTOR_BASE
BLADE_T = 3.0
BLADE_X0 = WM_X + MOTOR_BASE + 0.03
BLADE_X1 = BLADE_X0 + BLADE_T
CHORD = (0.53, -0.848)                    # blade chord direction in (y, z), from the photo

# --- Forks ----------------------------------------------------------------------------------------------------------
STRIP_T = 0.75                            # clear polycarbonate strip, the floor lip
SIDE_FORK_X = (29.9, 42.5)
MID_FORK_X = BLOCK_R_X
SIDE_TIP_Y, MID_TIP_Y = 77.0, 66.0
SIDE_K, MID_K = 0.40, 0.56                # ramp slopes
TIP_Z = 0.15
SIDE_TOE_Y, MID_TOE_Y = 70.0, 61.0
SIDE_SCREWS, MID_SCREWS = (36.5, 45.0, 56.0), (41.8, 48.0, 53.5)     # the lowest one is under the felt pad in the photo
STRIP_SCREWS = ("M2x8", "M2x8", "M2x6")   # the ramp is thin at the lowest one
SIDE_STRIP_Y0, MID_STRIP_Y0 = 33.5, 38.6

# --- Electronics ----------------------------------------------------------------------------------------------------
BATTERY_HALF = tuple(v / 2 for v in PACK.size)
BATTERY_AT = [-16.4, IN_REAR + SEAT_GAP + BATTERY_HALF[1], Z_DECK - FIT - BATTERY_HALF[2]]      # leads forward
SERVO_BACK_X = SERVO_X + SERVO_HALF_H + FIT + WALL      # far face of the wall behind the servo
RX_HALF = tuple(BOARD.size[i] / 2 for i in (1, 0, 2))        # standing on its long edge against that wall
RX_AT = [SERVO_BACK_X + FIT + RX_HALF[2], 0.4, Z_DECK - SEAT_GAP - RX_HALF[0]]
ESC_AT = [-25.8, -4.3, Z_FLOOR + WESC.size[2] / 2]
SWITCH_AT = [33.4, 9.0, Z_DECK - 1.45 - 2.25]     # screw heads stay under the plate
LEAD_HOLE = (-21.4, -17.6, 2.9, 6.8)              # x0, x1, y0, y1: motor leads through the plate

ARM_PITCH = 360.0 / ARM_TEETH
ARM_CONTACT = math.degrees(math.atan2(SERVO_Z_AXIS - PIVOT_Z, SERVO_Y_AXIS - PIVOT_Y)) % 360
TOOTH_REACH = 3.0                         # mm around a tooth root
TOOTH_ROOTS = [(GEAR_M * (ARM_TEETH / 2 - 1), math.radians(ARM_CONTACT + (k + 0.5) * ARM_PITCH)) for k in range(-1, 8)]     # (radius, direction)

# --- Wheel details --------------------------------------------------------------------------------------------------
LIP_R, LIP_T = RIM_R + 1.3, 0.9           # outer lip that keeps the tyre on
HUB_BOSS_R, AXLE_HUB_BOSS_R = 3.3, 4.1     # the second carries the sunk axle head
RIM_T = 2.4                               # rim under the tyre
WEB_T = 1.6                               # disc behind the spokes, and the closed face
SPOKES, SPOKE_HALF_W, SPOKE_T = 5, 1.0, 3.0
D_FLAT, SHAFT_END = MOT.flat, MOTOR_X + MOT.tip + 0.2  # shaft: flat above the axis, end of the bore
AXLE_HEAD_R, AXLE_HEAD_T, AXLE_HEAD_SINK = 2.6, 1.2, 0.45
AXLE_HEAD_POCKET_R, AXLE_HEAD_POCKET = 3.1, 0.6
AXLE_BORE_STEP = 0.8                      # the axle bore starts this far inside its boss
LIVE_HEAD_R, LIVE_HEAD_T, LIVE_AXLE_END = 2.4, 1.0, WHEEL_X1 - 5.1     # short enough to draw out into the tub
TYRE_X0 = GEAR_X1 + 1.2
TREAD_FILL, TREAD_DRAFT = 0.27, 0.03      # half tooth width and its taper, share of the pitch
IDLER_POCKET_R, IDLER_WEB = 6.6, 1.4

# --- Tub details ----------------------------------------------------------------------------------------------------
CHEEK_X0 = SIDE_FORK_X[1] - 1.0           # starts inside the side fork
CHEEK_Y0 = FRONT_Y + WHEEL_R + 1.9        # just ahead of the front tyre
CHEEK_DROP = 1.2                          # below the ramp, clear of the strip
CHEEK_OPEN = 4.0                          # its cavity runs out of the bottom
CHEEK_TOP_LEAD = 1.5
CHEEK_TOE_LOW_Y, CHEEK_TOE_TOP_Y = 63.0, 61.0
CHEEK_BACK_X, CHEEK_BACK_H = 53.4, 6.2
CHEEK_TIP, CHEEK_TIP_H = (56.2, 37.5), 2.2        # sharp outer corner (photo)
MOTOR_RIB_SLOTS = ((1.8, 9.4), (11.2, 18.8))      # open floor under the gearmotor, from its tail
TERMINAL_L, TERMINAL_HALF_W, TERMINAL_Z = 3.0, 3.2, Z_FLOOR + 1.5
SHAFT_SLOT = 1.9                          # half width, for the 3 mm shaft and its boss
SERVO_BOTTOM = SERVO_Z_AXIS - SERVO_HALF_T - SEAT_GAP
SERVO_POST_T, SERVO_POST_TRIM = 2.4, 0.6
SERVO_POST_X1 = SERVO_X - SERVO_EAR_Z0 + FIT + SERVO_POST_T
SERVO_POST_X0 = SERVO_X - SERVO_EAR_Z1 - FIT - WALL
SERVO_RIB_X = (SERVO_FACE_X + 3.6, SERVO_X + SERVO_HALF_H + FIT - 5.0)
SERVO_RIB_TRIM, SERVO_BACK_TRIM, SERVO_BACK_DROP = (3.0, 1.0), (5.0, 3.0), 4.0
RX_POST_L, RX_POST_X = 3.0, RX_AT[0] + RX_HALF[2] + FIT      # two posts keep the board against the wall
PINION_CLEAR_R = GEAR_M * SERVO_TEETH / 2 + 1.4
PINION_KEEL = (ARM_GEAR_X0 - GEAR_RUN - 0.6, SERVO_FACE_X)
RX_KEEL_Z = RX_AT[2] - RX_HALF[0] - SEAT_GAP - FLOOR      # the floor dips under the standing receiver
RX_POST_Y = (-8.0, 5.0)
BATTERY_SEAT = BATTERY_AT[2] - BATTERY_HALF[2] - SEAT_GAP
BATTERY_STOP_Z = BATTERY_AT[2] + 2.0
BATTERY_STOP_Y = 2.0                      # the right end stop reaches this far past the pack's middle
BATTERY_RAILS = (-13.0, 11.4)             # rail x from the pack centre
BATTERY_END_L = 2.4
SWITCH_PITCH = 7.5                        # ear holes, each way from the slider centre
SWITCH_POST_HALF, SWITCH_POST_IN = 2.4, 1.8       # outside, and toward the switch body
SWITCH_EAR_Z = 2.25                       # top of the ears above the switch origin
SWITCH_POST_Z = (SWITCH_AT[2] - 6.5, SWITCH_AT[2] + 1.7)
BLOCK_CHAMFER, BLOCK_FOOT, BLOCK_UNDERCUT = 2.5, 7.0, 3.5
BLOCK_L_LIFT = 6.0                        # the left block hangs above the belly
BLOCK_R_POCKET = ((BLOCK_R_X[0] + WALL + 1, BLOCK_R_X[1] - WALL - 1), (IN_FRONT + 3.4, BLOCK_Y1 + 0.5), PIVOT_Z - 3.0)
BLOCK_R_POCKET_Y = 37.5                   # the pocket floor follows the ramp from here
PLATE_BLOCKS = [((-IN_X, BATTERY_AT[0] - BATTERY_HALF[0] - FIT), (-15.6, -11.2)), ((-IN_X, -36.3), (20.0, IN_FRONT)),
                ((36.8, IN_X), (-15.5, -10.1)), ((36.3, IN_X), (21.7, IN_FRONT))]      # one round each lid screw, clear of the parts beside it
CLIP_DROP = 4.0                           # how far the lid clips root into the wall
SIDE_POCKETS = ((48.2, 52.8), (59.2, 65.5))        # y ranges under the strips
ARM_GEAR_CLEAR_R = GEAR_M * ARM_TEETH / 2 + 1.6
TIE_SLOT_HALF, TIE_SLOT_T, TIE_OUT = 1.5, 1.6, 0.9       # cable tie round the weapon ESC
FAR = 90.0                                # past every face of the robot

LID_BLOCK_GAP = FIT + ROOT_R             # clears the blend at the foot of the pivot blocks

# --- Lid cut-outs (photo) -------------------------------------------------------------------------------------------
LID_FRONT_GAP, LID_TAB_OUT, LID_TAB_Y0 = 0.7, 1.0, 20.0
LID_TABS = ((-CLIP_X[0] + LID_BLOCK_GAP, -29.6), (33.0, CLIP_X[0] - LID_BLOCK_GAP))
LID_LEFT_NOTCH = ((-FAR, -39.2), (-9.0, 0.8))
LID_SWITCH_NOTCH = ((SWITCH_AT[0] - 2.4, FAR), (5.2, 18.6))       # lever, and one switch screw
LID_DRIVER_R = 2.1                        # reaches the other switch screw
LID_GEAR_SLOT_Y0 = SERVO_Y_AXIS - 8.4
LID_CORNER_R = 0.6
HUB_SPACER = 1.0                          # step on loose gears that keeps the teeth off the wall
STRIP_INSET = 0.5

# --- Arm outline, traced from the photo -------------------------------------------------------------------------------
# head front, straight neck, kink, lower limb, hub, and back up the rear edge
ARM_OUTLINE = [(HEAD_Y + 8.2, HEAD_Z + 3.4), (14.4, 56.0), (14.6, 46.0), (31.0, 37.4), (PIVOT_Y + 6.2, PIVOT_Z + 3.6),
               (PIVOT_Y, PIVOT_Z - 4.0), (PIVOT_Y - 6.4, PIVOT_Z - 2.2), (21.0, 29.4), (4.6, 37.6), (0.9, 44.0),
               (0.4, 56.0), (HEAD_Y - 8.4, HEAD_Z - 3.0)]
ARM_EDGE_R = 1.2
ARM_BENDS, ARM_BEND_R = (2, 8, 9), 8.0    # the outline corners where the neck bends into the lower limb; one smooth curve (photo)
ARM_SLOT = ((4.4, 10.6), (42.5, 51.9))    # lightening slot in the neck
ARM_SECTOR = (-1.5 * ARM_PITCH, (round(SWING / ARM_PITCH) + 0.5) * ARM_PITCH)       # cut in the gaps, no split teeth
ARM_ROOT_R = 1.02                         # blends that just fit between slab and gear
ARM_SECTOR_ROOT_R = HUB_R + 0.9
MOTOR_SHAFT_R = 1.6                       # clearance for the motor's rear shaft end
LOCK_POST = (9.6, 54.6)
LOCK_POST_R, LOCK_LINK_HALF, LOCK_STICK_OUT = 1.5, 1.8, 0.5
LOCK_X = BLADE_X1 + 0.8                   # link plate, clear of the blade

# --- Screws ---------------------------------------------------------------------------------------------------------
STATOR_BC_R, BELL_BC_R = 4.5, 2.5         # tc1404 drawing: 4 x M2 on 9 mm (base) and on 5 mm (bell)
STATOR_SCREWS, BELL_SCREWS = 4, 2         # four button heads would touch on the bell
SCREW_PHASE = 45.0
STATOR_LEN, BLADE_LEN = "M2x8", "M2x5"
SWITCH_EAR_T = 0.5
PILOT_L = 25.0                            # pilots in the tub run right through, so chips fall out and no blind end is left

# --- Weapon leads ---------------------------------------------------------------------------------------------------
BATTERY_VIA = [[ARM_GEAR_X0 - 3.6, 20.0, 9.0], [ARM_GEAR_X0 - 3.6, 4.0, Z_FLOOR + 2.0], [ARM_GEAR_X0 + 2.0, 2.0, Z_FLOOR + 1.2]]      # round the servo gear
LEAD_AT = (sum(LEAD_HOLE[:2]) / 2, sum(LEAD_HOLE[2:]) / 2)
LEAD_BACK_Y = HEAD_Y - HEAD_R - 1.2       # behind the arm, outside everything it sweeps
LEAD_VIA = [[*LEAD_AT, 11.0], [*LEAD_AT, Z_DECK + 4.0], [(ARM_X0 + ARM_X1) / 2, LEAD_BACK_Y, 48.0],
            [(ARM_X0 + ARM_X1) / 2, LEAD_BACK_Y, HEAD_Z - 6.0]]      # in the arm's plane, so it reaches the motor base clear of the bell

BLACK, DARK, STEEL = "#1c1d21", "#26282d", "#8c9096"


def ramp(y, tip_y, k):
    """Height of a fork ramp (the underside of its strip) at y."""
    return TIP_Z + k * (tip_y - y)
