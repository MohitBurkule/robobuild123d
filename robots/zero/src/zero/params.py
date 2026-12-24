"""Zero master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, z = 0 on the axles.

Solved from the AWS 71, 74 and 76 photos together (about 20 marked points and the tyre outline in each, left/right symmetric, all
cameras free; most points within 4 px in 1000). Scale: the scoop is taken as 100 mm wide, right for the 4 inch cube of those years.
"""
from robot.cad.clamshell import Box, Motor

RUN = 1.3                          # running clearance beside a tyre
WHEEL_R, WHEEL_W = 12.0, 13.0
AXLE_Y = 13.3
RIM_R, RIM_DEPTH = 7.7, 6.0        # the hollow rim seen in the outer face

# ---- body: a wedge-shaped plan, narrow at the back, cut in beside each wheel
WALL = 2.0
SIDE_X = 31.0                      # outside of the wall beside the wheel
FRONT_Y = 28.0
STEP_X, STEP_Y = 37.0, 0.0         # widest point, just behind the wheel
REAR_X, REAR_Y = 11.3, -43.9
Z0, Z1 = 1.6 - WHEEL_R, 19.5 - WHEEL_R
PLAN_R = 1.5
BAY_R = 1.5
WHEEL_X = SIDE_X + RUN + WHEEL_W / 2

MOTORS = [Motor("m", AXLE_Y, SIDE_X - WALL)]
BATTERY = Box("lipo_2s_180", 0.0, -4.4, pad=(10.0, 7.0))
ESC = Box("malenki_nano", 0.0, -23.2)
SWITCH = Box("switch_slide_12x4", 23.0, -3.5)
LID_SCREWS = [(0.0, 22.6), (21.0, -14.0, 35.6), (-21.0, -14.0, -35.6)]
FRONT_SCREWS = [(s * x, z - WHEEL_R) for x, z in ((24.2, 11.8), (16.1, 13.5)) for s in (-1, 1)]

# ---- scoop: one aluminium sheet with a wide bend, its hollow face forward
PLATE_T = 1.5
HALF_W = 50.0
TIP = (46.4, 1.7 - WHEEL_R)        # (y, z) of the front face at the floor edge
TOP_Z = 20.1 - WHEEL_R
CURVE_R = 4.0                      # radius of the front face between the upright band and the floor blade
CORNER_Z = 4.0 - WHEEL_R           # where the two flat faces would meet
TOP_X, TOP_CUT = 43.0, 4.0         # the top corners are cut back

# ---- tail: the robot leans back on a printed skid block, screwed up into a pocket in the floor and cheap to replace
SKID = (0.0, -36.9)
SKID_X, SKID_Y, SKID_GAP = 5.0, 4.2, 0.15      # half sizes and clearance per side
SKID_Z = 0.3 - WHEEL_R             # its underside
SKID_IN = 3.0                      # depth of the pocket
SKID_WEB = 2.2                     # under the screw head, which sits well inside the block
SKID_LEN = 6
SKID_WALL = 1.2
SKID_BEVEL = 1.2
SKID_R = 1.4                       # its upright corners
HEAD_R = 2.9
