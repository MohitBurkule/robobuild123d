"""Master dimensions of Disector.

Frame: +x = robot's right, +y = forward, +z = up, floor z = 0. The photo shows the robot's front and RIGHT side.

Outside sizes come from a pinhole camera solve of the one photo (pose/camera.json): 25 left/right pairs of screws and
corners, the round saw and the straight side plate. The solve leaves the scale free; it is set so that the flared arms
just fit the 150 mm square. Sizes marked (choice) cannot be seen in the photo.
"""

from __future__ import annotations

import math

from robot.cad.bay import part_envelope
from robot.cad.chassis import Gearmotor, Pack
from robot.catalog import find

# --- Bought parts, by catalogue id: the tub follows them ---------------------------------------------------------------
MOTOR_ID = "n10_2200rpm_6v"
BATTERY_ID = "lipo_2s_180"
RECEIVER_ID = "malenki_nano"
WEAPON_ESC_ID = "bbb_ant_esc"
SERVO_ID = "servo_cs07_no_ears"
MOTOR = Gearmotor.of(MOTOR_ID, lying=False)
BATTERY, RECEIVER, WEAPON_ESC = Pack.of(BATTERY_ID), Pack.of(RECEIVER_ID), Pack.of(WEAPON_ESC_ID)

LIMIT = 150.0                             # antweight rules: grams, and mm square
FIT = 0.3                                 # room round bought parts, per side
SEAT = 0.15                               # and under them
TOUCH = 0.05                              # parts that rest on each other
SLIP = 0.15                               # printed parts that slide together
EMBED = 0.1                               # added blocks start this far inside the wall they grow from
OVER = 1.0                                # cutters run past the face
FAR = 200.0                               # past every face of the robot
LOAD_REACH = 5.0                          # corners this close to a screw are rounded
ROOT_R = 1.05                             # blend of inside corners

# --- Body section (y, z), the same from side to side ------------------------------------------------------------------
Y_TOP, Z_TOP, Z_BELLY = 1.7, 30.0, 1.5
SLOPE = math.radians(65.7)                # front slope
SL_Y, SL_Z = math.cos(SLOPE), math.sin(SLOPE)


def slope_y(z, n=0.0):
    """y of the front slope at height z, on the face `n` in front of the sheet."""
    return Y_TOP + (Z_TOP - z) * SL_Y / SL_Z + n / SL_Z


REAR = [(-30.2, Z_TOP), (-39.6, 15.5), (-39.6, 5.5), (-36.8, Z_BELLY)]                 # rear corners before rounding
REAR_R = (4.0, 8.0, 5.0, 2.0)
HALF_W = 49.9                             # over the side plates
PLATE_T = 0.75
BODY_X = HALF_W - PLATE_T
SIDE_T = 1.0                              # (choice)
IN_X = BODY_X - SIDE_T
SKIN = 1.2                                # (choice)
SHEET_T = 0.8
Z_FLOOR = Z_BELLY + SKIN
Z_DECK = Z_TOP - SKIN                     # underside of the green deck
DECK_Y = (-24.9, 0.7)
BACK_Y = DECK_Y[0]
FLOOR_END = -34.9                         # the floor stops here, the curved back closes the rest

# --- Drive: one N10 per side, wheels inside the body -----------------------------------------------------------------
WHEEL_R = 10.0         # catalog wheel_20x8
MOTOR_HALF_Y, MOTOR_HALF_Z, MOTOR_L = MOTOR.width / 2, MOTOR.height / 2, -MOTOR.tail
AXLE_Y = -27.2
MOTOR_X = 21.3
WHEEL_X = 38.1
WHEEL_SLOT_X = (33.6, 42.9)
WHEEL_WALL_Y = (-15.8, -14.8)             # wall between the wheel room and the electronics
GEAR_WALL_X = (31.95, 33.5)               # the gearbox stops against it, the shaft runs in a slot open to the rear
SHAFT_SLOT = 1.9
MOTOR_STOP_Y = AXLE_Y + MOTOR_HALF_Y + SEAT
MOTOR_STOP_T, MOTOR_STOP_X = 1.0, (15.0, 32.0)
MOTOR_RIB_X = ((12.6, 14.4), (27.0, 29.0))                  # ribs of the back that press on the gearmotor

