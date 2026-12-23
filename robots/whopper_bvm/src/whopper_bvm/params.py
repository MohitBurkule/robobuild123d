"""Whopper BVM masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

PHOTO numbers come from one camera solved over 23 left/right point pairs of the aws76 photo (pose/landmarks.json). The
solve gives ratios with Y = 0 at the plate screws; SCALE makes them mm so that a 10 mm thick N10 gearmotor just fits
under the lid and the robot stays inside the 150 mm square. CAT numbers are read from robot/catalog.py. Everything else
is a clearance, a wall or a relation.
"""
import math

from robot import shapes
from robot.catalog import find

MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID = "malenki_nano", "switch_bbb_ant_rvrn2"


def size(cid):
    """(x, y, z) size of a catalogue part in its own frame."""
    bb = shapes.to_solid(find(cid).shape).bounding_box()
    return bb.size.X, bb.size.Y, bb.size.Z


# ------------------------------------------------------------------------------------------------ photo masters
SCALE = 1.06


def ph(*v):
    """Photo units to mm."""
    out = tuple(round(x * SCALE, 2) for x in v)
    return out if len(out) > 1 else out[0]


BODY_HW = ph(70.0)                       # outer side faces
REAR_Y = ph(-48.4)
FRONT_Y = ph(-7.0)                       # vertical front face of the bar
LID_FRONT_Y = ph(-9.6)                   # front edge of the flat top
LID_LIP_Y = LID_FRONT_Y + 1.0            # lid edge; the tub carries the bevel from there
LID_TAB = (31.5, 36.5, 60.0)       # x of the tab that reaches the front face under the hook bracket
BEVEL_DROP = 2.4
BEVEL_Y = ph(-26.3)                      # outer corner: the plan cut from the ramp top to the side face
RAMP_IN, RAMP_OUT = ph(51.5, 58.7)       # ramp strip where it meets the lid
RAMP_TIP_IN, RAMP_TIP_OUT = ph(64.6, 69.6)
RAMP_TIP_Y = ph(43.0)
ARCH_LOW, ARCH_HIGH = [ph(43.9, -7.0), ph(54.7, 0.5)], [ph(40.0, -7.0), ph(54.7, 2.8)]  # front face sweeping into the ramp: foot, top
WHEEL_IN, WHEEL_OUT, AXLE_Y = ph(59.0, 67.0, -36.0)
HINGE_Y, HINGE_Z = ph(-41.4, 20.4)
TOWER_X0, TOWER_TOP = ph(16.0, 22.6)     # hinge towers either side of the arm
ARM_TOP_R, ARM_TOP_F = ph(-32.2, 25.4), ph(-5.2, 20.5)   # (y, z) of the arm's flat top
ARM_TOP_HW, ARM_HW = ph(8.8, 14.8)
FIN_TIP = ph(8.7, -43.1, 24.4)
PLATE_BOT, PLATE_TOP = ph(15.1, 2.3, 13.1), ph(17.0, -6.0, 24.1)  # corners of the chevron plate
PLATE_FLAT, PLATE_VEE = ph(14.3), ph(6.7)     # flat top corners end, valley half width
PLATE_VEE_T = 0.42                       # height of the valley, share of the plate
PLATE_SCREW_X, PLATE_SCREW_Z = ph(10.5, 16.8)
TINE_IN, TINE_OUT, TINE_TIP_Y = ph(9.4, 14.8, 42.3)
TINE_ROOT = ph(3.0, 12.8)
WEB_END = ph(14.0, 4.2)                  # lower front edge of the scoop between the tines
FORK_X = ph(25.2)
FORK_TOP = [ph(11.9, 14.9), ph(14.5, 12.0), ph(20.0, 8.6), ph(30.0, 5.8), ph(41.2, 3.2)]  # curved top edge of the fork
FORK_TIP_Y = ph(48.5)
FORK_SCREWS = [ph(17.4, 4.4), ph(23.4, 4.0)]
LUG_SCREW = ph(30.5, 9.2)                # (x, z) of the screw that holds the fork carrier to the front face
LUG_FACE = ph(-2.6)
SCREW_REAR_IN, SCREW_REAR_OUT, SCREW_FRONT = ph(25.1, -45.0), ph(54.62, -44.8), ph(62.9, -21.5)  # lid screws
HOOK_SCREW_IN, HOOK_SCREW_OUT = ph(37.2, -10.3), ph(50.6, -2.4)
HOOK_X, HOOK_TIP = ph(45.4), ph(0.6, 26.8)
HOOK_W, HOOK_TIP_T, HOOK_ROOT = 4.4, 2.4, ph(2.7)         # horn width, thickness at the tip, reach of its root
SWITCH_X = ph(39.8)
BUMP_TOP = ph(19.4)

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 1.6
FLOOR_T = 1.2
LID_T = 1.2
RIB = 1.2
FIT = 0.15
POCKET = 0.35
GAP = 0.5
RUN = 1.0
EPS = 0.5
FAR = 99.0                               # beyond the robot, for cutters
MOTOR_FIT = 0.08                         # the screwed lid clamps the gearmotors, so they fit snugly
BLEND = 1.06                             # radius of the inside corners
BLEND_UP = 1.14
PAD_SLOPE = 1.3                          # low pads and ribs have leaning sides instead of sharp inside corners

