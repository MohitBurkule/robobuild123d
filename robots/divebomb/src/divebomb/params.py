"""Master dimensions of DiveBomb.

Frame: +x = robot's right, +y = forward, +z = up, floor z = 0, y = 0 is the middle of the top plate.

Outside sizes come from a perspective camera solve of reference/divebomb.aws67.webp, scaled by the weapon motor (its can
is printed "1404 3700KV", an 18.2 mm bell). Sizes marked (choice) cannot be seen in the photo.
"""

from __future__ import annotations

import math

# --- Chassis tub -----------------------------------------------------------------------------------------------------
HALF_W = 43.5            # plate / tub half width
Y_REAR, Y_FRONT = -29.6, 28.9
WALL = 1.6               # (choice) 4 perimeters
FLOOR = 1.4              # (choice)
Z_BELLY = 1.2            # ground clearance (choice)
Z_FLOOR = Z_BELLY + FLOOR
IN_X = HALF_W - WALL
IN_REAR, IN_FRONT = Y_REAR + WALL, Y_FRONT - WALL

# --- Drive: one N10 per side, an idler gear carries it to the other wheel --------------------------------------------
# The photo shows a bare shaft in the open left front wheel and a closed left rear wheel. The left motor therefore sits in
# front (which frees the rear for the battery) and the right one at the rear, under the switch.
WHEEL_R = 12.5
WHEEL_W = 6.7
WHEEL_X1 = 56.8          # outer face
WHEEL_X0 = WHEEL_X1 - WHEEL_W
GEAR_M = 1.0
DRIVE_Z = 18             # teeth: wheel gears and idler are equal, so wheelbase = 2 x pitch diameter = 36 (photo: 35.8)
REAR_Y = -22.0
IDLER_Y = REAR_Y + GEAR_M * DRIVE_Z
FRONT_Y = IDLER_Y + GEAR_M * DRIVE_Z
MOTOR_Y = {-1: FRONT_Y, 1: REAR_Y}
GEAR_X0 = HALF_W + 1.4   # running gap to the side wall
GEAR_W = 4.0
GEAR_X1 = GEAR_X0 + GEAR_W
RIM_R = 9.4              # tyre seat on the hub
TREAD_H = 1.1
TREAD_N = 30
AXLE_D = 3.0
AXLE_BOSS_R = 3.2
AXLE_IN = 37.0           # inner end of the axle bosses
LIVE_AXLE_IN = 40.6      # left rear: short boss, the axle turns in it and is headed on the inside
MOTOR_NOSE = 10.55       # catalog n10_2200rpm_6v: gearbox face from its origin
MOTOR_TAIL = 10.55
MOTOR_HALF_Y, MOTOR_HALF_Z = 5.0, 6.0
MOTOR_X = IN_X - 0.15 - MOTOR_NOSE
FIT = 0.15               # snug print clearance per side

# --- Top plate ------------------------------------------------------------------------------------------------------
Z_DECK = WHEEL_R + MOTOR_HALF_Z + FIT     # tub rim: the plate clamps the gearmotors
PLATE_T = 0.8
Z_TOP = Z_DECK + PLATE_T                  # photo: 19.3
PLATE_SCREWS = [(-41.2, -13.4), (-39.0, 23.6), (39.5, -12.8), (39.0, 23.6)]
CLIP_X, CLIP_Y, CLIP_Z = (41.4, 44.6), (24.9, 28.9), 21.2      # raised corner blocks that locate the lid (photo)

# --- Arm pivot, swing and gear pair ---------------------------------------------------------------------------------
PIVOT_Y, PIVOT_Z = 32.5, 26.0
PIN_X0, PIN_X1 = -30.0, 7.0
ARM_X0, ARM_X1 = -18.0, -13.0             # arm slab
ARM_GEAR_X0, ARM_GEAR_X1 = -10.9, -7.0    # gear sector beside it
SERVO_Z_AXIS = Z_DECK - FIT - 6.0         # servo lies on its 12 mm side, clamped by the plate
SERVO_TEETH, ARM_TEETH = 17, 25
GEAR_C = GEAR_M * (SERVO_TEETH + ARM_TEETH) / 2
SERVO_Y_AXIS = PIVOT_Y - math.sqrt(GEAR_C ** 2 - (PIVOT_Z - SERVO_Z_AXIS) ** 2)
SERVO_SHAFT_OFF = 5.5                     # CS07 output shaft, off its body centre
SERVO_Y = SERVO_Y_AXIS - SERVO_SHAFT_OFF
SERVO_HALF_L, SERVO_HALF_T, SERVO_HALF_H = 11.5, 6.0, 11.35
SERVO_EAR = 16.0
SERVO_EAR_Z0, SERVO_EAR_Z1 = 5.65, 8.15   # ear slab along the shaft axis
SERVO_FACE_X = -6.0                       # output face
SERVO_X = SERVO_FACE_X + SERVO_HALF_H
SWING = 112.0                             # degrees forward from the parked pose
HUB_R = 7.0
BLOCK_R_X = (-6.2, 4.8)                   # right pivot block, standing on the centre fork root
BLOCK_L_X = (-24.2, -18.6)
BLOCK_Y1 = PIVOT_Y + 5.0
BLOCK_Z1 = PIVOT_Z + 5.0

# --- Arm head and hooked blade --------------------------------------------------------------------------------------
HEAD_Y, HEAD_Z = 7.2, 68.9
HEAD_R = 9.0
MOTOR_BASE = 6.0                          # catalog tc1404: base face / bell face from its origin
WM_X = ARM_X1 + MOTOR_BASE
BLADE_T = 3.0
BLADE_X0 = WM_X + MOTOR_BASE + 0.03
BLADE_X1 = BLADE_X0 + BLADE_T
CHORD = (0.53, -0.848)                    # blade chord direction in (y, z), from the photo

# --- Forks ----------------------------------------------------------------------------------------------------------
STRIP_T = 0.75                            # clear polycarbonate strip, the floor lip
SIDE_FORK_X = (29.2, 42.5)
MID_FORK_X = BLOCK_R_X
SIDE_TIP_Y, MID_TIP_Y = 77.0, 66.0
SIDE_K, MID_K = 0.40, 0.56                # ramp slopes
TIP_Z = 0.15
SIDE_TOE_Y, MID_TOE_Y = 70.0, 61.0
SIDE_SCREWS, MID_SCREWS = (36.5, 45.0), (41.8, 48.0)
SIDE_STRIP_Y0, MID_STRIP_Y0 = 33.5, 38.6

# --- Electronics ----------------------------------------------------------------------------------------------------
BATTERY_AT = [-16.4, IN_REAR + 0.2 + 8.0, Z_DECK - FIT - 6.0]      # tattu 2S 300 mAh, 45 x 16 x 12, leads forward
BATTERY_HALF = (22.5, 8.0, 6.0)
RX_AT = [28.4, 0.4, Z_FLOOR + 2.5]
ESC_AT = [-29.0, -4.6, Z_FLOOR + 2.0]
SWITCH_AT = [33.4, 9.0, Z_DECK - 1.45 - 2.25]     # screw heads stay under the plate
LEAD_HOLE = (-25.5, -19.6, 0.6, 6.8)              # x0, x1, y0, y1: motor leads through the plate

BLACK, DARK, STEEL = "#1c1d21", "#26282d", "#8c9096"


def ramp(y, tip_y, k):
    """Height of a fork ramp (the underside of its strip) at y."""
    return TIP_Z + k * (tip_y - y)
