"""Blue Terror numbers: X robot right, Y forward, Z up, floor Z = 0, middle axle at Y = 0. Units mm and degrees.

PHOTO: solved from the one wiki photo (aws72) with a pinhole camera, see SOLVE.md. CAT: catalogue.
Everything else is a relation or a print / fit rule.
"""
import math

from robot import shapes
from robot.catalog import find


def size(cid):
    b = shapes.to_solid(find(cid).shape).bounding_box().size
    return b.X, b.Y, b.Z


MOTOR_ID, BATTERY_ID, ESC_ID = "n10_2200rpm_6v", "lipo_2s_180_turnabot", "malenki_nano"
SWITCH_ID, INSERT_ID = "switch_bbb_ant_rvrn2", "heatset_m2"
BLUE, CLEAR, BLACK, RUBBER, TAPE, INK, FOAM = "#0f7fe0", "#cfe3dc", "#1d1e20", "#2a2b2d", "#15181a", "#1f5fd0", "#3a3d42"

# ---------------------------------------------------------------------------------------- print and fit rules
EPS = 0.05
ROOT = 0.5                      # how far an added feature runs into what it grows from
FAR = 200.0
WALL, FLOOR_T, RIB = 1.6, 1.2, 1.4
FIT = 0.2                       # printed part next to a printed part
SNUG = 0.35                     # room round a square bought part
SOFT_R = 1.1                    # inside corners

# ---------------------------------------------------------------------------------------- box and lid (PHOTO)
BOX_HW, BOX_Y0, BOX_Y1 = 34.0, -35.6, 54.2
BELLY_Z, LID_TOP, LID_T = 3.0, 26.7, 1.0
RIM_Z = LID_TOP - LID_T
DECK_Z = BELLY_Z + FLOOR_T
LID_R = 2.0
LID_X, LID_YR, LID_YF = 30.7, -31.0, 47.2                       # five lid screws: four corners and the middle of the rear
FRONT_TOP = 21.4                                                # the front wall stops below the lid, the pack shows in the gap
NOSE_R = 6.0                                                    # its lower edge is rounded like a beam

# ---------------------------------------------------------------------------------------- scoop (PHOTO)
SCOOP_T, SCOOP_HW = 2.0, 50.8
SCOOP_RIDE = 0.3                                                # its lower edge clears the floor
SCOOP_TOP, SCOOP_TIP = (59.9, 24.8), (83.1, SCOOP_RIDE + 0.72 * SCOOP_T)       # (y, z) of the outer face
SCOOP_S = (0.18, 0.57)                                          # screws, as a share of the way down
LUG_X0, LUG_X1 = 25.6, BOX_HW                                   # printed lugs that carry it
FLAP_SPLAY = 18.0                                               # the side flaps stand this far off square
FLAP_BACK = 20.0                                                # floor length of a flap
FLAP_TOP = 5.0                                                  # back edge starts this far below the top corner
FLAP_HEEL, FLAP_KNEE = (0.85, 0.3), (0.75, 9.0)                 # lower rear corner (share of the length, lift) and knee of the back edge
FLAP_LIFT, FLAP_R, FLAP_NECK = 3.0, 2.0, 0.1
TOE_X, TOE_Z = 43.5, 10.0                           # foot of the lug runs outwards behind the sheet and carries its corner
BLUNT = 1.2                                                     # thinnest end of a printed wedge
SCREW_X = (LUG_X0 + LUG_X1) / 2 + 0.6
S_LEN = math.hypot(SCOOP_TIP[0] - SCOOP_TOP[0], SCOOP_TIP[1] - SCOOP_TOP[1])
S_DIR = tuple((b - a) / S_LEN for a, b in zip(SCOOP_TOP, SCOOP_TIP))
S_OUT = (-S_DIR[1], S_DIR[0])                                   # outward normal

# ---------------------------------------------------------------------------------------- wheels and axles (PHOTO)
WHEEL_R, WHEEL_X0, WHEEL_X1 = 16.4, 39.0, 49.8
AXLE_Z, AXLE_F, AXLE_R = WHEEL_R, 39.8, -42.2
AXLES = {"f": AXLE_F, "m": 0.0, "r": AXLE_R}
RIBS, RIB_H, TYRE_T = 40, 1.1, 2.1                              # square cross ribs
HUB_R, HUB_T, PLATE_T = WHEEL_R - TYRE_T, 0.95, 1.2
BORE_R, TUBE_T = 5.6, 1.0                                       # open middle of the outer face
BOSS_R, NECK_X, NECK_RISE = 3.6, 40.9, 3.0                      # boss widens to the open tube
RUN = 0.8                                                       # hub to box
HUB_X0 = BOX_HW + RUN
PEG_N, PEG_EVERY = 9, 3
PEG_R, PEG_RND, PEG_T, PEG_W = 10.6, 1.6, 1.0, 3.0              # ring of three round and six flat pegs on the inside
SHAFT_R, FLAT_Z = 1.5, 1.0                                      # CAT: D shaft of the gearmotor
AXLE_D, AXLE_L, AXLE_BORE = 3.0, 16.0, 0.3                      # front wheels turn on a fixed M3 screw
SEAT_X, SEAT_R = 42.2, 1.1                                      # floor of the open middle: head of the axle screw, end of the motor shaft
RING_R, RING_GAP = 2.4, 0.08                                    # the boss of a free wheel runs on this small end against the box

