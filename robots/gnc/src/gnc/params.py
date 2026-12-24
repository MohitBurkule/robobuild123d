"""GNC dimensions. MASTERS come from the photo, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0. Millimetres, degrees.
PHOTO values come from a camera solve on the AWS photo (pose/camera.json), scaled so that the wedge blocks span 101.6 mm.
"""
import math

from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, MotorSeat, Pack, Plan, Servo

# ================================================================================================= MASTERS
HALF_W = 50.8           # SCALE: half of the 4 inch width, over the wedge blocks
POD_X0 = 12.3           # PHOTO: inner face of a pod (half the channel between the pods)
POD_X1 = 40.0           # PHOTO: outer face beside the wheels
POD_XW = 48.1           # PHOTO: outer face between the wheels
REAR_Y = -9.3           # PHOTO: rear face
WIDE_Y0, WIDE_Y1 = 13.6, 34.4        # PHOTO: the wide middle of a pod
SLOPE_Y0 = 49.6         # PHOTO: top edge of the sloped face
SLOPE_Y1 = 64.0         # PHOTO: its foot
TOP_Z = 27.0            # PHOTO: lid top
FOOT_Z = 11.4           # PHOTO: height of the slope's foot
BELLY_Z = 4.1           # PHOTO
WHEEL_D = 27.4          # PHOTO
WHEEL_W = 8.2           # PHOTO
AXLE_REAR, AXLE_FRONT = -2.6, 49.0   # PHOTO: wheel centres
BRIDGE_Y1 = 44.0        # PHOTO: front edge of the floor between the pods
PIVOT_Y, PIVOT_Z = 28.6, 17.5        # PHOTO: servo output
HEAD_W = 76.0           # PHOTO: rake width
TINES, TINE_W = 5, 10.0 # PHOTO
STEM_W = 16.0           # PHOTO
FORK_X = 43.5           # PHOTO: fork centre plane
FORK_TIP_Y = 119.5      # PHOTO
FORK_PIN_Y, FORK_PIN_Z = 70.9, 4.2   # PHOTO: hole in the side of the wedge block
FORK_T = 3.0            # PHOTO: sheet thickness

# bought parts, by catalogue id; swap one here and tub, lids and spec follow (robot/cad/chassis)
MOTOR_ID = "bbb_n10_1000rpm"
SERVO_ID = "servo_cs07"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "malenki_nano"
SWITCH_ID = "switch_slide_12x4"

NOSE_Y0, NOSE_Y1 = 60.6, 66.0
FLOOR_T = 1.3
WALL = 1.4
RIB = 1.2
LID_T = 1.5
SLOPE_T = 1.5           # lid's sloped front, measured square to it
FIT = 0.15              # printed fit per side
FUSE = 0.4              # overlap that joins two features of one part
FIL = 1.05              # corner radius in load paths
TALL = 80.0
OVER = 1.0              # cutters start this far outside

# =============================================================================================== RELATIONS
FLOOR_Z = BELLY_Z + FLOOR_T
RIM_Z = TOP_Z - LID_T                  # lid underside
IN_X0, IN_X1, IN_XW = POD_X0 + WALL, POD_X1 - WALL, POD_XW - WALL
SLOPE = math.atan2(TOP_Z - FOOT_Z, SLOPE_Y1 - SLOPE_Y0)
SLOPE_DEG = math.degrees(SLOPE)
AXLE_Z = WHEEL_D / 2


def slope_z(y, depth=0.0):
    """Height of the sloped face at y, `depth` below its surface (square to it)."""
    return TOP_Z - (y - SLOPE_Y0) * math.tan(SLOPE) - depth / math.cos(SLOPE)


def on_slope(d, out=0.0):
    """World (y, z), d down the slope from its top edge, `out` above the surface."""
    return (SLOPE_Y0 + d * math.cos(SLOPE) + out * math.sin(SLOPE), TOP_Z - d * math.sin(SLOPE) + out * math.cos(SLOPE))


# --- outline of both pods, for the chassis generator
PLAN = Plan(((POD_X1, REAR_Y, 0), (POD_X1, WIDE_Y0, 0), (POD_XW, WIDE_Y0, 0), (POD_XW, WIDE_Y1, 0), (POD_X1, WIDE_Y1, 0), (POD_X1, NOSE_Y1, 0)))

# --- screws and inserts
M2, CLEAR_D = 2.0, 2.4
BTN_D, BTN_H = fc.head(M2, "button")
INSERT_D, INSERT_L = 3.2, 3.0                         # CAT heatset_m2
BORE_D = INSERT_D - 0.2
BOSS_D = 2 * INSERT_D
SCREW_ROOM = 1.6                                      # bore below an insert

