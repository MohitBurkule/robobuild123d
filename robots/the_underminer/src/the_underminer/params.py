"""The Underminer masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

PHOTO numbers come from one camera fit (bundle adjustment) over 25 deck points and the wheels of aws64 and aws67. The
scale is the KST DS215MG servo, a stock 23 mm long case. The front of the robot faces the camera in aws67, so the
servo, on the image's left, is on the robot's RIGHT.
CAT numbers are read from robot/catalog.py. Everything else is a clearance, a wall or a relation.
"""
import math

from robot import shapes
from robot.catalog import find

# ------------------------------------------------------------------------------------------------ catalogue picks
MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_kst_ds215mg", "lipo_2s_180"
ESC_ID, SWITCH_ID = "malenki_nano", "switch_bbb_ant_rvrn2"


def size(cid):
    """(x, y, z) size of a catalogue part in its own frame."""
    bb = shapes.to_solid(find(cid).shape).bounding_box()
    return bb.size.X, bb.size.Y, bb.size.Z


# ------------------------------------------------------------------------------------------------ photo masters
BODY_HW, BODY_HL = 38.5, 51.0      # half width and half length of the deck
AXLE_F, AXLE_R = 41.0, -41.0       # wheel centres along Y
WHEEL_D, WHEEL_OUT = 21.8, 49.3    # tyre diameter, outer wheel face
SERVO_REAR_Y = -26.4               # rear side of the servo case
SCREW_X = 36.0                     # outer row of deck screws
SCREW_REAR_Y, SCREW_REAR2_Y = -49.0, -32.6
SCREW_FRONT_Y, SCREW_FRONT2_Y = 49.0, 32.6
SCREW_IN_X = 17.8                  # inner rear screws
SCREW_MID = (8.6, 3.8)             # screws beside the channel, one per lid
LED_XY = ((32.4, 7.6), (16.2, 7.6))  # two red windows in the right lid
LED_R = 2.5
COVER_X0, COVER_X1, COVER_Y0, COVER_Y1 = 10.0, 37.4, -16.0, 30.0  # raised battery cover (on the left: mirrored)
COVER_H = 4.0
COVER_R, COVER_RI, LID_LEDGE = 3.0, 1.6, 6.0        # plan corners outside and inside, lid edge left under the cover
COVER_LUG_R = 2.4
BAT_RIB_Y, BAT_RIB_HW = 9.0, 5.0                   # hold-down ribs over the battery
COVER_LUG_Y = -11.0
LUG_IN_GAP, LUG_W, LUG_L = 0.0, 5.0, 8.0          # rear pivot lugs beside the channel
ARM_W = 10.0
SCOOP_HW, SCOOP_TOP, SCOOP_TIP_Y, SCOOP_ANGLE = 23.7, 26.4, 84.0, 37.0
WEDGE_BLUNT = 1.5                                 # cut off the wedge's sharp end, so its lip is this much thicker
WEDGE_X0, WEDGE_X1, WEDGE_TOP, WEDGE_TIP_Y, WEDGE_ANGLE = 26.6, 50.0, 22.0, 78.0, 45.0
SCOOP_SCREWS_Y = (57.4, 62.8, 68.2)  # three screws down the scoop's centre line

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 1.5                         # printed wall
FLOOR_T, LID_T = 1.2, 1.5
RIB, STOP = 1.2, 3.0                # ribs, small stops and posts
FIT = 0.15                         # gap between stacked faces
POCKET = 0.35                      # pocket clearance per side
GAP = 0.5                          # static parts that must not touch
RUN = 1.0                          # running clearance
EPS = 0.5                          # boolean overshoot
BLEND, BLEND_UP = 1.05, 1.14        # radius of inside corners; upright ones a little wider so a floor fillet runs round them
COVE = 1.1                         # corner fillers where no fillet fits
SNUG = 0.1                         # gap to a stop that must take up play
LOAD_R = 3.6                       # inside corners this close to a screw or a lid joint get a radius
CORNER_R = 2.0

# ------------------------------------------------------------------------------------------------ heights
AXLE_Z = WHEEL_D / 2
MOTOR_LEN, MOTOR_W, MOTOR_H = size(MOTOR_ID)
BELLY_Z = 2.2
DECK_Z = BELLY_Z + FLOOR_T                         # inside floor
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
LID_Z0 = MOTOR_TOP + FIT                           # the lids hold the motors down
TOP_Z = LID_Z0 + LID_T
INNER_HW, INNER_HL = BODY_HW - WALL, BODY_HL - WALL

