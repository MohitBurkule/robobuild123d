"""Stronghold masters (mm). World frame: +x robot right, +y forward, +z up, floor z = 0, y = 0 at the plate foot.

Sizes come from a camera solve of the three AWS photos (one set of landmarks, three cameras, about 10 px residual),
scaled so the plate is 84 mm wide. Every other dimension below is a relation of these masters.
"""
from math import cos, radians, sin

from robot.cad.chassis import Gearmotor, Pack

# ---- bought parts, by catalogue id: swap one here and the pockets, the belly plate and the spec follow (robot/cad/chassis) ----
DRIVE_MOTOR = "bbb_n10_1000rpm"
ARM_MOTOR = "bbb_n10_600rpm"
BATTERY = "lipo_2s_180"
ESC_BOARD = "bbb_malenki_nano"
POWER_SWITCH = "switch_slide_12x4"

# ---- body masters: everything at the sides and at the rear is placed from these ----
SIDE_X = 44.5              # outer face of the side panels
REAR_Y = -57.5             # rear face
DECK_Z = 32.2              # top of the deck
BASE_Z0, BASE_T = 1.2, 1.8  # belly plate

# ---- front plate (measured) ----
PLATE_W = 2 * (SIDE_X - 2.5)
PLATE_T = 1.5
PLATE_TILT = 35.6          # deg back from vertical
PLATE_LEN = 33.5
PLATE_Z0 = 3.3
PLATE_SCREW_X = SIDE_X - 10.0
PLATE_SCREW_S = 29.8       # up the plate face, from its foot
SLOT_W, SLOT_S, SLOT_R = 5.0, 13.8, 1.5

# ---- print walls ----
NOTCH_TURN = 45.0          # deg
NOTCH_R = 1.08             # every inside corner of the prints is rounded to this
POCKET_EASE, POCKET_TOP = 0.4, 0.6     # motor pockets: room for that radius round the square gearboxes
EASE = 0.15                # slip fit per side
WALL = 1.6
SKIN = 1.6                 # deck / tray skin
FIT = 0.2                  # clearance per side round bought parts
GAP = 0.5                  # clearance between moving and fixed parts

# ---- body ----
WHEEL_Y = REAR_Y + 15.5
PANEL_Y1 = WHEEL_Y + 6.9   # the side panels stop here, the wheels show behind
GUARD_X, GUARD_Z = SIDE_X, 16.0

# ---- wheels and drive ----
WHEEL_R, WHEEL_W = 17.0, 6.4
WHEEL_X = SIDE_X - 5.8      # mid plane
TYRE_T = 2.6
WHEEL_GAP = 1.0
MOUNT_X = SIDE_X - 10.7    # outboard face of the motor wall
DRIVE, ARM = Gearmotor.of(DRIVE_MOTOR), Gearmotor.of(ARM_MOTOR)

# ---- hook arms ----
ARM_X, ARM_W, ARM_H = 18.7, 8.0, 7.0
ROOT_R = 3.7
ELBOW_Y, ELBOW_R = 11.2, 12.5   # centre-line bend: centre y and radius
TIP_Z = 13.8
XBAR_Y, XBAR_L, XBAR_T = 12.0, 10.0, 5.0
ARM_OPEN = 95.0

# ---- arm shaft, gears and arm motor ----
SHAFT_Y, SHAFT_Z, SHAFT_D = -25.9, 36.4, 3.0
SHAFT_X0, SHAFT_X1 = -30.0, 35.0
GEAR_M, GEAR_N, PINION_N = 0.5, 28, 20
GEAR_X0, GEAR_T = ARM_X + ARM_W / 2 + GAP, 3.0
BOSS_R, BOSS_L = 4.1, 5.0

# ---- forks (one laser-cut blade each, seen edge on) ----
FORK_X, FORK_T = 21.9, 3.0
FORK_TIP = (39.1, 0.4)
FORK_BARB = (27.0, 7.6)
FORK_NOTCH = (26.0, 4.8)
FORK_BEND = (2.5, 8.6)     # top edge, where the blade leaves the slot
FORK_HEEL = (2.5, 2.4)     # lower edge
FORK_BELLY = (24.0, 0.8)
FORK_BOLT = (-17.5, 11.5)
FORK_TOP_S = SLOT_S - 1.5 * PLATE_T      # the blade's top edge, as high up the plate
FORK_TAB = 3.4             # half height of the bolted tab

