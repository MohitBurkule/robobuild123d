"""DanTomThor masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0.

PHOTO numbers come from one camera fit (bundle adjustment with left/right symmetry) over about 90 points of aws72 and
aws70, typical error 2-3 px of 1400. They are in fit units; SCALE turns them into mm. The visible print layers of the shell
are 0.13-0.15 units apart, so with 0.2 mm layers SCALE is 1.4-1.5; 1.43 also puts the robot, arm folded back, just inside
the 150 mm square. CAT numbers are read from robot/catalog.py. Everything else is a clearance, a wall or a relation.
"""
import math

from robot import shapes
from robot.catalog import find

SCALE = 1.43


def ph(*v):
    """Photo fit units to mm."""
    return tuple(SCALE * c for c in v) if len(v) > 1 else SCALE * v[0]


def size(cid):
    """(x, y, z) size of a catalogue part in its own frame."""
    bb = shapes.to_solid(find(cid).shape).bounding_box()
    return bb.size.X, bb.size.Y, bb.size.Z


# ------------------------------------------------------------------------------------------------ catalogue picks
MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_hpn20_1000rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID = "malenki_nano", "switch_bbb_ant_rvrn2"

# ------------------------------------------------------------------------------------------------ hull corners seen in the photos (right side)
TOWER_REAR = ph(19.8, -19.6, 30.0)       # rear outer top corner of each tower
TOWER_FRONT = ph(17.1, -4.9, 29.6)       # where the top turns down
BROW = ph(16.7, 3.4, 27.7)               # lower end of the second facet
CHEEK = ph(20.2, 7.4, 24.7)              # upper end of the long front slope
ELBOW = ph(25.6, 6.0, 18.8)              # front corner of the side shelf
SHELF_REAR = ph(31.5, -13.5, 19.7)       # rear outer corner of the side shelf
SHELF_TOP = ph(25.4, -16.8, 23.2)        # rear inner corner of the side shelf
SHELF_SIDE_Y = ph(-3.7)                  # the shelf's outer corner
HIP = ph(34.5, 4.8, 8.6)                 # widest corner, on the seam between shell and base
TAIL = ph(31.8, -17.8, 8.6)              # rear corner on the seam
NOSE = ph(19.0, 27.2, 8.7)               # front slope's outer edge, lower down (under the scoop)
SEAM_FRONT = ph(18.6, 4.16)              # (y, z) of the seam where the scoop hides it
STERN = ph(20.0, -29.0)                  # (x, y) of the rear face at the seam; not in any photo
SLOT_HW, POCKET_Y0, POCKET_Z = ph(6.3, 1.5, 17.1)    # arm slot and the flat pocket in front of it: half width, rear sill, floor
# scoop
TIP = ph(32.0, 48.5, 0.0)
SCOOP_TOP = ph(22.8, 23.6, 17.2)
WING = ph(36.4, 25.0, 6.8)
WING_FOOT_Y = ph(40.8)
NOTCH_TOP, NOTCH_LOW, NOTCH_Z = ph(5.8, 3.4, 14.9)   # V notch: half widths, floor
TAPE_Y = ph(40.7)
# hammer
PIVOT_Y, PIVOT_Z = ph(-2.7, 24.6)
REST = 18.1                              # deg over the horizontal, pointing back
ARM_LEN, ARM_HW, ARM_HT = ph(51.1, 2.4, 2.4)
BLADE_U0, BLADE_U1 = ph(40.2, 50.2)      # along the arm
BLADE_V = ph(11.2)                       # half span across the arm

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 1.5
FLOOR_T = 1.5
FIT = 0.15
POCKET = 0.3
GAP = 0.5
RUN = 1.0
EPS = 0.5
BLEND = 1.06
BELLY_Z = 2.0
DECK_Z = BELLY_Z + FLOOR_T
LIFT = 0.15
RIDE = 0.3                               # scoop over the floor

