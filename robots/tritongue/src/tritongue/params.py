"""Tritongue masters, mm. X robot right (the switch side), Y forward, Z up; drum axle at Y = 0, floor at Z = 0.

Outline numbers come from one least-squares solve over both reference photos (18 landmarks, two pinhole cameras, robot
left/right symmetric; REFERENCE.md). Scale: the M3 button head on the axle is 5.7 and the plates come out 4.0 thick.
Everything inside the shell is in no photo and is our own layout.
"""
from math import asin, atan, cos, degrees, hypot, pi, radians, sin

EPS = 0.05
JOINT_GAP = 0.01             # drawn between screwed faces
FIT = 0.2
SOFT_R = 1.1                 # inside corners of every print
SOFT_END = 1.05              # the same where a pocket ends on the bulkhead
SOFT_KINK = 3.0              # outside, where the flat belly runs into the round scoop
CSK = 1.0                    # a 90 degree sunk head loses 1 mm of radius per mm of depth

# ---- side plates (photo solve), outline as (y, z)
PLATE_X1, PLATE_T = 36.0, 4.0
PLATE_X0 = PLATE_X1 - PLATE_T
AXLE_Z = 29.0
BOSS_R = 9.9
REAR_Y, REAR_Z = -76.0, 6.1
KINK = (-19.0, 8.6)
BELLY_MID, BELLY_END = (-10.7, 2.9), (0.0, 0.7)
TIP_LOW, TIP = (28.3, 0.4), (28.8, 1.2)
CLAW_MID, BARB, BARB_FOOT = (20.4, 5.1), (15.1, 11.3), (12.2, 9.0)
BOSS_OUT_DEG, BOSS_IN_DEG = -56.0, 104.0     # where the claw's front edge and the neck meet the round boss
TOP_AT, TOP_SLOPE = (-22.6, 42.6), 0.331     # top edge: a point on it and dz/dy
SHOULDER_Y, NECK = -13.3, (-6.2, 39.2)
SHOULDER_R, NECK_R, REAR_TOP_R, REAR_LOW_R, CLAW_R, BARB_R = 6.0, 4.0, 7.0, 4.0, 1.2, 0.5


def top_z(y):
    return TOP_AT[1] + TOP_SLOPE * (y - TOP_AT[0])


def belly_z(y):
    return REAR_Z + (KINK[1] - REAR_Z) * (y - REAR_Y) / (KINK[0] - REAR_Y)


# ---- drum
CORE_R, CORE_MID_R, CORE_WALL = 10.5, 8.4, 1.6
CORE_X = PLATE_X0 - 1.1
SLEEVE_R, SLEEVE_X = 10.7, (-25.0, 22.5)
LOBE_TIP_R, LOBE_W, LOBE_T = 25.5, 37.0, 10.0
LOBE_CORNER, LOBE_ROUND, LOBE_ROOT_R = 12.0, 3.5, 1.5
LOBE_X = (-4.0, -4.0, -4.0)
DRUM_DEG = 12.0              # rest angle of the first lobe from straight up, towards the front
KEY_W, KEY_R = 2.4, 9.7      # ribs of the core the urethane is cast round
AXLE_R = 1.5
NOSE_R = 2.4                 # end of the core that bears on the bearing's inner ring

# ---- axle: M3 titanium bolt right through, nut on the left
BRG_OD, BRG_W, BRG_FLANGE, BRG_FLANGE_T = 7.0, 3.0, 8.1, 0.5      # F683ZZ, its 8.1 flange is what the photo shows
BRG_X1 = PLATE_X1 + BRG_FLANGE_T
SHIM_R, SHIM_T = 2.5, 0.5    # keeps the turning bolt head and nut 1 mm off the plate
CLAMP_X = BRG_X1 + SHIM_T
HEAD_R, HEAD_K, HEX_AF = 2.85, 1.65, 2.0
NUT_T = 2.4
AXLE_END = -(CLAMP_X + NUT_T + 0.4)

# ---- belt: one round O-ring on the left end of the drum
BELT_X, BELT_CS, BELT_ID = -28.0, 1.5, 38.0
GROOVE_W, GROOVE_R = 2.0, 8.9
PULLEY_GROOVE_R, PULLEY_R = 3.45, 5.2
BELT_R1, BELT_R2 = GROOVE_R + BELT_CS / 2 + EPS, PULLEY_GROOVE_R + BELT_CS / 2 + EPS
REDUCTION = BELT_R1 / BELT_R2
RING_BORE = 7.2              # the driven ring is pressed on the core's left end, so a worn groove is a small reprint

