"""Master dimensions of Auger The Top (mm). +x robot right, +y forward, +z up, floor z = 0.

Sizes come from a perspective camera fitted to 30 points of the AWS 72 photo (camera azimuth ~150, elevation ~35),
scaled by the 18.2 mm can of the 1404 motor. Everything else is a relation of these masters.
"""

# --- running gear -------------------------------------------------------------------------------------------------
WHEEL_R, WHEEL_W = 15.0, 8.0            # wheel_30x8
AXLE_Y, AXLE_Z = -11.8, WHEEL_R
WHEEL_GAP = 1.0                         # wheel to pocket, sideways
TREAD_GAP = 1.5                         # wheel to pocket, front and rear
GM_FACE, GM_BACK = 11.25, -12.75        # N10 gearmotor: gearbox face / rear terminals from its origin
GM_Y, GM_Z = 12.0, 10.0                 # gearmotor section

# --- tub ----------------------------------------------------------------------------------------------------------
WALL, FLOOR, DECK = 1.6, 1.2, 1.5
Z_BOT, Z_DECK = 3.0, 24.0               # belly and top of the deck
Y_REAR, Y_FRONT = -31.0, 15.0
X_WELL = 35.0                           # inner wall of the wheel pocket (wheel side)
X_WHEEL = X_WELL + WHEEL_GAP + WHEEL_W / 2
X_CAP_IN = X_WHEEL + WHEEL_W / 2 + WHEEL_GAP
CAP_T = 2.0
X_CAP = X_CAP_IN + CAP_T                # half width of the robot
Z_IN = Z_BOT + FLOOR                    # tub floor, inside
Z_RIM = Z_DECK - DECK                   # the deck sits on the tub walls
FIT = 0.25                              # printed pocket clearance per side
MOTOR_X = X_WELL - WALL - GM_FACE - 0.1

# --- end caps and fork bosses (same stadium height: the cap is the outer boss run back past the wheel) ------------
BOSS_R = 10.6
BOSS_Z = Z_BOT + BOSS_R - 0.4
BOSS_Y = 22.5                           # clamp bolt of the forks
BOSS_W = 14.0
CAP_Y0 = -31.5
FORK_X = (X_CAP - BOSS_W / 2, 17.5)     # outer, inner fork plane

# --- forks --------------------------------------------------------------------------------------------------------
FORK_T = 1.5
FORK_TIP_Y, FORK_BARB_Y = 67.0, 53.5
FORK_SHANK, FORK_BARB = 3.6, 6.0
FORK_SLOT_ROOF = BOSS_Z + 4.0
FORK_SIDE = 0.1

# --- servo and arm pivot ------------------------------------------------------------------------------------------
PIVOT_Y, PIVOT_Z = -10.0, 40.0
SPLINE_OFF = 6.0                        # output spline from the middle of the 23 mm servo body (SG90 class)
SERVO_FACE_X = -14.0                    # output face, looking at the robot's left
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7
EAR_L, EAR_T, EAR_Z = 32.0, 2.5, 6.9    # mounting ears: length, thickness, height above the body centre
EAR_PITCH = 27.5
SERVO_X = SERVO_FACE_X + SERVO_H / 2
SERVO_Y = PIVOT_Y + SPLINE_OFF
EAR_X = SERVO_X - EAR_Z                 # middle of the ears
BOX_X0, BOX_X1 = EAR_X - EAR_T / 2 - 1.2, 15.5
BOX_Y0, BOX_Y1 = SERVO_Y - EAR_L / 2 - 4.0, SERVO_Y + EAR_L / 2 + 1.6
BOX_Z1 = PIVOT_Z + SERVO_W / 2 + 2.0
BOX_WALL = 1.4
PIN_R = 1.5                             # idler pin of the right arm plate

# --- arm (r, h) = (forward, up) from the pivot, traced from the photo ----------------------------------------------
ARM_IN, ARM_T = 19.5, 2.5               # inner face and thickness of each arm plate
MOTOR_R = 75.0                          # motor axis ahead of the pivot
HEAD_TOP, HEAD_T = 55.0, 4.0            # motor plate: top face above the pivot, thickness
ARM_OUTLINE = ((-1.5, -8.0), (57.5, 41.0), (72.5, 44.5), (72.5, 54.0), (69.0, 56.5), (59.0, 55.5),
               (47.0, 66.5), (43.0, 66.0), (43.5, 54.0), (40.5, 46.0), (-6.0, 4.0))
FIN_HOLE = ((47.0, 48.0), (47.0, 60.0), (55.5, 52.0))
HEAD_SCREWS = ((61.5, 48.5), (68.0, 48.5))
HORN_SCREWS = (7.5, 16.0)               # along the plate from the pivot
HORN_DIR = (0.7695, 0.6386)               # unit vector along the plate
TIES = (24.0, 44.0)                     # yellow ties, distance along the plate
LEAD_HOLE = (-13.5, -4.5, 25.2, 32.0)    # y0, y1, z0, z1: weapon leads leave the servo box under the servo
ARM_MIN, ARM_MAX = -34.0, 90.0          # joint travel about +x: bit tip on the forks .. arm upright

# --- motor and bit ------------------------------------------------------------------------------------------------
HEAD_BOT_Z = PIVOT_Z + HEAD_TOP - HEAD_T
STATOR_BACK, BELL_FACE, SHAFT_L = 6.0, 6.0, 4.0     # 1404: base back / bell face from its origin, free shaft
MOTOR_Y, MOTOR_Z = PIVOT_Y + MOTOR_R, HEAD_BOT_Z - STATOR_BACK
BIT_R, BIT_L, BIT_TIP = 1.5, 32.0, 5.0
STATOR_PCR = 4.5                        # 4 x M2 on 9 mm

# --- electronics --------------------------------------------------------------------------------------------------
BAT = (36.0, 17.0, 11.0)
BAT_AT = (0.0, Y_FRONT - WALL - FIT - BAT[1] / 2, Z_IN + 0.1 + BAT[2] / 2)
RX, ESC = (23.0, 16.0, 5.0), (22.0, 11.0, 4.0)
RX_AT = (0.0, BAT_AT[1], BAT_AT[2] + BAT[2] / 2 + 0.3 + RX[2] / 2)
ESC_AT = (-25.0, -1.4, Z_IN + 0.1 + ESC[2] / 2)
SWITCH_X, SWITCH_Z = 0.0, 13.0
SWITCH_FACE = 2.25                      # flange top above the switch origin
DECK_SCREWS = ((32.6, 12.6), (31.0, -27.6))

GREEN, MINT, PLATE, STEEL = "#22d331", "#8cf29a", "#16181a", "#8d8f8c"
YELLOW, BLACK = "#f2c832", "#1b1b1d"