# ---------------------------------------------------------------------------------------- motors
MOTOR_FACE, MOTOR_BACK, GEARBOX_L = 10.55, 10.55, 9.1           # CAT
MOTOR_W, MOTOR_H = 12.0, 10.0                                   # CAT, lying flat
MOTOR_GAP = 0.1                                                 # screwed part above the motor
MOTOR_X = BOX_HW - WALL - SNUG - MOTOR_FACE
MOTOR_TOP, MOTOR_BOTTOM = AXLE_Z + MOTOR_H / 2, AXLE_Z - MOTOR_H / 2
GEAR_X0 = MOTOR_X + MOTOR_FACE - GEARBOX_L - SNUG               # inner end of the gearbox
CAN_X0 = MOTOR_X - MOTOR_BACK                                   # inner end of the can
SEAT_HW, SEAT_XS = 3.4, (CAN_X0 + 3.0, MOTOR_X + MOTOR_FACE - 3.0)           # two ribs carry each motor
STOP_DROP = 3.0                                                 # nose of the clamp and cap behind the can: the motor cannot walk inwards
BAY_HALF = MOTOR_W / 2 + SNUG
SHAFT_ROOM = 2.2                                                # half width of the slot round shaft and collar
POST_HW, POST_HL = 4.0, BAY_HALF                                # post between the two motors of a row, carries the clamp screws
POST_SCREW = 3.2
CLAMP_T, CLAMP_W, CLAMP_END = 2.4, 12.0, 3.0
M2_CLEAR, M2_HEAD, M2_K = 2.4, 3.5, 1.3
INSERT_R, INSERT_L, INSERT_BOSS = 1.45, 3.0, 3.0
POST_Z = MOTOR_TOP + MOTOR_GAP

# ---------------------------------------------------------------------------------------- rear cap with its two ears (PHOTO)
CAP_AIR = (0.5, 0.75)                                           # more room at the gearbox, so that the roof's corners can be round
BAY_Y0 = AXLE_R - BAY_HALF - CAP_AIR[1] - WALL                               # back wall of the rear motor bay
EAR_X0, EAR_TOP, EAR_R = 20.5, 24.0, 2.0
CAP_Z = AXLE_Z                                                  # split line of the motor bay
ARCH_R = 9.2                                  # round roof over the motor cans
CAP_GAP = 0.6                                                   # cap to the box's rear wall
CAP_TOP = POST_Z + WALL                                         # flat roof, carries the two screw heads

# ---------------------------------------------------------------------------------------- electronics
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
ESC_L, ESC_W, ESC_H = size(ESC_ID)
BAT_X, BAT_Y = 0.0, BOX_Y1 - WALL - SNUG - BAT_W / 2             # against the front wall
BAT_SHELF, STOP_L = 9.4, 6.0                                                # pack stands high, right under the lid as in the photo
BAT_Z = BAT_SHELF + BAT_H / 2
SW_FLANGE_L, SW_FLANGE_T, SW_FLANGE_Z = 20.0, 0.5, 1.75   # CAT
SW_HOLE, SW_LEVER = 7.5, 5.45                                   # CAT
SW_SEAT = BELLY_Z + 0.5 + SW_LEVER - SW_FLANGE_Z - SW_FLANGE_T  # the lever tip stays inside the belly
SW_Z = SW_SEAT + SW_FLANGE_Z + SW_FLANGE_T
SW_X, SW_Y = -16.0, 18.6
SW_BLOCK_W, SW_MARGIN, SW_SLOT = 7.6, 1.2, (10.0, 5.0)
PAD = (24.0, 8.0)
ESC_X, ESC_Y, ESC_Z = 13.0, 18.6, DECK_Z + 0.45 + ESC_H / 2        # on a bed of silicone
ESC_STOP = 5.0

# ---------------------------------------------------------------------------------------- name label (PHOTO)
LABEL_SIZE, LABEL_AT, LABEL_TURN, LABEL_T = (50.0, 21.0), (0.0, 9.8), 2.0, 0.2
LETTER_H, LETTER_T, LINE_GAP = 9.0, 0.1, 9.5
NIB_R = 0.15                                                    # the marker rounds the inside corners of its strokes
WORDS = ("BLUE", "TERROR")

# ---------------------------------------------------------------------------------------- blocks of the box
BLOCK_X0 = SEAT_X - AXLE_L - 0.4                                # round the axle screw of a front wheel, to just past its tip
BLOCK_HW = 4.2
AXLE_TAP = 1.26                                                 # radius of the hole the M3 screw cuts its thread in
INSERT_ROOM = 2.5                                               # hole below an insert for the screw tip
HOLLOW_TOP = RIM_Z - INSERT_L - INSERT_ROOM - WALL              # room in the lugs and blocks ends below the lid's insert bores