# ------------------------------------------------------------------------------------------------ heights
WHEEL_D = 16.8
AXLE_Z = WHEEL_D / 2
MOTOR_LEN, MOTOR_W, MOTOR_H = size(MOTOR_ID)
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
BELLY_Z = 1.6
DECK_Z = BELLY_Z + FLOOR_T
LID_Z0 = MOTOR_TOP + FIT
TOP_Z = LID_Z0 + LID_T
INNER_HW = BODY_HW - WALL
INNER_REAR = REAR_Y + WALL
INNER_FRONT = FRONT_Y - 2 * WALL         # under the lid's front bevel
LOW_FRONT = FRONT_Y - 2.0                # below the bevel, for the battery lead
LOW_TOP = 9.6
CENTRE_TOP = LID_Z0 - RUN                # front wall under the arm

# ------------------------------------------------------------------------------------------------ drive
SHAFT = find(MOTOR_ID).shaft
WHEEL_W = WHEEL_OUT - WHEEL_IN
WHEEL_X = (WHEEL_IN + WHEEL_OUT) / 2
WELL_X1 = WHEEL_IN - RUN                 # inner wall of the wheel well
WELL_X0 = WELL_X1 - WALL
WELL_R = WHEEL_D / 2 + RUN - 0.2
CAN_STEP = 1.5                           # CAT: the can starts ahead of the solder tabs
MOTOR_X = WELL_X0 - MOTOR_FIT - SHAFT["at"][0]
MOTOR_BACK = MOTOR_X + find(MOTOR_ID).ports["terminals"][0] + CAN_STEP
SHAFT_SLOT = 4.6
TYRE_T, RIB_N, RIB_H = 1.8, 30, 0.45
HUB_R = WHEEL_D / 2 - TYRE_T
RIM_T = 1.6
BOSS_R = 3.2
SPOKES, SPOKE_W = 3, 2.4
SHAFT_R = SHAFT["dia"] / 2
FLAT_Z = 1.0                             # CAT: D flat height over the shaft axis
BORE_FIT = -0.02

