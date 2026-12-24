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
WHEEL_R, RIBS, RIB_H, RIB_LEAN = 10.9, 26, 0.8, 0.6
MODULE, HUB_Z, IDLER_Z = 1.0, 14, 16
TOOTH_TOP = 0.75                      # addendum cut to this many modules, so that the tooth tips print
CENTRE = MODULE * (HUB_Z + IDLER_Z) / 2
FRONT_Y, AXLE_Z = 5.0, WHEEL_R
IDLER_Y, REAR_Y = FRONT_Y - CENTRE, FRONT_Y - 2 * CENTRE
WALL_X, WALL_T = 31.0, 3.0            # outer face and thickness of the inner side wall
WALL_IN = WALL_X - WALL_T
GEAR_X0, GEAR_W = WALL_X + 0.6, 3.4
GEAR_X1 = GEAR_X0 + GEAR_W
TYRE_X0, TYRE_X1 = GEAR_X1 + 0.5, 43.0
HUB_R, HUB_RIM, HUB_WEB, BOSS_R = 8.6, 1.3, 1.8, 3.4
AXLE_D, AXLE_ID, RUN = 4.0, 2.2, 0.1
SHAFT_R, SHAFT_FLAT, SHAFT_L = 1.5, 1.0, 9.0      # 3 mm D shaft, flat 1.0 above centre
MOTOR_FACE, MOTOR_W, MOTOR_H, MOTOR_L = 11.25, 12.0, 10.0, 22.5
MOTOR_X = WALL_IN - MOTOR_FACE
MOTOR_BOSS_R = 2.3
MOTOR_IN, MOTOR_UP = 7.6, 10.4         # way out: towards the middle as far as the other motor lets it, then up past it
GROOVE = MOTOR_FACE + MOTOR_X + SHAFT_L - MOTOR_IN + 0.3      # x to which the wall is grooved for the shaft tip on that way
MOTOR_GAP = 0.35                      # sideways gap in the cradle

# ---- side rails (1 mm titanium)
RAIL_X, RAIL_T = 45.0, 1.0
HUB_END = RAIL_X - 0.4                # inner parts of the axle stack stop here
RAIL_POD_SCREWS = [(20.7, 10.8), (37.5, 5.7)]

# ---- flipper: u runs down the slope from the rear edge, v is up from the top face
SLOPE = 36.0
TOP_Y, TOP_Z = -3.3, 44.0
C, S = cos(radians(SLOPE)), sin(radians(SLOPE))


def slope(u, v=0.0):
    """(y, z) of a point of the flipper frame."""
    return TOP_Y + u * C + v * S, TOP_Z - u * S + v * C


def slope_at_z(z, v=0.0):
    """(y, z) where the plane at height v of the flipper frame crosses the level z."""
    return slope((TOP_Z + v * C - z) / S, v)


FRONT_W = 44.0                        # half width of the sheets in front, 1 mm inside the rails
PLATE_T, PAD_T = 1.8, 1.8             # black plate, and the two pads under it that sit on the arms
PLATE = [(25.2, 0.0), (FRONT_W, 52.0), (41.5, 52.0), (20.6, 41.6)]     # (half width, u): rear corner, blunt front corner, top of the titanium
PAD_U0, PAD_U1 = 11.0, 36.0
TIP_T, TIP_LAP, TIP_U1, TIP_SIDE = 0.8, 4.0, 59.0, 2.0
SKIRT_T, SKIRT_U0, SKIRT_BEND_Z, SKIRT_Y1, SKIRT_LIFT = 1.0, 38.0, 3.0, 64.0, 0.25
SKIRT_R = 1.5
ARM_TOP = -PLATE_T - PAD_T            # = under the skirt sheet as well
ARM_X0, ARM_X1, ARM_T = 13.2, 18.0, 3.4
ARM_U0, ARM_U1 = 3.0, 47.6
HINGE_Y, HINGE_Z, PIN_D, EYE_R = -7.1, 39.0, 3.0, 2.75
PIN_PRESS = 0.02
FLIP_DEG = 65.0
SCREW_X = 15.6
SCREWS_PLATE = (15.3, 32.6)           # u of the socket screws in the black plate
SCREW_TIP = 44.6

# ---- pneumatics
TANK_R, TANK_L, TANK_Y, TANK_Z = 13.0, 55.5, -17.0, 19.0
TANK_GAP, TANK_HOLE, RING_R = 0.15, 8.0, 13.4
SADDLE = (20.5, 23.5, 10.3, 9.5)       # x range, half length, top
FILL_Y, FILL_Z, FILL_R, FILL_X0 = -0.8, 27.9, 3.5, 24.0
FILL_LOBE, FILL_GAP = 6.0, 0.1
RAM_DEG = 19.0
ROD_Y, ROD_Z = 25.6, 15.5             # tip of the retracted rod
RAM_TIP, RAM_PIN, RAM_R = 15.0, 12.0, 5.5
RC, RS = cos(radians(RAM_DEG)), sin(radians(RAM_DEG))


def ram(d, off=0.0):
    """(y, z) at distance d along the ram axis from its centre, `off` above it."""
    return ROD_Y + (d - RAM_TIP) * RC + off * RS, ROD_Z - (d - RAM_TIP) * RS + off * RC


