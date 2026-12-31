"""Infernal dimensions. PHOTO masters come from both wiki photos, solved together; CAT from the catalogue; the rest are relations.
Swap a bought part by its catalogue id under "choices": the tub and the spec follow (robot/cad/chassis).

Frame: +X robot right, +Y forward, +Z up, floor Z = 0, Y = 0 at the toe of the front plate. Millimetres.
fit/solve.py finds both cameras and the corners the photos share (fit/solved.json, about 1 mm). Each flat plate was then
read off the photo flattened onto its own plane. Scale: 100 mm wide body, which makes the washers 5.0 mm (stock M2).
"""
import math

from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, Pack, Servo

TALL = 60.0             # above everything
# ================================================================================================= PHOTO masters
PLATE_DEG = 39.9                # slope of the front plate
TOE_Z = 0.3                     # its top face at the toe
FP_LEN, FP_TOP_HALF, FP_TOE_HALF = 33.3, 38.7, 31.9
FP_TOE_V = 1.7                  # plate starts here, so that its lower edge clears the floor by 0.2 mm
FP_TOP_R, FP_TOE_R = 5.0, 3.0
FP_SCREW = (32.7, 20.6)         # across, up the slope
FP_HOLE = (-1.2, 25.5, 2.4)     # spare hole: across, up, diameter
PATCH = ((-25.8, 4.4), (25.2, 4.8), (25.6, 22.2), (-26.2, 21.4))    # black sticker with the eyes
SIDE_X, SIDE_Y = 50.0, -34.0    # widest point: outside of the body where the front taper starts
NOSE_X, NOSE_Y = 38.9, -7.5     # taper ends here at floor level
CORNER = (45.4, -23.6, 15.5)    # top of the crease between flank and front corner facet
FACET = (33.6, -3.7)            # third point of that facet, at the belly
BEVEL_IN, BEVEL_DROP = 4.2, 3.0 # sloped shoulder between top plate and flank
REAR_Y = -81.0
REAR_Z, REAR_CORNER_Z = 12.5, 15.0      # rear wall, its raised ends
REAR_CUT = ((49.0, 10.0), (43.0, 15.0)) # chamfer of the rear top corners
DECK_Z = 18.4                   # top of the top plate
DECK_SIDE = ((41.0, -24.6), (43.2, -27.3), (45.6, -33.0), (47.1, -38.5), (47.1, -42.0), (45.4, -46.0), (45.2, -50.5), (43.4, -53.4),
             (33.5, -54.6))     # right edge of the top plate, front to rear
TAB_X1, TAB_Y = 33.5, -71.6     # tab over the motor
NOTCH = ((21.0, -58.0), (20.5, -54.0), (14.5, -46.4))   # servo window, right half
DECK_R = (0.0, 0.0, 0.0, 1.5, 3.0, 2.0, 1.5, 1.5, 1.5, 2.0, 1.0, 2.0, 1.0, 1.5, 2.0, 2.0, 0.0)    # its corner radii
DECK_SCREW = (41.6, -49.9)
GUARD = ((-46.6, 1.5), (-46.6, 19.2), (-53.6, 19.8), (-61.7, 18.1), (-71.9, 13.6), (-78.9, 11.3), (-80.9, 8.5), (-81.4, 2.0))
GUARD_R = (0.8, 0.8, 1.5, 1.5, 1.5, 1.0, 1.0, 0.8)
GUARD_SCREWS = ((-49.4, 12.4), (-78.2, 7.0))
GUARD_HOLE = (-49.4, 6.0)       # third hole, no screw in it on either side
FIN = ((-67.6, 34.3), (-69.0, 32.4), (-62.2, 28.0), (-61.4, 24.7), (-67.4, 22.6), (-71.0, 20.6), (-71.2, 14.5), (-61.0, 14.5),
       (-44.4, 24.6), (-20.5, 24.8), (-7.8, 13.6), (-4.4, 5.6), (-1.5, 12.2), (-2.5, 15.2), (-16.5, 30.5))
FIN_R = (1.2, 1.2, 2.0, 1.2, 1.5, 1.9, 1.9, 2.0, 2.0, 2.0, 1.0, 0.8, 1.5, 1.5, 1.5)
FIN_PIVOT, FIN_HOLES, FIN_BEAM = (-67.3, 17.8), ((-59.2, 20.9), (-52.0, 23.8)), (-45.3, 28.3)
FIN_SLOT, SLOT_L, SLOT_W = (-39.9, 27.7), 4.4, 1.7
WHEEL_X1, WHEEL_Y, WHEEL_D = 46.6, -65.8, 17.4
EYE_R = ((-20.2, 19.8), (-21.4, 16.1), (-19.0, 17.6), (-17.6, 16.9), (-17.3, 15.5), (-18.6, 11.7), (-18.7, 8.9), (-16.8, 7.0), (-14.5, 6.6),
         (-16.0, 8.8), (-16.2, 13.6), (-15.5, 15.6), (-14.9, 16.0), (-10.8, 14.4), (-11.5, 9.7), (-10.4, 8.5), (-9.0, 7.8), (-5.2, 9.8), (-7.2, 13.1), (-15.8, 20.2), (-18.5, 20.8))