# --- Servo and arm pivot ----------------------------------------------------------------------------------------------
PIVOT_Y, PIVOT_Z = -16.0, 25.4
SERVO_LONG, SERVO_W, SERVO_H = (round(v, 4) for v in part_envelope(find(SERVO_ID)).body.size)       # standing on its end
SERVO_HALF_T = SERVO_W / 2
SERVO_SHAFT_OFF = 5.5                     # output shaft, off its body centre
SERVO_X0 = -13.8                          # output face
SERVO_AT = [SERVO_X0 + SERVO_H / 2, PIVOT_Y, PIVOT_Z - SERVO_SHAFT_OFF]
SERVO_Z0, SERVO_Z1 = SERVO_AT[2] - SERVO_LONG / 2, SERVO_AT[2] + SERVO_LONG / 2
CRADLE_T = 1.0
LEDGE = 1.4                               # the servo stands on this much of each end wall
ARM_X0, ARM_X1 = -23.2, -19.5             # arm plate; its right face carries the saw motor
HUB_X1 = SERVO_X0 - TOUCH
HUB_R = 6.7
HUB_ROOM = 0.8                            # air round the hub and the arm
SPLINE_SCREW_R, SPLINE_BORE_END = 1.1, HUB_X1 - 3.2
PIN_R, PIN_X0 = 1.5, -30.4                # 3 mm steel pin pressed in the hub, turns in a saddle of the tub
PIN_RUN, PIN_PRESS = 0.12, 0.05
SADDLE_X = (-29.9, ARM_X0 - HUB_ROOM)
SADDLE_HALF = 4.2
CHANNEL_Z = 16.35                         # underside of the arm's channel, above the left gearmotor
CHANNEL_T = 1.0
CHANNEL_X = (ARM_X0 - HUB_ROOM, HUB_X1 + 0.2)
SWING = 112.0                             # degrees forward from the parked pose

# --- Saw head --------------------------------------------------------------------------------------------------------
HEAD_Y, HEAD_Z, HEAD_R = -54.2, 79.1, 10.4
MOTOR_BASE = 6.0                          # catalog tc1404: base face / bell face from its origin
WM_X = ARM_X1 + MOTOR_BASE
DISC_X0 = WM_X + MOTOR_BASE + 0.03
DISC_T, DISC_R, DISC_BORE = 1.0, 21.3, 5.0
DISC_X1 = DISC_X0 + DISC_T
SLOTS, SLOT_PHASE, SLOT_W, KEY_R, KEY_AT = 6, -7.0, 1.9, 1.75, 15.7
CLAMP_R, CLAMP_T, CLAMP_EDGE = 10.0, 3.2, 0.8
SPIGOT_R, SPIGOT_TIP_R, SPIGOT_H = DISC_BORE - 0.03, 4.5, 0.45      # shallow cone, centres the bore edge
STATOR_BC_R, BELL_BC_R, STATOR_PHASE = 4.5, 2.5, 45.0        # tc1404 drawing
BELL_PHASE = 135.0
MOTOR_TAIL_R = 2.2

# --- Arm outline (y, z) in the parked pose, traced from the photo in the plane x = ARM_X1 ----------------------------
# param: organic outline of the real arm, traced from the photo
ARM_TOP = [(-22.0, 29.4), (-28.0, 28.8), (-34.0, 28.0), (-39.5, 27.4), (-42.0, 28.7), (-47.0, 28.7), (-53.5, 31.6), (-56.7, 33.6), (-56.5, 35.9),
           (-58.8, 39.8), (-60.4, 53.6), (-59.5, 63.0), (-52.0, 70.0)]
ARM_REAR = [(-63.2, 82.0), (-71.6, 66.0), (-73.0, 51.2), (-72.7, 43.9), (-70.9, 33.4), (-69.3, 21.0), (-67.2, 10.4), (-65.2, 11.2), (-60.5, 18.7),
            (-57.4, 12.4), (-55.2, 14.0), (-51.0, 15.0), (-44.0, 17.0), (-37.5, 18.9), (-24.0, 19.6), (PIVOT_Y, 22.0)]
