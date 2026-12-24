"""Master dimensions of Auger The Top (mm). +x robot right, +y forward, +z up, floor z = 0.

Sizes come from a perspective camera fitted to 30 points of the AWS 72 photo (camera azimuth ~150, elevation ~35),
scaled by the 18.2 mm can of the 1404 motor. Everything else is a relation of these masters.
Swap a bought part by its catalogue id: the tub, the deck and the spec follow (robot/cad/chassis).
"""

from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# --- bought parts, by catalogue id --------------------------------------------------------------------------------
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_350"
RECEIVER = "malenki_nano"
WEAPON_ESC = "bbb_ant_esc"

# --- running gear -------------------------------------------------------------------------------------------------
WHEEL_R, WHEEL_W = 15.0, 8.0            # wheel_30x8
AXLE_Y, AXLE_Z = -11.8, WHEEL_R
WHEEL_GAP = 1.0                         # wheel to pocket, sideways
TREAD_GAP = 1.5                         # wheel to pocket, front and rear
GM = Gearmotor.of(MOTOR)

# --- printing: 3 perimeters (1.2 mm) and 20 % infill; share of each part's volume that is plastic, measured on a 0.3 mm
# voxel model (everything deeper than 1.2 mm under a face is infill) ------------------------------------------------
SOLID_TUB, SOLID_DECK, SOLID_HEAD = 0.79, 0.89, 0.77

# --- tub ----------------------------------------------------------------------------------------------------------
WALL, FLOOR, DECK = 1.4, 1.0, 1.4
Z_BOT, Z_DECK = 3.0, 23.4               # belly and top of the deck
Y_REAR = -31.0
Y_FRONT = 15.0
X_WELL = 37.6  # inner wall of the wheel pocket (wheel side)
X_WHEEL = X_WELL + WHEEL_GAP + WHEEL_W / 2
X_CAP_IN = X_WHEEL + WHEEL_W / 2 + WHEEL_GAP
CAP_T = 1.8
SHAFT_SLOT_R = 2.0                      # open-top slot for the 3 mm gearmotor shaft
SADDLE_W = 2.0                          # saddle ribs under the gearmotor
SADDLE_BACK, SADDLE_FRONT = 5.0, 2.4    # rear saddle ahead of the terminals, front one behind the wheel wall
SADDLE_WALL_H = 4.0                     # side cheeks above the motor axis
STOP_H, STOP_IN = 3.0, 2.5              # stop behind the terminals: above the axis, only on their front half
X_CAP = X_CAP_IN + CAP_T                # half width of the robot
Z_IN = Z_BOT + FLOOR                    # tub floor, inside
Z_RIM = Z_DECK - DECK                   # the deck sits on the tub walls
FIT = 0.25                              # printed pocket clearance per side
SNUG = 0.15                             # clearance to a stop rib that holds a board still
TOUCH = 0.1                             # gap to a face that only rests or holds down
RIB = 1.2                               # thickness of stop ribs
MERGE = 0.1                             # overlap that fuses a rib into its plate
ROUND = 1.2                             # radius of every inside corner in a load path
FAR = 99.0                              # cuts that run out of the part
MOTOR_X = MotorSeat.x_at_wall(GM, X_WELL, WALL, TOUCH)

# --- end caps and fork bosses (same stadium height: the cap is the outer boss run back past the wheel) ------------
BOSS_R = 10.6
BOSS_Z = Z_BOT + BOSS_R
BOSS_Y = 22.5                           # clamp bolt of the forks
BOSS_W = 10.5
NUT_T = 1.6
BOSS_ROOT_Y = Y_FRONT - 4.0             # rear end centre of a boss, buried in the front wall
RIM_STEP = 2.4                          # the rim runs this far past the deck before a boss may rise
CAP_EDGE_R = 1.2                        # outer edge of the end caps
SLOT_BACK = 0.4                         # idler boss ends this far before the arm plate
CAP_Y0 = -31.5
FORK_X = (X_CAP - BOSS_W / 2, 18.5)  # outer, inner fork plane

# --- forks --------------------------------------------------------------------------------------------------------
FORK_T = 2.0                            # AWS 72: top face is 0.67 of the shank height
FORK_TIP_Y, FORK_BARB_Y = 73.5, 58.3
FORK_SHANK, FORK_BARB = 3.1, 6.0
FORK_SLOT_ROOF = BOSS_Z + 3.4
FORK_SLOT_Y = Y_FRONT + 1.5               # flat sides of the slot end here, its round back goes on
FORK_HOLE = (2.8, 7.8)                  # lightening hole inside the boss: radius, height
FORK_SIDE = 0.1
FORK_GROUND, FORK_RISE = 0.2, 3.2       # tip clearance, how much the shank climbs to the boss
FORK_TIP = (0.3, 0.8)                   # chisel: length, height
BARB_BACK = (1.6, 0.8)
FORK_TAB = (3.3, 2.0, 1.5, 3.3, 5.0)    # tab: front ahead of the bolt, shoulder height, corner, top back, rear back
FORK_NECK_L = 3.0
FORK_HEEL = (7.5, 7.0)                  # heel heights
FORK_CORNER_R = 0.4

