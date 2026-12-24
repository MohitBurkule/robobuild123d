"""Step Up masters and relations (mm, deg). X robot right, Y forward (scoop end), Z up, arena floor Z = 0, Y = 0 midway between the axles.

PHOTO numbers come from one solve over all three photos (fit/solve.py), scaled by the 34 mm kit wheel. CAT numbers are read
from robot/catalog.py. Everything else is a wall, a clearance or a relation.
"""
import math

from robot import shapes
from robot.catalog import find

WHEEL_ID, MOTOR_ID, SERVO_ID = "bbb_wheel_34x6_5", "bbb_n10_1000rpm", "servo_cs07"
BATTERY_ID, ESC_ID, SWITCH_ID = "lipo_2s_180", "malenki_nano", "switch_bbb_ant_rvrn2"


def size(cid):
    """(x, y, z) size of a catalogue part in its own frame."""
    bb = shapes.to_solid(find(cid).shape).bounding_box()
    return bb.size.X, bb.size.Y, bb.size.Z


# ------------------------------------------------------------------------------------------------ photo masters
TRACK, AXLE = 47.7, 27.4                # wheel centre planes and axles, from the middle
PLATE_HW, PLATE_Y = 42.3, -45.7         # white rear plate: half width, outer face at its foot
PLATE_Z = (7.6, 32.6)                   # its lower and upper edge
PLATE_LEAN, PLATE_T = 2.0, 2.2          # top edge leans forward
SCOOP_HW, SCOOP_TOP = 48.4, 21.5        # white half-pipe scoop across the front
SCOOP_SAG = 1.4
SCOOP_END_R = 1.5                       # rounded ends of the lip
SCOOP_HEEL = (5.0, 41.0)                # its heel hooks this far under the belly; half width
SCOOP_LOW = 3.6                         # its lower edge
SCOOP_Y = (2.2, 5.0)                    # front face at the top and at the lip, ahead of the tub
PIVOT = (43.3, 17.5)                    # servo axis (y, z)
PAD_X = (-24.3, 10.7)                   # paddle: outer face of its flange, free edge
PAD_U = (19.9, 80.3)                    # its lower and upper edge, along the arm from the pivot
PAD_V = 5.3                             # its back face stands this far ahead of the arm
SCREW_U = (11.0, 15.5)                  # the two screws through the arm
PHOTO_ANGLE = 44.7                      # arm angle above the floor in the AWS 72 photo
LID_REAR, LID_FRONT = 31.0, 24.0        # top of the tape skin at the plate and over the front motors
BODY_HW, WAIST_HW = 41.5, 38.2          # tape skin beside the motors and between the wheels
WAIST_Y = (-12.0, 15.0)

# ------------------------------------------------------------------------------------------------ walls and fits
WALL, FLOOR_T, LID_T, RIB = 1.5, 1.2, 1.2, 1.2
KEY = 0.8                               # white parts reach this far into the tub: one print
FIT, GAP, RUN, EPS = 0.15, 0.5, 1.0, 0.5
FAR = 99.0
FIL = 1.1
BELLY_Z = 7.0
DECK_Z = BELLY_Z + FLOOR_T
FRONT_Y = 49.5                          # outer face of the tub's front wall, the scoop stands on it
REAR_Y = PLATE_Y + PLATE_T              # the rear plate closes the tub
LID_LEN = (REAR_Y + PLATE_LEAN, 30.0)   # y where LID_REAR and LID_FRONT are measured

# ------------------------------------------------------------------------------------------------ drive
WHEEL_R = find(WHEEL_ID).props["diameter_mm"] / 2
AXLE_Z = WHEEL_R
MOTOR_LEN, MOTOR_W, MOTOR_H = size(MOTOR_ID)
SHAFT = find(MOTOR_ID).shaft
GEAR_X = BODY_HW - WALL                 # gearbox face on the inside of the side wall
MOTOR_X = GEAR_X - SHAFT["at"][0]
MOTOR_BACK = MOTOR_X + find(MOTOR_ID).ports["terminals"][0]
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
SHAFT_SLOT = 2.0 + FIT                                # the gearbox has a 4 mm boss round the shaft
BED_X = (GEAR_X - 5.6, GEAR_X - 3.2)    # ribs beside the gearbox
STOP_W = 3.0

# ------------------------------------------------------------------------------------------------ servo: output to the robot's left, long side forward
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)                    # L includes the ears
SERVO_CASE, SERVO_EAR, SERVO_EAR_T = 23.0, 6.9, 2.5          # CAT: case length, ear plane, ear thickness
SERVO_FACE = -13.9                                            # output face
SERVO_X = SERVO_FACE + SERVO_H / 2
SERVO_Y = PIVOT[0] - (SERVO_CASE - SERVO_W) / 2
SERVO_Z = PIVOT[1]
SERVO_TOP = SERVO_Z + SERVO_W / 2
EAR_X = SERVO_X - SERVO_EAR
HOOD_X = (SERVO_FACE - FIT, SERVO_X + SERVO_H / 2 + WALL + GAP)    # raised box of the tape skin over the servo
HOOD_TOP = SERVO_TOP + 0.3 + LID_T
HOOD_Y1 = FRONT_Y
EAR_END = SERVO_Y + SERVO_L / 2

