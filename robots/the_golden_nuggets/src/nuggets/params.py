"""The Golden Nuggets numbers: X robot right, Y forward, Z up, floor Z = 0, lid shut. Units mm and degrees.

PHOTO: solved from the one wiki photo (aws67) with a pinhole camera and left / right symmetry, see SOLVE.md. Scale: the
foot of the front pods is as wide as the 4 inch cube of the AWS rules of that event.
CAT: catalogue. Everything else is a relation or a print / fit rule.
"""
import math

from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, Pack, Servo, Stop

from .seat import SlideIn

MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID, INSERT_ID = "bbb_malenki_nano", "switch_slide_12x4", "heatset_m2"
BLUE, PLATE_BLUE, YELLOW, GOLD, FOAM, STEEL = "#2f78d6", "#5b9bea", "#f7d21e", "#f0bd12", "#2b2422", "#b9b2ac"

# ---------------------------------------------------------------------------------------- print and fit rules
EPS = 0.05
ROOT = 0.5                      # how far an added feature runs into the wall it grows from
FAR = 90.0                      # half-space cutter
FIT = 0.2                       # printed part next to a printed or bought part
SNUG, LIFT = 0.55, 0.3          # beside and below a square bought part: its corner clears the rounded roots
RUN = 0.8                       # moving next to fixed
BLEND, ROOT_R = 1.25, 1.1       # inside corners seen from above, all the other inside corners
WALL, FLOOR_T, RIB = 1.8, 1.6, 1.8
INSERT_R, INSERT_L, INSERT_BORE, BOSS_R = 1.45, 3.0, 4.2, 3.2
CLEAR = {2.0: 2.4, 3.0: 3.4}
PILOT = {2.0: 1.65, 3.0: 2.5}

# ---------------------------------------------------------------------------------------- body (PHOTO)
RIM_Z, BELLY_Z = 20.4, 2.4
LIP_H = 1.4                                 # upright band at the foot of the slope
SIDE_X, REAR_Y = 36.6, -40.4                # flat side behind the gears, rear face
CHANNEL_X = 19.2                            # inner face of the front pods
EDGE_Y, FOOT_Y = 33.8, 45.8                 # top and foot of the front slope
POD_TOP_X = 45.3                            # outer end of the pod's top edge
FOOT_X = 36.7                               # where the slope's foot meets the corner facet
OUTER_FOOT_X, OUTER_FOOT_Y = 50.7, 39.3     # the corner facet's outer foot: the pod widens to the floor
POD_BACK_TOP, POD_BACK_FOOT = 31.2, 37.2    # rear face of the pod leans round the front tyre
NOTCH_Y = 29.5                              # front end of the recess for the top plates
DECK_Z = BELLY_Z + FLOOR_T
LIP_Z = BELLY_Z + LIP_H
SLOPE_RUN = (FOOT_Y - EDGE_Y) / (RIM_Z - LIP_Z)


def slope_y(z, depth=0.0):
    """Y of the front slope at height z, `depth` behind its skin."""
    return EDGE_Y + (RIM_Z - z) * SLOPE_RUN - depth * math.hypot(1.0, SLOPE_RUN)


IN_X, IN_REAR = SIDE_X - WALL, REAR_Y + WALL
SLOPE_WALL = 2.0
FRONT_WALL_Y0, FRONT_WALL_Z = 33.0, 11.5    # low wall behind the hinge, under the lid's nose

# ---------------------------------------------------------------------------------------- drive (PHOTO)
WHEEL_R, AXLE_Z = 10.9, 10.9
AXLE_M, AXLE_PITCH = -7.3, 28.8             # middle axle, wheel pitch
AXLES = {"f": AXLE_M + AXLE_PITCH, "m": AXLE_M, "b": AXLE_M - AXLE_PITCH}
IDLERS = {"f": AXLE_M + AXLE_PITCH / 2, "b": AXLE_M - AXLE_PITCH / 2}
TYRE_X0, TYRE_X1 = 40.4, 48.4
HUB_R, DISH_R, TYRE_EDGE = 8.8, 7.3, 0.7
TEETH = 12
MODULE = AXLE_PITCH / 2 / TEETH
BACKLASH, TIP_CUT = 0.25, 0.9               # tooth tips cut to 0.9 module: wide enough to print
SEAT = 0.4                                  # raised ring round each axle screw: the hub's thrust face
SEAT_R = {3.0: 3.0, 2.0: 2.4}
GEAR_X0, GEAR_W, WEB_T = SIDE_X + SEAT, 3.0, 1.1
GEAR_X1 = GEAR_X0 + GEAR_W
WEB_X1 = GEAR_X1 + WEB_T
IDLER_W = GEAR_W - 0.2                      # clears the tyres' inner faces
AXLE_D, AXLE_L = 3.0, 12                    # front and rear wheels turn on M3 screws
PIVOT_D, PIVOT_L = 2.0, 10                  # idlers on M2 screws
AXLE_BORE = 0.3                             # running fit on a screw shank

