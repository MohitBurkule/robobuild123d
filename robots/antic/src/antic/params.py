"""AntiC dimensions, mm. World frame: +x robot right, +y forward, +z up, floor at z = 0.

Shape numbers come from a camera solve on the reference photos (reference/MEASURED.md); the scale is set so that the body
fits the old 101.6 mm cube. Everything not visible in a photo is our own layout.
"""
from math import cos, radians, sin

# ---- materials of joints
M2, M2_CLEAR = 2.0, 2.3
INSERT_L, INSERT_BORE = 3.0, 3.0
BTN_D, BTN_H = 3.8, 1.3
CSK_D, CSK_H = 4.4, 1.2
FIT, GAP = 0.2, 0.5         # slip fit per side, running gap
FUSE = 0.05
FIL = 1.1                   # inside corner radius of the prints

# ---- drive train (each side: front hub on the motor, idler gear, rear hub on a fixed axle)
WHEEL_R, RIBS, RIB_H = 10.9, 26, 0.8
MODULE, HUB_Z, IDLER_Z = 0.8, 18, 20
CENTRE = MODULE * (HUB_Z + IDLER_Z) / 2
FRONT_Y, AXLE_Z = 5.0, WHEEL_R
IDLER_Y, REAR_Y = FRONT_Y - CENTRE, FRONT_Y - 2 * CENTRE
WALL_X, WALL_T = 31.0, 3.0            # outer face and thickness of the inner side wall
GEAR_X0, GEAR_W = WALL_X + 0.6, 3.4
GEAR_X1 = GEAR_X0 + GEAR_W
TYRE_X1 = 43.0
HUB_R, HUB_RIM, HUB_WEB = 8.6, 1.3, 1.8
AXLE_D, AXLE_ID = 4.0, 2.2
SHAFT_R, SHAFT_FLAT = 1.5, 1.0        # 3 mm D shaft, flat 1.0 above centre
MOTOR_FACE, MOTOR_W, MOTOR_H, MOTOR_L = 11.25, 12.0, 10.0, 22.5
MOTOR_X = WALL_X - WALL_T - MOTOR_FACE
MOTOR_BOSS_R = 2.0

# ---- side rails (1 mm titanium)
RAIL_X, RAIL_T = 45.0, 1.0
RAIL = [(-31.0, 6.3), (-31.0, 14.2), (17.6, 18.8), (33.6, 15.9), (50.3, 2.2), (50.3, 0.9)]
RAIL_POD_SCREWS = [(20.7, 10.8), (40.0, 5.5)]

# ---- flipper: u runs down the slope from the rear edge, v is up from the top face
SLOPE = 36.0
TOP_Y, TOP_Z = -3.3, 44.0
C, S = cos(radians(SLOPE)), sin(radians(SLOPE))


def slope(u, v=0.0):
    """(y, z) of a point of the flipper frame."""
    return TOP_Y + u * C + v * S, TOP_Z - u * S + v * C


PLATE_T = 1.8
PLATE = [(25.2, 0.0), (45.0, 52.0), (20.6, 41.6)]     # (half width, u): rear corner, front corner, top of the titanium
TIP_T, TIP_LAP, TIP_U1, TIP_W = 0.8, 4.0, 59.0, 45.3
SKIRT_T, SKIRT_U0, SKIRT_BEND_Z, SKIRT_Y1, SKIRT_LIFT = 1.0, 43.0, 3.0, 64.0, 0.25
SKIRT_W, SKIRT_R = 46.0, 1.5
HINGE_Y, HINGE_Z, PIN_D = -8.6, 39.0, 3.0
FLIP_DEG = 65.0
ARM_X0, ARM_X1, ARM_T = 13.2, 18.0, 4.7
ARM_U1 = 49.0
SCREW_X = 15.6
SCREWS_PLATE = (15.3, 34.6)           # u of the socket screws in the black plate
SCREW_TIP = 45.6
EYE_R = 3.2

# ---- pneumatics
TANK_R, TANK_L, TANK_Y, TANK_Z = 13.0, 50.0, -17.0, 19.0
TANK_HOLE = 8.0
FILL_Y, FILL_Z, FILL_R, FILL_X0, FILL_HEX = -0.3, 27.0, 3.5, 24.0, 11.0
FILL_LOBE = 6.0
RAM_DEG = 24.0
ROD_Y, ROD_Z = 27.5, 14.0             # tip of the retracted rod
RAM_TIP, RAM_PIN, RAM_R = 15.0, 10.5, 5.5
RC, RS = cos(radians(RAM_DEG)), sin(radians(RAM_DEG))


def ram(d, off=0.0):
    """(y, z) at distance d along the ram axis from its centre, `off` above it."""
    return ROD_Y + (d - RAM_TIP) * RC + off * RS, ROD_Z - (d - RAM_TIP) * RS + off * RC


EAR_X0, EAR_HEAD, EAR_NUT = 1.7, 4.4, 5.1
VALVE = (28.0, 12.0, 7.0)
VALVE_X, VALVE_Y = 22.2, 24.6

# ---- tub
BELLY, FLOOR_T = 2.4, 1.4
FLOOR = BELLY + FLOOR_T
TUB_Y0, WALL = -35.0, 1.8
POD_Y0, POD_X, NOSE_Y = 17.5, RAIL_X, 46.6
POD_WALL = 3.4
UNDER = -4.4                          # v of the tub's top edge below the flipper sheets
RIB_Y = 11.2
POST_X0, POST_X1, POST_Y1, POST_Z = 21.4, 27.4, 18.6, 16.0
POST_X, POST_Y = (POST_X0 + POST_X1) / 2, 15.4
REAR_SCREW_X, REAR_SCREW_Z = 11.0, 9.0

# ---- deck: battery bay, hinge cheeks and legs that clamp the motors
CHEEK_X0, CHEEK_X1 = 18.4, 20.6
DECK_Z, DECK_Y0 = 42.5, TUB_Y0 + WALL + FIT
BAT = (28.0, 18.0, 10.0)
BAT_Y, BAT_Z = -21.7, TANK_Z + TANK_R + 0.4
FOOT_T = 2.0
FOOT_Z = MOTOR_H / 2 + AXLE_Z + 0.1

# ---- rear flap
FLAP_T = 1.5
FLAP_TOP, FLAP_BOT = (-34.6, 39.0), (-43.9, 14.5)
FLAP = [(22.0, 39.0), (28.0, 36.8), (33.0, 14.5)]     # half width at height z
FLAP_SCREW_X, FLAP_SCREWS = 13.0, (34.5, 25.0)

# ---- electronics
ESC = (32.0, 21.5, 2.5)
ESC_X, ESC_Y = -20.6, 30.4
SWITCH = (11.8, 3.8, 4.0)
SWITCH_X, SWITCH_Y = 16.0, 34.4
FENCE_T, FENCE_H = 1.2, 2.2
