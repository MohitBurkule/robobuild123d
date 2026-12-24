"""Liftoff dimensions. MASTERS come from the photo, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0, Y = 0 at the crest where wedge and lid meet. Millimetres.
The photo looks at the robot's front left, so image right is -X. Photo masters come from a one-photo pinhole camera
solve (reference/cameras.json); its free scale is set so that a 12 mm servo and 10 mm gearmotors fit under the lids.
"""
import math

from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, MotorSeat, Pack, Servo

# ================================================================================================= MASTERS
# --- Bought parts, by catalogue id; swap one here and the tub, its lids and the spec follow (robot/cad/chassis)
MOTOR_ID = "bbb_n10_1000rpm"
SERVO_ID = "servo_cs07"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "bbb_malenki_nano"
SWITCH_ID = "switch_slide_12x4"

# --- Body sizes: everything at the sides follows POD_X1, everything at the inside of the pods POD_X0, the rear REAR_Y
TALL = 50.0             # above everything
TOE_Y = 46.0            # PHOTO: wedge toe
DECK_Z = 18.3           # PHOTO: lids and crest of the wedges
JOG_Y = -37.7           # PHOTO: rear end of the wide pod, wheel starts behind it
REAR_Y = -69.7          # PHOTO: rear edge of the lids
POD_X0 = 22.3           # PHOTO: pod inner face
POD_X1 = 58.5           # PHOTO: pod outer face
RIB_X = POD_X1 - 3.9    # PHOTO: outer edge of the ribbed strip, where the side chamfer starts
CHAMFER_H = 2.8         # PHOTO: height of the side chamfer
LID_X, LID_XR = POD_X1 - 12.0, POD_X1 - 9.5     # PHOTO: lid outer edge ahead of and behind the jog
PLATE_X0, PLATE_X1 = POD_X0 + 1.7, POD_X1 + 0.7 # PHOTO: wedge plate
ARM_HALF = POD_X0 - 1.7 # PHOTO: half width of the black strip
ARM_NOSE_Y, ARM_NOSE_Z0, ARM_NOSE_Z1 = 23.7, 2.5, 6.7   # PHOTO: rounded front edge of the lifter
CREASE_Y, CREASE_Z = -3.9, 15.5 # PHOTO
SEAM_Y, SEAM_Z = -27.5, 19.2    # PHOTO: seam across the black strip
TAIL_Y, TAIL_Z = REAR_Y + 2.2, 23.4     # PHOTO: rear end of the black strip
WHEEL_D, WHEEL_W = 23.4, 9.8    # PHOTO (outline fit 22-25)
WHEEL_X1 = POD_X1 + 1.7 # PHOTO: outer wheel face
WHEEL_Y = REAR_Y + 15.5 # PHOTO
WEDGE_SX, WEDGE_SY = (POD_X0 + 4.6, POD_X1 - 4.3), (3.9, 16.3)
WEDGE_SCREWS = ((WEDGE_SX[0], WEDGE_SY[0]), (WEDGE_SX[0], WEDGE_SY[1]), (WEDGE_SX[1], WEDGE_SY[1]))     # PHOTO: (x, y); torx screws
WEDGE_OPEN = (WEDGE_SX[1], WEDGE_SY[0])         # PHOTO: the fourth hole carries no screw on either side
LID_SCREWS = ((POD_X1 - 21.5, -3.6), (LID_XR - 4.7, REAR_Y + 4.1))      # PHOTO
SIDE_HOLE = (2.9, 4.8, 4.0)     # PHOTO: y, z, diameter of the hole in the left pod's side

BELLY_Z = 1.6           # ground clearance
FLOOR_T = 1.4
WALL = 1.6
LID_T = 1.5
PLATE_T = 2.2
ARM_T = 2.8
COVER_T = 2.0
GAP = 0.3               # printed slip gap
LIFT_MAX_DEG = 50.0

