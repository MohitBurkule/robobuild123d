"""Counterinsurgency masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

FIT numbers come from one camera fit (bundle adjustment) over 31 landmarks, 5 edge points and 12 wheel outline points
of the aws76 photo: residual 4 px rms on a 2000 px wide photo. The fit gives ratios; SCALE is set by the 14.6 mm
wheel radius that lets a stock N10 gearmotor lie under the lid, which also makes the screw heads M2.
CAT numbers are read from robot/catalog.py. Everything else is a clearance, a wall or a relation.
"""
import math

from robot import shapes
from robot.catalog import find

MOTOR_ID, BATTERY_ID = "bbb_n10_1000rpm", "lipo_2s_180"
ESC_ID, SWITCH_ID = "malenki_nano", "switch_bbb_ant_rvrn2"


def size(cid):
    """(x, y, z) size of a catalogue part in its own frame."""
    bb = shapes.to_solid(find(cid).shape).bounding_box()
    return bb.size.X, bb.size.Y, bb.size.Z


# ------------------------------------------------------------------------------------------------ photo masters (FIT)
F, HF = 25.5, 17.9                 # front top edge of the body: y, z
REAR_FIT, HR = -12.8, 22.2         # rear top edge
TILT = math.degrees(math.atan2(HR - HF, F - REAR_FIT))    # the lid falls towards the prongs
FB = 20.3                          # foot of the front wall: it leans in under the rim
BODY_HW = 51.0                     # body between the wheels
ARM_IN, ARM_OUT = 52.3, 60.5       # outer prongs
ARM_ROOT_Z, ARM_TIP, ARM_TIP_T = 16.5, 65.8, 2.2
AXLE_Y, WHEEL_R = -5.5, 14.6
WHEEL_IN, WHEEL_OUT = 52.5, 58.1
CR_X0, CR_X1, CR_TIP = 7.2, 10.9, 68.1        # centre prongs, right to left
CM_X0, CM_X1, CM_END, CM_END_T = -1.6, 4.5, 61.0, 3.0
CL_X0, CL_X1, CL_TIP = -9.2, -5.7, 68.5
CLEAR_TIP, CLEAR_T = 69.5, 1.0     # clear strip on the middle prong
CLEAR_ROOT = 58.5
PRONG_T = 1.4                      # height of a centre prong tip
SLOT_X0, SLOT_X1, SLOT_Y0 = -4.2, 4.6, 8.0    # opening in the lid behind the middle prong
BOSS_R, BOSS_L = 18.3, -17.0       # ends of the two thick roots either side of the slot
SCREWS = {"r": (52.0, 19.7), "l": (-52.0, 19.7), "m": (-9.2, 20.0), "b": (-11.2, -8.1)}
PLATE_Y0, PLATE_R = -9.2, 9.0      # wheel guard: rear end and its round
MID_Y0 = 23.5                      # root of the middle prong

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 1.5
FLOOR_T = 1.3
RIB = 1.2
FIT = 0.15                         # gap between stacked faces
POCKET = 0.2                       # pocket clearance per side
GAP = 0.5
CORNER = 0.35                      # pocket clearance where a square part meets a round corner
RUN = 1.0                          # running clearance
EPS = 0.5                          # boolean overshoot
BLEND = 1.05                       # inside corner radius in the load paths
BLEND_UP = 1.14                    # upright corners a little wider, so the floor fillet can run round them
TALL = 60.0                        # higher than the robot, trimmed by the lid plane

# ------------------------------------------------------------------------------------------------ lid plane frame
SIN, COS = math.sin(math.radians(TILT)), math.cos(math.radians(TILT))
NORMAL = (0.0, SIN, COS)


def on_lid(x, y, depth=0.0):
    """World point `depth` under the lid's top plane, below the point of that plane at (x, y)."""
    z = HF + (F - y) * SIN / COS
    return x, y - depth * SIN, z - depth * COS


# ------------------------------------------------------------------------------------------------ heights
AXLE_Z = WHEEL_R
BELLY_Z = 1.3
DECK_Z = BELLY_Z + FLOOR_T
LIP_Z = HF - 3.5                   # the upright rim ends here, the front wall leans in below it
LID_T = 1.6
TIP_Z = 0.3                        # prong tips over the floor