# ------------------------------------------------------------------------------------------------ drive
SHAFT = find(MOTOR_ID).shaft
PAD_T, PAD_HW, PAD_RUN = 0.6, 2.6, 2.2             # shallow swell on the side wall that bears on the gearbox face
MOTOR_X = INNER_HW - PAD_T - SNUG - SHAFT["at"][0]       # gearbox face against the side wall
MOTOR_BACK = MOTOR_X + find(MOTOR_ID).ports["terminals"][0]
MOTOR_CAN_END = MOTOR_X - SHAFT["at"][0]              # the can is as long behind the origin as the gearbox in front
RIB_RUN = 14.0                                     # cradle ribs reach this far in from the side wall
BEARER_X, BEARER_HW = (3.6, 11.0), 3.0              # bearers under the gearbox: from the side wall, half length
STOP_Y = 1.0, 1.9                                  # stop on the can's end, clear of the solder tabs
SHAFT_SLOT = 4.6
WHEEL_IN = BODY_HW + 1.1
WHEEL_W = WHEEL_OUT - WHEEL_IN
WHEEL_X = (WHEEL_OUT + WHEEL_IN) / 2
TYRE_T, RIB_N, RIB_H = 1.9, 26, 0.7
HUB_R = WHEEL_D / 2 - TYRE_T
RIM_T, WEB_T, WEB_IN = 1.3, 1.4, 1.2                  # web sits WEB_IN behind the outer face
BOSS_R = 3.2
SHAFT_R = SHAFT["dia"] / 2
FLAT_Z = 1.0                                       # CAT: D flat height over the shaft axis
BORE_FIT = -0.02

# ------------------------------------------------------------------------------------------------ servo, arm, channel
SERVO_L, SERVO_W, _ = size(SERVO_ID)               # L includes the ears
SERVO_CASE, SERVO_H = 23.0, 27.5                   # CAT
SERVO_EAR_Z, SERVO_EAR_T = 7.2, 2.0                # CAT: ear plane and thickness, servo frame
SERVO_OUT, SPLINE_R, SPLINE_L = 5.75, 2.5, 3.5     # CAT: output shaft offset along the case, radius, length
ARM_X1 = 4.6
ARM_X0 = ARM_X1 - ARM_W
CH_X0, CH_X1 = ARM_X0 - RUN, ARM_X1 + RUN          # channel for the arm
SERVO_FACE = CH_X1                                 # output face flush with the channel wall
SERVO_X = SERVO_FACE + SERVO_H / 2
SERVO_OUTER = SERVO_X + SERVO_H / 2
SERVO_Y = SERVO_REAR_Y + SERVO_CASE / 2
SERVO_OUT_Y = SERVO_Y - SERVO_OUT
SERVO_Z = LID_Z0 - FIT - SERVO_W / 2
EAR_X = SERVO_X - SERVO_EAR_Z
CASE_GAP, EAR_END, EAR_POST_X = 0.6, 0.1, 1.6

PIVOT_Y, PIVOT_Z, PIN_R = -46.0, 19.2, 1.0          # over the deck, so the pin slides out sideways
EYE_R = 2.8
LUG_TOP, LUG_R = 22.0, 2.0
PIN_X0, PIN_X1 = CH_X0 - LUG_W, CH_X1 + LUG_W
ARM_TOP, ARM_BOTTOM = 18.9, 9.0
ROOF_T = 1.7                                       # arm above the horn slot
ARM_TRAVEL = 22.0

HORN_X0, HORN_X1 = ARM_X0 + 4.4, SERVO_FACE - 0.4     # bar inner face, hub outer face
HORN_T = 3.0
HORN_HUB_R, HORN_R, ROLL_R = 4.0, 17.0, 2.2
ROLL_GAP = 0.1
ROLL_Z = ARM_TOP - ROOF_T - ROLL_GAP - ROLL_R
HORN_REST = math.degrees(math.asin((ROLL_Z - SERVO_Z) / HORN_R))
ROLL_Y = SERVO_OUT_Y + HORN_R * math.cos(math.radians(HORN_REST))
HORN_TRAVEL = 60.0
HORN_SLOT_Y0 = SERVO_OUT_Y - HORN_HUB_R - RUN
HORN_SLOT_Y1 = ROLL_Y + ROLL_R + RUN

# ------------------------------------------------------------------------------------------------ front parts
SKIN, SIDE_T = 1.8, 1.4
LIP_Z, LIP_T = 0.4, 0.9
BASE_T = 1.2                                      # floor that closes the scoop into a box
SCOOP_BACK, SCOOP_BACK_Z = BODY_HL + RUN, TOP_Z + RUN    # behind this the scoop stays above the deck
SCOOP_R, SCOOP_TOP_R = 2.6, 3.0
SCOOP_WEB_X = 9.0                                 # two webs that stiffen the box ahead of the arm
SCOOP_LEDGE = 4.0                                 # flat top behind the slope, reaching over the deck
OPEN = 5.0                                        # cavities run this far past an open side
NOSE_Z0 = 3.4                                     # lowest point of the arm under the scoop
NOSE_TIP_Y = 72.5
WEDGE_BACK, WEDGE_BACK_OUT = BODY_HL + FIT, AXLE_F + WHEEL_D / 2 + 1.6
TONGUE_X0, TONGUE_X1, TONGUE_Y1 = 29.6, 38.5, 67.0
TONGUE_XA, TONGUE_XB, TONGUE_Y2 = WEDGE_X0 + SIDE_T + FIT, WEDGE_X1 - SIDE_T - FIT, WEDGE_BACK_OUT + 5.5  # wide part, in front of the wheel
TONGUE_Z0, TONGUE_T, TONGUE_R = 3.3, 2.4, 1.3
WEDGE_SCREWS = ((32.4, 56.0), (35.8, 64.2))
WEDGE_BOSS_R, WEDGE_POST_Z = 2.7, 14.5            # posts for them; the rear one stops here, clear of the skin

