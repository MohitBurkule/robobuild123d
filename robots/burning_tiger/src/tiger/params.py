"""Burning Tiger master dimensions (mm). Frame: +X robot right, +Y forward, +Z up; wheel axles at Z = 0, front edge of
the red lid at Y = 0.

Sizes come from `fit/solve.py` (both photo cameras solved together, scale set by the M2 / M3 pan heads). SCALE maps those
photo millimetres to the model: 0.95 puts the whole robot inside the 150 mm square, which the screw-head scale
(+-8 %) cannot tell apart from 1.00.
"""
from math import atan2, cos, degrees, hypot, radians, sin

SCALE = 0.95
FIT, RUN = 0.2, 0.8                 # static clearance, running clearance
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
LID_X, LID_Y0 = 41.0, -76.5
BODY_X, BODY_Y0, BODY_Y1 = 42.5, -80.0, 0.0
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
NOSE_TOP = [(0.0, 6.2), (5.0, 5.8), (9.5, 4.6), (NOSE_Y1, 2.6)]   # sloped upper front edge (y, z)
BIG_X, BIG_Z = 21.6, 1.9            # the two silver M3 pan screws holding the nose

# ---- forks (2 mm aluminium)
FORK_X, FORK_T = 29.8, 2.0
FORK_BOLT = (14.6, -5.2)             # (y, z)
LUG_R, LUG_IN, LUG_OUT = 5.4, 24.6, 35.6
FORK = [(10.2, 4.0), (13.4, 3.7), (17.0, 1.2), (19.4, -2.6), (18.9, -11.9), (37.0, -13.0), (39.6, -6.4), (40.8, -6.6),
        (60.4, -15.4), (60.4, -16.2), (24.5, -16.2), (12.6, -14.6), (12.6, -9.5), (10.2, -5.0)]

# ---- wedge nose of AWS 74: two hollow ramps outside the scoop
RAMP_X, RAMP_TOP, RAMP_TOE, RAMP_WALL = (33.2, 57.6), (6.6, 5.8), 43.6, 1.3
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

# ---- bought parts
MOTOR = "bbb_n10_1000rpm"
MOTOR_FACE = 11.25                   # catalog x of the gearbox face
MOTOR_CX = IN_X - 0.1 - MOTOR_FACE
MOTOR_LEN_IN = 12.75                 # behind the catalog origin
BATTERY_AT = (22.6, -38.5, FLOOR_Z + 5.1)
ESC_AT = (-22.2, -41.5, FLOOR_Z + 1.4)
SWITCH_AT = (0.0, BODY_Y0 + 2.25, -4.0)


def slope(d, n=0.0, x=0.0):
    """World point `d` down the scoop slope from its back edge and `n` above the plate's top face."""
    a = radians(SCOOP_DEG)
    return (x, SCOOP_BACK[0] + d * cos(a) - n * sin(a), SCOOP_BACK[1] + d * sin(a) + n * cos(a))
