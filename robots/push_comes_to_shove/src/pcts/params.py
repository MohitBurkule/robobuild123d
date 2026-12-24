"""Push Comes to Shove: named dimensions (mm). Shape numbers come from the two-photo camera solve in
reference/cameras.json; the scale (1 unit = 1 mm) comes from the M3 nuts and the N20 motor blocks in the photos."""
import math

# ---- outline: side plates are parallelograms leaning back, so front and rear plates are the same part turned over
HALF_W = 50.0               # outer faces of the side plates
SIDE_H = 27.0
LEAN = 17.0                 # how far the top is set back from the bottom
FRONT_Y = 67.0              # bottom front corner
BASE_L = 119.0              # bottom edge length
WHEEL_D = 33.0
BELLY = 2.5                 # side plates' lower edge above the ground

SIDE_T, FLOOR_T, TOP_T, WEDGE_T = 1.5, 1.0, 1.0, 1.0
FIT = 0.1
CUT_R = 0.6
EPS = 0.05

AXLE_Z = WHEEL_D / 2
Z0, Z1 = BELLY, BELLY + SIDE_H
FLOOR_Z = Z0 + FLOOR_T      # what stands on the floor plate stands here
REAR_Y = FRONT_Y - BASE_L
MID = (FRONT_Y - (BASE_L + LEAN) / 2, (Z0 + Z1) / 2)   # half-turn centre of the whole outline
INNER_X = HALF_W - SIDE_T - FIT                      # outer face of every folded tab

# ---- wheels
WHEEL_Y = {"f": 33.0, "b": -28.5}
WHEEL_X0, WHEEL_W = 33.5, 9.0
WHEEL_X = WHEEL_X0 + WHEEL_W / 2
RIB_N, RIB_H = 36, 0.8
TYRE_T = 2.4
HUB_R = WHEEL_D / 2 - TYRE_T
RIM_T, BOSS_R, WEB_T = 1.2, 3.6, 1.6
WINDOW_N, WINDOW_R0, WINDOW_R1, SPOKE_W = 6, BOSS_R + 1.4, HUB_R - RIM_T - 1.2, 2.4

# ---- floor and top: a cross, the wheels stand in its four corners
TONGUE_W2 = 32.0
WING_Y = (-12.0, 20.0)
TAB_Y = {"top": 3.0, "floor": -1.6}    # centre of the folded tab and its screw
TAB_W2 = 5.0
TAB_Z = {"top": Z1 - 6.6, "floor": Z0 + 6.6}
TAB_EDGE = 3.0              # tab beyond the screw centre

# ---- front and rear plates, in the slope's own frame: s up the slope, n into the robot
SLOPE = math.hypot(LEAN, SIDE_H)
S_DIR = (-LEAN / SLOPE, SIDE_H / SLOPE)
N_DIR = (-S_DIR[1], S_DIR[0])
WEDGE_W2 = HALF_W + 0.2
TIP_GAP = 0.5               # front edge above the ground
WEDGE_S0 = (TIP_GAP - Z0) / S_DIR[1]
WEDGE_S1 = SLOPE + 0.6
EAR_S = (8.5, 25.5)
EAR_HOLES = (12.8, 21.2)
EAR_N, EAR_EDGE = 5.0, 3.2

# ---- hardware
M2_CLEAR, M2_NUT_H, M2_NUT_AF = 2.2, 1.6, 4.0
FACE_CLEAR, FACE_CSK_D, FACE_CSK_DEPTH = 1.8, 3.3, 0.75    # M1.6 countersunk into the gearbox face

# ---- gearmotor and its white block
MOTOR_ID = "bbb_n10_1000rpm"
GB_FACE, GB_L, CAN_BACK = 11.25, 9.0, 12.75
GB_W, GB_H = 12.0, 10.0
BUSH_R, SHAFT_R, FLAT_Z = 2.0, 1.5, 1.0
BORE_FIT = 0.05
NOTCH_TURN = 30.0
SOFT_R = 1.15
BLOCK_X0, BLOCK_X1 = 4.5, 32.0
CHEEK_T, BLOCK_WALL = 1.6, 1.2
BLOCK_AIR = SOFT_R + EPS
MOTOR_X = BLOCK_X1 - CHEEK_T - GB_FACE - EPS
BLOCK_TOP = AXLE_Z + GB_H / 2 + 0.6 + BLOCK_WALL
BLOCK_W2 = GB_W / 2 + BLOCK_AIR + BLOCK_WALL
FACE_SCREW = 4.5
EAR_T, EAR_R = 2.5, 3.6
EAR_X = 15.0
EAR_OFF = BLOCK_W2 + SOFT_R + M2_NUT_AF / math.sqrt(3) + 0.2

# ---- electronics
GAP = 0.15
BAY_Y = 2.25
BATTERY_ID, BAT = "lipo_2s_180", (28.0, 18.0, 10.0)
RX_ID, RX = "malenki_nano", (16.0, 23.0, 5.0)        # turned a quarter: leads leave front and rear
BAT_X, RX_X = -15.0, 9.4
SWITCH_ID = "switch_bbb_ant_rvrn2"
SW_X, SW_Y = 25.5, BAY_Y
SW_FACE, SW_HOLE, SW_FLANGE_T = 2.25, 7.5, 0.5
SW_PAD = 1.5                # printed pad under the switch: its lever stays above the ground when the tyres squash
SW_PAD_W2 = 4.2
SW_Z = FLOOR_Z + SW_PAD + SW_FACE
LEVER = (7.0, 4.2)

# ---- printed cradle over battery and receiver
CR_WALL = 1.2
CR_DECK = 1.2
CR_EAR_T = 2.5
FOOT_GAP = 0.05
CR_X0 = BAT_X - BAT[0] / 2 - GAP - CR_WALL
CR_X1 = RX_X + RX[0] / 2 + GAP + CR_WALL
CR_EAR_X = CR_X0 - 5.0       # screw ear on the left, room for a nut spinner beside the battery; the switch screws hold the right
CORNER = 1.2                # pocket corners stay open this far: a square pack needs no notch in the print
BAT_PLUG_W, RX_POST_W = 10.0, 3.0



def slope(s, n=0.0):
    """(y, z) of the point s up the front slope and n into the robot."""
    return (FRONT_Y + s * S_DIR[0] + n * N_DIR[0], Z0 + s * S_DIR[1] + n * N_DIR[1])


def turned(p):
    """The same point on the rear plate."""
    return (2 * MID[0] - p[0], 2 * MID[1] - p[1])