EYE_L = ((23.8, 21.2), (21.5, 21.8), (18.1, 21.8), (16.3, 18.8), (12.8, 15.1), (10.5, 11.5), (13.2, 10.2), (15.7, 10.6), (16.5, 13.5), (15.4, 16.3),
         (18.8, 18.9), (20.7, 16.9), (21.4, 13.2), (21.0, 11.8), (17.6, 8.8), (18.8, 8.2), (21.2, 9.2), (22.8, 11.2), (23.2, 13.4), (22.5, 16.2),
         (21.2, 19.4), (24.3, 20.2))

# ======================================================================================================= choices
MOTOR_ID = "bbb_n10_1000rpm"
SERVO_ID = "servo_kst_ds215mg"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "bbb_malenki_nano"
SWITCH_ID = "switch_bbb_ant_rvrn2"
FP_T, DECK_T, GUARD_T, FIN_T = 1.5, 1.0, 1.5, 2.0
WALL, FLOOR_T, RIB = 1.7, 1.2, 2.1
BELLY_Z = 1.5
FIT, GAP, RUN, FUSE = 0.15, 0.3, 1.0, 0.5
LIFT_MAX, PHOTO_LIFT = 95.0, 74.1
MOTOR_RIB_GAP = 3.0      # ribs start this far beside the servo
SERVICE_LIFT = 90.0     # lifter upright: the top plate comes off past it
TIP = 1.4                # blunt top edge of the sloped front wall
FIL = 1.1
LOAD_R = 6.5

# ===================================================================================================== relations
FLOOR_Z = BELLY_Z + FLOOR_T
SLOPE = math.radians(PLATE_DEG)
TAN = math.tan(SLOPE)
DECK_Z0 = DECK_Z - DECK_T
IN_PLATE = (0.0, -math.sin(SLOPE), -math.cos(SLOPE))    # into the front plate


def on_plate(x, v, drop=0.0):
    """World point `v` up the slope from the toe, `drop` below the plate's face."""
    return (x, -v * math.cos(SLOPE) + drop * IN_PLATE[1], TOE_Z + v * math.sin(SLOPE) + drop * IN_PLATE[2])


def slope_y(z, drop=0.0):
    """Y where the plane `drop` under the front plate's face reaches height z."""
    return -(z + drop / math.cos(SLOPE) - TOE_Z) / TAN


BODY_X = SIDE_X - GUARD_T + 0.4         # flank behind the guard plates, which stand 0.4 mm proud of the taper's widest point
TIP_Y = slope_y(DECK_Z0, FP_T + WALL) + TIP              # rear face of the blunted top edge and of the screw bosses
NOSE_BLUNT_Y = slope_y(BELLY_Z + TIP, FP_T)
DECK_FRONT_Y = slope_y(DECK_Z, FP_T) - 0.1      # front edge is trapped under the front plate

# --- fasteners
CLEAR_D, TAP_D = 2.4, 1.6
BTN_D, BTN_H = fc.head(2.0, "button")
INSERT_D, INSERT_L, BORE_D = 3.2, 3.0, 2.9
BOSS = 2 * INSERT_D
WASHER_D, WASHER_T = 5.0, 0.5
NUT_AF, NUT_T = 4.0, 1.6
SCREW_ROOM = 1.2
GUARD_PILOT, EAR_PILOT = 7.4, 6.0         # depth of the bores that the screws cut their thread in
BORE_FIL = 1.1

# --- drive
MOT = Gearmotor.of(MOTOR_ID)
SERVO_ROT = (90, 0, -90)                                # lies flat, output to the robot's left
SERVO = Servo.of(SERVO_ID, SERVO_ROT)
SHAFT_D, MOTOR_W, MOTOR_H = 2 * MOT.shaft_r, MOT.width, MOT.height
AXLE_Z = WHEEL_D / 2
SERVO_LEN = 2 * SERVO.body.hi[0]                        # case along the output shaft
SERVO_CASE, SERVO_W = SERVO.body.size[1:]
CAN_GAP = 0.75                                          # both cans end this far beside the servo
MOTOR_X = SERVO_LEN / 2 + CAN_GAP - MOT.tail
GEAR_X = MOTOR_X + MOT.face
GEAR_WALL = GEAR_X + FIT, GEAR_X + FIT + 1.4
WHEEL_X0 = GEAR_WALL[1] + RUN
WHEEL_W = WHEEL_X1 - WHEEL_X0
WHEEL_X = (WHEEL_X0 + WHEEL_X1) / 2
WELL_R = WHEEL_D / 2 + RUN
WELL_Y0, WELL_Y1 = WHEEL_Y - WELL_R, WHEEL_Y + WELL_R
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
MOT_Y0, MOT_Y1 = WHEEL_Y - MOTOR_W / 2 - FIT, WHEEL_Y + MOTOR_W / 2 + FIT
CAP_X0 = 24.5                                           # white motor cap; everything inboard stays clear of the lifter
CAP_X1 = GEAR_WALL[0] - FIT
CAP_EAR = (28.0, 31.5, 1.0)                             # its keys in the ribs: x, x, depth
CAN_RIB_Z = MOTOR_TOP - 2.5
SHAFT_ROOM = 0.35                                       # round the bushing, in the slot of the gearbox wall
STOP_HALF = 1.0                                         # post behind the can: between any motor's tabs, clear of the idler's seat
SADDLES = tuple((x, x + RIB) for x in (CAP_X0, GEAR_WALL[0] - 2 * RIB))     # ribs under the gearmotor

