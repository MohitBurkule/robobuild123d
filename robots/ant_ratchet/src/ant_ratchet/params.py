"""Ant Ratchet dimensions.

Frame: +X lateral, +Y forward (lifter lip), +Z up, floor at Z = 0, lifter pivot on Y = 0. The flank the AWS 76 photo
shows is -X. PHOTO values come from a camera fit of ~25 matched points in the AWS 76 photo (residual about 3 px),
scaled to a 101.6 mm (4 in) overall width. Everything under RELATIONS follows from the masters.
"""
import math

from robot import catalog

# ================================================================================================= MASTERS
OVERALL_W = 101.6      # RULE: AWS 4 in start cube, guard face to guard face
BODY_W = 71.6          # PHOTO
BODY_H = 31.6          # PHOTO: top of the lid
REAR_Y = -28.7         # PHOTO: rear wall
CHAMFER_Y = -9.6       # PHOTO: flat top ends, shallow slope starts
NOSE = (15.0, 28.4)    # PHOTO: (y, z) shallow slope meets the lifter plate slope
TOE = (47.1, 2.4)      # PHOTO: (y, z) lower end of the plate slope on the cheeks
CLEAR_Z = 1.8          # GUESS: floor clearance of the printed belly and blunt cheek toes
WALL = 1.6             # STD: 4 perimeters
FLOOR_T = 1.2          # GUESS: 6 solid layers under the electronics
SIDE_WALL = 2.4        # GUESS: rear side wall
CHEEK_T = 5.5          # PHOTO: ribbed cheek width beside the lifter
FIT = 0.1              # STD: snug printed pocket, per side
RUN = 0.6              # STD: running clearance of the lifter

LID_T = 2.0            # PHOTO: seam below the rear lid
LID_FRONT_Y = -7.4     # PHOTO: rear edge of the slot
LID_SCREW_X = 32.4     # PHOTO
LID_SCREW_YS = (-11.5, -23.7)   # PHOTO
LID_MID_SCREW = (-3.9, -16.8)   # PHOTO
SWITCH_XY = (-16.3, -18.1)      # PHOTO: rectangular hole in the lid
LED_XY, LED_D = (-27.2, -15.1), 2.4   # PHOTO: round hole (receiver bind LED)

BAR_REAR_Y = -4.0      # PHOTO: rear edge of the lifter's red top bar
SKIN_T = 1.4           # GUESS: lifter skin
PLATE_T = 1.0          # PHOTO: clear PC face
PLATE_GAP = 0.6        # PHOTO: PC starts just below the nose line
LIP_GAP = 0.4          # GUESS: lip height off the floor
BACK_LEN = 34.0        # PHOTO: printed backing ends where the clear lip starts
LIP_DEG = 24.0         # PHOTO (AWS 72): the free lip is bent flatter than the plate
LIP_BEND_R = 2.0       # STD: cold bend radius of 1 mm PC
PLATE_SCREW_X = 24.0   # PHOTO
PLATE_SCREW_S = (4.0, 17.5, 30.0)   # PHOTO: along the slope from the nose
LIFT_DEG = 45.0        # GUESS: lifter travel

WHEEL_D = 29.6         # PHOTO
WHEEL_W = 10.5         # PHOTO
WHEEL_Y = -15.3        # PHOTO
TEETH = 40             # PHOTO
TOOTH_H = 1.0          # PHOTO
TYRE_T = 3.0           # PHOTO: tread ring thickness with teeth
WHEEL_GAP = 1.4        # GUESS: wheel to body side and wheel to guard

GUARD_T = 1.5          # PHOTO: clear PC
GUARD_BEND_R = 2.0     # STD: cold bend radius of 1.5 mm PC
FLARE_DEG = 16.0       # PHOTO: plan taper of the side pods
BEND_Y = 8.9           # PHOTO: guard bend line
GUARD_Y = (-19.1, 20.7)    # PHOTO: rear and front edges
GUARD_Z = (4.3, 20.4)      # PHOTO
GUARD_NOSE = (13.5, 8.0, 16.4)     # PHOTO: front chamfers (y start, lower z, upper z)
GUARD_REAR_SCREWS_Z = (6.9, 14.0)  # PHOTO
GUARD_REAR_SCREW_Y = 4.15  # PHOTO
GUARD_FRONT_SCREW = (14.3, 10.6)   # PHOTO: (y, z)

FLARE_REAR_Y = 0.9     # PHOTO: rear face of the red side pod, just ahead of the tyre
FLARE_TOP = 19.8       # PHOTO
FLARE_KNEE_Y = 29.5    # GUESS: pod top stays level behind the skid's upper screw
SKID_T = 5.5           # PHOTO: black skid thickness (along X)
# param: organic side outline of the black skid, traced from the AWS 76 photo
SKID_YZ = ((22.4, 22.3), (30.5, 20.3), (44.5, 11.0), (51.0, 3.0), (49.5, 0.3), (40.0, 0.3), (38.7, 2.6), (23.4, 10.4))
# param: end
SKID_SCREWS = ((27.0, 16.6), (29.6, 10.9))   # PHOTO: (y, z); the lower one sits 1.8 mm higher for a 1.4 mm edge
SKID_HEAD_DEPTH = 2.5  # PHOTO: recessed heads

