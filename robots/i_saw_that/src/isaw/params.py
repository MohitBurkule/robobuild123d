"""Master dimensions of I SAW that!

Frame: +x = robot's right, +y = forward, +z = up, floor z = 0, y = 0 is the seam between the blue box and the black jaw.
The photo shows the robot's LEFT side (-x).

Outside sizes come from a pinhole camera solve of reference/i_saw_that_.aws76.webp (pose/camera.json), scaled by the saw:
its label reads 50 x 10 mm. Sizes marked (choice) cannot be seen in the photo.
"""

from __future__ import annotations

import math

from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# --- Bought parts, by catalogue id; swap one here and the box, its lid and the spec follow (robot/cad/chassis)
MOTOR = "n10_2200rpm_6v"
BATTERY = "lipo_2s_180"
RX = "malenki_nano"
WESC = "bbb_ant_esc"

LIMIT = 150.0                             # antweight rules: grams, and mm square
FIT = 0.45                                # room round bought parts, per side (corner blends sit in it)
SEAT = 0.2                                # and under them
RUN = 0.12                                # radial running clearance of a bore on its pin
TOUCH = 0.05                              # parts that rest on each other
EMBED = 0.1                               # added blocks start this far inside the wall they grow from
OVER = 1.0                                # cutters run past the face
FAR = 200.0                               # past every face of the robot
ROOT_R = 1.05                             # blend of inside corners

# --- Blue box --------------------------------------------------------------------------------------------------------
HALF_W = 56.5
Y_REAR = -44.7
WALL = 1.4                                # (choice)
FLOOR = 1.2                               # (choice)
Z_BELLY = 2.5
Z_FLOOR = Z_BELLY + FLOOR
Z_RIM = 27.6
LID_T = 1.5
Z_LID = Z_RIM + LID_T
IN_X, IN_REAR, IN_FRONT = HALF_W - WALL, Y_REAR + WALL, -WALL
FOOT_Z = 0.3                              # jaw and front corners reach the floor (photo)
FOOT_L, FOOT_FLAT, FOOT_W = 4.0, 1.5, 3.5

# --- Drive: one N10 per rear wheel -----------------------------------------------------------------------------------
WHEEL_R, WHEEL_X0, WHEEL_X1 = 15.7, 57.6, 65.3
MOT = Gearmotor.of(MOTOR, lying=False)    # stands on its narrow side
AXLE_Y = IN_REAR + FIT + MOT.width / 2
MOTOR_X = MotorSeat.x_at_wall(MOT, HALF_W, WALL, SEAT)
SHAFT_GAP = 0.4                           # round the shaft where it leaves the wall
MOTOR_RIB_T = 1.0                         # cheeks beside it
MOTOR_TAIL_T = 1.4                        # stop behind it, clear of its terminals
MOTOR_RIB_L = (2.4, 1.9)                  # saddles under its ends, tail and wall; boards and wires pass between them
_STOP_X = MOTOR_X + MOT.tail - FIT - MOTOR_TAIL_T         # the tail saddle starts under the stop: a gap between them would be too narrow to round
MOTOR_RIBS = ((_STOP_X, _STOP_X + MOTOR_RIB_L[0]), (IN_X - MOTOR_RIB_L[1], IN_X))
RIM_R = 12.9                              # tyre seat on the hub
LIP_R, LIP_T = 13.9, 0.9
TREAD_H, TREAD_N, TREAD_ROOT, TREAD_TIP = 0.9, 40, 0.3, 0.2                # tooth half widths, share of the pitch
RIM_T, WEB_T, HUB_BOSS_R = 1.8, 1.8, 3.6
SHAFT_END = MOTOR_X + MOT.tip + SEAT      # blind end of the D bore
LENS_R, LENS_L, LENS_W, LENS_AT = 9.4, 13.0, 4.6, (80.0, 200.0, 320.0)      # three swept windows (photo)

# --- Arm pivot, driven straight off the servo ------------------------------------------------------------------------
PIVOT_Y, PIVOT_Z = -12.9, 17.0            # (choice) behind the slot in the front wall
ARM_X0, ARM_X1 = -3.9, 4.6
HUB_R = 6.0
SERVO_FACE_X = -4.9
ARM_HUB_X0 = SERVO_FACE_X + TOUCH
SERVO_HALF_L, SERVO_HALF_T, SERVO_HALF_H = 11.5, 6.0, 11.35                 # catalog servo_cs07
SERVO_EAR, SERVO_EAR_Z0, SERVO_EAR_Z1, SERVO_EAR_HOLE = 16.0, 5.65, 8.15, 13.75
SERVO_SHAFT_OFF = 5.5                     # output shaft, off its body centre
SERVO_X, SERVO_Y = SERVO_FACE_X - SERVO_HALF_H, PIVOT_Y - SERVO_SHAFT_OFF
SERVO_POST_L = 7.0
SPLINE_SCREW_R = 1.1
SPLINE_BORE_END = -0.8
PIN_R, PIN_X0, PIN_X1 = 1.5, -0.3, 11.0   # 3 mm pin, other end of the pivot
PIN_POST_X, PIN_POST_HALF = (5.6, 10.0), 4.6
SWING = 52.0                              # degrees forward from the parked pose

