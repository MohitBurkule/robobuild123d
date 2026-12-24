"""Burning Tiger master dimensions (mm). Frame: +X robot right, +Y forward, +Z up; wheel axles at Z = 0, front edge of
the red lid at Y = 0.

Sizes come from `fit/solve.py` (both photo cameras solved together, scale set by the M2 / M3 pan heads). SCALE maps those
photo millimetres to the model: 0.95 puts the whole robot inside the 150 mm square, which the screw-head scale
(+-8 %) cannot tell apart from 1.00.
Swap a bought part by its catalogue id: the body and the spec follow (robot/cad/chassis).
"""
from math import atan2, cos, degrees, hypot, radians, sin

from robot.cad.chassis import Gearmotor, MotorSeat, Pack, Servo

# ---- bought parts, by catalogue id
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
ESC = "bbb_malenki_nano"
SERVO = "servo_cs07"
QUARTER = 90
MOT, PACK, BOARD = Gearmotor.of(MOTOR), Pack.of(BATTERY, -QUARTER), Pack.of(ESC, QUARTER)
LIFT_SERVO = Servo.of(SERVO, (QUARTER, 0, QUARTER))      # output along +X

SCALE = 0.95
FIT = 0.2                            # clearance between parts that sit together
SNUG = 0.05                          # clearance a part is held by
THRU = 60.0                          # long enough to cut through anything
WALL, FLOOR = 1.5, 1.2

# ---- wheels: 56 square teeth, three kidney windows
WHEEL_R, WHEEL_W, TOOTH_H, TEETH = 16.5, 8.6, 1.0, 56
WHEEL_IN = 44.6                      # inner face |x|
WHEEL_OUT = WHEEL_IN + WHEEL_W
AXLE_F, AXLE_R = -14.4, -67.4        # axle Y
GROUND = -WHEEL_R

# ---- lid (red) and body (yellow)
LID_T = 1.6
LID_TOP = 6.8
LID_Z = LID_TOP - LID_T              # underside = top of the body ledges
BODY_Y0 = -80.0
LID_X, LID_Y0 = 41.0, BODY_Y0 + 3.5
BODY_X, BODY_Y1 = 42.5, 0.0
BODY_Z0 = -11.4
RIM_Z = LID_TOP - 0.6                # rim stands around the lid edge
FLOOR_Z = BODY_Z0 + FLOOR
IN_X = BODY_X - WALL
POD_X, POD_Y, POD_Z1 = 54.0, (-48.8, -33.0), 1.0   # yellow block between the wheels

# ---- lid screws (x, y): three each side and one behind the window
LID_SCREWS = [(s * x, y) for s in (1, -1) for x, y in ((35.8, -3.9), (36.4, -26.0), (36.4, -57.5))] + [(-1.6, -65.4)]
POST_R, INSERT_R, INSERT_L = 3.0, 1.5, 3.0

# ---- nose (yellow front bar, swappable: fork nose AWS 76, wedge nose AWS 74)
NOSE_X, NOSE_Y1 = 45.0, 12.2
NOSE_TOP = [(0.0, 6.2), (5.0, 5.9), (10.2, 5.3), (NOSE_Y1, 4.5)]   # sloped upper front edge (y, z)
BIG_X, BIG_Z = 21.6, 1.4            # the two silver M3 pan screws holding the nose

# ---- forks (2 mm aluminium)
FORK_X, FORK_T = 29.8, 2.0
FORK_BOLT = (15.3, -5.2)             # (y, z)
LUG_R, LUG_IN, LUG_OUT = 5.4, 26.3, 35.6
FORK = [(10.2, 4.0), (13.4, 3.7), (17.0, 1.2), (19.4, -2.6), (18.9, -11.9), (37.0, -13.0), (39.6, -6.4), (40.8, -6.6),
        (60.4, -15.4), (60.4, -16.2), (24.5, -16.2), (12.6, -14.6), (12.6, -9.5), (10.2, -5.0)]

# ---- wedge nose of AWS 74: two hollow ramps outside the scoop
RAMP_X, RAMP_TOP, RAMP_TOE, RAMP_WALL = (33.2, 57.6), (6.6, 5.8), 43.6, 1.2
RAMP_FLOOR = 1.6                     # closes the ramp underneath: one ramp takes 300 N at the tip below nylon's yield
RAMP_VENT_Y = 6.5
RAMP_LIP = 2.0                       # height of the front edge
RAMP_BACK = 3.0                      # clears the front wheels