DRIVE_ID = "bbb_n10_1000rpm"    # GUESS: hidden
LIFT_ID = "n10_300rpm_6v"       # GUESS: hidden
BATTERY_ID = "lipo_2s_180"      # GUESS: hidden
ESC_ID = "bbb_malenki_nano"     # GUESS: hidden (receiver + 3 brushed channels)
SWITCH_ID = "switch_slide_12x4"  # PHOTO: size of the rectangular lid hole
INSERT_ID = "heatset_m2"

# ================================================================================================ RELATIONS
HALF_W = BODY_W / 2
IN_X = HALF_W - CHEEK_T                    # cheek inner face
SIDE_IN_X = HALF_W - SIDE_WALL             # rear side wall inner face
LID_Z0 = BODY_H - LID_T
FLOOR_Z1 = CLEAR_Z + FLOOR_T

DIP = math.degrees(math.atan2(BODY_H - NOSE[1], NOSE[0] - CHAMFER_Y))      # shallow slope of the bar
SLOPE = math.degrees(math.atan2(NOSE[1] - TOE[1], TOE[0] - NOSE[0]))       # lifter plate slope
SL_C, SL_S = math.cos(math.radians(SLOPE)), math.sin(math.radians(SLOPE))
DIP_C, DIP_S = math.cos(math.radians(DIP)), math.sin(math.radians(DIP))


def top_z(y):
    """Height of the shallow slope at y."""
    return BODY_H - (y - CHAMFER_Y) * DIP_S / DIP_C


def slope_pt(s, n=0.0):
    """(y, z) at distance s down the plate slope from the nose, n outward from it."""
    return NOSE[0] + s * SL_C + n * SL_S, NOSE[1] - s * SL_S + n * SL_C


# --- lifter motor: hangs under the bar, on the pivot axis
_lift = catalog.find(LIFT_ID)
LIFT_BODY_L = 21.1                         # CAT: gearbox + can
LIFT_HALF = (6.0, 5.0)                     # CAT: half sizes along the bar and normal to it
LIFT_SHAFT_X, LIFT_SHAFT_L = _lift.shaft["at"][0], _lift.shaft["len"]
SHAFT_D = _lift.shaft["dia"]
PIV_Z = top_z(0.0) - (LIFT_HALF[1] + FIT + SKIN_T) / DIP_C
LIFTER_X = IN_X - RUN                      # half width of the lifter
FLANGE_T = 2.8                             # lifter side flange (runs on the pivots)
HUB_GAP = 0.3
MOTOR_FLANGE_T = 1.6
HUB_D = 8.0                                # anchor hub journal
LIFT_FACE_X = LIFTER_X - LIFT_SHAFT_L - HUB_GAP / 2      # gearbox face; shaft tip ends inside the lifter
FACE_HEAD_D, FACE_HEAD_K = 3.0, 1.6        # STD: M1.6 cap head
FACE_CLEAR_D = 1.8
FACE_SCREW_R = 4.5                         # STD: N10 / N20 face holes, 9 mm apart along the 12 mm side
HUB_X0 = LIFT_FACE_X + MOTOR_FLANGE_T + FACE_HEAD_K + HUB_GAP
LIFT_AT_X = LIFT_FACE_X - LIFT_SHAFT_X
LIFT_BOX_X0 = LIFT_FACE_X - LIFT_BODY_L
BOX_WALL = 1.4
SWING_R = math.hypot(*LIFT_HALF) + 0.9     # everything on the lifter behind the pivot stays inside this
HUB_KEY_AF = HUB_D + 0.8                        # flats milled on the hub flange, keyed in the cheek
HUB_KEY_D = 10.4
HUB_KEY_L = 4.0
JOURNAL_FIT = 0.15                         # radial
PIN_D = 4.0
PIN_IN = 3.5                               # pivot pin engagement inside the lifter flange boss
WASHER_D, WASHER_T = 8.0, 0.8              # PHOTO: washer and nut on the pivot
NUT_D, NUT_T = 5.5, 1.2
RECESS_D = 10.0                            # PHOTO: round recess in the cheek
RECESS = WASHER_T + NUT_T
PRESS = 0.0  # nominal bore; FDM shrink gives the press
FLANGE_R = 7.4
FACE_ACCESS_D = FACE_HEAD_D + 0.4          # driver holes in the +X flange for the motor face screws