# =============================================================================================== RELATIONS
FLOOR_Z = BELLY_Z + FLOOR_T
LID_Z = DECK_Z - LID_T
MOTOR = Gearmotor.of(MOTOR_ID)
SERVO_ROT = (-90.0, 0.0, -90.0)                       # lies across the left pod, output axis towards the middle
SERVO = Servo.of(SERVO_ID, SERVO_ROT)
SERVO_H, SERVO_L, SERVO_W = SERVO.body.size           # along the output axis, from ear to ear, thickness
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2                 # output axis one half width in from the body end
EAR_X0, EAR_X1 = SERVO.ears[0].lo[0], SERVO.ears[0].hi[0]       # ear slab along the output axis
BATTERY, ESC, SWITCH = Pack.of(BATTERY_ID, 180), Pack.of(ESC_ID, -90), Pack.of(SWITCH_ID)
BAT_L, BAT_W, BAT_H = BATTERY.size
SW_L, SW_W, SW_H = SWITCH.size
SW_LIFT = 0.8

M2, CLEAR_D = 2.0, 2.4
CSK_D, CSK_H = fc.head(M2, "csk")
CSK_SEAT_D = 4.4
BTN_D, BTN_H = fc.head(M2, "button")
INSERT_D, INSERT_L = 3.2, 3.0                         # CAT heatset_m2
BORE_D = INSERT_D - 0.2
BOSS_D = 2 * INSERT_D
R_BOSS = BOSS_D / 2

# --- wedge
TIP_Z0, TIP_Z1 = 0.3, 1.6       # toe: just off the floor, thick enough that 300 N on its edge does not bend it
W = math.atan2(DECK_Z - TIP_Z1, TOE_Y)
WEDGE_DEG = math.degrees(W)
WEDGE_IN = (0.0, -math.sin(W), -math.cos(W))
NOSE_Y = 33.0                   # PHOTO: pod front under the plate
CAV_X1 = POD_X1 - 7.5            # solid outer cheek carries the outer screw


def wedge_z(y, drop=0.0):
    """Height at world y of the wedge face, `drop` below it along its normal."""
    return DECK_Z - y * math.tan(W) - drop / math.cos(W)


# --- lifter: servo output is the hinge
SERVO_UNDER = 0.05              # and this much over the pads
SERVO_LIFT = 1.1                # servo stands on two pads, over the rounded foot of its pocket
HINGE_Y, HINGE_Z = SEAM_Y + 3.0, FLOOR_Z + SERVO_LIFT + SERVO_W / 2 + SERVO_UNDER
SWEEP_R = math.hypot(SEAM_Z - HINGE_Z, SEAM_Y - HINGE_Y)
COVER_GAP = 0.6
COVER_EDGE_Y = SEAM_Y - 2.8     # blunt front edge of the cap over the sweep
ARM_TAIL_Y = SEAM_Y - 1.8       # blunt rear edge of the lifter
BORE_LEAN = 2.6                 # wedge bores lean back this much towards their tip
HUB_R = 4.0
HUB_GAP = 1.0                   # hub end to pod wall
HUB_X = POD_X0 - HUB_GAP
SERVO_FACE = HUB_X + 0.15       # servo body stands through the pod wall up to the hub
SERVO_X = SERVO_FACE + SERVO_H / 2
SERVO_Y = HINGE_Y + SERVO_OUT
EAR_IN, EAR_OUT = SERVO_X - EAR_X1, SERVO_X - EAR_X0      # ear slab, |x|
PIN_D, PIN_IN, PIN_OUT = 3.0, 7.0, 3.6   # dowel in the hub, in the pod wall
PIN_NECK = 2.8
POST_X1 = POD_X0 + PIN_OUT + 0.2

# --- drive
AXLE_Z = WHEEL_D / 2
REAR_X1 = LID_XR - 0.1          # outside of the narrow rear pod
MOTOR_SLIP = 0.45               # play at the motor's ends
MOTOR_X = MotorSeat.x_at_wall(MOTOR, REAR_X1, WALL, MOTOR_SLIP)
WHEEL_X = WHEEL_X1 - WHEEL_W / 2

