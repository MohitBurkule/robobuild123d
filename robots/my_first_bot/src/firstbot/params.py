"""My First Bot dimensions. MASTERS come from the photos, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0. Millimetres, degrees.
PHOTO masters: camera solve of AWS71 (tools/photo_cal.py, 2.5 px rms), scaled to body width 100 (an M3 button head then
measures 6.3 mm, so the true width is 90 to 100). `back` distances run rearward from the front edge of the wedge.
"""
import math

from robot import catalog
from robot.cad import fastener_catalog as fc

# ================================================================================================= MASTERS
BODY_W = 100.0          # PHOTO scale: outside of the side walls
BODY_L = 92.4           # PHOTO: front edge to rear wall
DECK_DEG = 17.6         # PHOTO: lid and front wedge lie in one plane
TIP_Z = 1.0             # top of the front edge
REAR_TOP = 28.0         # PHOTO: rounded rear ridge, proud of the lid
REAR_R = 10.0           # PHOTO: radius of that ridge
SEAM = 30.0             # PHOTO: seam between front wedge and tub, across deck and sides
LID_END = 80.3          # PHOTO: groove between lid and rear ridge
EYE_X, EYE_BACK = 28.3, 58.2            # PHOTO: eye centres
EYE_R, EYE_H, PUPIL_D = 12.4, 9.6, 7.7  # PHOTO: base radius, height of the flat dark pupil
SCREW_X, SCREW_BACK = 44.0, (37.3, 53.8)        # PHOTO: four black button heads
SLOT_W, SLOT_BACK = 7.2, (39.4, 56.4)   # PHOTO: arm slot
GILL_X, GILL_BACK, N_GILL = 30.0, 21.6, 5       # PHOTO: outer gills, row, count
GILL_L, GILL_W, GILL_DEG = 10.0, 3.2, 72.0      # PHOTO: almond gills, skewed
PIN_HOLES = ((14.0, 51.0), (18.6, 42.0))        # PHOTO: two pin holes by the right eye
PIN_D = 1.5
ARM_W, ARM_T = 4.7, 4.2                 # PHOTO: arm section across, along the robot
ARM_BEND = (53.8, 22.5)                 # PHOTO: (back, z) where the arm turns upward
ARM_TOP = (76.2, 60.5)                  # PHOTO: (back, z) of the propeller hub
ARM_ELBOW = (46.0, 14.6)                # PHOTO: root of the arm, low in the front of the slot
PROP_SPAN = 34.0                        # PHOTO: propeller tip to tip

MOTOR_ID, SERVO_ID = "bbb_n10_1000rpm", "servo_cs07"
BATTERY_ID, ESC_ID, SWITCH_ID = "lipo_2s_180", "bbb_malenki_nano", "switch_slide_12x4"

BELLY_Z = 1.2           # ground clearance; the photo shows the side walls down at the floor
FLOOR_T = 1.3
WALL = 2.6              # side walls: groove along the lid (photo)
REAR_WALL = 1.8
RIB = 1.6
LID_T = 2.0
LID_THIN = 1.2          # lid over the servo
GAP = 0.3               # printed slip gap
RUN = 1.0               # running clearance
WHEEL_D, WHEEL_W = 21.0, 7.0

# =============================================================================================== RELATIONS
HALF_W = BODY_W / 2
FRONT_Y = BODY_L / 2
REAR_Y = -FRONT_Y
A = math.radians(DECK_DEG)
FLOOR_Z = BELLY_Z + FLOOR_T


def at_back(back):
    return FRONT_Y - back


def deck_z(y, v=0.0):
    """Height of the deck plane shifted by v along its normal, at world y."""
    return TIP_Z + (FRONT_Y - y) * math.tan(A) + v / math.cos(A)


def deck(back, v=0.0):
    """World (y, z) of the deck point `back` behind the front edge, lifted v along the normal."""
    y = at_back(back)
    return (y + v * math.sin(A), deck_z(y) + v * math.cos(A))


NORMAL = (0.0, math.sin(A), math.cos(A))
INTO_DECK = (0.0, -math.sin(A), -math.cos(A))
SEAM_Y, LID_END_Y = at_back(SEAM), at_back(LID_END)

