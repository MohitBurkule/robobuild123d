"""Master dimensions of Sawcon.

Frame: +x = robot's right, +y = forward, +z = up, floor z = 0, y = 0 roughly the middle of the lids.

Outside sizes come from one camera solve over two photos of the same build (aws67 and aws66, 45 landmarks, about 5 px
error on 1400 px), scaled so the lid screws are M2 button heads. Sizes marked (choice) cannot be seen in any photo.
"""

from __future__ import annotations

import math

from robot.cad.chassis import Gearmotor, Pack, Servo

# --- Bought parts, by catalogue id: the pods' seats and the spec follow (robot/cad/chassis) -------------------------
MOTOR = "n10_2200rpm_6v"
BATTERY = "lipo_2s_180"
SERVO = "servo_cs07"
RX = "malenki_nano"
WESC = "bbb_ant_esc"
MOT, SWING_SERVO = Gearmotor.of(MOTOR, lying=False), Servo.of(SERVO, (90, 0, -90))
PACK, RX_BOARD, ESC_BOARD = Pack.of(BATTERY, 90), Pack.of(RX), Pack.of(WESC, 180)

# --- Fits -----------------------------------------------------------------------------------------------------------
RUN = 0.12               # radial running clearance of a bore on its axle
SEAT_GAP = 0.05          # a seat stops this far short of the part it carries
FIT = 0.15               # snug print clearance per side
ROOT_R = 1.05            # blend in loaded inside corners
FAR = 120.0              # past every face of the robot
LIMIT = 150.0            # antweight rules: grams, and mm square

# --- Tub: two pods, a cross box between them and a nose that carries the plough -------------------------------------
WALL = 1.4               # (choice)
FLOOR = 1.2              # (choice)
Z_BELLY = 3.0            # (choice) ground clearance
Z_FLOOR = Z_BELLY + FLOOR
Z_DECK = 19.5            # tub rim, under the lids
LID_T = 1.5
Z_TOP = Z_DECK + LID_T
POD_X = 40.5             # pod outside, beside the wheels
Y_REAR = -44.0
Y_FRONT = 35.0
CHANNEL_X = 8.9          # half width of the front channel, between the ears
SLOT_X = 11.2            # half width of the rear slot the blade hangs in
STEP_Y = -3.1             # the pods widen toward the channel from here forward
CROSS_Y = (-13.4, 6.2)   # cross box that joins the pods
IN_X = POD_X - WALL
IN_REAR, IN_FRONT = Y_REAR + WALL, Y_FRONT - WALL
TUNNEL = ((-6.7, CROSS_Y[1] - WALL), (Z_FLOOR, 14.5))      # wires cross from pod to pod in it

TUNNEL_LOW = ((CROSS_Y[0] + WALL, -5.9), (Z_FLOOR, 8.0))      # lower lane under the rear lid posts

# side bulges between the wheels
BULGE_X, BULGE_TOP_X = 48.0, 43.2
BULGE_TOP_Y = (-23.0, 15.6)
BULGE_Y = (-19.0, 8.0)
BULGE_Z = 10.0           # the outer face is upright below this, slopes in above
BULGE_ROOT_X = 36.0

# --- Wheels ---------------------------------------------------------------------------------------------------------
WHEEL_R = 12.0
WHEEL_X1 = 50.0
WHEEL_X0 = 41.7
FRONT_Y, REAR_Y = 29.0, -37.2
RIM_R = 9.4
LIP_R, LIP_T = 10.4, 0.9
HUB_BOSS_R, IDLE_BOSS_R = 3.3, 4.1
RIM_T = 1.6
WEB_T = 1.6
SPOKES = 5
SPOKE_HALF_W = 1.3
SPOKE_DISH = 0.8         # spokes sit this far in from the rim face
SPOKE_T = 3.0
TREAD_N, TREAD_H, TREAD_FILL, TREAD_DRAFT = 36, 0.9, 0.27, 0.03
HUB_STEP = 0.7           # boss toward the pod keeps the tyre off the wall