# ---- lifting arm: both rails, legs and scoop base are one print
RAIL_IN, RAIL_T = 10.4, 5.0
RAIL_OUT = RAIL_IN + RAIL_T
PIVOT = (-77.0, 11.0)                # M3 pivot bolt (y, z)
LEVER, LEVER_DEG = 11.4, 66.0        # pivot -> rear tube; the servo horn is the same (parallelogram)
TUBE_R_YZ = (PIVOT[0] + LEVER * cos(radians(LEVER_DEG)), PIVOT[1] + LEVER * sin(radians(LEVER_DEG)))
TUBE_F_YZ = (3.0, 12.6)
TUBE_OD = 7.6
ARM_MAX = 50.0
LEG_Y = (13.4, 17.4)
SCOOP_X = 15.4
SCOOP_BACK, SCOOP_TIP = (18.6, -4.2), (50.6, GROUND + 1.05)     # top face line of the scoop plate (y, z)
SCOOP_LEN = hypot(SCOOP_TIP[0] - SCOOP_BACK[0], SCOOP_TIP[1] - SCOOP_BACK[1])
SCOOP_DEG = degrees(atan2(SCOOP_TIP[1] - SCOOP_BACK[1], SCOOP_TIP[0] - SCOOP_BACK[0]))
PLATE_T, STRIP_T, STRIP_L = 1.0, 1.6, 12.0
BASE_LEN = SCOOP_LEN - 3.6           # the arm's scoop base backs the sheet almost to its tip
BASE_GAP, BASE_SKIN = 0.4, 2.0       # floor gap, wall under the sheet
SCOOP_SCREWS = [(s * 11.4, d) for s in (1, -1) for d in (3.4, 8.8)]   # (x, distance down the slope)

# ---- servo (output along +X) and linkage
SERVO_YZ_OUT = (-41.0, -1.0)
SERVO_CX = -8.9                      # catalog centre
SERVO_CY = SERVO_YZ_OUT[0] + 5.5     # spline is half a width in from the rear end
HORN_PIN = (SERVO_YZ_OUT[0] + LEVER * cos(radians(LEVER_DEG)), SERVO_YZ_OUT[1] + LEVER * sin(radians(LEVER_DEG)))
LINK_X, HORN_X = (1.6, 4.6), (5.0, 9.4)
LINK_LEN = hypot(TUBE_R_YZ[0] - HORN_PIN[0], TUBE_R_YZ[1] - HORN_PIN[1])
WINDOW = (-2.2, 10.2, -51.0, -25.4)   # x0, x1, y0, y1

# ---- pivot lugs on the lid
LUG_X = (6.6, 9.9)
LUG_TOP_R, LUG_TOE_R = 2.95, 0.5
LUG_REAR_Y, LUG_FRONT_Y = BODY_Y0 + 1.2, -66.0

# ---- bought parts
MOTOR_CX = MotorSeat.x_at_wall(MOT, BODY_X, WALL, 2 * SNUG)
ESC_PAD = 0.55
BATTERY_AT = (22.6, -38.5, FLOOR_Z + SNUG + PACK.size[2] / 2)
ESC_AT = (-22.2, -41.5, FLOOR_Z + ESC_PAD + BOARD.size[2] / 2)
SWITCH_FLANGE = 0.6                  # the flange sits on the outside of the rear wall
SWITCH_AT = (0.0, BODY_Y0 + 2.25 - SWITCH_FLANGE, -4.0)

RIB = 1.2                            # thickness of every printed rib and rail

# ---- cradle, posts and rails (body)
REAR_ROUND, SLOT_GAP = 2.0, 0.3      # rear corner radius, room round the motor's boss in its slot
CRADLE_X = tuple((x, x + RIB) for x in (IN_X - 9.4, MOTOR_CX + MOT.back + 10.0))       # the two cross ribs
CHEEK_Z = 1.5                        # top of the cradle's cheeks
STOP_T = 1.8                         # post behind the motor, between its solder tabs
POST_H, INSERT_BORE = 6.0, 5.0
M2_CLEAR_R, M3_CLEAR_R, M2_TAP_R, M3_TAP_R = 1.15, 1.65, 0.8, 1.25
EAR_POST, EAR_END, EAR_POST_Z = 1.6, 1.55, 3.0                    # post beside the ear plate, past its end, height of its top
RAIL_H, CORNER = 4.0, 4.0            # battery rails: height, reach round each corner
ESC_RAIL_H, ESC_RAIL = 3.2, 5.0      # receiver rails: height, half length
BIG_R, BIG_BOSS, BIG_BOSS_Y = 3.0, 3.2, -7.9                      # M3 screw column in the nose, thread boss in the body
SWITCH_HZ, SWITCH_HOLE_HX = 3.4, 5.75
SWITCH_BLOCK, SWITCH_EAR = (LUG_X[1] + FIT, 6.0), 7.5