BEND_S = BACK_LEN + 0.8                    # bend line of the lip, just past the backing
LIP_LEN = (slope_pt(BEND_S)[1] - LIP_GAP) / math.sin(math.radians(LIP_DEG))
LIP_C, LIP_S = math.cos(math.radians(LIP_DEG)), math.sin(math.radians(LIP_DEG))
PAD_T = 4.4                   # lifter depth under the plate screws
PAD_X = PLATE_SCREW_X - 3.2                # its inner edge
RAIL_H0, RAIL_H1 = 5.0, 1.0                # lifter side rails taper toward the lip

# --- inserts and screws
INSERT_OD, INSERT_L, INSERT_BORE = 3.2, 3.0, 3.16
BOSS_D = 2 * INSERT_OD
CLEAR_D = 2.4
CSK_D, CBORE_D = 4.1, 4.2
CSK_CONE = 0.85
BORE_STEP = 0.7                            # tapered step from the insert bore to the tip room
TIP_FLAT = 0.2
BORE_EXTRA = 2.0                           # screw tip room behind an insert

# --- drive
_drive = catalog.find(DRIVE_ID)
DRIVE_FACE_X = HALF_W - 0.6
DRIVE_SHAFT_X, DRIVE_SHAFT_L = _drive.shaft["at"][0], _drive.shaft["len"]
DRIVE_L = 24.0                             # CAT: terminals to gearbox face
DRIVE_HALF = (5.0, 6.0)                    # CAT: half sizes along Y and Z
DRIVE_IN_X = DRIVE_FACE_X - DRIVE_L
AXLE_Z = WHEEL_D / 2
POD_WALL = 1.4
TERMINAL_WINDOW = 7.0
WHEEL_X = HALF_W + WHEEL_GAP + WHEEL_W / 2
RIM_R = AXLE_Z - TYRE_T
RIM_T = 1.4
DISC_T = 2.0
WHUB_R = 4.0
WHUB_L = DRIVE_FACE_X + DRIVE_SHAFT_L - (WHEEL_X - WHEEL_W / 2) + 0.4
WHUB_COLLAR = WHEEL_X - WHEEL_W / 2 - DRIVE_FACE_X - 0.4  # hub boss reaches in to 0.4 mm off the gearbox face
FLAT = 0.95                                # shaft centre to the D flat

# --- side pods, guards, skids
TAPER = math.tan(math.radians(FLARE_DEG))
GUARD_IN_X = OVERALL_W / 2 - GUARD_T
BEND_IN_Y = BEND_Y - GUARD_T * math.tan(math.radians(FLARE_DEG / 2))
FL_N = (math.cos(math.radians(FLARE_DEG)), math.sin(math.radians(FLARE_DEG)))   # outward normal of the taper (x, y)
SEAT = 0.1                                 # pod face set back under the guard's bend radius
SKID_REAR_GAP = 0.3
HOOK_Z = 5.4                               # skid hook round the cheek toe: flat top, no feather edge
SKID_Y0 = min(y for y, _z in SKID_YZ) - SKID_REAR_GAP


def pod_x(y):
    """X of the pod / guard contact plane at y (guard inner face)."""
    return GUARD_IN_X - max(0.0, y - BEND_IN_Y) * TAPER


def outer_x(y):
    """X of the outer guard / skid plane at y."""
    return OVERALL_W / 2 - max(0.0, y - BEND_Y) * TAPER


def skid_in_x(y):
    """X of the skid's inner face (bolted to the pod)."""
    return outer_x(y) - SKID_T


# --- electronics
BAT_SIZE = (28.0, 18.0, 10.0)              # CAT
BAT_REAR_Y = 8.1                           # clears the lifter's motor box by 3 mm
BAT_Y = BAT_REAR_Y + BAT_SIZE[1] / 2
ESC_SIZE = (32.0, 2.5, 19.0)               # CAT, standing on its long edge against the rear wall
RIB_T, RIB_H = 1.2, 4.0
BULKHEAD_X = 18.5
BULKHEAD_Z = 10.8                          # wall ahead of the battery, against hits from low in front
ESC_Y = REAR_Y + WALL + 0.6 + ESC_SIZE[1] / 2      # foam tape behind it
ESC_Z = FLOOR_Z1 + ESC_SIZE[2] / 2
FLOOR_FRONT_Y = BAT_Y + BAT_SIZE[1] / 2 + 0.2 + 2 * RIB_T
POST_Z0, POST_ARM_Z1 = 17.0, 25.0                             # the middle lid post hangs off the drive pod
SWITCH_SIZE = (11.8, 3.8, 4.0)             # CAT
SWITCH_Z = BODY_H - 0.4 - SWITCH_SIZE[2] / 2
SWITCH_LIP = 1.4

# --- inside corners next to screws
NOTCH_R = 1.05                             # RULE: loaded printed inside corners r >= 1
LID_REACH = 3.2                            # as are upright ones this close under the lid
NOTCH_REACH = 3.6                          # corners this near a screw are rounded
SCREW_REACH = 7.0
MIN_TURN_DEG = 20.0
PROBE = 0.05
