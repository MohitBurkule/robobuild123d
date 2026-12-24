"""Smart Ant 5 master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, floor at Z = 0, wheel axle at Y = 0.

The outside comes from `fit/solve.py`: two photo cameras (AWS 61 and AWS 63) solved together with the shape, about 1 to 3 px
error. The scale makes the wheelbox 100 mm long and wide, just inside the 4 inch cube the robot was built for.

Slope frame (door, tray, servo, battery): origin at the door's rear edge, `t` down the slope, `n` square to it, 0 = door top.
"""
from math import acos, atan2, cos, degrees, hypot, radians, sin

FIT, SNUG, PLAY = 0.3, 0.1, 0.15                   # gap between parts that move or lift off / that sit together
THRU = 200.0
WALL, ROOF, RIB = 1.7, 1.7, 1.5
EASE, EASE_REACH = 1.17, 3.0            # inside corner radius, and how near to a load it is wanted
SCREW = {"clear": 1.15, "csk_r": 2.0, "csk_h": 1.2}
INSERT_R, INSERT_L, INSERT_BORE, POST_R = 1.5, 3.0, 4.4, 2.9
PIN_FIT = -0.03
PIN_R = 1.0                            # 2 mm hinge pin and M2 link screws

# ---- outside, solved from the photos
AXLE_Z = WHEEL_R = 14.08
FRONT = (48.6, 87.1, 6.6)              # door's front corner (|x|, y, z)
KINK = (41.8, 38.9)                    # door's side edge bends here (|x|, y)
REAR = (26.6, 1.0, 37.9)               # door's rear corner
SHOULDER = (40.3, -11.7, 28.9)         # body's top rear corner
SOLE = (50.35, 1.7)                    # side wall's lower edge (|x|, z)
HINGE = (-5.7, 42.8)                   # (y, z)
BARREL_R = 3.36
BODY_KNUCKLES = ((17.6, 26.6), (-4.4, 4.4), (-26.6, -17.6))
DOOR_KNUCKLES = ((4.8, 17.2), (-17.2, -4.8))
PIN_HALF = 27.4                        # its end shows beside the hinge

TILT = degrees(atan2(REAR[2] - FRONT[2], FRONT[1] - REAR[1]))
_C, _S = cos(radians(TILT)), sin(radians(TILT))


def slope(t, n=0.0, x=0.0):
    """World point at `t` down the slope and `n` above the door's top face."""
    return (x, REAR[1] + t * _C + n * _S, REAR[2] - t * _S + n * _C)


def unslope(y, z):
    """(t, n) of a world point."""
    dy, dz = y - REAR[1], z - REAR[2]
    return dy * _C - dz * _S, dy * _S + dz * _C


# ---- door: a grille with fins, hinged at the rear
DOOR_T = 2.5
DOOR_GAP, DOOR_PROUD = 0.3, 1.5         # the shoulders beside the door stop this much below its top, no feather edge
KINK_T = (KINK[1] - REAR[1]) / _C
FRONT_T = (FRONT[1] - REAR[1]) / _C
FIN_X, FIN_W = 13.2, 1.8               # five fins, all parallel to the sides
FIN_TOP = ((0.6, 1.0), (12.0, 3.2), (24.0, 4.0), (38.0, 3.2), (68.0, 1.2), (89.0, 0.6))     # (t, height)
CROSS_Y, CROSS_X, CROSS_W, CROSS_H = (37.6, 67.0), (36.5, 42.0), 2.4, 1.0
WINDOW_Y = ((7.0, 35.6), (39.6, 65.0), (69.0, 82.2))                                       # rows, rear to front
WINDOW_EDGE = ((18.8, 7.0), (25.4, 18.5), (30.6, 37.0), (37.2, 64.0), (39.6, 82.2))         # side limit (|x|, y)
WINDOW_R, WINDOW_MIN = (2.0, 1.0, 0.5), 18.0
SLOTS = ((-3.3, -1.0), (-7.4, -5.7), (-12.2, -9.1))                                         # narrow slots over the link (x)
SLOT_Y = (7.4, 33.8)
ARM_FEET = ((1.2, -1.25, 1.2), (5.0, -1.25, 1.2))      # (t, n, r) where a hinge barrel runs into the plate
LUG_FOOT, LUG_FOOT_R = 3.5, 0.5
KNUCKLE_FOOT = (2.9, 0.6)              # half width and corner radius where a body knuckle meets the deck
ARM_NOTCH = 1.2                        # the door's knuckles clear the deck from here, ahead of the hinge line
DOOR_MAX = 70.0