# --- servo and arm pivot ------------------------------------------------------------------------------------------
PIVOT_Y, PIVOT_Z = -10.0, 38.5
SPLINE_OFF = 6.0                        # output spline from the middle of the 23 mm servo body (SG90 class)
SERVO_FACE_X = -14.0                    # output face, looking at the robot's left
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7
EAR_L, EAR_T, EAR_Z = 32.0, 2.5, 6.9    # mounting ears: length, thickness, height above the body centre
EAR_PITCH = 27.5
SERVO_X = SERVO_FACE_X + SERVO_H / 2
SERVO_Y = PIVOT_Y + SPLINE_OFF
EAR_X = SERVO_X - EAR_Z                 # middle of the ears
BOX_X0, BOX_X1 = EAR_X - EAR_T / 2 - 0.4, 15.5
BOX_Y0, BOX_Y1 = SERVO_Y - EAR_L / 2 - 4.0, Y_FRONT      # front face flush with the body
BOX_Z1 = PIVOT_Z + SERVO_W / 2 + 2.0
BOX_WALL = 1.2
BOX_CORNER_R, BOX_TOP_R, BOX_FOOT_R = 2.0, 1.2, 1.3
PIN_R = 1.5                             # idler pin of the right arm plate
PIN_DEPTH = 2.8                         # pin past the inside of the box wall
EAR_END = 1.3                           # room past each ear tip for the seat's inside radius
PILOT_R = 0.8                           # M2 thread-forming screws
SERVO_FIT = 0.38                        # per side: lets the pocket corners keep their radius
PIN_HEAD = 1.5                          # pin past the outside of the arm plate
PIN_PRESS = 0.03                        # interference per side
IDLER_R = 3.6
EAR_BOSS = 7.5                          # depth of the bosses the servo screws bite into
SERVO_LEDGE = 1.5                       # floor left under each end of the servo
SERVO_WALL = 3.0                        # wall left behind the servo

# --- arm (r, h) = (forward, up) from the pivot, traced from the photo ----------------------------------------------
ARM_IN, ARM_T = 19.5, 2.5               # inner face and thickness of each arm plate
ARM_CORNER_R, FIN_CORNER_R = 1.5, 1.1
SERVO_ACCESS_R = 2.6                    # hole over the horn's centre screw
HORN_T, HORN_HUB_R, HORN_W = 3.6, 3.6, 6.0
HORN_TIP = 0.5                          # tip centre past the last horn screw
HORN_BORE_R = 1.1
MOTOR_R = 76.8  # motor axis ahead of the pivot
HEAD_TOP, HEAD_T = 50.3, 4.0  # motor plate: top face above the pivot, thickness
ARM_OUTLINE = ((-1.7, -7.6), (59.5, 37.4), (74.0, 40.3), (74.4, 49.4), (71.1, 51.9), (61.5, 51.3),
               (50.3, 62.2), (46.5, 61.9), (46.5, 50.4), (43.4, 42.8), (-5.6, 4.0))
FIN_HOLE = ((49.7, 44.5), (50.1, 56.0), (58.0, 48.0))
HEAD_SCREWS = ((63.7, 44.4), (70.2, 44.4))
HORN_SCREWS = (7.5, 16.0)               # along the plate from the pivot
HEAD_BACK, HEAD_FRONT = 60.2, 74.2  # side flanges of the motor plate, ahead of the pivot
HEAD_NOSE_R = 12.3
HEAD_FLANGE_T, HEAD_FLANGE_LOW = 5.0, 3.2   # flange thickness, its edge below the screws
HEAD_SEAT = 0.7                         # each flange sits this deep in a pocket of the arm plate
SEAT_GAP = 0.1
LEAD_GROOVE = (3.2, 2.4)                # width, depth
HORN_DIR = (0.7965, 0.6046)  # unit vector along the plate
TIES = (23.0, 42.0)  # yellow ties, distance along the plate
TIE_LEAD, TIE_T, TIE_W, TIE_L = 6.0, 1.0, 3.0, 14.8   # room for the leads, strap thickness and width, inner length
TIE_UP = 1.8                            # middle of the plate above the pivot line
LEAD_LOW = -6.2                         # leads pass below the horn, inside the first tie
LEAD_X = -ARM_IN + 3.5                  # nearer the tie than the plate
LEAD_EXIT = ((-10.5, PIVOT_Y + 1.0, PIVOT_Z - 11.0), (LEAD_X, PIVOT_Y + 8.0, PIVOT_Z - 6.0))
LEAD_RUN = ((14.0, LEAD_LOW), (19.0, LEAD_LOW), (24.0, LEAD_LOW / 2), (34.0, 0.0), (44.0, 0.0), (62.0, 0.0))   # (along, across) the plate
LEAD_HOLE = (PIVOT_Y - 3.5, PIVOT_Y + 5.5, Z_DECK + 1.2, PIVOT_Z - 8.0)    # y0, y1, z0, z1: weapon leads leave the servo box under the servo
ARM_MIN, ARM_MAX = -34.0, 90.0          # joint travel about +x: bit tip on the forks .. arm upright