# --- centre bay
COVER_HALF = POD_X0 - 0.4
COVER_Z0 = 16.0                 # lower edge of the cap's sides
COL_Z, BAY_REAR_Z = 13.0, 14.6  # tops of the front columns and of the rear wall
SKIRT_HALF = COVER_HALF - 1.2   # ... and so does its rear skirt
BOSS_FRONT_Y = COVER_EDGE_Y            # cap bosses lean forward under the front edge
COL_CLEAR = 0.7                 # cap bosses stay clear of the rounded corner beside the column
COL_X, COL_Y = 18.4, -40.3      # front pair, screwed from the belly
BAY_REAR_Y = TAIL_Y + 2.0       # centre rear wall stands inside the cover's rear skirt
SKIRT_SCREW_X = 17.0
SKIRT_T, SKIRT_Z0, SKIRT_SCREW_Z, SKIRT_LAND = 2.0, 7.0, 11.5, 5.4  # skirt and its two screws
SW_Y = TAIL_Y + 7.3
BAT_Y = SW_Y + (SW_W + BAT_W) / 2 + 2.0                 # one fence between switch and pack
FLOOR_FRONT = 13.0
TAIL_SLOPE = (TAIL_Z - SEAM_Z) / (SEAM_Y - TAIL_Y)
TAIL_DEG = math.degrees(math.atan(TAIL_SLOPE))


def cover_z(y, drop=0.0):
    return SEAM_Z + (SEAM_Y - y) * TAIL_SLOPE - drop


# ---------------------------------------------------------------------------------------------- printed details
FUSE = 0.5
FIL = 1.1
BORE_FIL = 1.1
SCREW_ROOM = 1.2
LID_REST = 0.8          # lid overlaps the strip's underside step by this much, clear of the ESC on its way out
LEDGE = 1.5                     # step under the lid's outer edge
RIBS, RIB_PITCH, RIB_CUT = 11, 3.0, 0.35    # PHOTO: grip ribs across the strip
RIB_Y0 = -3.0
SIDE_GAP = 0.4                  # motor in its cradle
SADDLE_W = 2.0
MOTOR_GRIP = 5.3                # height of the rib ahead of the motor above its underside
COLLAR_GAP = 0.35               # shaft slot round the boss on the gearbox face
WIN_Y = (WHEEL_Y - MOTOR.width / 2 - SIDE_GAP, WHEEL_Y + MOTOR.width / 2 + SIDE_GAP + 2.8)     # opening in the pod walls behind the motors
FENCE_T, FENCE_GAP = 1.2, 0.2
BAT_RIB = 11.0                  # length of the ribs at the ends of the battery, half that of the others
ESC_SHARE, SW_SHARE = 0.9, 0.95       # of each side that has a rib, the corners stay open
FENCE_BAT, FENCE_ESC, FENCE_SW = 4.0, 2.5, 3.0
SW_SLOT = (8.0, 2.8)
SW_RELIEF = (2.4, 0.4)
POST_GAP = 0.15
HOLD = 0.1                      # lid and cover ribs over what they hold down
HOLD_W = 1.6
TONGUE_Z = AXLE_Z - 2.5         # below the tabs and their wires
WIN_Z = (AXLE_Z - MOTOR.height / 2 - HOLD, TALL)
HOLD_BAT_X = 8.0
TEETH, TOOTH_GAP, TOOTH_D = 32, 0.95, 0.8    # PHOTO: fine ribbed tread
FACE_CUT, FACE_CUT_R, FACE_CUT_PCR = 1.0, 2.0, 7.6      # PHOTO: three marks on the outer face
SHAFT_FIT = 0.05                # TPU bore this much under the shaft radius
HUB_DEPTH = 6.0         # blind bore, the outer face stays closed
LOAD_R = 6.5            # corners this close to a screw are rounded
PAD_X0, PAD_X1 = POD_X0 + 8.0, SERVO_X + 7.5      # pads under the servo body
LID_RIB_L = 10.0                # ribs over it
PAD_PITCH = SERVO_L / 2
ESC_X, ESC_Y = LID_X - LID_REST - 0.25 - ESC.size[0] / 2, -23.2
JOG_R = 2.0
NOSE_R = 1.6
CSK_OVER = 0.4