# ------------------------------------------------------------------------------------------------ centre bay: servo
TOWER_T = 2.0
TOWER_X1 = TOWER_X0 + TOWER_T
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)
SERVO_CASE = 23.0                        # CAT
SERVO_EAR_Z, SERVO_EAR_T = 6.9, 2.5      # CAT
SERVO_X = -3.0
SERVO_FACE = SERVO_X + SERVO_H / 2
SERVO_Y = -27.4
SERVO_OUT_Y = SERVO_Y + (SERVO_CASE - SERVO_W) / 2
SERVO_Z = DECK_Z + 0.3 + SERVO_W / 2
SERVO_TOP = SERVO_Z + SERVO_W / 2
EAR_X = SERVO_X + SERVO_EAR_Z
EAR_POST_X, EAR_POST_Y, CASE_GAP = 2.4, 0.6, 0.4
HORN_X0 = SERVO_FACE + 0.3
HORN_X1 = HORN_X0 + 2.0
HORN_R, ROLL_R, HORN_HUB_R = 9.2, 1.8, 2.7
HORN_REST, HORN_TRAVEL = 10.0, 70.0     # deg: roller a little over the servo shaft at rest
STRIKER_GAP = 0.1

TAIL_Z0 = SERVO_TOP + 0.3                # cover behind the arm, over the servo and the wire lane
TAIL_T = 1.4
TAIL_Y1 = ARM_TOP_R[0] - 1.8
TAIL_SCREW = (11.5, REAR_Y + 3.9)
TAIL_FOOT = 2.0                          # foot past the screw
TAIL_SEAT = LID_Z0 + 2.2                 # counterbore floor
TAIL_BOSS_Z = (2.3, 7.4)                 # its underside climbs away from the rear wall

# ------------------------------------------------------------------------------------------------ side bays
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
MOTOR_FRONT = AXLE_Y + MOTOR_W / 2 + POCKET
BAT_Y = MOTOR_FRONT + 0.05 + BAT_W / 2
BAT_X = ph(33.9)                         # its lead leaves between the two front screw columns
BAT_Z = LID_Z0 - 0.2 - BAT_H / 2
ESC_L, ESC_W, ESC_H = size(ESC_ID)
ESC_X = -(TOWER_X1 + 6.0 + ESC_L / 2)
ESC_Y = MOTOR_FRONT + 1.6 + ESC_W / 2
ESC_Z = LID_Z0 - FIT - ESC_H / 2

# ------------------------------------------------------------------------------------------------ switch in the lid
SW_L, SW_W, _ = size(SWITCH_ID)
SW_FLANGE_Z, SW_FLANGE_T, SW_LEVER, SW_HOLE, SW_BODY_L = 1.75, 0.5, 5.45, 7.5, 10.6  # CAT
SWITCH_Y = INNER_REAR + POCKET + SW_W / 2 + 0.2

# ------------------------------------------------------------------------------------------------ fasteners
M2_CLEAR, M2_TAP = 2.4, 1.6
BOSS_R2 = 2.4
HEAD_R, HEAD_H = 1.75, 1.3               # M2 button head
LID_SCREW_L = 8.0
CHIP_ROOM = 0.8
LUG_SCREW_L = FORK_SCREW_L = 10.0
FORK_HOLE = 2.2

# ------------------------------------------------------------------------------------------------ arm
ARM_WALL = 1.6
ARM_LOW = TOP_Z + RUN                    # the arm's skirt over the bar
PIN_R = 1.0
ARM_TRAVEL = 18.0
FORK_T = 3.0
CHEEK_T = 2.0
TIP_Z, BLUNT = 0.3, 0.6
RAMP_BLUNT = 1.1

BLACK, GREY, SMOKE, STEEL, TYRE = "#1b1e1d", "#35393c", "#3b3632", "#c9cac6", "#8f9391"
SEAM = 0.3


def polar(y, z, r, deg):
    a = math.radians(deg)
    return y + r * math.cos(a), z + r * math.sin(a)


ROLL_Y, ROLL_Z = polar(SERVO_OUT_Y, SERVO_Z, HORN_R, HORN_REST)
STRIKER_Z = ROLL_Z + ROLL_R + STRIKER_GAP

