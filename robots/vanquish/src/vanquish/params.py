"""Vanquish master dimensions, mm. Read off the AWS 76 photo with a solved camera (azimuth 133, elevation 22 deg, 310 mm away);
the scale is the 23 mm motor bell, and the 8 mm M5 nut agrees with it. `U` coordinates run outboard from the centre plane."""
import math

from robot.catalog import find

MOTOR_ID, BATTERY_ID, ESC_ID, RX_ID = "bbb_n10_1000rpm", "lipo_2s_350", "bbb_ant_esc", "malenki_nano"
WMOTOR_ID, SWITCH_ID = "bbb_be1806_2300kv", "switch_bbb_ant_rvrn2"

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 1.4
FLOOR_T = 1.4
LID_T = 1.4
WEB_T = 3.0                       # upright above the deck
FIT = 0.15
GAP = 0.3
RUN = 1.0
EPS = 0.5
BLEND = 1.0                       # inside corners

# ------------------------------------------------------------------------------------------------ weapon stack along X
AXIS_Y, AXIS_Z = 14.6, 41.0
BELL_R = 11.5
BODY_HALF = 9.25                  # CAT: motor face to face / 2
BASE_T = 3.5                      # CAT: stator base
BLADE_T = 4.0
BLADE_X0 = -BODY_HALF + 2.0       # bell stands 2 mm proud of the blade
BLADE_X1 = BLADE_X0 + BLADE_T
BASE_PCD = 12.0
CORE_R = 1.0                      # CAT: motor's own 2 mm shaft
SHAFT_R = 2.5                     # M5
SHOULDER_R, SHOULDER_T = 3.2, 2.0
BEARING_R, BEARING_W = 5.0, 4.0   # MR105
SHAFT_OUT = 23.2                  # threaded end
NUT_AF, NUT_H = 8.0, 5.0          # DIN 985 M5

# ------------------------------------------------------------------------------------------------ uprights
X0_R = BODY_HALF                  # inner face of the right half: the motor base sits on it
X0_L = BODY_HALF + RUN            # inner face of the left half
HEAD_R = 9.0
HEAD_R_T = 5.0                    # right head: motor mount plate
BEAR_IN = BODY_HALF + SHOULDER_T      # inner end of the bearing
BEAR_OUT = BEAR_IN + BEARING_W
HEAD_L_OUT = BEAR_OUT + 1.0
LIP_R = 4.1
NUT_ROOM_R = 6.8
UP_TOE = (7.0, 2.0)
UP_KNEE = (10.0, 15.8)
UP_NECK = (17.0, 33.0)
UP_HEEL = (-18.5, 17.2)
UP_BACK = (-15.5, 27.0)
EAR = (-14.5, 32.0)               # lock pin ear
EAR_R, PIN_R = 3.0, 1.1

# ------------------------------------------------------------------------------------------------ pods
BELLY_Z = 2.0
DECK_Z = BELLY_Z + FLOOR_T
LID_Z0 = 15.8
TOP_Z = LID_Z0 + LID_T
FRONT_Y = 4.0
REAR_Y = -30.5
FORK_FACE = 50.3                  # wall the fork is screwed to
WHEEL_FACE = 45.6                 # wall beside the wheel
CORNER = (45.5, 0.5)              # front corner bevel: starts at x, ends at y
FIN_Y0, FIN_Y1, FIN_X = -9.0, -10.8, 55.0
GUSSET_X = 33.0
STRIP_X = 13.2                    # outer face of the upright web
RAIL_T = 2.2
RAIL_MID = (21.0, 21.5)           # sag point of the swept front rail (outboard x, z)

# ------------------------------------------------------------------------------------------------ drive
WHEEL_R, WHEEL_W = 10.5, 9.4
AXLE_Y, AXLE_Z = -22.8, WHEEL_R
WHEEL_X0 = WHEEL_FACE + RUN
WHEEL_X = WHEEL_X0 + WHEEL_W / 2
HUB_R, BOWL_R, HUB_WEB = 8.0, 6.6, 5.0
BOSS_R = 3.4
MOTOR_L, MOTOR_HW, MOTOR_HH = 24.0, 6.0, 5.0     # CAT
MSHAFT = find(MOTOR_ID).shaft
DSHAFT_R, FLAT_Z = MSHAFT["dia"] / 2, 1.0
MOTOR_X = WHEEL_FACE - WALL - FIT - MSHAFT["at"][0]
MOTOR_BACK = MOTOR_X - 12.75
SLOT_HW = 1.9