# ------------------------------------------------------------------------------------------------ plan
INNER_HW = BODY_HW - WALL
MOTOR_LEN, MOTOR_W, MOTOR_H = size(MOTOR_ID)
MOTOR_HALF_Y = (MOTOR_W * COS + MOTOR_H * SIN) / 2          # the motor lies parallel to the lid
REAR_IN = AXLE_Y - MOTOR_HALF_Y - CORNER
REAR_Y = REAR_IN - WALL
LID_Y0, LID_Y1, LID_HW = REAR_Y + WALL, F - WALL, INNER_HW
EAR_X, EAR_Y0, EAR_R = 55.0, 16.4, 1.5                      # lid corners over the outer screws
ROOT_Y0 = AXLE_Y + WHEEL_R + RUN + FIT                       # solid arm root ahead of the wheel
PLATE_IN = WHEEL_OUT + RUN

# ------------------------------------------------------------------------------------------------ drive
SHAFT = find(MOTOR_ID).shaft
MOTOR_WALL = INNER_HW - 0.8          # thicker wall at the gearbox: the lid then covers its collar too
MOTOR_X = MOTOR_WALL - CORNER - SHAFT["at"][0]
MOTOR_BACK = MOTOR_X + find(MOTOR_ID).ports["terminals"][0]
MOTOR_BOTTOM = AXLE_Z - MOTOR_H / 2
SHAFT_SLOT = 4.6
WHEEL_W = WHEEL_OUT - WHEEL_IN
WHEEL_X = (WHEEL_OUT + WHEEL_IN) / 2
TYRE_T = 2.6
HUB_R = WHEEL_R - TYRE_T
RIM_T = 1.6
HUB_BOSS_R = 3.6
SPOKES, SPOKE_W = 4, 2.6
SHAFT_R = SHAFT["dia"] / 2
FLAT_Z = 1.0                       # CAT: D flat height over the shaft axis
BORE_FIT = -0.02
CRADLE_X0 = 39.5                   # ribs hold the gearbox end
STOP_W, STOP_H = 4.0, 7.0

# ------------------------------------------------------------------------------------------------ battery, ESC (parallel to the lid)
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
ESC_L, ESC_W, ESC_H = size(ESC_ID)
WELL_WALL = 1.4
BAT_X = SLOT_X1 + WELL_WALL + 2 * FIT + BAT_L / 2
BAT_Y, BAT_DEPTH = 11.6, 8.2       # centre: over y, under the lid plane
BAT_AT = on_lid(BAT_X, BAT_Y, BAT_DEPTH)
BAT_AT = (BAT_X, BAT_Y, BAT_AT[2] + (BAT_AT[1] - BAT_Y) * SIN / COS)
ESC_X = -27.0
ESC_Y = 10.6
ESC_DEPTH = LID_T + FIT + ESC_H / 2
ESC_AT = on_lid(ESC_X, ESC_Y, ESC_DEPTH)
POST = 3.0
LOW_LANE = 7.5                     # height of wires under the ESC

# ------------------------------------------------------------------------------------------------ switch (lever through the belly)
SW_L, SW_W, _ = size(SWITCH_ID)
SW_X, SW_Y = 5.0, -5.6
SW_FLANGE_Z, SW_FLANGE_T = 1.75, 0.5                  # CAT: flange face and thickness, switch frame
SW_LEVER, SW_PINS = 5.45, 5.75                        # CAT: reach of lever and pins
SW_BODY_L, SW_HOLE = 10.6, 7.5                        # CAT: case length, ear holes
SW_Z = BELLY_Z + 0.6 + SW_LEVER
SW_SEAT = SW_Z - SW_FLANGE_Z
SW_TOP = SW_SEAT + 7.0
SW_WALL = 1.6
SWITCH_SCREW_L = 6.0

# ------------------------------------------------------------------------------------------------ fasteners
LID_SCREW, SWITCH_SCREW = "M2x8", "M2x6"
M2_CLEAR, M2_TAP = 2.4, 1.6
LID_BITE = 8.0 - LID_T              # thread in the tub under the lid
COLUMN_R = 3.2

# ------------------------------------------------------------------------------------------------ slot behind the middle prong
WELL_Z = 8.5                       # floor of the slot
WELL_RIDGES, WELL_RIDGE_H = (11.4, 15.0), 2.0

BLACK, DARK, TYRE, CLEARISH, HUB = "#1b1c1f", "#26282c", "#3a3b3d", "#c9c7bd", "#141517"
SEAM = 0.3
