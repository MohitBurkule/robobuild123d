"""IO masters and relations (mm, deg). X robot right, Y forward (flipper lip), Z up, arena floor Z = 0.

PHOTO numbers come from one camera solved over 27 landmarks of the only photo (aws63: pose/io.aws63.solve.json, camera
214 deg round, 59 deg up, 590 mm away). The solve gives ratios; the M3 dome heads (5.7 mm) and the 98-101 mm width set mm.
CAT numbers are read from robot/catalog.py. Everything else is a wall, a clearance or a relation.
"""
import math

from robot.catalog import find
from robot.cad.parts_lib import catalog_size as size, polar_at as polar

MOTOR_ID, SERVO_ID, BATTERY_ID = "n10_2200rpm_6v", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID = "malenki_nano", "switch_bbb_ant_rvrn2"


# ------------------------------------------------------------------------------------------------ photo masters
HALF_W = 50.25                     # outer face of the yellow bumper
FRONT_Y, REAR_Y = 33.0, -40.0      # bumper ends
SIDE_T = 4.5                       # bumper thickness beside the wheels
BAR_Y = 20.8                       # rear face of the front bar
BUMP_Z = 10.6                      # bumper top
BUMP_R = 1.9                       # rounding of its outer edges
WHEEL_D, WHEEL_W = 15.6, 14.0      # black foam tyre
FLANGE_D, FLANGE_T = 13.6, 0.8     # red hub flange
AXLE_F, AXLE_R = 12.2, -35.3
WHEEL_OUT = 44.8                   # outer end of the hub
LID_TOP = 14.1
LID_OUT, LID_IN = 48.3, 18.6       # lid edges, from the centre plane
LID_Y0, LID_Y1 = -23.8, 4.5
LID_TAB = (30.0, -30.6)            # inner rear corner of a lid runs back to the beam: outer x, rear y
BEAM_Y0, BEAM_Y1, BEAM_HW, BEAM_TOP = -42.7, -31.0, 29.4, 15.7
HINGE_Y, HINGE_Z = -29.5, 14.6
TAB_X, TAB_HW, TAB_SCREW_Y = 1.8, 5.0, -35.4                            # white strap bolted on the beam
PLATE_HW = 47.3                    # flat half width of the grey plate, up to the folds
PLATE_D = 24.9                     # its depth
WING, WING_FOLD = 10.2, 42.0       # folded ends: length, angle
WING_CUT = (9.4, 8.6)              # their corner cuts
STRIP_IN, STRIP_W = (3.2, 5.4)     # dotted grip strip: from the lip, width
SCREW_BACK = (16.6, 11.0)          # plate screws behind the lip: outer pair, centre one
SCREW_OUT = 23.8
PHOTO_ANGLE = 69.0                 # flipper angle in the photo, from rest
ARM_NECK, ARM_WIDE = 11.2, 29.0    # half widths of the white arm at the hinge and at the plate

# ------------------------------------------------------------------------------------------------ walls and fits
WALL, FLOOR_T, RIB = 1.6, 1.2, 1.2
FIT, POCKET, GAP, RUN, EPS = 0.15, 0.3, 0.5, 1.0, 0.5
BLEND, BLEND_UP = 0.6, 0.7
BELLY_Z = 0.8
DECK_Z = BELLY_Z + FLOOR_T

# ------------------------------------------------------------------------------------------------ drive
AXLE_Z = WHEEL_D / 2
MOTOR_LEN, MOTOR_L, MOTOR_H = size(MOTOR_ID)     # placed with the 12 mm side along Y, the 10 mm side upright
MOTOR_L, MOTOR_H = MOTOR_H, MOTOR_L
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
SHAFT = find(MOTOR_ID).shaft
SHAFT_R, SHAFT_FLAT = SHAFT["dia"] / 2, 1.0
WHEEL_IN = WHEEL_OUT - WHEEL_W
WHEEL_X = (WHEEL_OUT + WHEEL_IN) / 2
PLATE_WALL = 1.4                                  # wall that carries the gearbox face
GEAR_X = WHEEL_IN - RUN - PLATE_WALL
MOTOR_X = GEAR_X - SHAFT["at"][0]
MOTOR_BACK = MOTOR_X + find(MOTOR_ID).ports["terminals"][0]          # rear face of the can
HUB_R = 4.6
BORE_FIT = -0.02

# ------------------------------------------------------------------------------------------------ flipper plate at rest
TILT = 37.0                                       # plate slope at rest
PLATE_T = 1.0
LIP_Y, LIP_Z = 37.2, 0.7                          # underside of the lip
BEND_R = 2.6                                      # titanium, 2.5 t inside radius
ARM_T = 2.0
ARM_Z0 = 15.2                                  # underside of the arm at rest