# rear wheels sit on N10 gearmotors, front wheels run free on headed axles (choice)
MOTOR_HALF_Y, MOTOR_HALF_Z = MOT.width / 2, MOT.height / 2
MOTOR_SLIP = 0.3                          # play in front of the gearbox
MOTOR_X = IN_X - MOTOR_SLIP - MOT.face
SHAFT_R, D_FLAT, SHAFT_END = MOT.shaft_r, MOT.flat, MOTOR_X + MOT.tip + 0.2
SHAFT_SLOT = 0.4                          # room round the shaft in its slot
MOTOR_RIBS = (3.0, 15.0)                  # rib positions from the tail
AXLE_BOSS_R, AXLE_IN, AXLE_STEP = 3.4, 33.0, 0.8
AXLE_HEAD_R, AXLE_HEAD_T, AXLE_HEAD_SINK = 2.6, 1.2, 0.45
AXLE_POCKET_R, AXLE_POCKET = 3.1, 0.6

# --- Arm pivot and gear pair ----------------------------------------------------------------------------------------
PIVOT_Y, PIVOT_Z = 25.6, 27.3
EAR_R, EAR_T = 9.4, 4.4
PIN_R = 1.5
PIN_END = CHANNEL_X + EAR_T + 3.4
NUT_T = 2.4                               # M3 nut on each end of the pivot stud
GEAR_M, ARM_TEETH, PINION_TEETH = 1.0, 18, 17
GEAR_C = GEAR_M * (ARM_TEETH + PINION_TEETH) / 2
SERVO_Z = Z_DECK - 1.0 - 6.0
PINION_Y = PIVOT_Y - math.sqrt(GEAR_C ** 2 - (PIVOT_Z - SERVO_Z) ** 2)
PINION_X = (0.8, CHANNEL_X + WALL - 0.2)
PINION_TOOTH_X1 = 7.9
PINION_NECK_R = 4.0
SWING = 145.0

# --- Arm ------------------------------------------------------------------------------------------------------------
ARM_X = (0.4, 8.1)
SPOOL_X0, SPOOL_R = -8.1, 5.2
HUB_Y, HUB_Z = -44.0, 38.0
HEAD_X1 = 9.4                             # outer face of the motor cup
CUP_FLOOR = 2.6
CUP_R, HEAD_R = 10.2, 11.7
ARM_TOP = [(-42.0, 49.2), (-22.0, 41.4), (-6.0, 35.4), (12.0, 34.0)]
ARM_BOTTOM = [(12.0, 22.4), (-3.0, 23.0), (-20.0, 27.0), (-36.0, 28.6)]
ARM_WINDOW = [(-17.5, 30.6), (-17.5, 35.6), (-9.0, 32.6), (-3.0, 30.8), (-3.0, 27.0), (-9.0, 28.0)]
ARM_LEAD = (3.2, (-13.0, 33.0), (-44.0, 45.0))           # channel for the motor leads: width, both ends (y, z)
ARM_WEB = 1.6                             # web left behind the window

# --- Weapon motor, blade ---------------------------------------------------------------------------------------------
MOTOR_BASE = 6.0                          # catalog tc1404: base / bell face from its origin
WM_X = HEAD_X1 - CUP_FLOOR - MOTOR_BASE
BLADE_T = 3.0
BLADE_X1 = WM_X - MOTOR_BASE - 0.03
BLADE_X0 = BLADE_X1 - BLADE_T
CAP_R, CAP_T = 5.2, 1.0                   # steel washer under the blade screws
STATOR_BC_R, BELL_BC_R = 4.5, 2.5         # tc1404 drawing: 4 x M2 on 9 mm (base) and on 5 mm (bell)
# blade outline round the spin axis, (y, z) from it, traced from the photo in the blade's plane
BLADE_SHIFT = (2.5, 1.0)                  # best fit of the axis in the photo, within the camera's ~2.5 mm depth error
BLADE_OUT = [(-11.0, 17.2), (1.0, 16.6), (11.0, 12.6), (15.0, 8.2), (17.0, 2.0), (16.3, -5.0), (14.0, -10.0),
             (6.0, -19.2), (-0.8, -22.2), (-24.6, -17.0), (-28.8, -15.6), (-33.6, -12.8), (-34.2, -8.4), (-26.6, -5.0),
             (-15.8, 10.4)]