# ---- corner feet ----
FOOT_X0, FOOT_X1 = SIDE_X - 14.1, SIDE_X
FOOT_TIP_Y, FOOT_TIP_Z = 18.4, 0.5
FOOT_S = 16.0              # reach up the plate
FOOT_PAD_T = 2.4           # top edge off the plate, plastic under the screw heads
FOOT_SCREWS = ((FOOT_X0 + 3.7, 6.4), (FOOT_X0 + 3.7, 12.6), (FOOT_X0 + 8.95, 9.5))    # (x, s): three bolts in a triangle
FOOT_BLUNT, FORK_BLUNT = 1.0, 0.5
FOOT_KNEE = (3.0, 5.0)     # the chisel edge: back from the tip, up from the blunt end; keeps the nose thick where a hit bends it
FORK_HEEL_Y = -8.0         # the belly plate is slotted for the fork heel in front of this
TOE = 3.0

# ---- the aws72 build: nose bar on the belly plate, arms lifted ----
NOSE_Y, NOSE_RAMP = 2.4, 40.0
NOSE_LIP = 1.6             # the bar's lip rises this far above the plate's lower edge
AWS72_SWING = 42.0
AWS72_ARM_X = (-17.8, 8.8)         # the hooks of this frame are not centred: mid planes, from the camera fit to the plate and fork landmarks
AWS72_ROUND = 3.2                  # its hooks are tubular, not square
AWS72_WEB_Y, AWS72_WEB_T = -17.0, 3.0      # a web fills the frame from the crossbar back to here

# ---- lid ----
LID_X = MOUNT_X - 5.6
LID_Y0 = REAR_Y + 12.0
LID_TOP = 37.6
SWITCH_SKIN = 1.35         # lid left over the switch; its body then stands on the deck
LID_PROFILE = ((LID_Y0, 34.0), (LID_Y0 - 2.7, LID_TOP), (REAR_Y + 2.9, LID_TOP + 0.1), (REAR_Y, 33.0))
LID_SCREW_X, LID_SCREW_Y = MOUNT_X - 9.3, REAR_Y + 6.2

# ---- electronics ----
BAT_PACK, ESC_PACK = Pack.of(BATTERY, 90), Pack.of(ESC_BOARD)      # the battery lies along the robot
BAT, ESC, SWITCH = BAT_PACK.size, ESC_PACK.size, Pack.of(POWER_SWITCH).size
BAT_Y1 = -12.4             # its front end, behind the sloped wall

# ---- screws ----
M2_CLEAR, M2_INSERT_D, M2_INSERT_L = 2.3, 2.9, 3.0
INSERT_DEEP = 1.8          # hole left below an insert for the screw tip
BOSS_D = 6.4

# ================= relations =================
A = radians(PLATE_TILT)


def on_plate(s, out=0.0):
    """(y, z) of the point `s` up the plate's front face and `out` in front of it (negative = behind)."""
    return (-s * sin(A) + out * cos(A), PLATE_Z0 + s * cos(A) + out * sin(A))


PLATE_N = (0.0, cos(A), sin(A))         # outward normal
BASE_Z1 = BASE_Z0 + BASE_T
BASE_S = (BASE_Z1 - PLATE_Z0) / cos(A)     # where the plate face crosses the top of the belly plate
DECK_Y1 = on_plate((DECK_Z - PLATE_Z0 + PLATE_T * sin(A)) / cos(A), -PLATE_T)[0]     # front edge of the deck
AXLE_Z = WHEEL_R
MOTOR_X = MOUNT_X - WALL - POCKET_EASE - DRIVE.face
GEAR_CD = GEAR_M * (GEAR_N + PINION_N) / 2
ARM_MOTOR_Z = DECK_Z - SKIN - POCKET_TOP - ARM.height / 2      # straight under the deck
ARM_MOTOR_DZ = ARM_MOTOR_Z - SHAFT_Z
ARM_MOTOR_Y = SHAFT_Y - (GEAR_CD**2 - ARM_MOTOR_DZ**2) ** 0.5
ARM_MOTOR_X = GEAR_X0 - WALL - POCKET_EASE - ARM.face
BAT_AT = (0.0, BAT_Y1 - BAT[1] / 2, BASE_Z1 + BAT[2] / 2 + 0.1)
ESC_Z = BASE_Z1 + BAT[2] + ESC[2] / 2 + 0.25
ESC_AT = (0.0, -24.8, ESC_Z)
SWITCH_AT = (-10.0, REAR_Y + 5.9, LID_TOP - SWITCH_SKIN - SWITCH[2] / 2 - 0.05)