# --- motor and bit ------------------------------------------------------------------------------------------------
HEAD_BOT_Z = PIVOT_Z + HEAD_TOP - HEAD_T
STATOR_BACK, BELL_FACE, SHAFT_L = 6.0, 6.0, 4.0     # 1404: base back / bell face from its origin, free shaft
MOTOR_Y, MOTOR_Z = PIVOT_Y + MOTOR_R, HEAD_BOT_Z - STATOR_BACK
BIT_R, BIT_L, BIT_TIP = 1.5, 32.0, 5.0
BIT_WAIST, BIT_STEP, BIT_POINT_R = 0.3, 4.0, 0.3
SHAFT_BORE_R, SHAFT_CLEAR = 0.75, 0.2
STATOR_PCR = 4.5                        # 4 x M2 on 9 mm

# --- electronics --------------------------------------------------------------------------------------------------
BAT_YAW, ESC_YAW = 180, 90
BAT_PACK, RX_BOARD, ESC_BOARD = Pack.of(BATTERY, BAT_YAW), Pack.of(RECEIVER), Pack.of(WEAPON_ESC, ESC_YAW)
BAT, RX, ESC = BAT_PACK.size, RX_BOARD.size, ESC_BOARD.size      # as they lie
BAT_AT = (0.0, Y_FRONT - WALL - FIT - BAT[1] / 2, Z_IN + 0.1 + BAT[2] / 2)
RX_AT = (0.0, Y_FRONT - WALL - SNUG - RX[1] / 2, BAT_AT[2] + BAT[2] / 2 + 0.3 + RX[2] / 2)
ESC_AT = (-25.0, -1.4, Z_IN + 0.1 + ESC[2] / 2)
SWITCH_X, SWITCH_Z = 0.0, 13.0
SWITCH_FACE = 2.25                      # flange top above the switch origin
SWITCH_BODY = (11.3, 6.5)                # opening for its body
SWITCH_FLANGE = 0.5                     # flange lies on the rear wall
SWITCH_POST = (3.0, 9.6, 5.0, 4.6)     # x from, x to, depth behind the wall, half height
SWITCH_SCREW_X = 7.5
DECK_SCREWS = ((32.6, 12.6), (31.0, -27.6))
DECK_POST = 2.7                         # half width of the posts under the deck screws
POST_GAP = 3.0                          # a post this close to a wall runs into it
BAT_RIB = (6.0, 2.0)                    # side ribs: length, height above the pack's middle
BAT_BACK = (5.0, 2.0)                   # rear stops of the pack: width, how far inside its side
BAT_HOLD_T = 1.4
BAT_HOLD_AT = max(0.425, (RX[0] / 2 + SNUG + BAT_HOLD_T) / BAT[0])      # share of the pack's width from its middle, outside the receiver
BAT_HOLD = (BAT_HOLD_T, 6.0, BAT_HOLD_AT)       # ribs under the deck that press the pack: thickness, length, place
ESC_TRAY_H = 3.5
ESC_SIDE_Y = (-2.0, 8.0)                # side ribs along the board, clear of the gearmotor
ESC_END_X = 5.0                         # end stops, off the board's centre line
ESC_HOLD = (1.6, 1.0, 6.0)              # rib under the deck: width, y from, y to
RX_HOLD_X, RX_HOLD_Y = (9.6, 11.0), (-6.0, -2.0)
RX_STOP_X = (7.0, 9.4)                  # rear stops, either side of the solder pads
RX_SIDE_L = 2.4
MOTOR_HOLD_L, MOTOR_HOLD_AT = 8.0, 0.27  # hold-down ribs across the gearmotors: length, share of the motor's length from its middle

GREEN, MINT, PLATE, STEEL = "#22d331", "#8cf29a", "#16181a", "#8d8f8c"
YELLOW, BLACK = "#f2c832", "#1b1b1d"
