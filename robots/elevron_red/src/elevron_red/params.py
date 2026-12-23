"""Elevron Red masters (mm). z = 0 is the wheel axle, +y forward, +x the robot's right; the robot is built symmetric.

The outside sizes are photogrammetry: 45 matching points and 12 tyre outlines marked in AWS72 and AWS74 were solved for
both cameras and for the points at once (REFERENCE_SOLVE.md). Both photos then agree on a feature to 1-2 mm. Scale: the
fork build is as long as the 150 mm floor square allows, which puts the wheelbase at 52.8 mm (Elevron 3.0 Alt: 52 mm).
"""

# --- drive ---
WHEEL_R = 10.27
WHEEL_W = 8.9
HUB_R = 5.5
TRACK_X = 37.6           # wheel centre |x|
AXLE_Y = 26.4            # wheel centre |y|
MOTOR = "bbb_n10_1000rpm"
MOTOR_BACK, MOTOR_GB, MOTOR_SHAFT = 12.75, 11.25, 9.0   # catalog: rear face, gearbox face, shaft from the origin
MOTOR_W, MOTOR_H = 12.0, 10.0
SHAFT_BITE = 5.0

# --- fits ---
WALL = 1.4
FIT = 0.25               # pocket clearance per side
WHEEL_GAP = 1.2          # tyre to printed wall
TAP_D, CLEAR_D = 1.6, 2.4   # M2 thread-forming pilot and clearance hole

# --- tub and lid ---
CH_W = 65.0
CH_REAR = -33.0
CH_FRONT = 36.4
CH_Z0 = -8.6
CH_TOP = 7.0             # lid top: the red covers stand on it
LID_T = 1.6
FLANK_X = 37.3           # tub flank between the wheels (the side panel screws thread into it)
FLANK_Y = 14.0
MID_X = 33.9             # tub wall between the wheels
WELL_R = 1.2
FRONT_RAMP = 4.4         # tub front top edge cut back under the arm

# --- side panel (photo) ---
SP_X = 52.6              # pod outer face |x|
SP_REAR = -35.0
WEB_X = 40.0             # outer face of the waist between the wheels
SP_SOLE = 0.5            # panels hang this far above the floor
REAR_TOP, WEB_TOP, POD_TOP = 6.5, 5.0, 6.2
SKIN = 1.2
WAIST = ((-12.5, -8.6), (8.4, 11.2))     # y where the waist leaves the rear pod / reaches the front pod
NOSE_X0 = 12.6           # inner end of the front pod, next to the arm
NOSE_Y = 38.9            # top edge of the front face
SIDE_SCREWS = (-6.6, 6.4)
SIDE_SCREW_Z = -0.5
TAB_X, TAB_W, TAB_L = 22.0, 4.5, 6.0     # tongue of the front pod hooked over the tub front
VENT_W, VENT_D = 1.6, 0.5
FORK_X0, FORK_X1 = 38.4, 45.2            # fork inner / outer face
FORK_TIP_Y = 112.0
FORK_BARB_Y, FORK_BARB_H = 87.5, 3.4
FORK_TOP_Z, FORK_SLOPE = 5.6, -0.245     # fork top at NOSE_Y and its fall per mm

# --- lifter ---
PIVOT_Y, PIVOT_Z = -19.4, 23.4
BOSS_R = 8.0
ARM_X = 9.5              # outer faces of the black cheeks
CHEEK_T = 1.5
LIP_X = 5.0              # red strip half-width between the black lips
RAIL_T = 1.4             # red strip thickness
ROOF_T = 1.2             # black web under the red strip
ARM_LIFT_DEG = 25.0      # the push rod runs out of reach at 26 deg
HORN_TRAVEL_DEG = 32.0   # forward, for the full lift
LUG_T = 3.0
LUG_GAP = 0.5            # lug to cheek
PIVOT_SCREW, PIVOT_L = "M3x30", 30.0
PIVOT_D = 3.0
ARM_BOLTS = ((21.4, 14.4), (56.3, -4.6))   # photo: red heads low on the cheek (y, z)
ARM_BOLT, ARM_BOLT_L = "M3x25", 25.0
CAP_R, CAP_T = 3.5, 1.0
NUT, NUT_T = "nut_m3_thin", 1.8
TIP_74, TIP_72 = 84.0, 96.0              # blade tip y in the two builds
BLADE_T, BLADE_LAP = 0.8, 9.0            # AWS72 steel edge: thickness, overlap with the red tongue