# ------------------------------------------------------------------------------------------------ arm and paddle
FLANGE_T, PAD_T = 1.8, 2.0
PAD_SKEW = 4.0                          # all three photos: the hand-made paddle sits 3 to 8 deg out of square
HORN_T = 5.0                            # full grip for the two screws
HORN_X1 = PAD_X[0] + FLANGE_T + HORN_T                        # inner face of the arm strip
ARM_HW = 3.6                                                  # half width of strip and flange foot
HUB_R = 4.6
HORN_U = 24.0
FLANGE_BACK = 3.6                                             # the paddle's flange reaches this far behind the arm axis
FLANGE_U = 7.5
REST, LOW = 106.0, -4.0                                       # arm angles: folded up, paddle on the floor
TRAVEL = REST - LOW
M2_TAP = 1.6

# ------------------------------------------------------------------------------------------------ slot for the arm in skin and scoop
WELL_X = (PAD_X[0] - 2.6, HOOD_X[0] - RUN)
WELL_Y0 = AXLE + MOTOR_W / 2 + FIT + WALL
SCOOP_NOTCH = (WELL_X[0], EAR_X + SERVO_EAR_T / 2 + FIT)
NOTCH_Z = PIVOT[1] - ARM_HW - 4.0

# ------------------------------------------------------------------------------------------------ packing
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
ESC_L, ESC_W, ESC_H = size(ESC_ID)
BAT_X, BAT_Y, BAT_Z = 11.0, -2.5, DECK_Z + FIT + BAT_H / 2
ESC_X, ESC_Y, ESC_Z = -18.0, 0.5, DECK_Z + 0.1 + ESC_H / 2
SW_X, SW_Y = 21.5, 13.0
SW_FLANGE_Z, SW_FLANGE_T, SW_LEVER, SW_HOLE = 1.75, 0.5, 5.45, 7.5      # CAT, switch frame
SW_Z = BELLY_Z + 0.4 + SW_LEVER                                         # lever points down, recessed in the belly
SW_SEAT = SW_Z - SW_FLANGE_Z - SW_FLANGE_T
SW_SLOT = (4.0, 1.7)

# ------------------------------------------------------------------------------------------------ fasteners
M2_CLEAR = 2.4
INSERT_R, INSERT_L, BOSS_R = 1.45, 3.0, 2.8
HEAD_R, HEAD_H = 2.0, 1.3
CHIP = 0.5
M2_LID, M2_SWITCH, M2_ARM = 8.0, 4.0, 8.0
POST_Z = 13.0                                                 # the skin's bosses stand on floor posts of this height
POST_WEB = POST_Z - BELLY_Z - HEAD_H - FIT                    # plastic between a screw head and the boss
LID_SCREWS = [(29.2, 40.6), (-35.0, 41.0), (31.6, -14.6), (-31.6, -14.6), (0.0, -34.0)]

M2_SCOOP = 6.0
SCOOP_SCREWS, SCOOP_SCREW_Z = (-35.0, 17.0, 37.6), 10.0        # from the front into inserts in the tub's front wall
CSK_D, CSK_H = 3.8, 1.2                                       # flat head, flush in the scoop
SCOOP_BOSS = (2.9, 5.2)                                       # half width, depth of the blocks behind the wall
SCOOP_TIP = 4.2                                               # bore depth, past the screw tips
CORNER_R = 1.5                                                # inside corner of the paddle's angle section
FLANGE_TAPER, FLANGE_LIP, FLANGE_STEP = 0.62, 1.5, 3.4        # flange narrows from here on, to this much; slope at its foot
EAR = ((41.5, 41.7), (47.2, 47.7), 10.0)                       # corner blocks that back the scoop's ends: x, y of the slope, top
HOOD_FLARE = 3.6                                              # its sides slope out this far, too flat to be a notch
HOOD_BACK = 6.0                                               # the servo box starts this far inside the sloping sheet
LOAD_R = 10.0                                                 # inside corners this close to a screw or a seat get rounded
SOFT = 43.0                                                   # low pads slope at this angle, no notch to round
BAR_IN, BAR_BACK, BAR_HL = 6.0, 4.0, 4.0                      # bars over a motor and ribs over the battery

INK_W, INK_UP, INK_DOWN = 1.4, 0.3, 1.0                       # lettering: stroke width, proud of the skin, into it
TAPE = (9.0, 0.3)                                             # green tape on the paddle: height, thickness

GREEN, WHITE, HORN_WHITE, INK, STEEL = "#6cbf4b", "#ece9e2", "#dcdcd4", "#1d211c", "#b9bcc0"


def scoop_arc():
    """Three points (y, z) of the scoop's front face: top, middle, lip."""
    y0, y1 = (FRONT_Y + d for d in SCOOP_Y)
    z0, z1 = SCOOP_TOP, SCOOP_LOW + RUN
    return (y0, z0), ((y0 + y1) / 2 - SCOOP_SAG, (z0 + z1) / 2), (y1, z1)


def scoop_face(z):
    """y of the scoop's front face at height z."""
    (ya, za), (yb, zb), (yc, zc) = scoop_arc()
    # quadratic through the three points: the arc is flat enough
    return sum(y * (z - p) * (z - q) / ((s - p) * (s - q)) for y, s, p, q in ((ya, za, zb, zc), (yb, zb, za, zc), (yc, zc, za, zb)))


def lid_top(y):
    """Height of the skin's outer face."""
    (y0, y1) = LID_LEN
    return LID_REAR + (LID_FRONT - LID_REAR) * (y - y0) / (y1 - y0)


def on_arm(u, v, angle=REST):
    """(y, z) of a point `u` along the arm from the pivot and `v` ahead of its axis."""
    a = math.radians(angle)
    return PIVOT[0] + u * math.cos(a) + v * math.sin(a), PIVOT[1] + u * math.sin(a) - v * math.cos(a)