# --- drive motors
MOTORS = {"f": Gearmotor.of(MOTOR_ID), "r": Gearmotor.of(MOTOR_ID, standing=True, roll=90)}      # front lies flat under the slope, rear stands
SHAFT_D = 2 * MOTORS["f"].shaft_r
MOTOR_ROOM = 0.35                                     # its square corner stands in the rounded corner of the pod
MOTOR_X = MotorSeat.x_at_wall(MOTORS["f"], POD_X1, WALL, MOTOR_ROOM)
SLOT_GAP = 0.3                                        # shaft slot round the boss on the gearbox face
CRADLE_X = (17.5, 33.0)                               # ribs under can and gearbox
CRADLE_T = 2.4
CRADLE_UP = 1.0                                       # its cheeks over the shaft axis
STOP_X = MOTOR_X + MOTORS["f"].tail - FIT             # motor back stop
WHEEL_X = POD_X1 + 1.1 + WHEEL_W / 2

# --- lid screws: PHOTO positions (x, y) in the right and the left pod
LID_SCREWS_R = ((35.4, 6.8), (35.4, 38.4))
LID_SCREWS_L = ((-29.6, 7.9), (-25.4, 38.0))
CORBEL_Z = 15.0                                       # wall bosses taper off to here

# --- servo: lies in the left pod, output through the inner wall
SERVO = Servo.of(SERVO_ID, (90, 0, 90))
SERVO_H, SERVO_L, SERVO_W = SERVO.body.size
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2                 # output axis one half width in from the body end
EAR_L = SERVO.ears[1].hi[1] - SERVO.ears[0].lo[1]
SERVO_FACE_X = -(POD_X0 + 0.2)
SERVO_X = SERVO_FACE_X - SERVO_H / 2
SERVO_Y = PIVOT_Y - SERVO_OUT
POST_X = (-21.0, -IN_X0)                              # ear posts
POST_TOP = PIVOT_Z + SERVO_W / 2 - 1.0
FOOT_R = 1.3                                          # round foot of the front post; not FIL, two equal rounds meet in a point
POST_CAP = 1.3                                        # post end wall behind the ear tips
SERVO_PAD_X = (-34.4, -32.0)                         # pad under the far end of the body, and how far it stops short of its sides
SERVO_PAD_IN = 3.0

# --- electronics, right pod: ESC on the floor, battery on four posts above it
BATTERY, ESC = Pack.of(BATTERY_ID, -90), Pack.of(ESC_ID, 90)
BAT_W, BAT_L, BAT_H = BATTERY.size
ESC_H = ESC.size[2]
BAT_X, BAT_Y = IN_X0 + 0.5 + BAT_W / 2, 24.7
ESC_X, ESC_Y = BAT_X, BAT_Y
BAT_Z0 = FLOOR_Z + ESC_H + 0.6
ESC_FENCE_H = 2.0
SHELF, GUARD, GUARD_H = 2.4, 1.3, 4.0                 # battery posts: ledge, upstand, its height
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0
SW_X, SW_Y = 21.4, 6.9                                # PHOTO: white socket in the right lid (24, 8); reached between two tines
SW_Z = TOP_Z - SW_H / 2 - 0.2
SW_FRAME_H = 2.2

# --- wire duct across the rear of the channel
DUCT_Y1, DUCT_TOP = 5.4, 11.4
DUCT_WIN = (REAR_Y + WALL + 1.2, DUCT_Y1 - RIB - 0.5, 9.9)      # window through the pods' inner walls: y0, y1, top
REAR_WALL_Z = RIM_Z                                   # PHOTO: wall between the pods

# --- nose and wedge blocks
NOSE_TOP = FOOT_Z - SLOPE_T / math.cos(SLOPE) - 0.1 + 1.3
FLANGE_Y0 = 64.35
WEDGE_Y0 = NOSE_Y1
WEDGE_TOP_Y, WEDGE_TOP_Z = 68.3, 10.4                 # PHOTO
WEDGE_TIP_Y, WEDGE_LOW = 81.0, 1.1                    # PHOTO tip; lowest edge clears the floor
WEDGE_EDGE = 1.2                                      # blunt front edge
WEDGE_HEEL = ((71.3, WEDGE_LOW), (67.8, 3.3), (WEDGE_Y0, 5.6))   # PHOTO
WEDGE_SCREW_X, WEDGE_SCREW_Z = (17.6, 30.0), 7.3      # PHOTO
WEDGE_SEAT_Y = 69.0
WEDGE_POCKET = (6.2, 6.0, 4.0)                       # width, height, further opening upwards
WEDGE_BLUNT_Y = 70.5                                  # the roof over the fork slot ends here

