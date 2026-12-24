"""Flik master dimensions (mm). Frame: +X robot right, +Y forward, +Z up; wheel axles at Z = 0, the arm's hinge bolts at Y = 0.

Sizes come from `fit/solve.py`: three photo cameras solved together, scale set by the two switch screws (15 mm apart).
Swap a bought part by its catalogue id: the tub and the spec follow (robot/cad/chassis).
"""
from math import atan2, cos, degrees, hypot, radians, sin

from robot.cad.chassis import Gearmotor, MotorSeat, Pack, Servo

# ---- bought parts, by catalogue id
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
ESC = "bbb_malenki_nano"
SERVO = "servo_cs07"
MOT, PACK, BOARD = Gearmotor.of(MOTOR), Pack.of(BATTERY), Pack.of(ESC)
LIFT_SERVO = Servo.of(SERVO, (90, 0, -90))           # output along -X

FIT = 0.2                            # clearance between parts that sit together
SNUG = 0.05                          # clearance a part is held by
THRU = 60.0                          # long enough to cut through anything
WALL, FLOOR = 1.5, 1.2
RIB = 1.2                            # printed ribs and rails
SHEET = 1.5                          # yellow FR4 sheet: flipper, lid, side and rear panels
CORNER_R = 1.6                       # upright corners of a pocket
EASE, EASE_REACH = (1.15, 0.6), 5.0  # radii tried on inside corners, distance from a screw that counts as loaded
DECK_EASE = 1.2, 1.1, 1.0, 0.6       # the lugs' feet are close together: more radii to try

# ---- wheels
WHEEL_R, WHEEL_W, AXLE_Y = 12.0, 8.8, 4.0
WHEEL_IN = 35.8                      # inner face |x|
GROUND = -WHEEL_R
RIM, WEB, HUB_WALL_R = 2.4, 2.0, 3.4
BORE_R, FLAT = 1.45, 1.1

# ---- tub (black): narrow between the wheels, full width in front of them, sloped nose
DECK_TOP, DECK_T = 14.5, 1.6
DECK_Z = DECK_TOP - DECK_T
TUB_Z0 = -10.1
FLOOR_Z = TUB_Z0 + FLOOR
REAR_Y = -5.7
REAR_X = 34.8
FRONT_X = 45.7
STEP_Y = 17.3
IN_X = REAR_X - WALL                 # inner wall face at the motors

# ---- hinge: two M3 bolts, each through a deck lug, an arm knuckle and a second deck lug
HINGE_Z = 20.0
LUG_R, LUG_OUT, LUG_IN = 4.4, (21.3, 27.2), (9.7, 14.2)
LUG_FOOT_Y = (REAR_Y, 4.4)
KNUCKLE_R, KNUCKLE_X = 3.8, (14.5, 21.0)
M2_CLEAR_R, M3_CLEAR_R, M2_TAP_R = 1.15, 1.65, 0.8

# ---- lid (yellow) and the hollow arm (black) under it
ARM_X, ARM_Y0 = 21.0, 7.0            # leaves room for a spanner on the hinge nuts
LID_Y0 = 6.5
LID_X, LID_TOP = 23.4, 24.7
ARM_TOP = LID_TOP - SHEET
ARM_Z0 = DECK_TOP + 0.5
ARM_WALL, ARM_SKIN = 1.6, 1.2
LID_SCREW = (18.1, 33.1)
INSERT_R, INSERT_L, INSERT_BORE, POST_R, POST_H = 1.5, 3.0, 5.0, 2.9, 7.0

# ---- flipper plate (yellow): top face from PLATE_TOP down to the floor
PLATE_TOP, PLATE_TIP = (45.7, 26.5), (83.9, -10.9)      # (y, z) solved
PLATE_X, PLATE_LEN = 46.0, 52.9
SLOPE = degrees(atan2(PLATE_TIP[1] - PLATE_TOP[1], PLATE_TIP[0] - PLATE_TOP[0]))
PLATE_SCREW = (18.1, 25.1)           # (x, distance down the slope)
LEG_T, LEG_SKIN, LEG_END = 4.2, 1.4, 44.0             # the arm's sloped front that carries the plate
LID_Y1 = 45.0
ARM_MAX = 60.0

# ---- depths below the plate's top face, measured square to the slope
NOSE_N = SHEET + 0.4                 # tub nose beside the arm
LEG_N = SHEET + LEG_T                # underside of the arm's front
RECESS_N = LEG_N + 0.4               # recess in the nose for it
RECESS_X = ARM_X + 0.8
WALL_CAP = 1.1                       # the sloped wall's inside turns upright this far below the deck
CHEEK_Y = 52.0                       # side walls are BOSS_DEEP thick in front of this
TOE_H = 5.0                          # height of the cavity's blunt toe
TOE_Y = 79.0                         # the nose ends in a small upright face, not a knife edge

# ---- side panels (y, z), outer faces at SIDE_X
SIDE_X = FRONT_X + SHEET
SIDE_TOP, SIDE_TIP, SIDE_TOE = (55.2, 13.7), (78.2, TUB_Z0), 1.2          # the tip ends in a small upright face, not a knife edge
SIDE_TOE_Y = SIDE_TIP[0] + (SIDE_TOP[0] - SIDE_TIP[0]) * SIDE_TOE / (SIDE_TOP[1] - SIDE_TIP[1])
SIDE = [(-6.3, -4.4), (-7.1, 13.7), SIDE_TOP, (SIDE_TOE_Y, TUB_Z0 + SIDE_TOE), (SIDE_TOE_Y, TUB_Z0), (2.2, TUB_Z0)]
SIDE_SCREWS = [(27.7, 4.4), (59.1, 3.5)]
BOSS_DEEP = 4.6                      # insert bosses behind the tub wall
REAR_BOSS = 3.4                      # shorter ones in the rear wall: the motors pass them on the way in
REAR_TOP = DECK_TOP + 0.9
REAR_SCREW = (20.0, 9.2)             # (x, z)

