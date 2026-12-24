"""Stewie dimensions. MASTERS come from the photo, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0. Millimetres, degrees.
PHOTO values come from a one-photo camera solve (reference/cameras.json): 27 marked corners, left/right symmetry, lip on the
floor. One photo leaves the scale free; it is set so that the wheel guards are 100 mm apart (old 4 inch cube rule).
"""
import math

from robot import catalog
from robot.cad import fastener_catalog as fc

# ================================================================================================= MASTERS
BODY_W = 72.0           # PHOTO: body and top plate width
REAR_Y = -22.8          # PHOTO: rear face
PLATE_Y1 = 47.6         # PHOTO: front edge of the green top plate
ARCH = ((PLATE_Y1, 20.8), (14.0, 29.3), (REAR_Y, 33.3))     # PHOTO: arched top of the plate, (y, z)
NOSE = (60.0, 9.7)      # PHOTO: the black nose falls off at 40 deg in front of the plate; its end is hidden by the scoop
SLOT_HALF = 7.4         # PHOTO: slot in the plate
SLOT_Y0 = -9.6          # PHOTO: closed rear end of the slot
ARM_HALF = 6.5          # PHOTO: arm fills the slot
ARM_REAR = (-0.6, 0.4)  # PHOTO: rear end of the arm (y), depth of its top under the plate top
SCOOP_LIP = (86.3, 1.4)         # PHOTO: lip (y, z of the top face)
SCOOP_TOP = (48.2, 21.8)        # PHOTO: narrow top edge
LIP_HALF, SHOULDER_HALF, TOP_HALF = 36.2, 38.2, 6.2     # PHOTO: half widths of the scoop at lip, shoulders, top edge
SHOULDER_Y = 60.9       # PHOTO
WING = (47.1, 53.1, 1.0)        # PHOTO: rear lower corner of the side wing
WHEEL_D, WHEEL_W = 29.0, 8.8    # PHOTO
WHEEL_Y = -4.5          # PHOTO
GUARD_X = 48.4          # PHOTO: inner face of the wheel guard
GUARD_T = 1.5
GUARD_FRONT = ((17.6, 5.6), (18.4, 19.6))               # PHOTO: straight front edge, bottom and top
GUARD_TOP = (3.0, 27.4)         # PHOTO: point on the top arc
GUARD_REAR = (-23.0, 30.2)      # top rear corner over the rear bracket
GUARD_LOW = (-13.6, 9.6)       # PHOTO: point on the round lower rear edge

MOTOR_ID, SERVO_ID = "bbb_n10_1000rpm", "servo_cs07"
BATTERY_ID, ESC_ID, SWITCH_ID = "lipo_2s_180", "bbb_malenki_nano", "switch_slide_12x4"

BELLY_Z = 2.0           # PHOTO: belly line
FLOOR_T = 1.5
WALL = 2.0
RIB = 1.6
PLATE_T = 2.0
SHEET_T = 1.2           # aluminium scoop
GAP = 0.3               # printed slip gap per side
POCKET_GAP = 0.36       # gearbox to the rounded corner of its pocket
RUN = 1.1               # running clearance
FLIP_MAX_DEG = 45.0
HINGE_Y, HINGE_Z = 12.5, 16.4       # servo axis: the arm's rear end then sweeps just clear of the slot end

# =============================================================================================== RELATIONS
HALF_W = BODY_W / 2
IN_X = HALF_W - WALL
FLOOR_Z = BELLY_Z + FLOOR_T


def _circle(p, q, r):
    """Centre and radius of the circle through three points."""
    a = 2 * (q[0] - p[0]), 2 * (q[1] - p[1]), q[0]**2 + q[1]**2 - p[0]**2 - p[1]**2
    b = 2 * (r[0] - p[0]), 2 * (r[1] - p[1]), r[0]**2 + r[1]**2 - p[0]**2 - p[1]**2
    det = a[0] * b[1] - a[1] * b[0]
    c = (a[2] * b[1] - a[1] * b[2]) / det, (a[0] * b[2] - a[2] * b[0]) / det
    return c, math.dist(c, p)


ARCH_C, ARCH_R = _circle(*ARCH)


def arch_z(y, v=0.0):
    """Height at y of the arched plate top shifted by v along its normal."""
    return ARCH_C[1] + math.sqrt((ARCH_R + v)**2 - (y - ARCH_C[0])**2)


def arch(y, v=0.0):
    """(y, z) of the point v above the plate-top point at y, along the normal."""
    n = arch_normal(y)
    return (y + v * n[1], arch_z(y) + v * n[2])


def arch_normal(y):
    return (0.0, (y - ARCH_C[0]) / ARCH_R, (arch_z(y) - ARCH_C[1]) / ARCH_R)


def neg(d):
    return tuple(-c for c in d)


# --- scoop plane: d runs from the lip up the slope, v out of the top face
S = math.atan2(SCOOP_TOP[1] - SCOOP_LIP[1], SCOOP_LIP[0] - SCOOP_TOP[0])
SCOOP_L = math.dist(SCOOP_TOP, SCOOP_LIP)
SHOULDER_D = (SCOOP_LIP[0] - SHOULDER_Y) / math.cos(S)
SCOOP_N = (0.0, math.sin(S), math.cos(S))


def scoop(d, v=0.0):
    return (SCOOP_LIP[0] - d * math.cos(S) + v * math.sin(S), SCOOP_LIP[1] + d * math.sin(S) + v * math.cos(S))