def on_plate(back, up=0.0):
    """(y, z) of a point `back` from the lip along the plate, `up` above its underside."""
    a = math.radians(TILT)
    return LIP_Y - back * math.cos(a) + up * math.sin(a), LIP_Z + back * math.sin(a) + up * math.cos(a)


DOWN = (-math.sin(math.radians(TILT)), -math.cos(math.radians(TILT)))    # into the plate (y, z)

# ------------------------------------------------------------------------------------------------ servo and horn
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)        # L includes the ears
SERVO_CASE, SERVO_EAR, SERVO_EAR_T = 23.0, 6.9, 2.5                       # CAT: case length, ear plane, ear thickness
SERVO_H = 22.7                                    # CAT: case height
SERVO_X, SERVO_Y = 0.6, -11.4
SERVO_FLOOR = 0.8                                 # thinner floor under the servo
SERVO_Z = BELLY_Z + SERVO_FLOOR + 0.1 + SERVO_W / 2
SERVO_OUT_Y = SERVO_Y - (SERVO_CASE - SERVO_W) / 2                        # output at the rear end
SERVO_FACE = SERVO_X - SERVO_H / 2                # output faces the robot's left
HORN_T = 2.0
HORN_X1 = SERVO_FACE - 0.3
HORN_X0 = HORN_X1 - HORN_T
HORN_R, ROLL_R, HORN_HUB_R = 16.5, 2.0, 3.6
ROLL_Z = ARM_Z0 - 0.1 - ROLL_R
HORN_REST = math.degrees(math.asin((ROLL_Z - SERVO_Z) / HORN_R))
ROLL_Y, _ = polar(SERVO_OUT_Y, SERVO_Z, HORN_R, HORN_REST)
HORN_TRAVEL, FLIP_TRAVEL = 105.0, 72.0


def horn_back(z):
    """Rear face (y) of the fully raised horn's bar at height z; the bar is as wide as the hub all along, to be safe."""
    a = math.radians(HORN_REST + HORN_TRAVEL)
    return SERVO_OUT_Y + (z - SERVO_Z) / math.tan(a) - HORN_HUB_R / math.sin(a)



# ------------------------------------------------------------------------------------------------ packing
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
ESC_L, ESC_W, ESC_H = size(ESC_ID)
BAY_Y0, BAY_Y1 = LID_Y0, AXLE_F - WHEEL_D / 2 - RUN - 1.1          # inside faces of the bay walls
BAY_T = 1.1
BAT_X, BAT_Y = 28.2, -11.9
BAT_Z = DECK_Z + FIT + BAT_H / 2
ESC_X, ESC_Y = -30.95, -8.15
ESC_Z = DECK_Z + 3 * FIT + ESC_H / 2
SW_X, SW_Y = -34.4, -19.2
SW_L, SW_W, _ = size(SWITCH_ID)
SW_FLANGE_Z, SW_FLANGE_T, SW_LEVER, SW_HOLE = 1.75, 0.5, 5.45, 7.5      # CAT, switch frame
SW_Z = BELLY_Z + 0.4 + SW_LEVER                   # lever points down, recessed
SW_SEAT = SW_Z - SW_FLANGE_Z - SW_FLANGE_T         # top of the block the flange is screwed on, from inside
SW_SLOT = (4.0, 1.7)                              # half size of the slot the lever slides in

# ------------------------------------------------------------------------------------------------ fasteners
M2_CLEAR, M3_CLEAR, M2_TAP, M3_TAP = 2.4, 3.4, 1.6, 2.5
INSERT_R, INSERT_L, BOSS_R = 1.45, 3.0, 2.8       # bore for the 3.2 mm heat-set insert
HEAD2_R, HEAD2_H = 2.0, 1.3                       # M2 button head pocket
LID_T = 1.1
LID_Z0 = LID_TOP - LID_T
POST_R = 3.0
LID_SCREWS = [(45.7, -9.8), (27.1, -26.15)]        # right side; photo: (46.3, -9.8), (29.1, -27.5)
M3_LEN, M2_LID, M2_SWITCH = 10.0, 5.0, 4.0
CHIP = 0.4                                        # pilot runs on past the screw tip
CAP_BOSS_Z = 4.0                                  # cap bosses stand on floor pads of this height
CAP_SCREWS = [(1.0, -31.8), (18.8, -25.6), (-18.8, -25.6)]
FCAP_SCREWS = [(0.0, 9.0), (16.9, 1.9), (-16.9, 1.9)]
CAP_Z0 = MOTOR_TOP + FIT
FCAP_Y1 = 13.3
CAP_TOP = ARM_Z0 - GAP                             # everything under the arm stays this low
HOLD_Z = SERVO_Z + SERVO_W / 2 + 0.1              # underside of the straps over the servo ears