# param: end
ARM_EDGE_R, ARM_BEND = 0.6, 25.0         # only corners that turn more than this many degrees are rounded

# --- Saw lock: blue bar pushed in from the rim; its fin fills one slot of the saw, its tongue sits in the arm head -----
LOCK_SLOT = 2                             # number of the slot it uses, counted from SLOT_PHASE
LOCK_ANGLE = SLOT_PHASE + 360.0 / SLOTS * LOCK_SLOT
LOCK_W, LOCK_FIN_W = 5.0, 1.6
LOCK_ROOT_R, LOCK_BAR_R1, LOCK_HANDLE_T = 20.0, 26.5, 3.5
LOCK_X0, LOCK_X1 = ARM_X1 - 2.6, DISC_X0 - 0.3
LOCK_TONGUE_T, LOCK_TONGUE_R = 1.4, 13.4
LOCK_EAR_R, LOCK_EAR_W = 16.6, 9.0

# --- Front: sheet, eyes, tine mounts, flared arms; slope frame (x, s down the slope, n out of it) ----------------------
SHEET = [(48.2, 0.9), (48.2, 16.7), (25.0, 16.7), (20.0, 22.5), (17.6, 30.4), (-17.6, 30.4), (-20.0, 22.5), (-25.0, 16.7), (-48.2, 16.7), (-48.2, 0.9)]
SHEET_R = 0.8
SHEET_BOSS_L, SHEET_BOSS_R = 5.2, 2.2
SHEET_SCREWS = [(45.0, 3.9), (37.9, 3.9), (6.0, 3.9), (6.4, 26.2)]
EYE_AT, EYE_R, EYE_T = [(6.3, 14.0), (-5.0, 14.0)], 6.2, 1.2
PEG_R, PEG_L, PEG_PRESS = 1.6, 2.2, 0.05           # peg behind each eye, pressed in a hole of the sheet
IRIS_R, IRIS_T, IRIS_IN = 4.7, 0.4, 0.3
MOUNT_X = 29.2
MOUNT_PAD = [(-8.8, 20.5), (-5.5, 17.2), (2.2, 17.2), (8.4, 21.7), (9.5, 26.7), (8.6, 32.6), (-7.6, 32.6), (-10.0, 30.5)]     # x inboard of MOUNT_X
MOUNT_T = 3.5
MOUNT_SCREWS = [(0.0, 20.9), (-6.6, 25.0), (6.6, 25.0)]
MOUNT_NECK_HALF = 3.5
HINGE_Y, HINGE_Z = 32.5, 5.6
CLEVIS_HALF = 5.2
CLEVIS_SIDE = [(HINGE_Y - 6.4, 1.5), (HINGE_Y - 6.4, 8.6), (HINGE_Y - 1.5, 9.6), (HINGE_Y + 3.0, 9.2), (45.0, 3.0), (45.0, 1.5)]
CLEVIS_ROUND = {1: 1.0, 2: 2.0, 3: 2.0}
NECK_SIDE = [(11.0, 11.0), (19.0, 8.0), (30.0, 7.6), (30.0, 1.5), (11.0, 1.5)]
FORK_T, FORK_GAP = 2.0, 0.2
FORK_LEN = 40.4
FORK_TIP_Z = 0.8
FORK_REST = math.degrees(math.asin((HINGE_Z - FORK_TIP_Z) / FORK_LEN))      # tip on the floor
FORK_SIDE = [(-2.9, -2.9), (4.0, -2.9), (26.0, -2.2), (38.6, -0.5), (FORK_LEN, 0.0), (39.6, 0.6), (24.0, 2.2), (4.0, 2.9), (-2.9, 2.9)]     # along / above the blade
FORK_EDGE_R = 0.4
FORK_DROOP = 12.0                         # further down than level floor, as in the photo (robot held off the ground)
HINGE_R = 1.0
FIN_PAD_X, FIN_FOOT_X = 48.9, 51.0       # outer edge behind the side plate's face / lower corner in front of it, ends inside the strip
FIN_PAD = [(FIN_PAD_X, 18.4), (39.0, 17.2), (39.6, 32.8), (FIN_PAD_X, 32.8)]
FIN_PAD_T = 3.2
FIN_SCREWS = [(41.1, 23.1), (43.2, 26.3)]
FIN_KEY_X, FIN_KEY_S, FIN_KEY_L = (45.4, 47.2), (17.8, 20.0), 3.4      # tongue behind the pad, seated in a slot of the tub
FIN_T = 2.4
FIN_ROOT, FIN_TIP = (45.4, 12.4), (72.2, 50.6)
FIN_Z0, FIN_TOP_ROOT, FIN_TOP_TIP = 1.0, 14.2, 12.3

