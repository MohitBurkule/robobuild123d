"""Masters and relations (mm). X robot right, Y forward, Z up, axles at Z = 0.

PHOTO numbers come from one pinhole camera solved on 29 points of aws74 (pose/aws74_landmarks.json, 3 px rms). The
solve gives ratios; a 28 mm tyre makes the deck screw heads measure as M2 and their pairs 18 mm apart, the hole pitch
of a stock N20 bracket. The robot is the same shape upside down: turn the front end 180 degrees about the X axis and
you have the rear end.
"""
import math

from robot import shapes
from robot.cad.chassis import Gearmotor, MotorSeat, Pack
from robot.catalog import find

MOTOR_ID, BATTERY_ID, ESC_ID, SWITCH_ID = "bbb_n20_600rpm", "lipo_2s_350", "bbb_malenki_nano", "switch_bbb_ant_rvrn2"


def box(cid):
    """(min, max) corners of a catalogue part in its own frame."""
    bb = shapes.to_solid(find(cid).shape).bounding_box()
    return bb.min, bb.max


# ------------------------------------------------------------------------------------------------ photo masters
HALF_H = 11.2                                  # deck and belly, above and below the axles
WHEEL_R, WHEEL_OUT, WHEEL_IN = 14.0, 60.6, 51.4
AXLE_Y = 15.65                                 # midway between the two screws of a bracket
WAIST = 50.3                                   # half width between the wheels
BLOCK_TOP = (61.6, 58.8, 32.2)                 # front block at deck level: outer x, front corner x, front edge y
BLOCK_LOW = (67.1, (60.9, 40.2), (50.4, 51.1))  # at belly level: outer x, plan corner, tip corner
DECK_SCREW_X = 40.0
SWITCH_X, SWITCH_Y = 18.9, 26.4
SKIN_X, SKIN_TOP = 49.6, 0.13                  # clear ramp skin: half width, start as a share of the slope

# ------------------------------------------------------------------------------------------------ walls and fits
DECK_T, WALL, RAMP_T, BASE_T = 1.6, 1.5, 1.8, 2.0
FIT, RUN, EPS = 0.15, 1.2, 0.5
BLEND = 1.06                                   # radius of inside corners
BLEND_UP = 1.3                                 # upright ones: this much larger, so the deck fillet can roll round them
NUDGES = (1.0, 1.04, 1.1, 0.96)                  # tried in turn: some radii leave slivers where fillets meet
LIP = 1.0                                      # height of the blunt front lip
BLUNT = 1.0                                    # flat on the outer corners of the end blocks: no knife edge
RIB = 1.6
NOTCH_Y = AXLE_Y + WHEEL_R + RUN               # face of the end blocks behind and ahead of the wheels
DECK_Z = HALF_H - DECK_T                       # underside of the deck
REAR_IN = BLOCK_LOW[2][1] - 2 * RAMP_T - 2 * WALL           # end of the room in the rear block
BASE_Z = -HALF_H + BASE_T                      # inside of the base plate

# ------------------------------------------------------------------------------------------------ fasteners (M2)
M2_CLEAR, HEAD_D, HEAD_K = 2.4, 3.5, 1.3
CSK_D, CSK_K = 4.4, 1.2
INSERT_R, INSERT_L = 1.45, 3.0
NUT_H = find("nut_m2").shape["height"] if "height" in find("nut_m2").shape else 1.6
BOSS_R = 2 * 1.6                               # twice the insert radius
DECK_SCREW_L, BASE_SCREW_L, SWITCH_SCREW_L = 10.0, 6.0, 8.0

# ------------------------------------------------------------------------------------------------ drive
MOT, PACK, BOARD = Gearmotor.of(MOTOR_ID, lying=False), Pack.of(BATTERY_ID, 90), Pack.of(ESC_ID, 90)
MOTOR_X = MotorSeat.x_at_wall(MOT, WAIST, WALL, FIT)     # gearbox against the side wall
BRACKET_PITCH = 18.0
BRACKET_SIDE = MOT.width / 2 + FIT                  # inner face of a bracket leg, from the motor's axis
LEG_OUT = BRACKET_PITCH / 2 + BOSS_R
LEG_TOP = MOT.height / 2 + FIT                       # bracket legs butt on the deck bosses here
SHAFT_GAP = 0.3                                   # slot in the side wall, round the bushing on the shaft
STOP_W = 4.0
HUB_R, RIM_T, BOSS_HUB_R = 12.7, 1.6, 3.2
SPOKE_W, SPOKE_T, SPOKE_IN, SPOKE_FLARE = 2.4, 3.0, 0.8, 2.2   # spokes sit SPOKE_IN behind the rim face
BORE_FIT = -0.02
WHEEL_W = WHEEL_OUT - WHEEL_IN
WHEEL_X = (WHEEL_OUT + WHEEL_IN) / 2

# ------------------------------------------------------------------------------------------------ battery, ESC, switch
BAT_H, ESC_H = PACK.size[2], BOARD.size[2]
BAT_Z = BASE_Z + BAT_H / 2 + FIT
BAT_TOP = BAT_Z + BAT_H / 2
ESC_Z = BAT_TOP + FIT + ESC_H / 2
ESC_TOP = ESC_Z + ESC_H / 2
_lo, _hi = box(SWITCH_ID)
SW_L, SW_W, SW_BACK, SW_LEVER = _hi.X - _lo.X, _hi.Y - _lo.Y, _lo.Z, _hi.Z
SW_FLANGE_Z, SW_FLANGE_T, SW_PITCH = 2.25, 0.5, 15.0   # CAT: flange face, thickness, ear holes
SW_Z = HALF_H - 0.6 - SW_LEVER                         # lever ends 0.6 below the deck
SW_SEAT = SW_Z + SW_FLANGE_Z
SW_SLOT = (8.6, 4.2)

# ------------------------------------------------------------------------------------------------ base plate
BASE_INSET = 4.65                                      # belly opening behind the outer belly outline; the plate has FIT less
NOTCH_IN = NOTCH_Y - RAMP_T                              # its rear edge
PLATE_CORNER = 3.2                                     # cut off its pointed corners
_front, _rear = NOTCH_Y + 6.2, -NOTCH_Y + RAMP_T + BOSS_R
BASE_SCREWS = [(46.0, _front), (0.0, _front), (-46.0, _front), (27.0, _rear), (0.0, _rear), (-27.0, _rear)]

BLUE, BLACK, RED, CLEAR = "#0a66ab", "#33342f", "#a32b2a", "#8fa6c4"


def ramp(share):
    """(y, z) on the ramp face, share 0 at the deck edge and 1 at the lip."""
    y0, y1 = BLOCK_TOP[2], BLOCK_LOW[2][1]
    return y0 + (y1 - y0) * share, HALF_H * (1 - 2 * share)


RAMP_DEG = math.degrees(math.atan2(2 * HALF_H, BLOCK_LOW[2][1] - BLOCK_TOP[2]))
SKIN_T = 1.0