# --- bought parts
MOTOR = catalog.find(MOTOR_ID)
SHAFT_ROOT, SHAFT_L, SHAFT_D = MOTOR.shaft["at"][0], MOTOR.shaft["len"], MOTOR.shaft["dia"]
MOTOR_W, MOTOR_H, MOTOR_BACK, MOTOR_TAIL = 12.0, 10.0, 11.25, 12.75      # CAT: can end, solder tabs behind the origin
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2                 # output axis one half width in from the body end
EAR_X0, EAR_X1, EAR_L = 5.65, 8.15, 32.0              # ear slab along the output axis
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
ESC_L, ESC_W, ESC_H = 32.0, 19.0, 2.5
SW_L, SW_W, SW_H, SW_LIFT = 11.8, 3.8, 4.0, 0.8       # lifted so the slider ends flush with the belly

M2, M3 = 2.0, 3.0
CLEAR_D, CLEAR3_D = 2.4, 3.4
CSK_D, CSK_H = fc.head(M2, "csk")
CSK_SEAT_D = 4.4
BTN3_D, BTN3_H = fc.head(M3, "button")
INSERT_D, INSERT_L = 3.2, 3.0
BORE_D = INSERT_D - 0.2
TAP3_D = 2.5

# --- wheels and motors
AXLE_Z = WHEEL_D / 2
WHEEL_Y = REAR_Y + REAR_WALL + RUN + WHEEL_D / 2 + 0.1
WHEEL_X = HALF_W - WALL - RUN - WHEEL_W / 2
WELL_X = WHEEL_X - WHEEL_W / 2 - RUN                  # wheel-well inner wall, outer face
MOTOR_FACE_X = WELL_X - RIB - GAP
MOTOR_X = MOTOR_FACE_X - SHAFT_ROOT
WELL_Y1 = WHEEL_Y + WHEEL_D / 2 + RUN
SHAFT_SLOT = SHAFT_D + 1.7                            # passes the 4 mm boss on the gearbox

# --- servo and arm: output axis across the robot, body tilted with the deck
PIVOT_BACK = 51.2                                     # foremost place where the servo fits between floor and lid
PIVOT_V = -(LID_THIN + 0.1 + SERVO_W / 2)
PIVOT_Y, PIVOT_Z = deck(PIVOT_BACK, PIVOT_V)
ARM_X = 0.0
SERVO_FACE = ARM_X + ARM_W / 2 + 0.25                 # body top face
SERVO_X = SERVO_FACE + SERVO_H / 2                    # output points to the left
EAR_WX = (SERVO_X - EAR_X1, SERVO_X - EAR_X0)
SERVO_X1 = SERVO_X + SERVO_H / 2
ARM_HUB_R = 3.6
ARM_MIN, ARM_MAX = -25.0, 12.0                        # swing forward / back in the slot


def servo_pt(d, h):
    """World (y, z) of a servo-frame point: d forward of the output axis along the deck, h along its normal."""
    return (PIVOT_Y + d * math.cos(A) + h * math.sin(A), PIVOT_Z - d * math.sin(A) + h * math.cos(A))


# --- lid
LID_HALF = HALF_W - WALL - GAP
LID_FRONT = SEAM + GAP
LID_BACK = LID_END - GAP
BOSS_R = 3.2
SCREW_L = 10
BOSS_DEEP = SCREW_L - LID_T + 0.8

# --- front wedge
SHELF = 14.0                                          # tub floor reaches this far under the wedge
SOLE_Z = 0.3                                          # the wedge ahead of that floor fills down to here: its thickness
                                                      # carries a hit on the tip
SHELF_T = 1.9
SHELF_R, REBATE_R = 1.5, 1.1                         # rounded top front edge of that floor, and the matching inside corner of the wedge
NOSE_SCREW_BACK = SEAM - 4.6
NOSE_SCREW_X = (7.5, 37.5)                           # between the gills
GILL_DEEP = 1.6

# --- electronics
ESC_X, ESC_Y = -(ARM_W / 2 + 4.6 + ESC_L / 2), SEAM_Y - RIB - GAP - ESC_W / 2
BAT_X = -21.8
ESC_LIFT = 1.0                                        # pads: clear of the rounded wall feet
BAT_Y = ESC_Y - ESC_W / 2 - 1.6 - BAT_W / 2
SW_X, SW_Y = 16.0, SEAM_Y - 9.0