# --- servo, horn, push rod (servo lies across the tub, output to the right, horn beside the arm) ---
SERVO = "servo_cs07"
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7
SERVO_EAR_L, SERVO_EAR_OFF, SERVO_EAR_T = 32.0, 6.9, 2.5
SERVO_OUT = 6.0                          # output axis from the body's end
SERVO_Z = -1.0
HORN_X, HORN_GAP, HORN_T = 11.5, 0.2, 1.6      # inner face beside the arm, gap to the servo face, thickness
HORN_HUB_R, HORN_W, HORN_TIP_R = 3.5, 5.6, 2.2
HORN_TOP = 22.6                          # top of the horn (photo)
HORN_PIN_Z = 17.0
ROD_D = 1.2
ROD_ARM = (12.8, 15.2)                   # push rod's hole in the arm cheek (y, z)

# --- red covers ---
COV_X0, COV_X1 = 14.8, 28.5
COV_REAR, COV_FRONT = -32.0, 30.4
RIDGE_REAR, RIDGE_FRONT, RIDGE_Z = -21.6, 12.4, 18.8
NOTCH_X, NOTCH_Y0, NOTCH_Y1 = 22.0, -11.5, 9.5      # opening over the electronics (photo)
COV_SCREWS = ((26.6, -17.0), (26.6, 17.0))
COV_PAD_R, COV_PAD_Z = 3.4, 11.0
COL_R = 2.6
MARK_H, MARK_D, MARK_Y = 4.2, 0.4, (-11.5, -0.5)     # "0 1" on the cover: height, depth, y of the characters
STUD_Y, STUD_Z = -17.6, 14.6
STUD, STUD_L = "M3x12", 12.0
CSK_D, CSK_K = 6.0, 1.7
COV_SCREW, COV_SCREW_L = "M2x12", 12.0
SIDE_SCREW, SIDE_SCREW_L = "M2x8", 8.0
HEAD_SINK = 1.4           # M2 button heads sit this deep

# --- electronics ---
BATTERY = "lipo_2s_180"
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
BAT_X = -21.3
ESC = "malenki_nano"
ESC_L, ESC_W, ESC_H = 23.0, 16.0, 5.0
ESC_X = 22.6
SWITCH = "switch_slide_12x4"
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0
SW_X, SW_Y = 26.0, -1.0


# ---------------- derived ----------------
def ground_z():
    return -WHEEL_R


def sole_z():
    return ground_z() + SP_SOLE


def lid_z0():
    return CH_TOP - LID_T


def floor_top():
    return CH_Z0 + WALL


def tyre_x0():
    return TRACK_X - WHEEL_W / 2


def tyre_x1():
    return TRACK_X + WHEEL_W / 2


def well_x():
    return tyre_x0() - WHEEL_GAP


def well_half():
    return WHEEL_R + WHEEL_GAP


def pod_x0():
    """inner face of the pods, just outside the tyres"""
    return tyre_x1() + WHEEL_GAP


def motor_x():
    return tyre_x0() + SHAFT_BITE - (MOTOR_GB + MOTOR_SHAFT)


def horn_x():
    """(inner, outer) face of the horn beside the arm"""
    return HORN_X, HORN_X + HORN_T


def servo_center():
    return HORN_X - HORN_GAP - SERVO_H / 2, 0.0, SERVO_Z


def horn_y():
    return -SERVO_L / 2 + SERVO_OUT


def rod_x():
    return horn_x()[1] + ROD_D / 2 + FIT / 2


def bat_center():
    return BAT_X, 0.0, floor_top() + BAT_H / 2 + FIT / 2


def esc_center():
    return ESC_X, 0.0, floor_top() + ESC_H / 2 + FIT / 2


def sw_center():
    return SW_X, SW_Y, lid_z0() - SW_H / 2


def fork_top(y):
    return FORK_TOP_Z + FORK_SLOPE * (y - NOSE_Y)


def lug_x():
    return ARM_X + LUG_GAP, ARM_X + LUG_GAP + LUG_T


def cover_screw_z():
    """seat of the cover screw heads"""
    return COV_PAD_Z - HEAD_SINK


def side_screw_x():
    """seat of the side screw heads (|x|)"""
    return WEB_X - HEAD_SINK