# ---- details ----
BAY_Y = WHEEL_Y + WHEEL_R + WHEEL_GAP      # front end of the wheel bays
BELLY_Y1 = -PLATE_T - EASE                 # the belly plate ends behind the front plate
BLOCK_H = M2_INSERT_L + INSERT_DEEP + WALL  # height of an insert's block
PINION_X1 = GEAR_X0 + GEAR_T + 2 * GAP     # a saddle starts here, beside the pinion
BASE_SCREWS = ((SIDE_X - 16.0, -10.2), (SIDE_X - 5.5, WHEEL_Y + 22.2), (MOUNT_X - 9.8, REAR_Y + 4.9))
POCKET_T = 1.4             # cheeks and stops of the motor saddles
SADDLE_T = 4.4             # length of each saddle along its motor
PRESS_SPREAD = 0.267       # belly plate ribs under the drive motors, as a share of the motor's length from its middle
POST = 4.0
RIB_X0 = 16.4              # inner end of the fork bolt boss
CORNER_X0 = SIDE_X - 19.2           # inner face of the corner blocks (foot and front belly screws)
HEAD_Z0 = 19.0             # lower face of the plate screw blocks under the deck
LUG = 3.6                  # half width of the blocks round single inserts
DRIVER_D = 4.8
STOP_T = 1.4
PANEL_T = WALL             # the tub has one wall thickness
FRONT_WALL = 1.8
HUB_R, SPOKES = 4.0, 5
LID_SEAT = 1.8
CSK_D, CSK_K = 4.4, 1.05
CSK_DRAFT = 2.0            # deg, opens the well above a sunk lid screw
GEAR_ADD, GEAR_DED = 1.0, 1.25
TOOTH_ROOT, TOOTH_TIP = 0.36, 0.11     # half widths as a fraction of the pitch


def plate_holes():
    return [(s * x, h) for s in (-1, 1) for x, h in ((PLATE_SCREW_X, PLATE_SCREW_S), *FOOT_SCREWS)]


def foot_knee():
    """Where the foot's top face turns down into the chisel edge."""
    return FOOT_TIP_Y - FOOT_KNEE[0], FOOT_TIP_Z + FOOT_BLUNT + FOOT_KNEE[1]


def foot_height(s):
    """How far the foot's top face stands off the plate, `s` up the plate (top edge FOOT_PAD_T, down to the knee)."""
    (y0, z0), (y1, z1) = on_plate(FOOT_S, FOOT_PAD_T), foot_knee()
    y, z = on_plate(s)
    n = (cos(A), sin(A))
    return ((y0 - y) * (z1 - z0) - (z0 - z) * (y1 - y0)) / (n[0] * (z1 - z0) - n[1] * (y1 - y0))


def lid_screws():
    return [(s * LID_SCREW_X, LID_SCREW_Y) for s in (-1, 1)]


def base_screws():
    return [(s * x, y) for s in (-1, 1) for x, y in BASE_SCREWS]


def mesh_dir():
    """Angle (rad, in the y-z plane) from the arm shaft to the motor shaft."""
    from math import atan2
    return atan2(ARM_MOTOR_Z - SHAFT_Z, ARM_MOTOR_Y - SHAFT_Y)


def gear_phase():
    """A tooth of the shaft gear points at the pinion."""
    return mesh_dir()


def pinion_phase():
    """A gap of the pinion faces the shaft gear."""
    from math import pi
    return mesh_dir() + pi + pi / PINION_N


SWITCH_LIP = 0.7           # rim that keeps the switch in
BUSH_EASE = 0.3            # clearance round the motors' bushes
TAIL = 1.0                 # how far the guard runs behind the rear wall
GEAR_FILLET = 0.16
WIRE_RELIEF = 0.2          # radius of the wire-cut relief holes