# ---- weapon motor GR1507, base on the bulkhead, bell to the left, shaft end in a bearing of the left plate
MOTOR_Y, MOTOR_Z = -44.3, 20.3
BULK_X = (-6.9, -4.4)
MOTOR_BASE, MOTOR_BELL, MOTOR_TIP = 10.4, 6.7, 18.7
WM_X = BULK_X[0] - MOTOR_BASE
WM_SCREW_R, WM_SCREW_DEG = 6.0, (90.0, 180.0, 270.0)
PULLEY_X = (WM_X - MOTOR_TIP + 5.0, WM_X - MOTOR_BELL - 0.6)
SHAFT5_R, SHAFT_THREAD, THREAD_PITCH, THREAD_CUT = 2.5, 8.2, 0.8, 0.4
SHAFT_IN = 8.4               # shaft end inside the stator, from the motor's origin
BULK_BORE = 2.6
MR85_OD, MR85_W = 8.0, 2.5
BULK_REAR = -54.5            # wires pass behind this edge
CENTRES = hypot(MOTOR_Y, MOTOR_Z - AXLE_Z)

# ---- shell: one printed tube between the plates
SHELL_INSET, WALL = 0.4, 1.3
SCOOP_R = LOBE_TIP_R + 1.3   # its front follows the lobes, like the plates' lower edge
LIP_Y = 4.3
FRONT_TOP_R = 3.0
BELT_AIR = 1.4               # air round the belt where it goes through the front wall

# ---- screws shell to plate, (y, z): the first two are in the photos, the third sits behind the wheel
BOSS_POST_R, M2_PILOT, M2_CLEAR = 2.4, 0.8, 1.1
PLATE_SCREWS = ((-29.3, 37.2), (-23.2, 11.0), (-57.5, 26.6))
M2_HEAD_R, PILOT_L, POST_L = 2.1, 7.5, 10.5

# ---- pit pin holes round the axle (photo): a pin beside the drum core stops the lobes
LOCK_HOLES = ((-9.2, 37.6), (-11.6, 27.4), (-2.8, 18.7))
LOCK_R = 1.25

# ---- drive
WHEEL_Y, WHEEL_Z = -65.7, 16.5
WHEEL_R, WHEEL_X = WHEEL_Z, (38.7, 43.8)
RIM_R, HUB_RIM_T, SPOKE_W, SPOKES, HUB_R = 11.2, 1.4, 3.8, 3, 4.4
HUB_IN, HUB_IN_R = PLATE_X1 + 0.8, 2.4
GB_FACE, SHAFT_R, FLAT = 11.25, 1.5, 0.95
DRIVE_X = PLATE_X0 - GB_FACE - EPS
GB_BUSH_R, GB_BUSH_L, GB_CONE, SHAFT_HOLE_R = 2.2, 0.9, 0.5, 1.8
FACE_SCREW = 4.5
M16_CLEAR, M16_HEAD_R = 0.9, 1.7

# ---- switch in the right plate: flange inside, lever in the window
SW_Y, SW_Z = -41.5, 30.1
SW_DEG = degrees(atan(TOP_SLOPE))       # it sits parallel to the roof
SW_PITCH, SW_WINDOW = 7.5, (8.0, 5.4)

# ---- battery, on edge behind the front wall
BAT = (36.0, 11.0, 17.0)     # x, y, z as it sits
BAT_X = PLATE_X0 - FIT / 2 - BAT[0] / 2
BAT_AIR, BAT_SOFT_R = 0.15, 0.5
BAT_Y1 = -(SCOOP_R + WALL) - 3 * FIT    # 3 mm and a wall between pack and lobes
BAT_Y0 = BAT_Y1 - BAT[1]
BAT_Z0 = belly_z(BAT_Y1) + SHELL_INSET + WALL + BAT_AIR
BAT_Z1 = BAT_Z0 + BAT[2]
RIB = 1.2
LIP_REAR, LIP_FRONT = 3.6, 2.8
RIB_X = (BULK_X[1] + 2.0, 18.0)         # ribs stop short of bulkhead and screw posts: no notch at a joint


def on_drum(r, deg):
    """(y, z) at radius r round the axle, angle from +y."""
    return (r * cos(radians(deg)), AXLE_Z + r * sin(radians(deg)))


def switch_at(along):
    """(y, z) on the switch's long axis, `along` mm towards the front."""
    return (SW_Y + along * cos(radians(SW_DEG)), SW_Z + along * sin(radians(SW_DEG)))


def belt_tangents():
    """Upper and lower tangent points of the belt's centre line: (drum up, motor up, drum low, motor low)."""
    uy, uz = MOTOR_Y / CENTRES, (MOTOR_Z - AXLE_Z) / CENTRES
    a = asin((BELT_R1 - BELT_R2) / CENTRES)
    out = []
    for s in (1, -1):
        ny, nz = s * uz, -s * uy
        dy, dz = ny * cos(a) + uy * sin(a), nz * cos(a) + uz * sin(a)
        out += [(dy * BELT_R1, AXLE_Z + dz * BELT_R1), (MOTOR_Y + dy * BELT_R2, MOTOR_Z + dz * BELT_R2)]
    return out


BELT_LEN = pi * BELT_ID