# ------------------------------------------------------------------------------------------------ hinge
PIN_R, PIN_FIT = 1.0, 0.1
KNUCKLE_R, LUG_R = 1.95, 2.7                      # the arm knuckles pass close over the servo ear
LUG_X0, LUG_X1 = TAB_X - TAB_HW, TAB_X + TAB_HW
PIN_X0, PIN_X1 = TAB_X - ARM_NECK + 0.4, TAB_X + ARM_NECK - 0.4
STRAP_T, STRAP_POST_Z = 1.8, 5.6

YELLOW, WHITE, GREY, STRIP, BLACK, RED, STEEL = "#e9bd1c", "#ece6da", "#77777c", "#a3a196", "#1b1c1e", "#d8262c", "#b9bcc0"

# ------------------------------------------------------------------------------------------------ plate nuts
NUT_AF, NUT_T, NUT_WEB = 5.5, 1.8, 2.2
M3_PLATE = 5.0
SPINE_HW = 5.6                                    # tongue of the arm flange round the centre nut
MOTOR_CLEAR = (AXLE_F + MOTOR_L / 2 + GAP, MOTOR_TOP + 0.7)     # y, z the arm keeps out of at rest
HORN_ROOM = 0.7                                   # the caps and posts stay this far from the horn's sweep
ARM_Y1 = FRONT_Y - WALL - RUN / 2                 # the arm stays behind the front wall
NUT_EDGE = NUT_AF / 2 + 1.0                       # flange past the nut centre
FLANGE_T = NUT_WEB                                # the nuts bear on the underside of the flange
ARM_NOTCH_Y, ARM_FLARE_Y, ARM_WIDE_Y = HINGE_Y + 5.0, -8.0, 4.0
ARM_BULGE = 4.0                                   # the left edge runs out over the horn first

# ------------------------------------------------------------------------------------------------ inside corners
ROOT_UP, ROOT_R = 1.12, 1.06                      # upright inside corners, then all others
KEY_DIGITS = 2
NOTCH = 0.75                                      # two faces that turn less than 44 deg make no notch (difference of their normals)
SOFT = 43.0                                       # low steps slope at this angle, no notch to round
BED_RIB = (2.3, 5.2)                              # ribs beside a motor: from the gearbox face inwards
STOP_D = 3.4                                      # end stop behind a motor
BED_PAD = 1.2                                     # half width of the pads under a motor
CAP_PAD_X = (GEAR_X - 4.0, MOTOR_X, MOTOR_BACK + 1.6)
SHELF_Z = LID_Z0 - GAP                            # cap bosses under a lid end here
RIDGE_FOOT, RIDGE_OUT = 2.6, 1.0                  # sloped foot of the ridge that carries a lid on the bumper
HORN_SLOT = (HORN_X0 - HORN_ROOM, HORN_X1 + HORN_ROOM / 2)
CASE_POST = 2.2                                   # posts round the servo ears
BLOCK_X = (-4.4, 5.3)                             # it opens the rear wall below, this far to each side
BLOCK_GAP = 1.2
# block that joins the middle cap boss and the strap post
LIP_MIN = 1.2                                     # bumper is cut off where the flipper leaves less than this
WING_FOOT = 0.4                                   # corner cuts of a folded end start this far past the fold line
FENCE_LEG, BAT_FENCE_H, ESC_FENCE_H = 2.2, 4.0, 6.5
STRAP_TAIL_R = 3.6
BED_PAD_X = (GEAR_X - 4.0, MOTOR_BACK + 3.8)      # pads under a motor
CAP_TIP = CAP_SCREWS[1][1] + BOSS_R + 1.2         # front edge of the rear cap
PIN_BITE = 0.03                                   # arm knuckles grip the pin
NOTCH_ROOM = 1.6                                  # arm notch ahead of the lug
PAD_L = 3.0                                       # half length of the hold-down ribs under a lid
ESC_RIB_IN = 0.8                                  # they stand this far in from the ends of the ESC
CAP_EDGE = FCAP_SCREWS[1][1] - BOSS_R - 1.3       # rear edge of the front cap
FAR = 99.0                                        # past every part
GUARD_X, GUARD_T = (-17.6, -14.2), 1.2            # guards that keep the leads out of the horn's sweep
GUARD_Y, GUARD_Z = (-4.6, -18.7), LID_Z0 - 1.5
POST_BACK = 1.2                                   # the ear posts stop short of the ear ends, away from the cap screws
SW_WALL = 0.95                                    # round the switch's inserts