# ------------------------------------------------------------------------------------------------ packing
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
LIFT = 0.5
BAT_X, BAT_Y = -21.6, 0.0                         # long side along Y
BAT_Z = DECK_Z + LIFT + BAT_H / 2
BAT_TOP = BAT_Z + BAT_H / 2
ESC_L, ESC_W, ESC_H = size(ESC_ID)
ESC_X, ESC_Y = 22.4, 23.6
ESC_TOP = LID_Z0 - FIT                             # right under the lid, wires pass below
ESC_Z = ESC_TOP - ESC_H / 2
ESC_POST_X, ESC_POST_W, ESC_LEDGE = 7.5, 3.0, 1.2  # posts: distance from the middle, width, ledge under the board
ESC_STOP_Y = 6.4                                  # inner end stop, clear of the wire duct
ESC_HOLD = 1.0                                    # posts rise this far past the board's mid plane
SW_L, SW_W, _ = size(SWITCH_ID)
SW_X, SW_Y = 22.0, 7.6
SW_FLANGE_Z, SW_FLANGE_T = 1.75, 0.5               # CAT: flange face and thickness, switch frame
SW_LEVER, SW_PINS, SW_BODY_L, SW_HOLE = 5.45, 5.75, 10.6, 7.5  # CAT
SW_Z = BELLY_Z + 0.6 + SW_LEVER                    # lever points down, recessed 0.6 mm
SW_SEAT = SW_Z - SW_FLANGE_Z
SW_ROOM, SW_WALL = 1.05, 2.0                                     # housing round the switch
DUCT_Y, DUCT_HW, DUCT_TOP = 24.0, 3.0, 7.0         # covered wire duct under the arm

# ------------------------------------------------------------------------------------------------ fasteners
M2_CLEAR, M2_TAP = 2.4, 1.6
COL_R = 2.2                                        # lid screw columns
LID_SCREW_L, COVER_SCREW_L, SCOOP_SCREW_L, WEDGE_SCREW_L, SWITCH_SCREW_L = 8.0, 12.0, 8.0, 8.0, 6.0
CHIP_ROOM = 0.8
SW_TOP = SW_SEAT + SWITCH_SCREW_L + CHIP_ROOM          # switch house and the board posts that grow out of it

TEXT_FAT = 0.23                                    # the painted letters are fatter than the font
TEXT_KEY_MM3 = 1.2                                 # least volume a letter shares with the lid
BLACK, ORANGE, BLUE, WHITE, RED, STEEL = "#1c1d20", "#f47a1f", "#2a35c0", "#e9ecf5", "#8c1a1a", "#8d8f94"
TEXT_H, TEXT_PROUD, TEXT_KEY = 8.4, 0.5, 0.6         # letters stand proud of the deck and run into it (one two-colour print)
TEXT_LINES = (("Under", 24.6, 17.8), ("miner", 22.0, 26.8))   # word, centre X, centre Y


def slope(tip_y, angle, z):
    """Y of a front face at height z."""
    return tip_y - (z - LIP_Z - LIP_T) / math.tan(math.radians(angle))


def right_screws():
    """Screws of the right lid (x, y)."""
    return [(SCREW_X, SCREW_REAR_Y), (SCREW_IN_X, SCREW_REAR_Y), (SCREW_X, SCREW_REAR2_Y), SCREW_MID,
            (SCREW_X, SCREW_FRONT2_Y), (SCREW_X, SCREW_FRONT_Y)]


def left_screws():
    """Screws that hold only the left lid."""
    return [(-SCREW_X, SCREW_REAR_Y), (-SCREW_IN_X, SCREW_REAR_Y), (-SCREW_X, SCREW_REAR2_Y), (-SCREW_X, SCREW_FRONT_Y)]


def cover_screws():
    """Screws through the raised cover and the left lid."""
    return [(-SCREW_X, COVER_LUG_Y), (-SCREW_MID[0], SCREW_MID[1]), (-SCREW_X, SCREW_FRONT2_Y)]


LETTERS = sum(len(word) + word.count("i") for word, *_ in TEXT_LINES)   # an i is two pieces