# ---------------------------------------------------------------------------------------------- printed details
FUSE = 0.5
TALL = 60.0
FIL = 1.1
FENCE_T, FENCE_GAP = 1.2, 0.15
FENCE_BAT, FENCE_SW = 3.2, 2.5
SW_SLOT = (8.0, 2.8)
SW_RELIEF = (2.4, 0.4)
CRADLE_GAP = 0.15
SADDLE = (3.0, 5.0)             # saddle distance from the motor's back stop, from the well wall
STOP_LOW = 1.5                  # end stop stays below the solder tabs
HOLD_CLEAR = 0.1
LEG_X = (28.0, 34.0)            # lid legs ahead of the motors
LEG_T, LEG_Z = 1.8, 6.5
LEG_GROOVE = 3.0                # clears the motor corner from the rounded root of the leg
HOLD_AHEAD = 1.0                # press pads ahead of the axle, clear of the lid's rear edge
HOLD_BAT_X = 9.0
HOLD_SERVO_X = (17.0, 20.0)
EAR_FIT = 0.15
BED_SHORT = 3.5                 # servo bed ends ahead of the motor's way out
POST_T = 2.2                    # ribs either side of the servo ears
EYE_SINK = 0.3                  # the base sits this deep in the lid, which keys it
EYE_WALL, EYE_FLOOR = 1.8, 1.2
PUPIL_T, PUPIL_KEY = 1.2, 0.3
PROP_HUB = (6.4, 7.0, 4.4)
PROP_ROOT, PROP_TIP, PROP_T, PROP_PITCH = 6.0, 2.4, 1.6, 18.0
PEG = 3.0                       # square peg of the arm in the propeller hub
SKIRT_T, SKIRT_Z = 1.2, 6.0     # lid ribs either side of the arm slot, above the wire lane
SKIRT_BACK = (LID_FRONT + 6.5, SLOT_BACK[1])     # left rib, from and to behind the front edge
SKIRT_RIGHT = PIVOT_BACK - SERVO_W / 2 - 3.0     # the right one ends ahead of the servo
LID_BEVEL = 0.9                 # clears the rounded corners of the lid seat
POCKET_SIDE = 1.1               # lid pocket over the servo, beside its rounded corners
ESC_PAD = (16.0, 9.0)
EAR_POST_L = 5.4
GILL_ROUND = 0.8
BORE_ROOM = 1.0                 # rounded end of the insert bore
SHAFT_FIT, SHAFT_FLAT = 0.05, 0.5
TEETH, TOOTH_GAP, TOOTH_D = 16, 1.4, 1.2
WHEEL_HOLES, WHEEL_HOLE_PCR, WHEEL_HOLE_R = 5, 5.9, 1.9

# --------------------------------------------------------------------- AWS67 front: clear plate over a steel blade
BLADE_W, BLADE_T = 102.4, 0.8           # PHOTO: a little wider than the body
BLADE_OUT = 2.4                         # along the slope, which ends it 0.25 mm over the floor; with the plate set back
                                        # the steel shows 6 mm, as in the photo
BLADE_IN = 17.0
PLATE_T = 1.8
PLATE_BACK = (4.0, SEAM - 0.4)
PLATE_SCREWS = ((33.0, 25.4), (-32.0, 25.4), (0.0, 14.0))        # PHOTO: (x, back), solved (34, 27), (-32, 31), (0, 7): the middle head stays 1 mm over the floor, all kept on the wedge where the thread is long enough
PLATE_SCREW_L, PLATE_SCREW_ROOM = 6, 0.4                        # black screws driven straight into the wedge, as in the photo
M16 = 1.6                               # the wedge is 4.5 mm deep there: 2.6 thread diameters of an M1.6, too little for an M2
TAP16_D, CLEAR16_D = 1.25, 1.8
CAP16_D, CAP16_H = fc.head(M16, "cap")
EYE67_BACK = 66.5                       # PHOTO 71: as far back as the lid carries them; AWS71 has them 8 mm further forward
EYE67_H, PUPIL67_D = 11.2, 4.8          # PHOTO: taller domes, small pupils
ARM67_LONGER = 4.0                      # PHOTO: top of the arm 73 over the floor
ARM67_DEG = -15.0                       # PHOTO: the arm stands steeper in AWS67
PROP67_SPAN = 21.0                      # PHOTO: shorter cap

# ------------------------------------------------------------------------------------------------- wire waypoints
LANE_X, LANE_Z = ARM_X - ARM_W / 2 - 2.8, FLOOR_Z + 1.0         # floor lane between arm and battery
LANE_Y = (ARM_HUB_R, PIVOT_Y, PIVOT_Y - 2 * ARM_HUB_R)           # ahead of the hub, beside it, behind it
UNDER_SERVO = (SERVO_FACE + 4.0, LANE_Y[-1] - 1.0, LANE_Z)
OVER_ESC = ((ARM_X, 10.8, LANE_Z), (ESC_X + ESC_L / 4, ESC_Y + 3.0, FLOOR_Z + 5.0), (ESC_X - ESC_L / 2 + 2.0, ESC_Y, FLOOR_Z + 5.0))
SERVICE_DEG = -25.0                     # arm swung upright by the servo before the lid lifts over it