# --- servo lies flat, output to the robot's left; its axis is the lifter pivot
RAISE = 0.7                                             # pivot sits this much above the photo reading, to clear the motors
PIVOT = (FIN_PIVOT[0], FIN_PIVOT[1] + RAISE)
SERVO_OUT, EAR_PITCH = 5.75, 13.75                      # CAT
EAR_X, EAR_T = -SERVO.ears[0].center[0], SERVO.ears[0].size[0]
SPLINE_R, SPLINE_L = 2.5, 3.5
SERVO_Y, SERVO_Z = PIVOT[0] + SERVO_OUT, PIVOT[1]
SERVO_Y0, SERVO_Y1 = SERVO_Y - SERVO_CASE / 2, SERVO_Y + SERVO_CASE / 2
EAR_FACE, POST_X0 = -EAR_X - EAR_T / 2, -EAR_X + EAR_T / 2 + 0.05
POST_X1 = POST_X0 + 6.8
POST_Z = SERVO_Z + SERVO_W / 2 - 0.6, SERVO_Z + BOSS / 2        # front (hides the servo lead), rear
FRONT_POST = (SERVO_Y1 + FIT, SERVO_Y1 + FIT + 5.0)
REAR_POST = (REAR_Y + 1.2, SERVO_Y0 - FIT)
FIN_X0 = 17.2                                           # inner face of both fins
FIN_X1 = FIN_X0 + FIN_T
HORN_X0 = SERVO_LEN / 2 + 0.35
HORN_HUB_R, HORN_T, HORN_ARM_R = 3.7, 2.0, 2.9
HORN_X1 = FIN_X1 + HORN_T
HUB_WINDOW_R = HORN_HUB_R + 0.4                         # left fin is cut open round the horn's hub
TAB_X0 = 23.9

# --- idler: bracket behind the servo carries the right fin
ARM_X0, ARM_X1 = SERVO_LEN / 2 + 0.2, FIN_X0
FOOT_X0, FOOT_Z0, FOOT_Z1 = POST_X1 + 0.3, REAR_Z + 0.1, 17.0
FOOT_Y1 = SERVO_Y0 - 0.5
FOOT_SCREW_Y = (REAR_Y + FOOT_Y1) / 2
FOOT_SCREWS = (FOOT_X0 + 3.3, ARM_X0 - 3.5)
IDLER_R = 3.6

# --- cross beam
BEAM = ((-3.4, -2.6), (2.8, -2.6), (4.6, -0.4), (1.4, 2.6), (-3.4, 2.6))    # PHOTO: section round the beam screw

# --- bay
BATTERY = Pack.of(BATTERY_ID, 180)
BOARD = Pack.of(ESC_ID)
BAT_H, ESC_H = BATTERY.size[2], BOARD.size[2]
BAT_X, BAT_Y = -23.6, -34.8
ESC_X, ESC_Y = 9.5, -34.6
BULK_T, BULK_X = 1.4, 28.0                # low wall behind the bay, closes the view through the servo window
LANE_X, LANE_W, LANE_H = (-11.0, 11.0), 6.0, 4.0        # wire lanes under it
FENCE_T, FENCE_GAP, FENCE_BAT, FENCE_ESC, FENCE_RUN = 1.2, 0.3, 4.0, 2.2, 9.0
SW_X, SW_Y = 34.0, -35.05
SW_LEVER, SW_HOLE, SW_FLANGE_Z, SW_FLANGE_T = 5.45, 7.5, 1.75, 0.5         # CAT, switch frame
SW_Z = BELLY_Z + 0.4 + SW_LEVER
SW_SEAT = SW_Z - SW_FLANGE_Z - SW_FLANGE_T
SW_SLOT = (2.0, 4.6)
SW_PAD = 3.4
SW_SLOT_R = 1.0
PAD_X, PAD_Y = 14.0, 10.0

# --- sticker, tread
PATCH_T, EYE_FIL = 0.12, 0.4
TEETH, TOOTH_GAP, TOOTH_D = 24, 0.7, 0.7                # PHOTO: fine ribbed tread
SHAFT_FIT, SHAFT_FLAT = 0.05, 0.5
SPLINE_FIT = 0.0
FACE_SKIN = 1.3                                         # closed outer face of the wheel