# --- Saw head --------------------------------------------------------------------------------------------------------
HEAD_Y, HEAD_Z, HEAD_R = 13.4, 83.3, 8.6
HEAD_X0, HEAD_X1 = -6.0, 0.0              # motor pad; screws go in from the open side
MOTOR_BASE = 6.0                          # catalog tc1404: base face / bell face from its origin
WM_X = HEAD_X0 - MOTOR_BASE
DISC_X1 = WM_X - MOTOR_BASE - 0.03
DISC_T, DISC_R, DISC_BORE = 1.0, 25.0, 5.0        # Bosch Carbide Multi Wheel 50 x 10
DISC_X0 = DISC_X1 - DISC_T
SLOTS, SLOT_PHASE, SLOT_W, KEY_R, KEY_AT = 6, -5.5, 1.9, 1.75, 18.5
CLAMP_R, CLAMP_T, CLAMP_EDGE = 10.6, 3.3, 0.6
CLAMP_X0 = DISC_X0 - CLAMP_T
SPIGOT_R, SPIGOT_TIP_R, SPIGOT_H = DISC_BORE - 0.03, 4.5, 0.45      # shallow cone, centres the bore edge
STATOR_BC_R, BELL_BC_R, SCREW_PHASE = 4.5, 2.5, 38.0        # tc1404 drawing
MOTOR_TAIL_R = 2.2
LOCK_ANGLE = SLOT_PHASE - 120.0           # the keyhole beside the arm takes the lock pin
LOCK_Y = HEAD_Y + KEY_AT * math.cos(math.radians(LOCK_ANGLE))
LOCK_Z = HEAD_Z + KEY_AT * math.sin(math.radians(LOCK_ANGLE))
LOCK_R, LOCK_EAR_R, LOCK_EAR_X0 = 1.55, 3.6, -1.0
LOCK_KNOB_R, LOCK_KNOB_T, LOCK_OUT = 3.4, 2.5, 1.0

# --- Arm outline (y, z) in the parked pose; the visible part is traced from the photo ----------------------------------
ARM_FRONT = [(-6.6, 18.0), (-3.0, 27.6), (-1.2, 29.6), (0.8, 38.1), (3.6, 47.0), (7.4, 60.0), (10.8, 69.0), (14.2, 78.0), (19.0, 82.0)]
ARM_BACK = [(8.0, 82.0), (4.6, 70.0), (1.6, 58.0), (-1.1, 50.4), (-3.5, 43.9), (-6.2, 35.2), (-9.4, 27.0), (-17.6, 19.0)]
ARM_EDGE_R = 1.5
NECK_TOP = 74.2                           # the thick part of the arm ends here; above it only the motor pad

# --- Black jaw -------------------------------------------------------------------------------------------------------
JAW_HALF = 57.0
JAW_T = 3.4                               # side walls
JAW_FRONT_T = 2.3
JAW_FLOOR_T, JAW_FLOOR_Y, JAW_FLOOR_X = 1.4, 26.7, 47.0
POST_X, POST_Y, POST_Z, POST_CHAMFER = 49.5, 8.0, 25.4, 3.3   # also the height of the back wall
SLOT_X, SLOT_Z = (-5.0, 5.7), 14.6        # opening for the arm
# side wall outline (y, z): flat, slope, five rip teeth, toe
JAW_SIDE = [(0, FOOT_Z), (66.4, FOOT_Z), (67.4, 1.2), (64.6, 1.9), (51.3, 6.9), (50.2, 6.9), (50.2, 5.3), (46.6, 9.0), (45.6, 9.0),
            (45.6, 6.7), (41.0, 11.0), (39.9, 11.0), (39.9, 8.4), (33.9, 13.9), (32.8, 13.9), (32.8, 10.6), (25.8, 17.0), (24.7, 17.0),
            (24.7, 10.8), (9.6, 21.6), (8.0, 22.2), (0, 22.2)]
VALLEY_R = 0.55                           # between the teeth
# --- Barbed steel forks (standing strips) ----------------------------------------------------------------------------
FORK_T = 1.2
FORK_X1 = 50.0
FORK_X0 = FORK_X1 - FORK_T
FORK_BOTTOM = 0.3
FORK = [(69.6, FORK_BOTTOM), (54.0, 10.0), (54.0, 6.3), (25.6, 5.2), (17.0, 13.0), (7.4, 13.0), (7.4, 4.6), (20.0, 4.6), (24.5, FORK_BOTTOM)]
FORK_SCREW = (13.8, 8.7)
FORK_TIPS, FORK_TIP_R, FORK_CORNER_R = (0, 1), 0.4, 0.5
BLOCK_X0, BLOCK_Y, BLOCK_Z = 40.9, (6.6, 16.0), 12.9