# the switch hangs in the lid bump, its body clear of the motor below
SW_SEAT = MOTOR_TOP + 3.5 + FIT
SW_PAD = 0.75                             # pads under the switch flange clear the pocket's rounded floor
SW_CORNER = 1.2                          # radius along the pocket's floor
SW_Z = SW_SEAT - SW_FLANGE_Z
SW_ROOM = (SW_L / 2 + 1.9, SW_W / 2 + 1.1)  # half size of the pocket, room for rounded corners
BUMP_HX = SW_ROOM[0] + 0.95
BUMP_Y1 = ph(-37.0)
HOOK_T = 1.6
RAMP_FLAT = 3.2                          # level strip where the ramp leaves the lid
STEP_X = ph(42.8)                        # the raised step beside the lid starts here
LID_GROOVE = 1.35                        # gap ahead of the lid, room for the tub's inside corner
FIN_BLUNT = 1.2
KEY_SLOPE = 1.25                         # its sides lean, so neither part has a sharp notch
CARRIER_KEY, KEY_HALF = 0.8, (1.8, 1.0)  # key on the fork carrier: depth, half size at its end
KEY_DROP, KEY_CORNER = 2.9, 1.0          # its place under the screw, cut corners
RELIEF_R, RELIEF_IN = 1.2, 0.7           # corner relief of the motor pocket

# chevron plate frame: origin at the middle of its bottom edge, x across, `up` along the plate, `out` its normal
PLATE_T = 1.6
_dy, _dz = PLATE_TOP[1] - PLATE_BOT[1], PLATE_TOP[2] - PLATE_BOT[2]
PLATE_L = math.hypot(_dy, _dz)
PLATE_UP = (_dy / PLATE_L, _dz / PLATE_L)
PLATE_OUT = (_dz / PLATE_L, -_dy / PLATE_L)
PLATE_SCREW_V = (PLATE_SCREW_Z - PLATE_BOT[2]) / PLATE_UP[1]

# ------------------------------------------------------------------------------------------------ details named for the part code
STOP_H = 4.5                             # post behind each gearmotor
LUG_R, LUG_LOW = 3.4, 5.4                # fork carrier: head of the lug, its length below the screw
CARRIER_Z0, CARRIER_Z1 = 1.2, 7.2        # clamp heights, under the lug screw's driver path
NECK_LOW = 4.2                           # neck top below the lug screw
CLAMP_BACK, CLAMP_END = 4.0, 3.0         # clamp behind the fork, past the last screw
CLAMP_NOSE = (2.7, 1.4)                  # cheek height over the front screw, at its end
SLOT_RELIEF = 1.4                        # corner fillets of the clamp slot stay clear of the fork
HEAD_ROOM = 0.6
FORK_FOOT = (22.0, 1.6)                  # y where the fork's belly leaves the floor, height at its back
FORK_BACK_Z = FORK_TOP[0][1] - 0.6
STEP, STEP_R = 0.5, 0.25
WIRE_WINDOW = (1.0, 5.0, 3.3, 9.3)       # y from the rear wall, z
GUSSET_W, GUSSET_TOP_W, GUSSET_FLAT = 4.6, 1.4, 2.0
GUSSET_FRONT = LID_FRONT_Y - 6.4
GUSSET_SLOT = (1.4, 5.0, 6.0)            # wall left inside, distance from hinge and from the front end
TRUSS = [ph(33.1, -22.2), ph(47.2, -32.2), ph(53.0, -26.5), ph(45.8, -18.7), ph(37.3, -32.4)]
TRUSS_W, TRUSS_H = 1.4, 0.6
TRUSS_SLOPE = 2.7
EAR_W, EAR_R = 3.2, 3.0                  # hinge ears of the arm
FIN_T = 1.6
TINE_BACK = FRONT_Y + 3.4
WEB_T = 1.8
ROOT_H = 1.5
PLATE_BACK = 3.6                         # extra thickness behind the plate for its screws
PIN_PRESS, PIN_RUN = 0.03, 0.12
STRIKER_L = (12.5, 2.0)                  # leg behind and ahead of the roller
SKIRT = 3.2                              # height of the arm's upright side over the lid, at the front