# ---- lid details
WINDOW_R = 1.0
LID_RELIEF = 0.65                    # height of the bevel under the side edges
TONGUE_Z = MOT.collar_r + SLOT_GAP      # closes the motor boss slot in the side wall: height of its underside, half width
TONGUE_HY = TONGUE_Z - FIT
FOOT_X, FOOT_HY = 5.0, 6.0          # ribs that hold the battery down: off its middle, half length

# ---- nose details
NOSE_IN = [(-3.0, BODY_Z0 + FLOOR), (-3.0, 4.7), (NOSE_Y1 - WALL, 3.6), (NOSE_Y1 - WALL, BODY_Z0 + FLOOR)]
WHEEL_GAP_X, WHEEL_GAP_Y = WHEEL_IN - 1.0, 3.2                     # nose corner cut back for the front wheel
LUG_BACK = [(5.0, FORK_BOLT[1] + 2.5), (5.0, BODY_Z0 + 3.5)]      # rear circles of the fork lug outline
LUG_BACK_R = 3.5
SLOT_Y, SLOT_BACK, SLOT_ROUND = 9.0, 1.3, 1.0          # slot with a round back end behind the square fork tail
LUG_REACH = 6.5
FORK_ROUNDS, FORK_ROUND = ((18.9, -11.9), (37.0, -13.0), (12.6, -9.5)), 0.6
RAMP_REAR_CUT, RAMP_RIB_X = 1.6, 45.2

# ---- clear tape on the ramps and the scoop (both photos)
TAPE_T, TAPE_IN = 0.1, 0.6           # thickness, bare edge round it
TAPE_SHARE = 0.7                     # upper part of the ramp, where the tape has lifted and looks pale
RAMP_SLOPE = atan2(RAMP_TOP[1] - GROUND - 2 * FIT - RAMP_LIP, RAMP_TOE - RAMP_TOP[0])
SCOOP_TAPE_HX, SCOOP_TAPE_D = 12.0, (STRIP_L + 2.0, SCOOP_LEN - 3.0)     # half width; from, to down the scoop slope

# ---- arm, link, horn
RAIL_SIDE = [(-79.5, 14.0), (-77.4, 23.6), (-75.0, 25.6), (-69.6, 25.7), (-56.0, 14.2), (3.0, 16.4), (7.6, 14.0), (17.4, 7.2),
             (17.4, -4.6), (13.4, -6.0), (13.4, 6.2), (6.4, 9.6), (3.0, 9.0), (-57.0, 7.7), (-70.0, 8.6)]
HUMP = [(*PIVOT, 3.5), (PIVOT[0] + 1.5, PIVOT[1] + 6.0, 4.4), (PIVOT[0] + 9.0, PIVOT[1] + 1.0, 4.1)]   # round rear end
LEG_FOOT_Z, CAV_Y = -4.0, 19.4
SEAT_BACK = 1.3                      # round back end of the sheet's seat
CAV_X, BOSS_DEEP = 7.0, 8.0            # hollow between the two rows of inserts
SLEEVE_R, EYE_BORE, EYE_R = 2.3, 2.5, 4.65          # the right rear spacer runs through the link eye
LINK_KNEE, LINK_KNEE_R, PIN_EYE_R = (TUBE_R_YZ[0] + 13.5, TUBE_R_YZ[1] - 5.4), 2.4, 2.9
HUB_R, HUB_X, HORN_SCREW_R = 3.6, 2.75, 1.1
PIN_R, PIN_HEAD_R, PIN_HEAD, PIN_LEN = 1.0, 2.0, 1.3, 7.8

# ---- wheel details
TOOTH_SHAPE = ((0, 0), (0.12, 1), (0.61, 1), (0.73, 0))           # (share of the pitch, share of the tooth height)
RIM, HUB_WALL_R, WEB = 1.5, 3.4, 1.8
WINDOW_AT, WINDOW_LEN, WINDOW_W = 9.0, 4.6, 4.6
BORE_R, FLAT = 1.45, 1.1

# ---- inside corners
CAV_CORNER_R = 1.3
CORNER_R = 1.6                       # upright corners of a pocket
EASE, EASE_REACH = (1.15, 0.6), 5.0  # radii tried on inside corners, distance from a screw that counts as loaded



def slope(d, n=0.0, x=0.0):
    """World point `d` down the scoop slope from its back edge and `n` above the plate's top face."""
    a = radians(SCOOP_DEG)
    return (x, SCOOP_BACK[0] + d * cos(a) - n * sin(a), SCOOP_BACK[1] + d * sin(a) + n * cos(a))