# --- Deck, strip, servo cover, switch --------------------------------------------------------------------------------
STRIP_T = 1.5
# param: organic bat-wing strip, traced from the photo in the plane z = 32
STRIP_FRONT = [(46.4, -4.8), (46.4, 0.2), (41.5, 2.2), (37.0, 3.0), (30.0, 1.8), (22.0, 1.2), (13.6, 1.6), (13.0, 3.6), (9.6, 2.0), (3.0, 2.0), (-3.0, 3.4),
               (-9.0, 3.8), (-17.0, 3.8), (-24.0, 3.2), (-30.0, 1.6), (-38.5, 2.6), (-43.0, 1.6), (-46.4, 0.0)]
STRIP_REAR = [(-46.4, -6.6), (-42.0, -7.6), (-37.0, -6.6), (-32.0, -7.7), (7.5, -7.7), (10.5, -6.2), (32.0, -6.2), (37.0, -6.6), (42.0, -7.4)]
# param: end
STRIP_SCREWS = [41.6, 34.2]
STRIP_SCREW_Y = -1.7
COVER_X = (-15.15, 10.6)
COVER_SIDE = [(-24.4, Z_DECK), (-24.4, Z_TOP), (-17.8, 38.0), (-10.6, 38.0), (-7.8, Z_TOP), (-7.8, Z_DECK)]
COVER_WALL = 1.0
COVER_FLANGE = 1.4
COVER_EAR_X = 18.3
COVER_SCREWS = [(16.1, -19.4), (16.1, -8.4)]
COLUMN_Y1 = -6.3                          # column and flange end behind the receiver's plugs
COLUMN_HALF, COLUMN_X = 2.2, 13.9                           # the front half of their column starts here, beside the receiver
SWITCH_X, SWITCH_Y = -21.0, -3.4
SWITCH_EAR, SWITCH_UNDER, SWITCH_TOP = 7.5, 1.75, 2.25       # catalog switch: ear hole pitch, ear underside and top above its origin
SWITCH_AT = [SWITCH_X, SWITCH_Y, Z_TOP + STRIP_T - SWITCH_UNDER]
SWITCH_BODY = (5.3, 2.9)
SWITCH_PLATE_T = 1.0
SWITCH_PLATE = (10.6, 3.9)
SWITCH_LEVER = (3.4, 1.9)                 # half window for the lever's travel

# --- Curved back -----------------------------------------------------------------------------------------------------
BACK_SCREW_X = 38.4                       # through the back into a block on each gearbox wall
BACK_SCREW_Y, BACK_SCREW_Z = -32.4, 24.4
BACK_DISH_R, BACK_BOSS_R = 2.3, 4.4        # flat under the head, and the boss behind it
BACK_BLOCK_Y, BACK_BLOCK_Z = (-30.7, -23.9), (20.8, Z_DECK - SLIP)
BACK_LOW_Y = -39.6                        # seat of the low screws, on the flat of the back
BACK_LOW = [(4.6, 8.6), (-4.6, 8.6)]      # (x, z) screws into the pillar between the gearmotors
PILLAR_HALF, PILLAR_Y = 7.4, (-36.6, -28.4)