# ---- lip: aluminium strip over a polycarbonate sheet that runs on to the floor
LIP_X = 50.55
LIP_REAR, LIP_FRONT, SHEET_TIP = (88.3, 8.1), (104.4, 4.0), 116.2     # (y, z) of the strip's top face, y of the clear sheet's edge
STRIP_T, SHEET_T, SHEET_GROUND, BEND_R = 1.5, 2.0, 0.4, 3.0
LIP_TILT = degrees(atan2(LIP_REAR[1] - LIP_FRONT[1], LIP_FRONT[0] - LIP_REAR[0]))
TONGUE = (85.4, 97.0, 0.4)             # y0, y1, underside z
LIP_SCREW_X, LIP_SCREW_S = (14.0, 40.0), 4.7                          # |x|, distance down the strip

# ---- body
DECK_Z, REAR_WALL = 38.3, 2.0
RECESS_R, RECESS_X = 15.7, 41.6        # wheel cut-out
RECESS_FOOT = 3.6                      # below this it is cut square, so the side wall does not run out to a point
SILL = (82.6, 84.6)
SHELF_Z = AXLE_Z + 5.0 + SNUG
SHELF_T, TRAY_T = 1.6, 1.5
STEP = (6.0 + SNUG, 7.7)               # rib in front of the motors, it carries the tray

# ---- servo: on its side, parallel to the door, output to the left
SERVO, SERVO_L, SERVO_H, SERVO_T = "servo_kst_ds215mg", 23.0, 27.5, 12.0
SERVO_FACE = 2.7
SERVO_CX = SERVO_FACE + SERVO_H / 2
SERVO_TOP = -5.2
TRAY_N = SERVO_TOP - SERVO_T - SNUG
SERVO_CT = 25.15                       # rear end just clears the rib at STEP
SERVO_OUT_T = SERVO_CT - 5.75
SERVO_N = SERVO_TOP - SERVO_T / 2
EAR_X = (SERVO_CX - 8.2, SERVO_CX - 6.2)
EAR_HALF = 16.0
EAR_POST_X = (EAR_X[0] - 2.8, EAR_X[1] + 2.8)
TOE = 1.5                              # the posts stand back this much at their feet, room for the rounded corner
SERVO_SCREW = EAR_HALF + TOE + INSERT_R + 1
STRAP_T, STRAP_W, STRAP_R = 1.5, 5.8, 1.0

# ---- linkage
PIN = slope(15.9, -5.64)[1:]           # link pin in the door (y, z)
SERVO_YZ = slope(SERVO_OUT_T, SERVO_N)[1:]
HORN_R, LINK_LEN = 15.0, 21.0
HORN_X, LINK_X = (-0.6, SERVO_FACE - 0.3), (-3.7, -1.5)
HUB_R, EYE_R = 3.6, 2.7
LUG_R, LUG_RIGHT, LUG_LEFT = 2.8, (-1.3, 0.6), (-9.0, -3.9)
LINK_SCREW, HORN_SCREW = 10.0, 6.0     # M2x10 through the door's lugs, M2x6 into the horn
HEAD_R, HEAD_H = 2.0, 1.3              # 4 mm pan head
THREAD_R, SPLINE_R = 0.8, 2.45         # bores the screws and the servo spline cut into


def crank(deg):
    """(horn angle, door pin, horn pin) with the door open by `deg`."""
    a = radians(deg)
    y, z = PIN[0] - HINGE[0], PIN[1] - HINGE[1]
    pin = (HINGE[0] + y * cos(a) - z * sin(a), HINGE[1] + y * sin(a) + z * cos(a))
    dy, dz = pin[0] - SERVO_YZ[0], pin[1] - SERVO_YZ[1]
    d = hypot(dy, dz)
    t = atan2(dz, dy) - acos((HORN_R ** 2 + d ** 2 - LINK_LEN ** 2) / (2 * HORN_R * d))
    return degrees(t), pin, (SERVO_YZ[0] + HORN_R * cos(t), SERVO_YZ[1] + HORN_R * sin(t))


HORN_REST, _, HORN_PIN = crank(0)
HORN_TRAVEL = crank(DOOR_MAX)[0] - HORN_REST
EAR_SLACK = 0.12
LINK_SLOT = ((-5.9, SERVO_FACE - 0.1), (22.5, 37.0))                  # opening in the tray: x, t

# ---- battery, beside the link and parallel to the door
BATTERY, BATTERY_L, BATTERY_W, BATTERY_T = "lipo_2s_180", 28.0, 18.0, 10.0
BATTERY_CX, BATTERY_N = -22.5, TRAY_N + SNUG + BATTERY_T / 2
BATTERY_CT = 27.8
BATTERY_TOP = BATTERY_N + BATTERY_T / 2 + 0.05
BATTERY_SCREW = BATTERY_L / 2 + 0.3 + POST_R
RAILS = ((5.0, (31.0, 37.0)), (9.3, (16.0, 37.0)))     # right and left of the pack: height on the tray, from and to; the left one hides its lead
TRAY_END = SERVO_CT + SERVO_SCREW + POST_R + 2 * EASE
LEAD_GUARDS = (((10.0, 32.5), (40.5, 42.0), -7.0), ((-41.0, -32.0), (31.0, 32.5), -8.0))      # walls that hide the leads from the front: x, t, top
TRAY_Z = 3.5                           # nothing of the tray hangs lower than this

