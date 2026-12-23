"""Baby Boomer masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

PHOTO numbers come from one camera fit (bundle adjustment) over about 60 points of aws72 and aws73. The fit gives
ratios; SCALE turns them into mm so that the wheels are a stock 23 mm and the lid screw heads measure as M3.
CAT numbers are read from robot/catalog.py. Everything else is a clearance, a wall or a relation.
"""
import math

from robot import shapes
from robot.catalog import find

# ------------------------------------------------------------------------------------------------ catalogue picks
MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID = "malenki_nano", "switch_bbb_ant_rvrn2"


def size(cid):
    """(x, y, z) size of a catalogue part in its own frame."""
    bb = shapes.to_solid(find(cid).shape).bounding_box()
    return bb.size.X, bb.size.Y, bb.size.Z


# ------------------------------------------------------------------------------------------------ photo masters
SCALE = 1.09
BODY_HW = 36.0  # half width of tub and lid (fit 31.5 x SCALE, less the wheel gap)
FRONT_Y = 36.2  # tub and lid front edge
AXLE_F, AXLE_R = 23.6, -29.8  # wheel centres along Y
WHEEL_D, WHEEL_W = 22.6, 6.8
WHEEL_OUT = 43.8  # outer wheel face
SCREW_X, SCREW_YF, SCREW_YR = 26.4, 32.2, -20.6  # lid screws
FLAP_HW = 10.6                     # yellow flap half width
FLAP_FRONT, RAMP_TIP = 38.2, 60.4  # front step of the flap, ramp tip
STEP_Z = 9.0                       # where the front step turns into the ramp
HINGE_Y, HINGE_HW = -15.6, 9.4  # hinge pin line, hinge half width
LEAF_R, LEAF_F = -24.0, -7.6  # rear edge of the rear leaf, front edge of the front leaf
FLAP_SCREW_Y = 22.6  # single screw on the flap's centre line
FORK_X, FORK_TIP = 31.0, 80.4  # fork plane, fork tip
BARB_Y = 65.0  # step (barb) on the fork
BLOCK_OUT = 47.8  # outer end of the front blocks, ahead of the wheels
BLOCK_NOSE = 44.4  # foremost face of the front blocks
SIDE_Y0, SIDE_Y1 = -13.6, 11.0  # dark green block between the right wheels

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 1.8                         # printed wall
FLOOR_T = 1.5
RIB = 1.2                          # cradle ribs
FIT = 0.15                         # gap between stacked faces (lid, seats)
BLEND = 1.06                       # radius of every inside corner of the tub: no notch to crack from
FOOT_GAP = 0.02                    # least gap between a fillet and the chamfer over it
BLEND_UP = 1.14                     # upright inside corners
POCKET = 0.35                      # pocket clearance per side: a square part still clears a BLEND corner
LIFT = 0.3                         # parts stand on pads, clear of the floor fillets
PAD_TAPER = 50.0                   # deg, soft sides of pads and seats
GAP = 0.5                          # static parts that must not touch
RUN = 1.0                          # running clearance
EPS = 0.5                          # boolean overshoot
FILLET = 1.0

# ------------------------------------------------------------------------------------------------ heights
AXLE_Z = WHEEL_D / 2
MOTOR_LEN, MOTOR_H, MOTOR_W = size(MOTOR_ID)          # the 12 mm side stands upright, the 10 mm side lies along Y
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
BELLY_Z = 2.4
DECK_Z = BELLY_Z + FLOOR_T                            # inside floor
LID_T = 2.4
LID_Z0 = MOTOR_TOP + FIT                              # the lid holds the motors down
TOP_Z = LID_Z0 + LID_T
INNER_HW = BODY_HW - WALL
REAR_Y = AXLE_R - MOTOR_W / 2 - POCKET - WALL
CORNER_R = 2.0                                        # plan corners of tub and lid

# ------------------------------------------------------------------------------------------------ drive
SHAFT = find(MOTOR_ID).shaft
MOTOR_X = INNER_HW - POCKET - SHAFT["at"][0]             # gearbox face against the side wall
MOTOR_BACK = MOTOR_X + find(MOTOR_ID).ports["terminals"][0]
STOP_W, STOP_H = 4.0, 5.0                             # little post behind each motor
SHAFT_SLOT = 4.6                                      # U slot: the 4 mm gearbox collar drops in from the top
WHEEL_IN = WHEEL_OUT - WHEEL_W
WHEEL_X = (WHEEL_OUT + WHEEL_IN) / 2
TYRE_T = 2.0
RIB_N, RIB_H = 36, 0.5                                # tread ribs
HUB_R = WHEEL_D / 2 - TYRE_T
RIM_T = 1.8
BOSS_R = 3.4
SPOKES, SPOKE_W = 3, 2.6
SHAFT_R = SHAFT["dia"] / 2
FLAT_Z = 1.0                                          # CAT: D flat height over the shaft axis
BORE_FIT = -0.02                                      # press fit
SHAFT_TIP = MOTOR_X + SHAFT["at"][0] + SHAFT["len"]