# --- forks: 3 mm sheet, hinged on a steel pin
FORK_GAP = 0.3
FORK_KNUCKLE_R = 3.4
FORK_UNDER = 0.35                                     # tip just off the floor
FORK_BAR_H = 3.0                                      # PHOTO
FORK_STEP_Y, FORK_PEAK_Y, FORK_PEAK_Z = 102.8, 106.0, 7.1        # PHOTO
FORK_TIP_T = 0.55
FORK_LIFT_DEG = 12.0
PIN_D = 2.0
PIN_PRESS = 0.02                                      # steel dowel in reamed aluminium
PIN_X = (38.2, HALF_W - 0.3)

# --- arm: pose of the photo
STEM_K, STEM_C = 1.69, 72.2                           # PHOTO: front face z = C - K * y
STEM_T = 6.4
STEM_A = math.atan2(STEM_K, 1.0)                      # slope of the stem to the horizontal
STEM_FOOT_R = 4.2
ARM_FWD_DEG, ARM_BACK_DEG = 86.0, 12.0
STEM_FIL = 4.0                                        # PHOTO: big radius where stem meets rake
LIP_CUT_Z = 62.0
SLOT_Z = 68.2                                         # PHOTO: slots between the tines end here
LIP_CUT = (-3.4, 50.0)                                # PHOTO: rear scoops start here, cut square to the rake's lower face
LIP_CUT_L = 20.0
HORN_T, HORN_L = 2.4, 20.0                            # PHOTO: white servo horn on the stem's left face
HORN_R0, HORN_R1 = 4.2, 3.0
HORN_X = -STEM_W / 2
HORN_SCREWS = (9.5, 16.5)

# --- wheels (one piece TPU, ribbed tread, four leaf-shaped windows)
RIBS, RIB_GAP, RIB_D = 30, 1.2, 0.7
RIM_T, DISC_T, HUB_R, HUB_CAP = 2.4, 2.2, 3.4, 1.3
LEAVES, LEAF_PCR, LEAF_L, LEAF_R = 4, 7.0, 7.6, 5.2
SHAFT_FIT, SHAFT_FLAT = 0.05, 0.5
BORE_PRESS = 0.05                                      # TPU bore smaller than the shaft, per side

# --- eye stickers on the slopes (x across, d down the slope): PHOTO
EYE_T, INK_T = 0.2, 0.15
EYE_X = 25.4
EYE_BALL, EYE_BALL_R = (0.4, 11.6), 7.6
EYE_RING_R, EYE_IRIS_R = 5.9, 5.2
PUPIL, PUPIL_R = (-1.4, 13.9), 2.9
LID_FAN_R, LID_FAN_IN = 11.6, 7.6                     # lashes on a fan around the ball
LASHES, LASH_STEP, LASH_W = 5, 23.0, 0.9
LASH_R = (7.4, 10.0)
LASH_MID = -8.0

# ---------------------------------------------------------------------------------------------- printed details
FOOT_END_Y = 64.0               # lid foot: blunt front edge
SEAT_GAP = 0.05                 # lid foot over the nose
SLACK = 0.08                    # hold-down ribs over what they hold
RIB_IN = 1.5                    # ribs stop short of the part's edges
BAT_RIB_X, BAT_RIB_Y = 5.0, 9.0
SERVO_RIB_IN, SERVO_SKIRT = 2.0, 1.4
FLOOR_FIL, POCKET_FIL = 1.01, 1.35                     # floor edges a touch tighter than the uprights, else the corner patch degenerates
STOP_LOW, STOP_W = 1.2, 3.0     # motor stops: below the flat solder tabs; width beside the upright ones
STOP_Z = (-2.6, 1.4)
EYE_FIL = 0.6
INK_FIL = 0.15
RAKE_FACE = ((5.9, 62.2), (-4.0, 49.2))                 # PHOTO: lower face of the rake, front and rear edge (y, z)
RAKE_FACE_A = math.atan2(RAKE_FACE[0][1] - RAKE_FACE[1][1], RAKE_FACE[0][0] - RAKE_FACE[1][0])
WALL_END_Y = NOSE_Y0 - 2 * FLOOR_FIL                    # pod walls step down to the nose here; the lid's cheeks close the gap
BRIDGE_FIL = 2.0
# outer faces of the servo posts (rear, front); the front one is flush with its lid column
POST_END = {-1: SERVO_Y - EAR_L / 2 - FIT - POST_CAP, 1: LID_SCREWS_L[1][1] + BOSS_D / 2}