MOTOR = Gearmotor.of(MOTOR_ID)              # CAT
MOTOR_FACE, SHAFT_L, SHAFT_D = MOTOR.face, MOTOR.tip - MOTOR.face, 2 * MOTOR.shaft_r
MOTOR_W, MOTOR_H = MOTOR.width, MOTOR.height
GEARBOX_L = 9.0                             # CAT
MOTOR_GAP = 0.4                             # face to wall: the gearbox corner clears the rounded root
MOTOR_X = SlideIn.x_at_wall(MOTOR, SIDE_X, WALL, MOTOR_GAP)
SHAFT_GAP = 0.5                             # round the motor's collar in the wall
SLIDE_OUT = 10.0                            # the motor goes this far inwards, then lifts out
DRIVE = SlideIn("motor", MOTOR, MOTOR_X, AXLE_M, AXLE_Z, SHAFT_GAP)
STOP_Z = 3.0                                # the plate's corner stops reach down to this height above the axle
STOP_L = 2.5
SHAFT_FLAT = MOTOR.flat
BOSS_X1 = MOTOR_X + MOTOR_FACE + SHAFT_L - 0.4
HUB_BOSS_R = 3.6

# ---------------------------------------------------------------------------------------- side beams carry all axles
BEAM_X0 = 28.6
BEAM_Y1 = 25.0                              # front end: leaves room to take the switch out past it
MOTOR_BAY = MOTOR_W / 2 + SNUG              # half length of the gap in the beam
PLATE_T, PLATE_DROP = 1.6, 0.4              # top plates sit a little below the rim (PHOTO)
PLATE_Z1 = RIM_Z - PLATE_DROP
PLATE_Z0 = PLATE_Z1 - PLATE_T
ROOF_Z = PLATE_Z0 - 1.2                     # underside of the pods' roof
PLATE_X0, PLATE_X1 = 19.9, IN_X - 0.3       # PHOTO inner edge
PLATE_Y0, PLATE_Y1 = IN_REAR + FIT, NOTCH_Y - 0.6
PLATE_RIB_IN = 3.2                          # its rib stays this far off the bevel and the beams
PLATE_BEVEL = 0.65                          # under the outer edges: clears the rounded root of the rim
PLATE_SCREW_X, PLATE_SCREW_Y = 31.4, (15.3, -28.3)      # PHOTO

# ---------------------------------------------------------------------------------------- lid flipper (PHOTO)
LID_X, LID_T, LID_SIDE_T = 18.0, 1.8, 2.2   # half width, skin, thickness seen on the side edge
LID_SIDE_W = 2.0
LID_REAR = -37.4
LID_Z0 = RIM_Z - LID_T
PIVOT_Y, PIVOT_Z = 38.6, 8.0                # hinge at the foot of the nose
KNUCKLE_R = 3.3
KNUCKLE_X0, KNUCKLE_X1 = 8.6, 14.0
TAB_X0 = KNUCKLE_X1 + 0.4
NOSE_LIP = 1.2                              # upright edge of the nose
NOSE_FOOT_Z = 12.5                          # lower edge of the nose between the tabs
PIN_R, PIN_X1 = 1.0, 16.7
LID_TRAVEL = 25.0
NOSE_T = 2.8
NOSE_CUT = 0.3                              # nose sits this far behind the pods' slope
TAB_R = (slope_y(PIVOT_Z, NOSE_CUT) - PIVOT_Y) / math.hypot(1.0, SLOPE_RUN)      # round end tangent to the nose