BEND_R = 2.0            # inside bend radius of the wings
SCOOP_SCREWS = [(x, SCOOP_L - d) for d in (3.4, 11.6) for x in (-3.1, 3.1)]      # PHOTO: four in a square at the top

# --- bought parts
MOTOR = catalog.find(MOTOR_ID)
SHAFT_ROOT, SHAFT_L, SHAFT_D = MOTOR.shaft["at"][0], MOTOR.shaft["len"], MOTOR.shaft["dia"]
MOTOR_W, MOTOR_H, MOTOR_BACK, MOTOR_TAIL = 12.0, 10.0, 11.25, 13.0      # CAT
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7            # CAT: body
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2                   # output axis one half width in from the body end
EAR_PITCH, EAR_X0, EAR_X1 = 13.75, 5.65, 8.15           # CAT: hole from centre, ear slab along the output axis
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
ESC_L, ESC_W, ESC_H = 32.0, 19.0, 2.5
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0

M2, CLEAR_D, TAP_D = 2.0, 2.4, 1.7
BTN_D, BTN_H = fc.head(M2, "button")
INSERT_D, INSERT_L = 3.2, 3.0                           # CAT heatset_m2
BORE_D, BOSS_D = INSERT_D - 0.2, 2 * INSERT_D
SCREW_ROOM = 1.6                                        # bore below an insert
WASHER_T = 0.3

# --- wheels, motors, guards
AXLE_Z = WHEEL_D / 2
WHEEL_X = HALF_W + RUN + WHEEL_W / 2
MOTOR_X = IN_X - POCKET_GAP - SHAFT_ROOT
GUARD_OUT = GUARD_X + GUARD_T
FRONT_BR_Y = (WHEEL_Y + AXLE_Z + RUN + 0.2, 17.6)       # front bracket ahead of the wheel
FRONT_BR_Z = 19.0                                       # PHOTO: its flat top
REAR_BR_Y1 = -16.2
REAR_BR_Z = (21.4, 29.6)
GUARD_SCREWS = ((14.3, 8.4), (14.3, 15.6), (-19.4, 26.4))       # PHOTO: two in front, one at the rear top

# --- servo and arm
SERVO_X = ARM_HALF + 0.25 + SERVO_H / 2
SERVO_Y = HINGE_Y + SERVO_OUT
EAR_FACE = SERVO_X - EAR_X0                             # mounting face of the ears, away from the arm
EAR_HEAD = SERVO_X - EAR_X1
POST_W, POST_T = 7.0, 4.6
SERVO_SCREWS = tuple(SERVO_Y + s * EAR_PITCH for s in (-1, 1))
HUB_R = 6.0
IDLER_D = 3.0
IDLER_X = (-ARM_HALF - 0.6, -ARM_HALF - 5.0)            # post, inner and outer face
IDLER_NECK, IDLER_HORN, IDLER_R = 2.8, 2.8, 3.8

# --- electronics
BAT_X, BAT_Y = -(IN_X - 0.6 - BAT_W / 2), WHEEL_Y + MOTOR_W / 2 + RIB + 1.6 + BAT_L / 2
ESC_X, ESC_Y = 14.6, SERVO_Y
SW_X, SW_Y, SW_LIFT = -21.0, 42.0, 1.0

# --- top plate screws
PLATE_SCREWS = [(s * (IN_X - BOSS_D / 2 + 0.6), y) for s in (-1, 1) for y in (REAR_Y + 5.6, PLATE_Y1 - 4.8)]     # PHOTO

# ---------------------------------------------------------------------------------------------- printed details
FUSE = 0.5
TALL = 60.0
FIL = 1.1
SEAM = 0.25             # plate to nose
CRADLE_GAP, CRADLE_LOW = 0.15, 1.5
SHAFT_CLEAR = 0.85
HOLD_CLEAR = 0.1
PEG_R = 2.2
PLATE_BEVEL = 1.2
SKIRT_T = 1.6           # wall under the plate beside the slot's open rear end
SKIRT_Z = AXLE_Z + MOTOR_H / 2 + 0.5    # just above the motor tails, wires pass below
COVE_R, COVE_STEPS = 1.5, 7
POCKET_FIL = 0.84
FIL_TIGHT = 1.03        # second try where FIL does not fit
FENCE_T, FENCE_GAP, FENCE_H = 1.2, 0.25, 3.0
SW_SLOT = (8.0, 2.8)
SW_RELIEF = (2.4, 0.4)
ARM_SKIN, ARM_WEB = 2.4, 2.4
ARM_DEPTH = 9.0         # arm depth under its top ahead of the hinge
ARM_TAIL = 7.0          # ... and at its rear end
ARM_WAIST = 14.0        # ahead of the hinge
ARM_POINTS, ARM_TOP_Y1 = 6, PLATE_Y1 - 4.0
PAD_L, PAD_T = 17.0, 7.0        # solid pad under the scoop, for the four inserts
HOOD_T, HOOD_Z = 1.4, 11.8       # under the swing of the arm's rear end
STEEP = 1.15            # a little steeper than 45 deg
SEAT = PLATE_T + 0.12   # plate underside to tub rim
GROOVES, GROOVE_W, GROOVE_D = 5, 0.6, 0.6               # PHOTO: rings in the tyre
WHEEL_HOLES, WHEEL_HOLE_PCR, WHEEL_HOLE_R = 6, 8.2, 3.0
SHAFT_FIT, SHAFT_FLAT = 0.05, 0.5
INK, KEY = 0.95, 0.25          # inlay depth, extra key into the plate
STICKER = (-21.0, 12.0)         # PHOTO: devil sticker on the robot's left half