# ------------------------------------------------------------------------------------------------ seam between shell and base
SEAM_Z = HIP[2]
SEAM_DROP = (SEAM_Z - SEAM_FRONT[1]) / (SEAM_FRONT[0] - HIP[1])
BED_T = 2.7                              # front of the base: plate that carries the scoop
BED_Z = BELLY_Z + BED_T
SEAM_END_Y = HIP[1] + (SEAM_Z - BED_Z) / SEAM_DROP

# ------------------------------------------------------------------------------------------------ drive
WHEEL_D, WHEEL_W = 22.0, 6.5
AXLE_Y, AXLE_Z = -5.0, WHEEL_D / 2
MOTOR = find(MOTOR_ID)
SHAFT = MOTOR.shaft
MOTOR_LEN, MOTOR_W, MOTOR_H = size(MOTOR_ID)
GEARBOX_W, GEARBOX_H = 12.0, 10.0        # CAT; lies on its wide side
FACE = 12.25                             # CAT: gearbox front face, motor frame
FACE_SCREW = 4.5                         # CAT: M1.6 face holes either side of the shaft
COLLAR_R, COLLAR_L = 2.0, 0.75            # CAT: round step on the gearbox face
BULK_T = 1.8                             # wall the gearbox is screwed to
BULK_X = 34.1                            # its inner face
MOTOR_X = BULK_X - FACE
MOTOR_BACK = MOTOR_X + MOTOR.ports["terminals"][0]
MOTOR_ROOM = GEARBOX_W / 2 + 2 * POCKET   # half width kept free over each motor, so it lifts straight out
BULK_HW = FACE_SCREW + 3.2               # half width of that wall
BULK_TOP = AXLE_Z + 3.2
SHAFT_TIP = MOTOR_X + SHAFT["at"][0] + SHAFT["len"]
WHEEL_IN = BULK_X + BULK_T + RUN
WHEEL_X = WHEEL_IN + WHEEL_W / 2
WHEEL_OUT = WHEEL_IN + WHEEL_W
WHEEL_ROOM = 1.3
TYRE_T, RIB_N, RIB_H = 2.0, 36, 0.4
HUB_R, RIM_T, BOSS_R, SPOKES, SPOKE_W = WHEEL_D / 2 - TYRE_T, 1.6, 3.4, 3, 2.6
SHAFT_R, FLAT_Z, BORE_FIT = SHAFT["dia"] / 2, 1.0, -0.02
FACE_SCREW_L = 4.0

# ------------------------------------------------------------------------------------------------ hammer drive: servo under the pivot, one gear pair
MODULE, ARM_TEETH, SERVO_TEETH = 1.0, 10, 13
TIP_H, BACKLASH = 0.73 * MODULE, 0.04    # teeth cut short: the tip stays over two nozzle lines wide
SERVO_AXIS_Z = PIVOT_Z - MODULE * (ARM_TEETH + SERVO_TEETH) / 2
GEAR_R = MODULE * SERVO_TEETH / 2 + TIP_H
TRAVEL = 164.0
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)
SERVO_CASE, SERVO_EAR_Z, SERVO_EAR_T, SERVO_HOLE = 23.0, 6.9, 2.5, 13.75    # CAT, servo frame
SERVO_TOP_Z = 11.35                      # CAT: output face of the case, servo frame
PIN_R, PIN_BORE, PRESS = 1.5, 1.65, 0.02
POST_R = 4.0
POST_IN = ARM_HW + 0.6
POST_OUT = SLOT_HW - 1.4                 # clear of the right motor's back
CHEEK_T = 5.8                            # plate the servo ears are screwed to
CHEEK_IN = SLOT_HW - GAP                 # its face next to the gears
CHEEK_OUT = CHEEK_IN + CHEEK_T
SERVO_X = -(CHEEK_OUT + SERVO_EAR_Z + SERVO_EAR_T / 2)
SERVO_FACE = SERVO_X + SERVO_TOP_Z
SERVO_Y = PIVOT_Y - (SERVO_CASE - SERVO_W) / 2
CHEEK_Y0, CHEEK_Y1 = SERVO_Y - SERVO_HOLE - 3.6, SERVO_Y + SERVO_HOLE + 3.6
GEAR_X0, GEAR_X1 = SERVO_FACE + 0.2, -(ARM_HW + 0.35)
ARM_GEAR_X = -(CHEEK_IN - 4 * GAP)     # clear of the servo screws' tips
MOUNT_Z = BELLY_Z + BED_T                 # hammer mount stands on a thicker patch of floor
MOUNT_T = 2.4
MOUNT_BEAM = 2.0                         # over the servo
MOUNT_SCREWS = ((-(CHEEK_IN + CHEEK_T / 2), -19.0), (-(CHEEK_IN + CHEEK_T / 2), 4.9), (3.6, 5.0))
MOUNT_BOSS_R = 3.3