# --- Side plates and wheel guards --------------------------------------------------------------------------------------
PLATE_SCREWS = [(-1.6, 21.4), (-1.6, 9.6)]
PLATE_REAR_SCREW = (-34.6, 12.6)
GUARD = [(-29.6, 23.2), (-29.6, 28.2), (-26.6, 29.4), (-14.0, 29.4), (-13.4, 23.4), (-16.6, 21.5), (-16.6, 12.6), (-15.6, 9.6), (-16.0, 4.4), (-22.4, 4.4), (-22.4, 22.6)]
GUARD_T = 1.5
GUARD_FIN_Y = (-22.4, -20.9)
GUARD_FIN = [(0.0, 4.4), (3.0, 4.4), (10.6, 22.0), (10.6, 29.4), (0.0, 29.4)]             # out of the plate, height
GUARD_SCREWS = [(-26.6, 25.4), (-17.4, 24.3), (-17.7, 8.0)]
SIDE_BOSS = 5.5
CLEAR_OF_SCREW = 4.1                      # square edges this far from a screw's axis are out of its load path

# --- Screw bosses ----------------------------------------------------------------------------------------------------
BOSS_R = 2.7
# solid blocks behind the slope, all with round feet
LOW_BLOCK_X, LOW_BLOCK = 17.8, (6.2, 16.8)                  # tine mounts and flared arms: from this x to the side wall; depth, first s
MID_BLOCK_X, MID_BLOCK = (-11.4, 11.4), (5.5, 22.0)         # lower sheet screws
TOP_BLOCK_Z = (21.9, 20.0)                # under the deck, for strip, switch and upper sheet screws; its underside rises to the rear
TOP_BLOCK_R, TOP_BLOCK_L = (29.6, -4.4), (10.8, -5.8)       # first x and rear face, right and left
FOOT_R = 1.3
SIDE_BLOCK_X = 39.0                       # from here to the side wall all solid, for the side plate and flared arm screws

# --- Electronics -----------------------------------------------------------------------------------------------------
BATTERY_HALF = tuple(v / 2 for v in BATTERY.size)           # standing on its long edge
BATTERY_AT = [32.6, -14.6 + BATTERY_HALF[2], Z_FLOOR + SEAT + BATTERY_HALF[1]]
RX_HALF = tuple(v / 2 for v in RECEIVER.size)               # standing on its long edge, wires run under it
RX_LIFT, ESC_LIFT = 3.6, 2.3
RX_AT = [1.1, -5.75, Z_FLOOR + RX_LIFT + RX_HALF[1]]
ESC_HALF = tuple(v / 2 for v in WEAPON_ESC.size)            # standing on end
ESC_AT = [-35.8, -14.6 + ESC_HALF[2], Z_FLOOR + ESC_LIFT + ESC_HALF[0]]
FENCE_T, FENCE_H, FOOT = 1.0, 2.6, 1.2
WALL_GAP = BATTERY_AT[1] - BATTERY_HALF[2] - WHEEL_WALL_Y[1]          # battery and speed controller lean on the wheel room's wall
DUCT_X, DUCT_Z = (-6.0, 6.0), 7.2       # wire duct under the servo

GREEN, BLUE, BLACK, ORANGE = "#1c7a45", "#2b3a9e", "#17211d", "#f2561d"
SHEET_COLOR, CLEAR, LOCK_BLUE, WHITE = "#c9b7b4", "#3c5a52", "#1a5fb4", "#f1f1ee"

FORK_LIFT = 20.0
PRESS = {("press_fit", "pivot"): PIN_PRESS, ("press_fit", "saw_l"): PIN_PRESS, ("press_fit", "wheel"): 0.1, ("press_fit", "eyes"): PEG_PRESS}      # mm of interference
# --- Wires -----------------------------------------------------------------------------------------------------------
LEAD_Y, LEAD_X = -62.0, ARM_X1 + 1.5      # the saw leads run on the arm's right face
LEAD_VIA = [[-28.0, -3.0, 14.0], [-9.6, -1.0, 24.0], [-17.0, -11.0, 33.5], [LEAD_X, -30.0, 30.5], [LEAD_X, -46.0, 24.0], [LEAD_X, LEAD_Y, 40.0], [LEAD_X, LEAD_Y - 4.0, 60.0]]