# ---- drive
MOTOR, MOTOR_FACE, MOTOR_BACK = "bbb_hpn20_1000rpm", 12.25, 12.25
WALL_X = RECESS_X - WALL               # inner face of the wall the motor pushes against
MOTOR_CX = WALL_X - SNUG - MOTOR_FACE
MOTOR_IN = MOTOR_CX - MOTOR_BACK
MOTOR_RIB_Z = 9.0
SHAFT_SLOT_R = 2.4
MOTOR_W, MOTOR_H = 12.0, 10.0
WHEEL_X = (42.9, 50.4)
SHAFT_R, SHAFT_FLAT, SHAFT_END = 1.5, 1.0, MOTOR_CX + 21.25
PRESS = 0.03
HUB_WALL_R, HUB_OUT_R, HUB_RIM, HUB_INSET, SPOKES, SPOKE_W, SPOKE_TURN = 3.4, 11.4, 1.4, 1.5, 5, 1.6, 18.0
TREADS, TREAD_DEPTH = 24, 0.8

# ---- base: printed panel under a brass plate that is the ballast up front
BASE_Z, BASE_T, PAD_T, BRASS_T = SOLE[1], 1.2, 2.4, 0.5      # PAD_T where screws pass and under the brass
BASE_TOP, PAD_TOP = BASE_Z + BASE_T, BASE_Z + PAD_T
PAD_X = 14.0
BASE_Y = (SHOULDER[1] + REAR_WALL + FIT + EASE, SILL[0] - FIT)      # clear of the rounding along the rear wall
BRASS_Y = (48.0, SILL[0] - FIT)
BASE_WINDOW = (39.0, (50.0, 77.0))      # the brass is the floor here
REAR_POST = (9.0, -5.7)
FRONT_POSTS = ((43.6, 52.0), (43.8, 71.0))
FRONT_POST_TOP = 20.0                  # they end at the door
ESC, ESC_AT, ESC_HALF = "bbb_malenki_nano", (21.0, 18.8, BASE_TOP + 0.6 + 1.25), (16.0, 9.5)
ESC_RAIL_H, ESC_PLAY = 2.8, 0.2
ESC_CORNER, ESC_BEARER = (11.0, 5.5), 9.0         # rails keep clear of the corners with the solder pads; two bearers under the board
BEARER, BEARER_X = 4.5, (4.0, 7.5)               # half length of the ribs that press on a motor, inset from its ends
WINDOW_ROUND = 3.0
SWITCH, SWITCH_SEAT, SWITCH_XY, SWITCH_EAR = "switch_bbb_ant_rvrn2", 5.2, (-25.0, 11.6), 7.5
SWITCH_LEVER, LEVER_R = (0.25, 3.8, 1.8), 1.1                        # window: offset, half length with 3 mm throw, half width
SWITCH_PAD = (10.4, 2.95)
TRAY_HOLES = (((-37.8, -33.6), (21.0, 30.0)), ((23.5, 31.5), (37.4, 40.2)))      # battery and servo leads pass the tray here (x, t)
ESC_T = 2.5
ESC_TOP = ESC_AT[2] + ESC_T / 2
ESC_STOPS, ESC_STOP_Y = (12.5, 30.5), (12.0, 25.0)                    # ribs under the tray that keep the board down

VIA = {"w_bat": (slope(26.0, -13.0, -35.6), slope(25.5, TRAY_N - 3.4, -35.6)),
       "w_ml": ((8.2, 24.8, 7.4), (8.2, 11.0, 8.0)),                     # pinned points of the leads
       "w_servo": (slope(38.7, -11.2, 26.8), slope(38.7, TRAY_N - 3.4, 26.8))}

# ---- lettering on both sides, cut film
TEXT, TEXT_H, TEXT_T, TEXT_Y, TEXT_UP = "SmartAnt 5 V2.1", 6.6, 0.1, 43.0, 0.6                # ends short of the door gap
NUMBER, NUMBER_H, NUMBER_Y, NUMBER_UP = "5", 7.0, 31.0, 11.0
TEXT_CUT_R, TEXT_CRUMB = (0.12, 0.14, 0.16, 0.19, 0.11), 0.05        # inside corner radii a cutter leaves, shortest edge to leave