# ---------------------------------------------------------------------------------------- servo and horn
UNDER_MOTOR = DRIVE.body.lo[2] - FIT - DECK_Z           # height on the floor that a motor passes over
SERVO_ROT = (90, 0, 90)                                 # output towards the robot's right, ears front and rear
SERVO = Servo.of(SERVO_ID, SERVO_ROT)                   # CAT
SERVO_H, SERVO_CASE, SERVO_W = SERVO.body.size
EAR = SERVO.ears[1]                                     # the front one
SERVO_FACE = 5.0                                        # output side
SERVO_X = SERVO_FACE - SERVO_H / 2
SERVO_Y = AXLE_M + MOTOR_W / 2 + SNUG + SERVO_CASE / 2
SERVO_Z = DECK_Z + LIFT + SERVO_W / 2
SHAFT_Y = SERVO_Y + (SERVO_CASE - SERVO_W) / 2          # CAT: output axis 5.5 off centre, at the front end
EAR_X, EAR_T = SERVO_X + EAR.center[0], EAR.size[0]
EAR_POST = (RIB, SERVO.body.hi[0] - EAR.hi[0])          # beside the ear plate; on the horn's side it ends with the case
_BESIDE = (EAR.lo[0] - SNUG - SERVO.body.lo[0]) / 2     # half of the case's back beside the rear ear
SERVO_STOP = Stop(-1, _BESIDE, RIB, UNDER_MOTOR - LIFT, SNUG, SERVO.body.lo[0] + _BESIDE - SERVO.body.center[0], axis=1)
HORN_X0, HORN_X1 = SERVO_FACE + FIT, SERVO_FACE + FIT + 3.0
HORN_R, HORN_ROLL, HORN_HUB_R = 18.0, 1.7, 3.2
HORN_REST = math.degrees(math.asin((LID_Z0 - 0.1 - HORN_ROLL - SERVO_Z) / HORN_R))


def lift_at(alpha):
    """Lid angle (deg) with the horn at `alpha` deg above the rear horizontal: its round end tangent to the lid's underside."""
    dy = PIVOT_Y - SHAFT_Y + HORN_R * math.cos(math.radians(alpha))
    dz = SERVO_Z + HORN_R * math.sin(math.radians(alpha)) - PIVOT_Z
    return math.degrees(math.atan2(dz, dy) - math.asin((LID_Z0 - PIVOT_Z - HORN_ROLL) / math.hypot(dy, dz)))


HORN_TRAVEL = next(a for a in range(20, 140) if lift_at(HORN_REST + a) >= LID_TRAVEL)

# servo clamp: bridge over the case, one screw beside it and one ahead of the front ear
CLAMP_T = 1.2
CLAMP_Z0 = SERVO_Z + SERVO_W / 2 + 0.1
CLAMP_FOOT_Z = FRONT_WALL_Z                                     # its feet stand lower: button heads stay under the lid
CLAMP_SIDE = (SERVO_X - SERVO_H / 2 - SNUG - RIB - BOSS_R, SERVO_Y + 2.0)
CLAMP_FRONT = (EAR_X - 5.0, FRONT_WALL_Y0 - BOSS_R)
CLAMP_W = 7.0

# ---------------------------------------------------------------------------------------- electronics
PACK = Pack.of(BATTERY_ID)                              # CAT
BAT_L, BAT_W, BAT_H = PACK.size
BAT_RIB_Z = 7.0                                         # rib ahead of the pack stays below its leads
BAT_Y = IN_REAR + SNUG + BAT_W / 2
BAT_Z = DECK_Z + LIFT + BAT_H / 2
BATTERY = PACK.at(0, BAT_Y, DECK_Z + LIFT)
BAT_RIB_SHARE = (1.0, 1.0 + ROOT / (BAT_L / 2 + SNUG))   # runs on in front of the blocks beside the pack
STRAP_T, STRAP_W = 1.5, 7.0
STRAP_Z0 = BAT_Z + BAT_H / 2 + 0.1
STRAP_FOOT_Z = 11.0
STRAP_X = BAT_L / 2 + SNUG + RIB + BOSS_R
STRAP_Y = BAT_Y - 0.5
ESC = Pack.of(ESC_ID, 270)                              # CAT
ESC_W, ESC_L, ESC_H = ESC.size
ESC_X = BEAM_X0 - FIT - ESC_W / 2 - 0.3
ESC_Y = MOTOR_BAY + AXLE_M + 1.0 + ESC_L / 2
ESC_Z = DECK_Z + EPS + ESC_H / 2
BOARD = ESC.at(ESC_X, ESC_Y, DECK_Z + EPS)
FENCE_SHARE = 0.6                                       # of the board's rear and inner side
SLIDER = Pack.of(SWITCH_ID)                             # CAT
SW_L, SW_W, SW_H = SLIDER.size
SW_LIFT = 0.8
SW_X, SW_Y = 27.9, 37.4                                 # in the hollow of the right front pod
SWITCH = SLIDER.at(SW_X, SW_Y, DECK_Z + SW_LIFT)
SW_RELIEF = (2.4, 0.4)                                  # thumb nail relief at one end: length, margin round the body
SW_SLOT = (8.0, 2.8)
SW_FENCE_T, SW_FENCE_H = 1.4, 3.0
SW_FENCE_SHARE = (1.0, 1.0 + SW_FENCE_T / (SW_L / 2 + FIT))      # the front wall reaches round the ends of the other two

M2_HEAD_D, M2_HEAD_H = fc.head(2.0, "button")
M3_HEAD_D, M3_HEAD_H = fc.head(3.0, "button")