# --- Lid -------------------------------------------------------------------------------------------------------------
LID_SCREWS = [(-51.2, -4.0), (51.2, -4.0), (-30.6, -17.0), (-7.0, Y_REAR + 3.3)]
LID_SLOT_X = (-5.6, 6.0)
WINDOW_X, WINDOW_Y = (-4.6, 8.3), (-30.5, -14.0)
TRI_ROWS = [(-5.9, -1), (-11.0, 1), (-18.6, -1), (-25.2, 1), (-32.2, -1), (-40.0, 1)]        # row y, apex direction
TRI_X = [-45.3, -37.5, -29.5, -21.7, -13.9, 17.4, 25.4, 33.4, 41.4, 49.0]
TRI_W, TRI_H, TRI_R = 5.0, 4.4, 0.4
TRI_KEEP = 4.6                            # no window this close to a screw or a pad
CLIP_X, CLIP_Y, CLIP_H, CLIP_HOLE = (-10.8, -6.9), (-9.6, -4.2), 6.4, 1.7
MOTOR_PAD_X, MOTOR_PAD_Y = (36.0, 53.0), (-36.7, -35.5)     # rib on the gearmotor, between two rows of windows

# --- Electronics -----------------------------------------------------------------------------------------------------
# all three lie with their long side along y; `*_BOX` is where each one is
BATTERY_YAW, RX_YAW, ESC_YAW = -90, 90, -90
BATTERY_PACK = Pack.of(BATTERY, BATTERY_YAW)
BATTERY_BOX = BATTERY_PACK.at(22.4, IN_FRONT - FIT - BATTERY_PACK.size[1] / 2, Z_FLOOR + SEAT)
RX_BOX = Pack.of(RX, RX_YAW).at(-43.9, -19.3, Z_FLOOR + SEAT)
ESC_BOX = Pack.of(WESC, ESC_YAW).at(41.7, -19.4, Z_FLOOR + SEAT)
SWITCH_AT = [12.3, -34.4, Z_LID + 2.0]     # stands on the lid (photo)
# ear hole pitch, ear underside and top above the switch origin, and how far each post reaches from it
SWITCH_EAR, SWITCH_UNDER, SWITCH_TOP, SWITCH_POST = 7.5, 1.75, 2.25, (5.6, 10.3)
SWITCH_HALF_W, SWITCH_HOLE_HALF = 2.9, 3.4
TIE_HALF, TIE_T, TIE_OUT = 1.6, 1.4, 0.4

# --- Screws ----------------------------------------------------------------------------------------------------------
JAW_SCREWS = [(46.0, 19.2), (35.0, 6.8)]
CORNER_X, CORNER_Y, CORNER_Z = 43.0, -7.6, 8.0        # corner columns of the box; below this height they lean back at 45 degrees
LOW_BOSS_Z, LOW_BOSS_Y = 10.0, -7.2       # short enough to leave the receiver its room
BOSS_HALF = 2.9

BLUE, SAW_BLUE, BLACK, DARK, STEEL = "#1668c4", "#2733a8", "#16201d", "#1b1c1f", "#8c9096"


def at_head(radius, deg):
    a = math.radians(deg)
    return HEAD_Y + radius * math.cos(a), HEAD_Z + radius * math.sin(a)


# --- Wires -----------------------------------------------------------------------------------------------------------
SWITCH_WIRE = {"external": True, "exposed_reason": "the last few millimetres run up through the lid to the switch pins, as on the real robot"}
LEAD_BACK_Y = LOCK_Y - LOCK_EAR_R - 1.4   # behind the arm and its lock pin
LEAD_REAR_Y = BATTERY_BOX.lo[1] - 4.75    # and round the fence behind the battery
LEAD_VIA = [[30.0, LEAD_REAR_Y, 7.0], [8.0, LEAD_REAR_Y, 9.0], [3.0, -27.0, 16.0], [2.0, -23.5, Z_LID + 2.0], [0.4, -9.6, 41.0], [0.4, LEAD_BACK_Y, 56.0], [WM_X, LEAD_BACK_Y, LOCK_Z]]
# inside runs, kept under the solid strips of the lid lattice
ROW_GAP_Y, COL_GAP_X = -28.7, -25.6       # strip between two rows / two columns of windows
SERVO_WIRE_VIA = [[-36.0, -8.45, 8.0], [COL_GAP_X, -8.45, 8.0], [COL_GAP_X, ROW_GAP_Y, 8.0], [-20.0, -31.3, 12.0]]
MOTOR_L_VIA = [[-46.0, ROW_GAP_Y, 11.0], [-33.5, ROW_GAP_Y, 11.0]]
BEHIND_WINDOW_Y = WINDOW_Y[0] - 2.0
MOTOR_R_VIA = [[-9.0, BEHIND_WINDOW_Y, 9.7], [11.0, BEHIND_WINDOW_Y - 0.5, 14.0]]
UNDER_ARM_Z, OVER_BATTERY_Z = 5.4, 15.4   # the signal lead dives under the arm hub, then climbs over the pack
ESC_SIGNAL_VIA = [[-20.0, -8.2, UNDER_ARM_Z], [-8.0, -8.2, UNDER_ARM_Z], [3.0, -5.5, UNDER_ARM_Z], [11.7, -5.5, 6.0], [12.0, -2.6, OVER_BATTERY_Z], [33.0, -2.6, OVER_BATTERY_Z]]
