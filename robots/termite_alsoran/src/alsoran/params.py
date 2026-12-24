"""Named dimensions (mm) of Alsoran, the black two-wheel wedge of Termite Cluster.

X = robot right, Y = forward (the end with the lip), Z = up. Z = 0 is the floor, Y = 0 the wheel axle.
Outside sizes come from one camera and size solve over the AWS 69 and AWS 68 photos (fit/camera_fit.py, about 0.5 mm rms),
scaled by the 20 mm wheels that Alsoran shares with Defiant.
"""
import math

# ------------------------------------------------------------------ bought parts
MOTOR_ID, ESC_ID, BATTERY_ID, SWITCH_ID = "bbb_n10_1000rpm", "bbb_malenki_nano", "lipo_2s_180", "switch_slide_12x4"
MOTOR_FACE, MOTOR_BACK, MOTOR_SHAFT = 11.25, 12.75, 9.0        # from the motor's origin; the shaft stands out of the face
MOTOR_HY, MOTOR_HZ = 6.0, 5.0     # gearbox half depth and half height
COLLAR_R, FACE_SCREW = 2.0, 4.5   # raised ring round the shaft; M1.6 taps either side of it
SHAFT_D, SHAFT_FLAT = 3.0, 1.0    # flat height above the axis
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
ESC_L, ESC_W, ESC_H = 32.0, 19.0, 2.5
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0

# ------------------------------------------------------------------ general
FIT = 0.15                        # printed pocket clearance per side
RUN_GAP = 1.2                     # wheel to anything fixed
BITE = 0.1                        # overlap that merges two solids
FAR = 60.0                        # cutter length that clears the robot
RIB = 1.2
IN_R = 1.0                        # inside corners
ROUND = 1.1                       # inside corners that carry load
M2_CLEAR, M2_PILOT = 2.3, 1.6

# ------------------------------------------------------------------ wheels (same as Defiant's)
WHEEL_R, HUB_R, HUB_RIM_R = 10.0, 7.0, 7.9
WHEEL_W, TYRE_W = 7.8, 6.0
BLOCKS, SLOT_W, SLOT_DEPTH = 10, 1.0, 1.3
HUB_WALL, HUB_BOSS_R = 1.2, 3.2
HUB_FLARE = 1.1                   # drum and rim meet in a cone this long, not in a notch
AXLE_Z = WHEEL_R

# ------------------------------------------------------------------ tub: narrow back between the wheels, wide splayed wedge in front
BELLY_Z, FLOOR_T = 1.3, 1.0
DECK_Z = BELLY_Z + FLOOR_T
BACK_X, BACK_WALL = 35.2, 1.5     # half width of the back
BACK_IN = BACK_X - BACK_WALL
BACK_GAP, REAR_WALL = 1.1, 1.2    # behind the gearboxes, room for the corner radius
BACK_Y0 = -MOTOR_HY - BACK_GAP - REAR_WALL
BACK_Y1 = 24.0                    # the back's walls run this far into the wedge
BACK_R, BACK_IN_R = 1.5, ROUND     # rear corners, outside and inside
TOP_Z = 19.2                      # level top edge of back and wedge
SIDE_WALL, STEP_WALL = 1.8, 1.6
SPLAY = 0.33                      # side walls lean in by this much per mm of height
STEP_LEAN = 0.28                  # so do the two short walls behind the wedge
STEP_Y, STEP_X = 16.6, 46.5       # rear bottom corner of the wedge
NARROW = 0.025                    # the wedge gets this much narrower per mm towards the lip
KNEE_Y, KNEE_Z = 52.7, 18.6       # here the side walls start to fall
SEAT_Y = 82.7                     # tape's rear edge
SEAT_Z = 6.9
NOSE_Y, NOSE_Z = 92.0, 3.9        # front edge of the print
NOSE_BACK = 78.5                  # the nose is solid from here on
WHEEL_X = BACK_X + RUN_GAP + WHEEL_W / 2

# ------------------------------------------------------------------ top plate
PLATE_T = 1.5
PLATE_Y0, PLATE_Z0 = 36.8, 25.2   # rear edge, top face
PLATE_Y1, PLATE_Z1 = 81.9, 6.5    # front edge, top face
PLATE_X0, PLATE_X1 = 34.7, 40.4   # half widths, rear and front
PLATE_NOSE_R = 1.3                # lower front edge, clears the radius in the rebate
PLATE_CUT_X, PLATE_CUT_Y = 3.2, 6.0             # cut rear corners
PLATE_FALL = (PLATE_Z0 - PLATE_Z1) / (PLATE_Y1 - PLATE_Y0)
PLATE_A = math.degrees(math.atan(PLATE_FALL))
PLATE_L = math.hypot(PLATE_Y1 - PLATE_Y0, PLATE_Z0 - PLATE_Z1)
PLATE_DROP = PLATE_T / math.cos(math.radians(PLATE_A))                  # vertical thickness

SCREW_L = 8.0
PLATE_SCREWS = ((29.4, 44.8), (29.4, 49.0), (0.0, 43.0), (0.0, 56.4))   # (x, y) on the top face, read through both fitted cameras; the first two are mirrored

# ------------------------------------------------------------------ name label, a film on the plate
LABEL_Y0, LABEL_Y1, LABEL_X = 43.9, 54.6, 23.4
LABEL_T, LABEL_R = 0.1, 2.0
NAME = ("Termite Cluster", "Alsoran")
NAME_H = 4.3                      # em size
NAME_V = (0.27, 0.73)             # line centres, share of the label's height
FONT, PEN_R = "Liberation Sans", 0.05