# ------------------------------------------------------------------------------------------------ blade
BLADE_T, BLADE_FIT = 1.6, 0.1
BLADE_U = (BLADE_U0 + BLADE_U1) / 2

# ------------------------------------------------------------------------------------------------ electronics
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
BAT_X, BAT_Y = 0.0, 19.7
BAT_Z = DECK_Z + LIFT + BAT_H / 2
ESC_L, ESC_W, ESC_H = size(ESC_ID)
ESC_X, ESC_Y = 19.2, -26.0                # under the right tower, turned a quarter
ESC_Z = DECK_Z + LIFT + ESC_H / 2
RIB, RIB_UP = 1.4, 3.5                   # walls round battery and ESC
SW_L, SW_W, _ = size(SWITCH_ID)
SW_X, SW_Y = 28.6, 13.4
SW_FLANGE_Z, SW_FLANGE_T, SW_LEVER, SW_BODY_L, SW_HOLE = 1.75, 0.5, 5.45, 10.6, 7.5    # CAT
SW_Z = BELLY_Z + 0.6 + SW_LEVER
SW_SEAT = SW_Z - SW_FLANGE_Z
SW_WALL = 1.8
SW_ROOM = BLEND + FIT                    # round the flange, so the rounded corners stay clear of it

# ------------------------------------------------------------------------------------------------ fasteners
M16_CLEAR, M2_CLEAR, M25_CLEAR = 1.8, 2.4, 2.9
M2_TAP, M25_TAP = 1.6, 2.05
CSK_M16, CSK_M2, CSK_M25 = 3.3, 3.8, 5.4
INSERT_R, INSERT_L = 1.45, 3.0
MOUNT_SCREW_L = 10.0
SHELL_SCREW_LS = 10.0, 20.0              # front, rear
SCOOP_SCREW_L, SWITCH_SCREW_L, SERVO_SCREW_L, BLADE_SCREW_L = 10.0, 6.0, 8.0, 10.0
SHELL_SCREWS = ((20.0, 33.0), (35.6, -27.0))
SCOOP_SCREWS = ((33.0, 47.0), (41.5, 41.0))
COLUMN_R = 3.4
CORNER_LEAN = 8.0                        # deg
CHIP = 0.4
BED_HW, BED_Y1 = 46.5, 55.0              # the bed reaches well under the scoop, so only a short toe stands free
NOSE_LAP = 2.0                           # the scoop's solid nose rests on the bed's front edge over this length

RED, BLACK, GREY, GREEN, STEEL, PINK, TYRE = "#a3152c", "#1b1a1c", "#8f939a", "#1d7a4c", "#8d8a80", "#d98a98", "#17181a"
SEAM = 0.3                               # drawn gap between two colours of one print


# ------------------------------------------------------------------------------------------------ blunt edges and slot lining
TOE_T = 1.3                              # height of the shell's and scoop's lower edges
SCOOP_FLAT = 1.0                         # taken off the scoop's sharp upper edge
LINER_Z = AXLE_Z + GEARBOX_H / 2 + RUN   # walls beside the arm slot end just over the motors
LINER_Y = PIVOT_Y - GEAR_R - RUN - GAP   # front edge of the floor under the resting arm
SKIRT_HY = WHEEL_D / 2 + WHEEL_ROOM


def arm_point(u, v=0.0):
    """(y, z) of a point `u` along and `v` across the resting arm."""
    a = math.radians(REST)
    return PIVOT_Y - u * math.cos(a) + v * math.sin(a), PIVOT_Z + u * math.sin(a) + v * math.cos(a)
