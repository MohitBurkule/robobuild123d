"""Elevron Red masters (mm). z = 0 is the wheel axle, +y forward, +x the robot's right; the robot is built symmetric.

The outside sizes are photogrammetry: 45 matching points and 12 tyre outlines marked in AWS72 and AWS74 were solved for
both cameras and for the points at once (BUILD_NOTES.md). Both photos then agree on a feature to 1-2 mm. Scale: the
fork build is as long as the 150 mm floor square allows, which puts the wheelbase at 52.8 mm (Elevron 3.0 Alt: 52 mm).
Swap a bought part by its catalogue id: the tub and the spec follow (robot/cad/chassis).
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4]))
from robot.cad.chassis import Gearmotor, Pack, Servo  # noqa: E402

# --- bought parts, by catalogue id
MOTOR = "bbb_n10_1000rpm"
SERVO = "servo_cs07"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"
MOT, PACK, BOARD = Gearmotor.of(MOTOR), Pack.of(BATTERY, 90), Pack.of(ESC, 90)
LIFT_SERVO = Servo.of(SERVO, (90, 0, 90))

# --- drive ---
WHEEL_R = 10.27
WHEEL_W = 8.9
HUB_R = 5.5
TRACK_X = 37.6           # wheel centre |x|
AXLE_Y = 26.4            # wheel centre |y|
MOTOR_BACK = -MOT.back    # end of the solder tabs behind the origin
MOTOR_W, MOTOR_H = MOT.width, MOT.height
SHAFT_BITE = 5.0

# --- fits ---
WALL = 1.4
FIT = 0.33               # pocket clearance per side: a square corner clears the pocket's 1 mm inside radius
SEAT_LIFT = 0.95         # battery, ESC and motors stand on pads this high: their edges clear the rounded pocket floors
SEAT_GAP = 0.05          # faces a screw pulls together
PIVOT_PLAY, BOLT_PLAY, PIN_PLAY = 0.15, 0.2, 0.15      # radial play of the pivot screw, bolts and push rod pins
SHAFT_ROOM = 2.0         # radius of the opening round a motor shaft
NOTCH_R = 1.1           # inside corners of the prints
EDGE = 0.9               # least height of a bevelled edge
WHEEL_GAP = 1.2          # tyre to printed wall
TAP_D, CLEAR_D = 1.6, 2.4   # M2 thread-forming pilot and clearance hole

# --- tub and lid ---
CH_REAR = -33.9
CH_FRONT = 36.4
CH_Z0 = -8.6
CH_TOP = 7.0             # lid top: the red covers stand on it
LID_T = 1.6
FLANK_X = 37.3           # tub flank between the wheels (the side panel screws thread into it)
FLANK_Y = AXLE_Y - WHEEL_R - WHEEL_GAP     # the flank fills the room between the two wheel wells
MID_X = 33.9             # tub wall between the wheels
WELL_R = 1.2
FRONT_RAMP = 4.0         # tub front top edge cut back under the arm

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
SIDE_SCREW_Z = -1.4
TAB_X, TAB_W, TAB_L = 22.0, 4.5, 6.0     # tongue of the front pod hooked over the tub front
VENT_W = 1.6
VENT_D = 0.6             # the vents are grooves: both photos show red at their bottom
FRAME_H = 0.5            # raised triangle on the short nose
TIP_T = 0.95             # fork tip height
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
ARM_BOLTS = ((22.4, 15.2), (56.3, -4.6))   # photo: red heads low on the cheek (y, z)
ARM_BOLT = ("M3x20", "M3x25")            # the rear one runs beside the left cover: shorter, its nut let into the cheek
ARM_NUT_SINK = (1.2, 0.0)
ARM_NUT_R, ARM_NUT_PAD = 4.3, 4.6        # recess round that nut, backing behind it
ARM_TUBE_R = 3.4         # tube round a cross bolt
CAP_R, CAP_T = 3.5, 1.0
NUT, NUT_T = "nut_m3_thin", 1.8
TIP_74, TIP_72 = 84.0, 96.0              # blade tip y in the two builds
TONGUE_T = 0.95                          # red blade's front edge
BLADE_T, BLADE_LAP, BLADE_OUT = 0.8, 9.0, 4.0      # AWS72 steel edge: thickness, length inside the tongue, length outside
BLADE_COVER, BLADE_HOLE_R = 0.95, 1.3    # plastic above and below it, holes the plastic runs through

# --- servo, horn, push rod (servo lies across the tub, output to the right, horn beside the arm) ---
SERVO_H, SERVO_L, SERVO_W = LIFT_SERVO.body.size
SERVO_EAR_L = LIFT_SERVO.ears[1].hi[1] - LIFT_SERVO.ears[0].lo[1]
SERVO_OUT = 6.0                          # output axis from the body's end
SERVO_Z = CH_Z0 + WALL + FIT + SERVO_W / 2      # the pocket's floor is the bay's floor
HORN_X, HORN_GAP, HORN_T = 11.5, 0.2, 1.6      # inner face beside the arm, gap to the servo face, thickness
HORN_HUB_R, HORN_W, HORN_TIP_R = 3.5, 5.6, 2.2
ROD_GAP = 0.15                           # push rod to horn
HORN_ROOM, HORN_SLOT = 0.8, 0.4           # room round the horn's hub and tip, slot beside its faces
HORN_TOP = 22.6                          # top of the horn (photo)
HORN_PIN_Z = 17.0
ROD_D = 2.0                              # pins of the push rod
ROD_T, ROD_W = 1.4, 3.6                  # printed push rod: thickness, width
ROD_ARM = (12.8, 15.2)                   # push rod's hole in the arm cheek (y, z)

# --- red covers ---
COV_X0, COV_X1 = 14.8, 28.5
COV_REAR, COV_FRONT = -32.0, 30.4
RIDGE_W = 2.0             # flat top of the ridge
RIDGE_REAR, RIDGE_FRONT, RIDGE_Z = -21.6, 11.4, 18.8
NOTCH_X, NOTCH_Y0, NOTCH_Y1 = 22.0, -11.5, 9.5      # opening over the electronics (photo)
COV_SCREWS = ((25.3, -17.0), (25.3, 17.0))
COV_SEAT_R = 2.9          # half width of the screw seats, open to the cover's edge
COV_SEAT_Z = 8.2          # seat of the cover screw heads
COV_CORE = (1.5, 5.6, -9.8, 7.8, 13.2)   # hollow under the ridge: x from the inner face, y, top
NUT_FLOOR = 11.0          # floor of the opening round the stud's nut
COL_R = 2.67             # half width of the columns under the cover screws: flush with the ends of the battery pocket
LEAD_Y = 3.4              # half length of the room for the battery lead, between the side screws
MARK_H, MARK_D, MARK_Y = 4.2, 1.2, (-10.2, 0.8)     # "0 1" on the cover: height, depth, y of the characters
MARK_PROUD = 0.2         # the characters stand this much out of the slope
MARK_W, MARK_STROKE = 3.0, 0.95
NUT_ROOM = 3.6           # half width of the opening round the stud's nut
CORNER_R = 1.3            # upright corners of a cut-out, where three rounds meet
STUD_Y, STUD_Z = -17.6, 14.6
STUD, STUD_L = "M3x12", 12.0
STUD_WALL = 0.9           # lug material round the stud's countersink
CSK_D, CSK_K = 6.0, 1.7
COV_SCREW, COV_SCREW_L = "M2x12", 12.0
SIDE_SCREW, SIDE_SCREW_L = "M2x8", 8.0
HEAD_SINK = 1.3           # M2 button heads sit this deep

# --- electronics ---
BAT_W, BAT_L, BAT_H = PACK.size
ESC_W, ESC_L, ESC_H = BOARD.size
SWITCH = "switch_slide_12x4"
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0
SW_Y = -1.0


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


def bay_x():
    """inner face of the tub wall beside the wheel wells"""
    return well_x() - WALL


def bay_y():
    """end walls of the tub: they back the motors"""
    return AXLE_Y + MOTOR_W / 2 + FIT


def well_half():
    return WHEEL_R + WHEEL_GAP


def pod_x0():
    """inner face of the pods, just outside the tyres"""
    return tyre_x1() + WHEEL_GAP


def motor_x():
    return tyre_x0() + SHAFT_BITE - MOT.tip


def horn_x():
    """(inner, outer) face of the horn beside the arm"""
    return HORN_X, HORN_X + HORN_T


def servo_center():
    return HORN_X - HORN_GAP - SERVO_H / 2, 0.0, SERVO_Z


def horn_y():
    return -SERVO_L / 2 + SERVO_OUT


def rod_x():
    return horn_x()[1] + ROD_T / 2 + ROD_GAP


def bat_center():
    return bay_x() * -1 + FIT + BAT_W / 2, 0.0, floor_top() + BAT_H / 2 + SEAT_LIFT


def esc_center():
    return bay_x() - FIT - ESC_W / 2, 0.0, floor_top() + ESC_H / 2 + SEAT_LIFT


def sw_center():
    return bay_x() - FIT - SW_W / 2, SW_Y, lid_z0() - FIT - SW_H / 2


def fork_top(y):
    return FORK_TOP_Z + FORK_SLOPE * (y - NOSE_Y)


def lug_x():
    return ARM_X + LUG_GAP, ARM_X + LUG_GAP + LUG_T


def side_screw_x():
    """seat of the side screw heads (|x|)"""
    return WEB_X - HEAD_SINK