# ------------------------------------------------------------------------------------------------ packing (X rows)
ESC_L, ESC_W, ESC_H = size(ESC_ID)
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)            # L includes the ears
SERVO_CASE = 23.0                                     # CAT: case length without ears
SERVO_EAR_Z, SERVO_EAR_T = 6.9, 2.5                   # CAT: ear plane and thickness, servo frame
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
ESC_X = -INNER_HW + POCKET + ESC_W / 2
ESC_Y = 3.6
SERVO_X = ESC_X + ESC_W / 2 + GAP + SERVO_H / 2
SERVO_FACE = SERVO_X + SERVO_H / 2
SERVO_OUT_Y = -2.0                                    # output shaft
SERVO_Y = SERVO_OUT_Y - (SERVO_CASE - SERVO_W) / 2
SERVO_Z = DECK_Z + LIFT + SERVO_W / 2
SERVO_TOP = SERVO_Z + SERVO_W / 2
HORN_T = 2.0
HORN_X0 = SERVO_FACE + 0.2
HORN_X1 = HORN_X0 + HORN_T
GUARD_T = 1.2                                         # wall between horn and battery
GUARD_X = HORN_X1 + 4.0
BAT_X = GUARD_X + GUARD_T + POCKET + BAT_W / 2     # clear of the slit beside the flap: nothing sees it from above
BAT_Y0 = -17.1
BAT_Y = BAT_Y0 + BAT_L / 2
BAT_Z = DECK_Z + LIFT + BAT_H / 2
BAT_TOP = BAT_Z + BAT_H / 2
ESC_Z = LID_Z0 - FIT - ESC_H / 2                      # carried high under the lid, wires pass below
ESC_SHELF = ESC_Z - ESC_H / 2
SHELF_W = 1.7
ESC_POST = 3.0                                        # posts between the port pairs
ESC_STOP_Y = 6.6, 11.0                                # stop at the board's inner edge, ahead of the servo case
EAR_X = SERVO_X + SERVO_EAR_Z                         # ear mid plane
EAR_POST_X = 2.4                                      # post on each side of a servo ear
CASE_GAP = 0.6                                        # posts to servo case
EAR_POST_Y = 0.6                                      # post past the ear's end

# ------------------------------------------------------------------------------------------------ fasteners
M2_CLEAR, M25_CLEAR, M3_CLEAR = 2.4, 2.9, 3.4
INSERT_R, INSERT_L = 1.45, 3.0                        # bore for a 3.2 mm heat-set insert
BOSS_WALL = 1.6
M2_TAP, M25_TAP, M3_TAP = 1.6, 2.1, 2.5                          # pilots for screws cut straight into the print
M3_LEN, M2_LEN = 10.0, 6.0
BLOCK_SCREW_L, CHIP_ROOM = 10.0, 0.3                  # pilots run on past the screw tip
BOSS_HX = 3.4
BOSS_HY = 3.15

# ------------------------------------------------------------------------------------------------ hinge (stock 0.5 mm steel)
LEAF_T, PIN_R = 0.5, 0.75
KNUCKLE_RI = PIN_R + 0.05
KNUCKLE_RO = KNUCKLE_RI + LEAF_T
HINGE_Z = TOP_Z + KNUCKLE_RO
KNUCKLE_GAP = 0.2                                     # between the two knuckles
CURL = 215.0                                          # deg the leaf wraps round the pin
CURL_END = 2.35                                       # straight end, folded back down to the leaf
HINGE_SCREW_X = 5.2
HINGE_SCREW_YR = (LEAF_R + HINGE_Y - KNUCKLE_RO) / 2
HINGE_SCREW_YF = (LEAF_F + HINGE_Y + KNUCKLE_RO) / 2
HINGE_SCREW_L, SWITCH_SCREW_L = 4.0, 6.0
SEAT_Z0 = SERVO_TOP + POCKET                             # insert seats stop just above the servo