# ------------------------------------------------------------------ beams that carry the plate
BEAM_X0, BEAM_X1, BEAM_WEB = 27.7, 32.2, 1.8
BEAM_Y0, BEAM_Z0 = 6.5, 20.3      # rear end, top
BEAM_CAP = 3.5                    # depth of the cap at its outer edge
BEAM_BOSS = (40.0, 57.5)          # full width where the plate's screws bite; the beam ends with it
MID_X, MID_WEB = 2.0, 1.8         # centre beam: half width of the boss, web thickness
MID_BOSS = (39.0, 63.0)
MID_DEPTH = 12.0                  # depth of the boss
MID_DOORS = ((13.0, 24.0), (28.0, 38.0))                                # wires cross under the centre beam here
DOOR_H = 5.0

# ------------------------------------------------------------------ steel tie rod, yoke and upright tab
ROD_R, ROD_Y, ROD_Z = 1.0, 8.6, 18.3
ROD_X = BACK_IN - 0.4
ROD_PRESS, ROD_PASS = 0.05, 0.15
YOKE_X0, YOKE_X1, YOKE_Y1, YOKE_Z = 5.4, 6.8, 11.0, 20.6
YOKE_WEB_Z = 12.0
TAB_X, TAB_T, TAB_Z = 3.0, 2.4, 31.5
TAB_LEAN = 2.6                    # the tab's tip curls forward
POST_Y0 = MOTOR_HY + FIT + 0.15

# ------------------------------------------------------------------ drive
MOTOR_X = BACK_IN - MOTOR_FACE
FACE_L, FACE_CLEAR = 4.0, 1.9
FACE_CSK_D, FACE_CSK_K = 3.4, 1.0
MOTOR_SHELVES = ((13.5, 15.5), (28.0, 30.0))
CHEEK_Y0 = MOTOR_HY + FIT
CHEEK_X0 = 11.0                   # from here to the beam; the corner beside the face screws stays free
CHEEK_Z = 7.4

# ------------------------------------------------------------------ electronics, both in the open bay in front of the motors
HOOK = 1.2                        # hooks lap this far over the rear end of battery and board
HOOK_T = 1.3
SLIDE = 0.12                      # gap over a held part
ESC_X = BEAM_X0 - FIT - ESC_W / 2
ESC_Y0 = CHEEK_Y0 + RIB + FIT
ESC_Y1 = ESC_Y0 + ESC_L
ESC_Z = DECK_Z + 0.02 + ESC_H / 2
BAT_X = -(BEAM_X0 - FIT - BAT_W / 2)
BAT_Y0 = 11.0
BAT_Y1 = BAT_Y0 + BAT_L
BAT_Z = DECK_Z + 0.02 + BAT_H / 2
FENCE_L = 6.0
POST_W, POST_T, POST_X = 4.0, 2.4, 3.4   # feet under the plate that hold the front ends down, either side of the part's middle
FOOT_GAP = 0.6                    # before the front end, room for the radius inside the foot
SW_X, SW_Y = -14.0, 52.8
SW_Z = DECK_Z + 0.02 + SW_H / 2
SW_FIT = 0.1
SW_SLOT_L, SW_SLOT_W = 8.0, 2.6
SW_SLOT_END = 1.0                 # the slot widens to the case at its front end for a fingernail
SW_POST = 3.0

# ------------------------------------------------------------------ lip: clear sheet in a slot of the nose, two cross pins
LIP_T, LIP_IN = 0.5, 7.4
LIP_Y, LIP_X1 = 102.0, 44.4
LIP_X0 = 43.6
TONGUE_X = 40.5
LIP_FLOOR = 0.4                   # edge above the floor
SLOT_GAP = 0.1
SLOT_Z = BELLY_Z + 1.25
LIP_A = math.degrees(math.atan2(SLOT_Z - LIP_FLOOR - LIP_T / 2, LIP_Y - NOSE_Y))
LIP_L = math.hypot(SLOT_Z - LIP_FLOOR - LIP_T / 2, LIP_Y - NOSE_Y)
PIN_X, PIN_R, PIN_L, PIN_IN, PIN_LOW, PIN_PRESS = 25.0, 1.0, 3.6, 5.0, 2.1, 0.05

TAPE_T, TAPE_EDGE = 0.1, 0.3      # grey tape over the joint of plate, walls and nose


def side_x(y, z):
    """Half width of the wedge's outside at (y, z)."""
    return STEP_X - SPLAY * (z - BELLY_Z) - NARROW * (y - STEP_Y)


def step_y(z):
    """Rear face of the wedge's outer part at height z."""
    return STEP_Y + STEP_LEAN * (z - BELLY_Z)


def plate_z(y):
    """Top face of the plate."""
    return PLATE_Z0 - PLATE_FALL * (y - PLATE_Y0)


def under(y):
    """Underside of the plate."""
    return plate_z(y) - PLATE_DROP


def beam_top(y):
    """Top edge of the beams: rising to the plate, then along its underside."""
    peak = under(PLATE_Y0)
    if y >= PLATE_Y0:
        return under(y)
    return BEAM_Z0 + (peak - BEAM_Z0) * (y - BEAM_Y0) / (PLATE_Y0 - BEAM_Y0)