# ---- deck screws: front pair and one between the hinges
DECK_SCREWS = [(42.4, 41.4), (-42.4, 41.4), (0.0, -1.9)]

# ---- servo (output along -X), horn, link
SERVO_YZ = (24.5, 6.7)               # output axis (y, z)
SERVO_CX = 12.0
SERVO_CY = SERVO_YZ[0] + 5.5
SERVO_FACE = SERVO_CX - 11.35
SERVO_HY, SERVO_HZ = (v / 2 for v in LIFT_SERVO.body.size[1:])
EAR_X = tuple(SERVO_CX + b[0] for b in (LIFT_SERVO.ears[0].lo, LIFT_SERVO.ears[0].hi))
EAR_POST, EAR_END, EAR_POST_Z = 1.6, 1.35, 9.0        # post beside the ear plate, past its end, height of its top
PIN = (16.2, 18.0)                   # link pin in the arm (y, z): the screw in the arm's left side
HORN_R, HORN_REST = 10.0, 265.0      # crank radius and its rest direction
HORN_PIN = (SERVO_YZ[0] + HORN_R * cos(radians(HORN_REST)), SERVO_YZ[1] + HORN_R * sin(radians(HORN_REST)))
LINK_LEN = hypot(PIN[0] - HORN_PIN[0], PIN[1] - HORN_PIN[1])
HORN_MIN = -125.0                    # crank travel for the full arm stroke
ARM_PIN_LEN = 25.0                   # M2x25 through the arm's left wall, a rib and the link into the right rib
HORN_X, LINK_X = (-3.4, SERVO_FACE - 0.3), (-6.8, -3.8)
HUB_R, PIN_EYE_R, EYE_R, HORN_SCREW_R = 3.6, 2.7, 3.0, 1.1
PIN_R, PIN_HEAD_R, PIN_HEAD, PIN_LEN = 1.0, 2.0, 1.3, 6.4
CLEVIS_L, CLEVIS_R = (-8.8, -7.1), (-3.5, 3.2)          # arm ribs either side of the link; the pin threads into the right one
CLEVIS_Y1 = 20.0
SLOT = (-9.2, SERVO_FACE + 0.5, 6.5, 26.0)              # x0, x1, y0, y1: link and horn pass through the deck

# ---- bought parts
MOTOR_CX = MotorSeat.x_at_wall(MOT, REAR_X, WALL, 2 * SNUG)
MOTOR_HY, MOTOR_HZ = MOT.width / 2, MOT.height / 2
CRADLE_X = tuple((x, x + RIB) for x in (IN_X - 9.4, MOTOR_CX + MOT.back + 10.0))
CHEEK_Z, SLOT_GAP = 1.5, 0.3         # top of the cradle's cheeks, room round the shaft's collar
MOTOR_FOOT_X = MOTOR_CX              # deck foot on the motor can
BATTERY_HX, BATTERY_HY, BATTERY_HZ = (v / 2 for v in PACK.size)
BATTERY_AT = (-27.0, 29.4, FLOOR_Z + BATTERY_HZ + SNUG)
RAIL_H, CORNER = 4.0, 4.0
ESC_PAD = 0.55
ESC_AT = (22.0, 30.0, FLOOR_Z + ESC_PAD + BOARD.size[2] / 2)     # under the servo
ESC_RAIL_H, ESC_RAIL, ESC_SHARE = 3.2, 5.0, 0.4       # rail height; pads this far from the middle; share of a side with a rail
SWITCH_AT = (-27.9, 18.5, DECK_Z - 2.25)
SWITCH_EAR, SWITCH_FLANGE = 7.5, 0.5
SWITCH_LEVER = (0.0, 2.0, 3.6)       # window for the lever: offset, half width, half length (3 mm travel)
FOOT_HY = 5.0
LEAD_Z = -5.0                        # leads that cross the robot run behind the servo horn, round the servo post
LEAD_CROSS = [(EAR_X[1] + EAR_POST + 2.6, SERVO_CY - SERVO_HY - 2.5), (EAR_X[1] + EAR_POST + 0.6, AXLE_Y + 8.0),
              (HORN_X[1] + 1.6, AXLE_Y + 5.0), (LINK_X[0] - 0.7, AXLE_Y + 5.0)]
LEAD_LEFT = (LINK_X[0] - 5.2, AXLE_Y + 8.3)
ESC_FOOT_X = 28.0                    # deck rib onto the board, beside the servo

# ---- tabs of the AWS 74 build (clear polycarbonate, under the front deck screws)
TAB_T, TAB_W, TAB_IN, TAB_OUT = 1.0, 13.0, 39.6, 64.2


def slope(s, n=0.0, x=0.0):
    """World point `s` down the slope from the plate's top edge and `n` above its top face."""
    a = radians(SLOPE)
    return (x, PLATE_TOP[0] + s * cos(a) - n * sin(a), PLATE_TOP[1] + s * sin(a) + n * cos(a))


def slope_at(z, n):
    """(y, z) on the line `n` above the plate's top face, at height z."""
    a = radians(SLOPE)
    s = (z - PLATE_TOP[1] - n * cos(a)) / sin(a)
    return slope(s, n)[1:]