# ------------------------------------------------------------------------------------------------ flap
SLOT_HW = FLAP_HW + 0.6
SLOT_Y0 = HINGE_Y - 1.4
FLAP_REAR = HINGE_Y + KNUCKLE_RO + 0.8
FLAP_WALL = 1.6
RAMP_LIP = 0.7                                        # thickness of the ramp edge
RAMP_Z0 = 0.5                                         # ramp edge over the floor
CLEAR_TIP_Y = 50.0  # the translucent strip starts here
FLAP_RIB_X, FLAP_RIB_T = 4.0, 1.6                     # two ribs, the striker sits between them
FLAP_RIB_Y0, FLAP_RIB_Y1 = 14.0, FRONT_Y - WALL - GAP
FLAP_RIB_Z0 = 13.2
STEP_R = 5.0                                          # concave radius from step to ramp

# ------------------------------------------------------------------------------------------------ servo linkage
HORN_R = 12.6                                         # output shaft to roller
HORN_REST = -14.0                                     # deg, forward and slightly down
HORN_TRAVEL = 80.0
ROLL_R = 2.0
HORN_HUB_R = 3.4
FLAP_TRAVEL = 34.0
STRIKER_GAP = 0.1
STRIKER_BACK = 9.0                                    # length of the striker's sliding face
STRIKER_Y1 = 29.0


def polar(y, z, r, deg):
    a = math.radians(deg)
    return y + r * math.cos(a), z + r * math.sin(a)


ROLL_Y, ROLL_Z = polar(SERVO_OUT_Y, SERVO_Z, HORN_R, HORN_REST)

# ------------------------------------------------------------------------------------------------ front blocks and forks
BLOCK_IN = FLAP_HW + 1.0
BLOCK_Z0 = 1.6
BLOCK_SHOULDER = BODY_HW + 0.6
BLOCK_SIDE_Z = 9.0                                    # where the rounded shoulder meets the vertical outer edge
BLOCK_BEVEL = 2.5
BLOCK_LIP_Y, BLOCK_WAIST = 40.3, (41.4, 12.0)  # top lip, crease of the sloped front face
CREASE_R = 8.0                                        # soft crease across the front face
BLOCK_NOSE_Z = 4.0
TONGUE_T, TONGUE_Y = 2.4, 42.0  # tub floor tongue under each block
TONGUE_X0, TONGUE_X1 = 15.0, 27.8
BLOCK_SCREWS = (17.2, 25.4)
BLOCK_SCREW_Y = 39.25
FORK_T = 2.0
TONGUE_X2 = FORK_X + WALL                            # narrow end of the tongue, under the fork
FORK_Z = BELLY_Z + TONGUE_T + 0.1
FORK_TAIL = (38.4, 40.0)  # hook captured behind the block's front skin
FORK_TAIL_H, FORK_NECK_H = 5.0, 0.6
FORK_SHANK_H, FORK_HEAD_H = 2.6, 4.6
FORK_TIP_Z, FORK_BLUNT = 0.3, 0.5
FORK_FIT = 0.12
FORK_LOW = 2.3                                        # underside of the fork where it leaves the tongue

# ------------------------------------------------------------------------------------------------ side block with the switch
SIDE_X1 = 44.6
SIDE_Z0, SIDE_TOP = BELLY_Z, LID_Z0
SW_L, SW_W, _ = size(SWITCH_ID)
SW_X = BODY_HW + GAP + SW_W / 2
SW_Y = (SIDE_Y0 + SIDE_Y1) / 2
SW_FLANGE_Z, SW_FLANGE_T = 1.75, 0.5                  # CAT: flange face and thickness, switch frame
SW_LEVER, SW_PINS = 5.45, 5.75                        # CAT: reach of lever and pins, switch frame
SW_BODY_L = 10.6
CHAMBER_R, CHAMBER_H = 1.1, 2.3                       # round room for chips past the pilot: no sharp hole bottom
SW_HOLE = 7.5                                         # CAT: ear holes
SW_Z = SIDE_Z0 + 0.6 + SW_LEVER                       # lever points down, recessed 0.6 mm
NAIL_HY, NAIL_Z = 6.0, SIDE_Z0 + 3.2                # notch that lets a finger reach the lever
SW_SEAT = SW_Z - SW_FLANGE_Z
SIDE_SEAM_X = SW_X - SW_W / 2 + BLEND_UP              # colour change, outside root fillets and pocket corners
SW_TOP = LID_Z0 - 1.4                                 # roof of the switch pocket
WIRE_Z0, WIRE_Z1 = SW_TOP - 4.1, SW_TOP - 1.1         # window through the wall for the switch leads
WIRE_HY = 3.4

GREEN, YELLOW, DARK, BLACK, STEEL, CLEARISH = "#35d63a", "#dcee1c", "#0f7a5c", "#17181a", "#8d8a80", "#e6f0b8"
SEAM = 0.3                                            # overlap of two-colour prints