PIN_Y, PIN_Z = ram(-RAM_PIN)
PUSH_U0, PUSH_T = 41.4, 3.0          # cross bar the rod pushes on
EAR_X0, EAR_HEAD, EAR_NUT = 1.55, 4.4, 5.1
EAR_REAR, EAR_FRONT, EAR_H = -14.6, -9.3, 3.2            # along the ram axis, half height
SLAB_Y1, SLAB_Z0, SLAB_T = -3.4, 32.4, 1.7               # shelf the ears hang from
TONGUE = 1.8                          # shelf under the ears reaches this far round them
VALVE = (25.0, 11.0, 7.0)
VALVE_X, VALVE_Y = 14.2, 23.8

# ---- tub
BELLY, FLOOR_T = 2.4, 1.4
FLOOR = BELLY + FLOOR_T
TUB_Y0, WALL = -35.0, 1.8
BACK_Z = 13.0
POD_Y0, POD_X, POD_WALL = 17.5, RAIL_X, 3.4
UNDER = ARM_TOP - 0.8                 # v of the tub's top edge below the flipper sheets
BLUNT = WALL                          # flat left on edges that the slope would cut to a knife
POD_Y1 = slope_at_z(FLOOR + 1.8, UNDER)[0]
CREST_X, CREST_Z = 36.6, 26.5         # pod wall beside the flipper plate, higher as in the photo
NOSE_Y = slope_at_z(BELLY + 1.2, UNDER)[0]
CRADLE_X0, CRADLE_X1, CRADLE_T = 14.0, WALL_IN - 2.8, 1.6
SEAT_W, SEAT_GAP = 7.0, 0.1
FOOT_Z = AXLE_Z + MOTOR_H / 2 + 0.4
POST_X0, POST_X1, POST_Y1 = 19.8, CRADLE_X1, 17.6
POST_X, POST_Y = 22.5, 14.6
POST_BORE = 6.0
WINDOW = (4.0, 17.5, -26.5, -14.5)
RAIL_GAP = 0.7                        # rails end this far below the skirt
RAIL = [(-31.0, 6.3), (-31.0, 14.2), (17.6, 18.8), (31.0, 16.3), slope(50.5, ARM_TOP - RAIL_GAP), slope_at_z(2.2, ARM_TOP - RAIL_GAP), (48.0, 0.9)]

# ---- deck: battery bay, hinge cheeks and legs that clamp the motors
CHEEK_X0, CHEEK_X1 = 18.4, 20.6
TAB_GAP = 0.05
DECK_Z, DECK_Y0, DECK_Z0 = 42.5, TUB_Y0 + WALL + TAB_GAP, 32.4
BACK_T = 1.6
REAR_SCREW_X, REAR_SCREW_Z = 11.0, 9.0
TAB_W, TAB_Z0, TAB_T = 6.4, 4.3, INSERT_L
BAT = (28.0, 18.0, 10.0)
BAT_GAP = 0.5
BAT_PAD = 0.42                        # foam tape under the pack, lifts it over the rounded shelf corner
BAT_Y, BAT_Z = -22.05, TANK_Z + TANK_R + 0.4
FRONT_WALL_Y0, FRONT_WALL_Y1 = BAT_Y + BAT[1] / 2 + BAT_GAP, -11.3
WIRE_GATE = (6.0, 37.0)
LEDGE = (8.0, 5.4, 2.0)               # inner x, depth, thickness of the shelves under the battery's rear edge
SHELF_Y1 = DECK_Y0 + BACK_T + LEDGE[1]
CORNER_Y1 = SHELF_Y1 - 2.5            # end of the battery's corner stops
FOOT_T, FOOT_X1, FOOT_Y1 = 2.0, WALL_IN - 1.0, POD_Y0 - 0.4        # the foot stops short of the wall behind the ESC
STOP_X, STOP_T, STOP_Y0, STOP_Y1 = MOTOR_X - MOTOR_FACE - 0.45, 1.6, 2.2, 5.2     # finger behind each motor can
STOP_Z0 = AXLE_Z + 0.8
DRIVER_R = 2.2
HOOD = (27.5, -12.7, -2.0, 34.4, 36.0)          # roof over the fill hose beside each cheek: outer x, y range, z range
CHEEK = [(DECK_Y0, DECK_Z), (HINGE_Y + 1.9, DECK_Z), slope(1.0, ARM_TOP + 0.8), slope(9.0, ARM_TOP + 0.8), (10.0, 26.0), (11.3, FOOT_Z), (-2.4, FOOT_Z),
         (-3.2, 19.0), (-4.0, 25.0), (-8.0, 31.0), (-12.0, DECK_Z0), (-22.5, DECK_Z0), (SHELF_Y1 + FIL + GAP, BAT_Z - LEDGE[2]), (DECK_Y0, BAT_Z - LEDGE[2])]

# ---- rear flap
FLAP_T = 1.5
FLAP_TOP, FLAP_BOT = (-35.0, 39.0), (-44.3, 14.5)
FLAP = [(22.0, 39.0), (28.0, 36.8), (33.0, 14.5)]     # half width at height z
FLAP_SCREW_X, FLAP_SCREWS = 13.0, (31.3, 23.0)
BACK_GAP = 0.4                        # deck wall ends above the tub's back wall
GUSSET_W, GUSSET_Z = 6.4, (35.2, 19.6, 15.0)          # width; top, bottom at the flap, bottom at the wall

# ---- electronics
ESC = (32.0, 19.0, 2.5)
ESC_X, ESC_Y = -20.6, 29.8
SWITCH = (11.8, 3.8, 4.0)
SWITCH_X, SWITCH_Y = 35.6, 27.0         # lies along y in the right pod
BED = 0.35                            # silicone under a bonded part
SW_SLOT = (2.8, 8.0)
FENCE_T, FENCE_H, FENCE_GAP, FENCE_SHARE = 1.2, 2.2, 0.35, 0.45