BLADE_ROUND = 1.0
BLADE_RIM = 3.0
BLADE_RIM_REAR = 2.5                      # the photo's rim is thinner behind BLADE_REAR_Y
BLADE_REAR_Y = -9.0
LOCK_POST, LOCK_FINGER = (22.0, -6.0), (7.0, -10.5)      # (y, z) from the spin axis; the finger then moves up to the blade
LOCK_R, LOCK_LINK_HALF, LOCK_T = 1.5, 1.9, 1.6

# --- Plough: bent plate -----------------------------------------------------------------------------------------------
PLOUGH_T = 1.0
PLOUGH_LOW = (52.0, 1.1)                  # front lower edge (y, z)
PLOUGH_TOP = (36.1, 28.0)
PLOUGH_BOTTOM_X, PLOUGH_NOTCH_X, PLOUGH_TIP_X = 36.0, 9.9, 55.2
PLOUGH_TIP_Y, PLOUGH_TIP_Z = 46.6, 7.6
PLOUGH_SHOULDER_X = 16.0                  # the top edge starts to fall here
PLOUGH_CREASE_TOP = (43.8, 15.6)          # (x, z)
PLOUGH_NOTCH_Z = 13.6
PLOUGH_SCREW = (21.6, 10.3)                # (x, z)
NOSE_X = 31.0                             # nose half width behind the plough
NOSE_TOP_Z = 15.5
NOSE_BAR = (4.0, 12.6)                    # bar across the channel: depth, top z
BOSS_R = 3.2

# --- Electronics (choice) ----------------------------------------------------------------------------------------------
SERVO_HALF_H, SERVO_HALF_L, SERVO_HALF_T = (v / 2 for v in SWING_SERVO.body.size)
SERVO_EAR = SWING_SERVO.ears[1].hi[1]
SERVO_EAR_Z = -SWING_SERVO.ears[0].hi[0], -SWING_SERVO.ears[0].lo[0]
SERVO_OFF = 5.5                           # output shaft off the body centre
SERVO_X = CHANNEL_X + WALL + 0.1 + SERVO_HALF_H
SERVO_Y = PINION_Y - SERVO_OFF
RX_HALF, ESC_HALF, BAT_HALF = (tuple(v / 2 for v in p.size) for p in (RX_BOARD, ESC_BOARD, PACK))
RX_AT = [25.85, -22.4, Z_FLOOR + SEAT_GAP + RX_HALF[2]]
ESC_AT = [28.7, -7.35, Z_FLOOR + SEAT_GAP + ESC_HALF[2]]
BAT_AT = [-27.0, -16.0, Z_FLOOR + SEAT_GAP + BAT_HALF[2]]      # its long side runs front to rear
SWITCH_AT = [-22.5, 8.0, Z_DECK - 1.45 - 2.25]
SWITCH_PITCH, SWITCH_EAR_Z, SWITCH_EAR_T = 7.5, 2.25, 0.5

# --- Lids ---------------------------------------------------------------------------------------------------------------
LUG_OUT = 1.0                             # the rear lid screws stand this far behind the pods
LID_SCREWS = [(14.6, -10.4), (14.6, Y_REAR - LUG_OUT), (37.0, Y_REAR - LUG_OUT), (42.0, -9.8)]
LUG_R = 2.7
POST_R = 2.1                              # posts inside the pods, slim so the saw ESC fits between them
LID_INNER_X = CHANNEL_X + EAR_T + 0.4     # edge beside the ears
LID_EAR_Y = 10.0                          # the lid steps out round the ear from here forward
LEVER_SLOT = ((-24.8, -20.2), (4.6, 12.0))
STATOR_LEN, BLADE_LEN = "M2x6", "M2x6"

ORANGE, WHITE, BLACK, STEEL, DARK = "#f47a1c", "#dfddd8", "#1c1d21", "#8c9096", "#4a4c58"