# ------------------------------------------------------------------------------------------------ rear beam: battery box, lap joint of the halves
BAT_L, BAT_W, BAT_H = 36.0, 17.0, 11.0
BAT_HX = BAT_L / 2 + FIT                          # end stops
BAT_Y1 = -15.1                                    # front face of the pack, 3 mm behind the blade circle
BAT_Y, BAT_Z = BAT_Y1 - BAT_W / 2, DECK_Z + FIT + BAT_H / 2
LANE_T = 3.4                                      # wire lane behind the pack
BOX_Y1 = BAT_Y1 + FIT + WALL
BOX_Y0 = BAT_Y1 - BAT_W - FIT - LANE_T - WALL
ROOF_Z0 = BAT_Z + BAT_H / 2 + FIT
ROOF_Z1 = ROOF_Z0 + WALL
LAP_Z = 8.8                                       # left half below, right half above
LAP_GAP = 0.1
LANE_RIB_X = 12.0
FLAP_Y = 0.6                                      # the two screw flanges reach forward to here
FLAP_X0, FLAP_X1 = STRIP_X + GAP, BAT_HX
FLAP_T = 2.8                                      # lower flange, heads sunk
FLAP_SCREWS = [((FLAP_X0 + FLAP_X1) / 2, y) for y in (-9.6, -2.6)]
SWEEP_R = 38.2                                    # blade circle plus running clearance

# ------------------------------------------------------------------------------------------------ right pod: weapon ESC, switch
ESC_L, ESC_W, ESC_H = 22.0, 11.0, 4.0
ESC_X, ESC_Y, ESC_Z = 31.2, -8.0, LID_Z0 - FIT - ESC_H / 2
SW_X, SW_Y = 31.0, -7.6
SW_FLANGE_Z, SW_FLANGE_T, SW_LEVER, SW_PINS = 1.75, 0.5, 5.45, 5.75      # CAT, switch frame
SW_L, SW_W, SW_BODY_L, SW_HOLE = 20.0, 5.8, 10.6, 7.5
SW_Z = BELLY_Z + 0.6 + SW_LEVER
SW_SEAT = SW_Z - SW_FLANGE_Z

# ------------------------------------------------------------------------------------------------ left pod: receiver
RX_L, RX_W, RX_H = 23.0, 16.0, 5.0
RX_X, RX_Y, RX_Z = 32.3, -6.6, DECK_Z + FIT + RX_H / 2

# ------------------------------------------------------------------------------------------------ fork plates
FORK_T = 3.0
FORK_X = FORK_FACE + FORK_T / 2
FORK_SCREWS = ((-4.4, 11.3), (-2.8, 6.0))
FORK_TIP_Y = 36.2
FORK_LINE = [(4.6, 17.9), (3.4, 13.6), (4.4, 9.8), (FORK_TIP_Y, 1.5), (FORK_TIP_Y, 0.4), (30.0, 0.4), (8.0, 2.8), (-1.0, 2.8),
             (-6.4, 3.2), (-8.4, 9.0), (-8.2, 14.6), (0.5, 14.6), (2.2, 17.9)]

# ------------------------------------------------------------------------------------------------ hinge lugs under the blade
LUG_X = (12.8, 19.2)              # centres
LUG_T, LUG_R, LUG_HOLE = 2.8, 3.6, 1.1
LUG_Y, LUG_Z = 11.0, 6.4

# ------------------------------------------------------------------------------------------------ fasteners
M2_CLEAR, M2_TAP, M25_CLEAR, M25_TAP = 2.4, 1.6, 2.9, 2.1
INSERT_R, INSERT_L = 1.45, 3.0
BOSS = 3.0
LID_FRONT = {"r": (47.3, -0.4), "l": (35.6, -0.4)}  # as in the photo, not mirrored
LID_REAR = (33.0, REAR_Y - 2.4)
LID_IN = (21.6, -11.4)
HEAD_ROOM_R, HEAD_ROOM_T = 2.1, 1.5
LID_SCREW_L, FORK_SCREW_L, BASE_SCREW_L, SWITCH_SCREW_L = 5.0, 7.0, 6.0, 6.0
PHASE_HOLE = (8.6, 20.8)          # (y, z) where the weapon leads enter the right pod
PHASE_R = 2.2

BLACK, STEEL, BRIGHT, WHITE, DARK = "#17191a", "#55595c", "#b9bec2", "#eef0ea", "#26292b"

# ------------------------------------------------------------------------------------------------ blade outline
# param: organic outline of the real blade traced through the solved camera, (y, z) from the axle; `HEEL` is hidden in the
# photo and set so the blade balances
EDGE = [(-10.6, 34.2), (5.8, 17.6), (10.4, 12.6), (13.5, 7.0), (14.5, 2.0), (14.0, -3.5), (15.0, -8.0), (19.4, -14.2)]
BELLY = [(19.4, -14.2), (14.3, -20.0), (7.5, -23.6), (0.6, -25.0)]
HEEL = [(0.6, -25.0), (-6.0, -21.5), (-11.6, -15.5), (-15.4, -8.0), (-16.6, 0.0), (-15.8, 6.0)]
NAPE = [(-15.8, 6.0), (-13.4, 10.6), (-9.9, 15.0), (-9.6, 19.5), (-12.0, 24.6), (-16.4, 28.8)]
TIP = [(-16.4, 28.8), (-17.6, 31.0), (-16.6, 33.0), (-13.7, 34.6), (-10.6, 34.2)]
# param: end


def polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)
