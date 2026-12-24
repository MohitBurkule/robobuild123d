"""Zero master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, z = 0 on the axles.

Solved from the AWS 71, 74 and 76 photos together (about 20 marked points and the tyre outline in each, left/right symmetric, all
cameras free; most points within 4 px in 1000). Scale: the scoop is taken as 100 mm wide, right for the 4 inch cube of those years.
"""
from robot.cad.chassis import Gearmotor, Pack, Plan
from robot.cad.clamshell import Motor

# ---- bought parts by catalogue id: swap one and the tub, the lid and the spec follow
MOTOR = "bbb_n10_600rpm"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"
SWITCH = "switch_slide_12x4"

RUN = 1.3                          # running clearance beside a tyre
WHEEL_R = 12.0
WHEEL_W = 13.0
AXLE_Y = 13.3
RIM_R, RIM_DEPTH = 7.7, 6.0        # the hollow rim seen in the outer face

# ---- body: a wedge-shaped plan, narrow at the back, cut in beside each wheel
WALL = 2.0
SIDE_X = 31.0                      # outside of the wall beside the wheel
FRONT_Y = 28.0
STEP_OUT = 6.0                     # just behind the wheel the body gets this much wider per side: its widest point
STEP_X, STEP_Y = SIDE_X + STEP_OUT, 0.0
REAR_X = 11.3                      # half width of the rear edge
REAR_Y = -43.9
BELLY = 1.6                        # underside over the floor
TOP = 19.5                         # top of the lid over the floor
Z0, Z1 = BELLY - WHEEL_R, TOP - WHEEL_R
PLAN_R = 1.5
BAY_R = 1.5                        # upright corners of the room and the lid
FLOOR_T = 1.6
LID_T = 2.0
FIT = 0.1                          # printed pocket to a bought part, per side
LID_PLAY = 2 * FIT                 # lid to the walls it sinks between
SEAT_R = 1.1                       # between the lid's seat and the walls

# ---- places, from above; switch and rear screws follow the side walls
BATTERY_AT = (0.0, -4.4)
ESC_AT = (0.0, -23.2)
SWITCH_AT = (SIDE_X - 8.0, -3.5)
REAR_SCREW = (SIDE_X - 10.0, -14.0)
LID_SCREWS = ((0.0, 22.6), REAR_SCREW, (-REAR_SCREW[0], REAR_SCREW[1]))
FRONT_SCREWS = [(s * x, z - WHEEL_R) for x, z in ((24.2, 11.8), (16.1, 13.5)) for s in (-1, 1)]      # (x, z)
SCREW_DEPTH = 7.2                  # the blocks behind the front screws reach this far back
SWITCH_SLOT = (-3.0, 6.2, -2.2, 1.2)          # opening in the lid over the slider, from the middle of the switch

# ---- fittings
POST_GAP = 3.0                     # a screw post this close to a wall runs into it: the rear walls slant, so a corner comes closer
SADDLE = 1.5                       # ribs under a motor
RIB = 1.4                          # cradle walls, switch posts
CRADLE_UP = 2.0                    # the motor cradle ends this far above the axle
SHAFT_PLAY = 2 * FIT               # slot in the wall round the gearbox's bushing
FENCE_T, FENCE_UP, FENCE_LAP = 1.2, 3.0, 5.0  # low walls round the corners of pack and board
PRESS_T, PRESS_L = FENCE_T, 7.0    # lid ribs on pack and board
CLAMP_HALF = 1.0                   # half width of the lid rib along each motor
TONGUE_T = FENCE_T                 # root of the lid's tongues in the shaft slots

# ---- relations
WHEEL_X = SIDE_X + RUN + WHEEL_W / 2
FLOOR_Z, LID_Z = Z0 + FLOOR_T, Z1 - LID_T     # top of the floor, underside of the lid
MOT = Gearmotor.of(MOTOR)
DRIVE = Motor("m", AXLE_Y, SIDE_X - WALL, MOTOR)
BATTERY_BOX = Pack.of(BATTERY).at(*BATTERY_AT, FLOOR_Z)
ESC_BOX = Pack.of(ESC).at(*ESC_AT, FLOOR_Z)
SWITCH_BOX = Pack.of(SWITCH).at(*SWITCH_AT, LID_Z - FIT - Pack.of(SWITCH).size[2])


def plan(r):
    """Outline of the tub from the rear to the front, its outside corners rounded by `r`."""
    return Plan(((REAR_X, REAR_Y, r), (STEP_X, STEP_Y, r), (SIDE_X, STEP_Y, PLAN_R), (SIDE_X, FRONT_Y, r)))


# ---- scoop: one aluminium sheet with a wide bend, its hollow face forward
PLATE_T = 1.5
HALF_W = 50.0
TIP = (46.4, 1.7 - WHEEL_R)        # (y, z) of the front face at the floor edge
TOP_Z = 20.1 - WHEEL_R
CURVE_R = 4.0                      # radius of the front face between the upright band and the floor blade
CORNER_Z = 4.0 - WHEEL_R           # where the two flat faces would meet
TOP_X, TOP_CUT = 43.0, 4.0         # the top corners are cut back

# ---- tail: the robot leans back on a printed skid block, screwed up into a pocket in the floor and cheap to replace
SKID = (0.0, REAR_Y + 7.0)
SKID_X, SKID_Y, SKID_GAP = 5.0, 4.2, 0.15      # half sizes and clearance per side
SKID_Z = 0.3 - WHEEL_R             # its underside
SKID_IN = 3.0                      # depth of the pocket
SKID_WEB = 2.2                     # under the screw head, which sits well inside the block
SKID_LEN = 6
SKID_WALL = 1.2
SKID_BEVEL = 1.2
SKID_R = 1.4                       # its upright corners
HEAD_R = 2.9