def plough_y(z):
    """Front face of the plough's flat middle at height z."""
    (y0, z0), (y1, z1) = PLOUGH_LOW, PLOUGH_TOP
    return y0 + (y1 - y0) * (z - z0) / (z1 - z0)


_dy, _dz = PLOUGH_LOW[0] - PLOUGH_TOP[0], PLOUGH_TOP[1] - PLOUGH_LOW[1]
PLOUGH_N = (0.0, _dz / math.hypot(_dy, _dz), _dy / math.hypot(_dy, _dz))      # outward normal of the flat middle

WM_SHAFT_R = 1.0                          # clearance for the motor's 1.5 mm shaft end
BLADE_BLEND = 1.5
LOCK_GAP, LOCK_OUT = 0.8, 0.6

# --- Print and fit details ------------------------------------------------------------------------------------------------
BED_TOP = 3.0            # motor cradle walls reach this far above the shaft
TERMINAL_GAP = 4.0
POST_DROP = 0.0          # servo posts end level with the rim, the lid closes their slots
SERVO_RIBS = (SERVO_X - 3.0, SERVO_X + 7.0)
SERVO_BACK_TRIM = 5.0
FENCE_TRIM, FENCE_Z = 2.5, 8.2
STUB_HALF = 1.3                           # receiver end stops stand between its solder pads
NOSE_LIP = 1.2                            # upright lower edge of the nose
PRESS = 0.0                              # wheel bore under the motor shaft, per side
SWITCH_POST_HALF, SWITCH_POST_IN = 2.4, 1.8
BOSS_L = 9.8
LUG_L = 12.0
NECK_GAP = 1.0
LEAD_HOLE = (-5.0, 11.0)                  # (x, z) hole in the front of the cross box for the weapon leads
LEAD_R = 2.0
LID_INSET, LID_CORNER_R = 0.4, 1.05
PAD_T, PAD_L = 1.4, 7.0                  # lid ribs that press the loose parts down
PLOUGH_SHOULDER_DROP = 0.6
PLOUGH_BEND_R = 2.5
PLOUGH_TIP_CUT = 2.0
TAB_HALF = (2.6, 2.6, 10.0)              # red guard: half x, half y, height over the lid
TAB_Y = 15.8
TAB_PEG = (2.0, 1.5)                      # half sizes of its peg in the lid
STATOR_SCREWS, BELL_SCREWS = 4, 2       # four button heads would touch on the bell
PILOT_SPARE = 0.3                         # pilots run on past the screw tip
PLOUGH_MATERIAL = "titanium"
LEAD_VIA = [[SLOT_X, -7.4, 6.0], [LEAD_HOLE[0], CROSS_Y[1] - 3.0, LEAD_HOLE[1]], [LEAD_HOLE[0], CROSS_Y[1] + 1.0, LEAD_HOLE[1]], [-4.0, 16.0, 33.0], [-1.2, -4.0, 34.0], [ARM_X[0] + 3.0, *ARM_LEAD[1]], [ARM_X[0] + 3.0, -26.0, 38.0]]
EAR_LEDGE_Z = SERVO_Z + SERVO_HALF_T + 2 * FIT      # the ear overhangs the servo from here up
BLADE_TOOTH = 12                          # index of the hooked spur in the outline
BLADE_TAB_GUESS = (7.0, 0.5)              # half-width mm, direction rad
BLADE_TAB_RANGE = ([6.0, -1.5], [16.0, 1.5])
BLADE_BALANCE = 0.01                      # mm the mass centre may miss the axis
BLADE_TOL = 0.01
# (y, z) of each wire where it passes the windows between the pods
LANES = {"w_sw_wesc": (-10.8, 5.6), "w_sw_rx": (-8.9, 5.2), "w_ml": (-9.0, 6.9)}
CORBEL_Z = 12.5                           # the lid posts inside the pods start here at their tip and lean on the wall below
WEB_R = 1.2                               # corner radius of the rooms beside the web
WEB_X = POD_X - 0.55                      # the web stops here so the saw ESC lifts past it
WEB_Z = 10.5                              # underside of the web that holds the outer lid screw
