"""Ice Breaker Junior: every master dimension (mm) and the relations between them.

Body frame: X = robot right, Y = forward, Z = up from the floor under the wheels; the lids are level in this frame.
make_spec.py pitches the whole body nose-down about the wheel axle until the fork tips touch the floor.
Sizes come from a camera fit of the three AWS photos (REFERENCE.md, "Measured size"), scaled so that the robot is
as wide as the 4 inch cube of those events allowed.
"""
import math

# clearances and walls
FIT = 0.2            # printed locating fit, per side
DISC_RUN = 1.1      # beside and around the disc
RUN = 1.0            # running clearance around anything that turns
WALL = 1.8           # four perimeters
FLOOR_T = 1.2
LID_T = 1.8
PLATE = 1.8          # structural side plates
BOSS_R = 3.1         # around an M2 heat-set insert
INSERT_L = 3.0

# body tub
TUB_HALF_W = 38.0
TUB_Z0 = 8.0
TUB_REAR = -25.0
TUB_FRONT = 25.0
LID_TOP = 24.4
TUB_TOP = LID_TOP - LID_T
FLOOR = TUB_Z0 + FLOOR_T

# drive
WHEEL_R = 15.0
WHEEL_W = 7.4
WHEEL_Y = -17.0
WHEEL_Z = WHEEL_R
MOTOR_L_FACE = 11.25     # N10: origin to gearbox face
MOTOR_HW, MOTOR_HH = 6.0, 5.0
MOTOR_WALL_X = 35.4      # inner face of the wall the gearbox bears on
MOTOR_X = MOTOR_WALL_X - 0.1 - MOTOR_L_FACE
MOTOR_REAR_X = 12.5       # back of the can: a floor stop stands behind it
TUB_REAR_HALF_W = 37.3   # flat relief beside the wheel
WHEEL_X0 = TUB_REAR_HALF_W + 1.3
WHEEL_X = WHEEL_X0 + WHEEL_W / 2
HUB_R = 12.6
SHAFT_R = 1.5

RELIEF_Y = (-1.6, -0.8)  # the tub steps in between these to clear the tyre

# wheel guard
GUARD_T = 2.0
GUARD_X0 = WHEEL_X0 + WHEEL_W + RUN
GUARD_X1 = GUARD_X0 + GUARD_T
GUARD_R = 12.4
GUARD_Y, GUARD_Z = WHEEL_Y + 1.6, WHEEL_Z
GUARD_FRONT = 11.0
GUARD_KNEE = 0.6        # the arm reaches full width here
GUARD_Z0, GUARD_Z1 = 8.0, 21.4
GUARD_SCREWS = ((2.6, 16.4), (2.6, 11.0), (8.4, 13.7))   # (y, z): the three bores in the photos

# weapon
AXLE_Y, AXLE_Z = 29.0, 29.5
DISC_R = 17.8
DISC_T = 3.0
DISC_TEETH = 3
DISC_ARC = 77.0          # degrees of full radius per tooth, the rest is a flat
DISC_PHASE = 21.0
BELL_R, MOTOR_L = 10.5, 14.0
MOTOR_BACK = 12.7        # x of the stator face on the right arm
MOTOR_FACE = MOTOR_BACK - MOTOR_L
DISC_X1 = MOTOR_FACE
DISC_X0 = DISC_X1 - DISC_T
DISC_X = (DISC_X0 + DISC_X1) / 2
WM_BOLT_R = 8.0
WM_BOLT_DEG = (45.0, 135.0, 315.0)
LOCK_R, LOCK_DEG, LOCK_D = 13.9, 58.0, 3.05
BRG_R, BRG_T = 4.0, 3.0
BRG_X1 = -9.0
BRG_X = BRG_X1 - BRG_T / 2
WSHAFT_X0, WSHAFT_X1 = BRG_X1 - BRG_T + 0.2, MOTOR_BACK - 1.2   # right through the motor

# weapon arms (two side plates, each ends in a round pod)
ARM_X1 = 9.8
ARM_X0 = ARM_X1 - PLATE
ARM_Z0 = LID_TOP + FIT
ARM_REAR = -16.4
POD_WALL_X0 = MOTOR_BACK
POD_WALL_X1 = POD_WALL_X0 + PLATE
POD_RIM = 1.2
POD_R = BELL_R + 1.1 + POD_RIM
POD_IN_R = MOTOR_FACE + 2.2       # inner edge of the right rim
POD_IN_L = DISC_X0 - 1.65 - RUN   # inner edge of the left rim: clears the disc bolt heads
HUMP_REAR_Z, HUMP_FRONT_Z = 33.4, 39.6
HUMP_REAR_Y, HUMP_FRONT_Y = -10.0, 14.5
HUMP_ROUND = 7.0
COVER_T = 1.6

# core (spine under the cover, carries the arms)
CORE_X = ARM_X0
CORE_Y0, CORE_Y1 = ARM_REAR + FIT, 10.8
CORE_NOSE_Y = 17.8         # the right half runs on beside the disc to its front screw
CORE_FLOOR_T = 2.0
CORE_TOP = 31.6
CORE_SCREWS = ((-2.6, -14.1), (2.6, -14.1), (3.3, 14.2))   # (x, y) into the tub posts
ARM_SCREWS = ((-11.0, 28.4), (-1.2, 28.4))   # (y, z) into the core
HT_SCREW = (7.25, 8.0)
HT_HL = 2.6

# horns
HORN_T = 2.0
HORN_SCREWS = ((15.2, 35.7), (13.6, 31.7))
HORN_TIP = (20.6, 53.6)
HORN_R0, HORN_R1 = 3.4, 2.4

# strap ("S plate")
STRAP_T = 1.2

# forks
FORK_X = 33.7
FORK_W = 6.4
FORK_TIP_Y = 66.0
FORK_TIP_T = 1.4
FORK_TIP_Z = 6.3
FORK_FACE = 28.0
FORK_SIDE = TUB_HALF_W + PLATE
FORK_IN = 18.6
FORK_SIDE_Y0 = 16.0
FORK_Z0, FORK_Z1 = 7.2, TUB_TOP
FS_SCREW = (23.6, 17.6)      # (x, z)
SS_SCREW = (19.4, 14.6)      # (y, z)

# lids (screws, right side)
LID_FO = (35.6, 24.6)
LID_RO = (33.6, -6.4)
LID_RI = (6.4, -21.4)
LID_FI = (18.8, 19.2)

# inner walls
WELL_X = 15.9                # half width of the open weapon well between the pods
WELL_REAR = 9.6

# electronics (centres, body frame)
BATTERY = (2.2, -0.7, FLOOR + 6.6)
BATTERY_L, BATTERY_W = 36.0, 20.0
RXESC = (-25.7, 3.2, FLOOR + 3.0)
WESC = (27.6, 4.6, FLOOR + 2.4)
SWITCH = (27.4, 8.4, LID_TOP - 3.2)
SWITCH_L, SWITCH_W = 11.8, 3.8


WHEEL_PROUD = 0.15           # wheels carry the robot, the tips skim the floor


def pitch_deg():
    """Nose-down angle that puts the fork tips on the floor the wheels stand on."""
    lo, hi = 0.0, math.radians(15)
    for _ in range(60):
        a = (lo + hi) / 2
        z = WHEEL_Z - WHEEL_R / math.cos(a) + math.tan(a) * (FORK_TIP_Y - WHEEL_Y)
        lo, hi = (a, hi) if z < FORK_TIP_Z - WHEEL_PROUD else (lo, a)
    return math.degrees(lo)


def polar(r, deg):
    """(y, z) at radius r and angle deg around the weapon axle, 0 = forward, 90 = up."""
    a = math.radians(deg)
    return AXLE_Y + r * math.cos(a), AXLE_Z + r * math.sin(a)


GUARD_SEAT = (4.4, 4.4, 2.4)  # plastic under each screw head
GUARD_FOOT = 2.4         # guard thickness under the screw heads
CORE_Z0 = TUB_TOP


def hump_top(y):
    """Height of the cover's outer face over the sloping part of the hump."""
    t = (y - HUMP_REAR_Y) / (HUMP_FRONT_Y - HUMP_REAR_Y)
    return HUMP_REAR_Z + t * (HUMP_FRONT_Z - HUMP_REAR_Z)
WELL_LIP_Z = 12.4        # height of the tub's front wall inside the weapon well
LIP_X, LIP_Y = 7.6, 31.0
LID_FRONT = 27.8
HT_IN = 4.2                  # inner face of the cover's screw blocks
STRAP_R = 3.4
COVER_FRONT = 22.0
WINDOW_X1, WINDOW_Y0 = 3.0, 3.8
BEAK = ((11.5, 25.0, 39.0), (13.6, 39.8, 28.9), (26.0, 23.3, 25.2), (21.0, 39.0, 25.6), (18.0, 24.6, 31.2))
TREAD_N, TREAD_R, TREAD_D = 32, 1.3, 0.7
HOOK_W, HOOK_L, HOOK_T = 2.2, 1.4, 1.4      # tongues at the back of the cover, under ledges of the core
LEDGE_T = 1.4
EDGE = 1.2                   # blunt edge of the beak
HEAD_R, HEAD_OPEN = 1.95, 3.0   # button head bore; heads with more clearance than this sit in a deep bore
HT_SPOT_R = 1.65             # level spot on the arm over the cover insert
CORNER = 1.2                 # chamfer on outside corners that sit in a rounded inside corner
BRG_RELIEF_R, BRG_RELIEF_L = 2.7, 1.2
# parts drawn about their own centre: the ones that sit on the weapon axle
ORIGIN = {"weapon": (DISC_X, AXLE_Y, AXLE_Z), "wshaft": ((WSHAFT_X0 + WSHAFT_X1) / 2, AXLE_Y, AXLE_Z),
          "wbearing": (BRG_X, AXLE_Y, AXLE_Z)}

# body details
BITE = 0.1                   # how far added solids sink into their neighbour so the union is one solid
SKIN = 0.5                   # inset of everything inside the tub, keeps it clear of the outer faces
FAR = 60.0                   # cutter size, beyond every part
INSERT_BACK = 1.7            # plastic behind an insert
PAD_DEEP = INSERT_L + 0.2    # pad inside the side wall for the guard's inserts
WM_RECESS = (0.0, 0.0, 3.95)                     # the lowest motor screw is reached through the beak
SOFT_R, SOFT_REACH = 1.02, 5.4                   # inside corners this close to a screw get a gusset
FOOT = SOFT_R + BITE         # the same gusset drawn from inside the wall it stands on
DISH = 1.6                   # wall height of a dished screw seat
RO_DROP = 4.5                # height of the corbelled lid post beside the wheel
HANG_DROP = 4.8              # height of the core's hanging rear posts
HANG_W = 3.0                 # width of the 45 degree beam that carries each of them
CRADLE_L, CHEEK_L, CHEEK_UP = 13.0, 4.5, 3.4     # motor cradle: floor pad length, cheek length, cheek top above the axle
STOP_T, STOP_HW, STOP_Z = 1.4, 4.0, 12.6         # floor stop behind the can, below the solder tabs
RELIEF_HOLE_R = 2.4          # gearbox bushing hole
BAT_RIB_T, BAT_RIB_HW, BAT_RIB_H = 1.0, 6.0, 5.0
SHELF_Z = 15.0               # switch rib and wire ports start here
TRENCH_RUN = 1.6       # disc clearance inside the tub
LIP_ROOT, LIP_T = 14.0, 2.0
PHASE_PORT_Y = (11.9, 14.7)
PHASE_PORT_Z = (12.6, 18.4)
LEAD_PORT_X = (10.6, 14.9)
PAD_X, PAD_HW = (28.0, 34.0), 2.0                # lid pad on the gearbox
GROOVE_X, GROOVE_Y, GROOVE_D = (11.0, 27.0), (-22.5, -8.6), 0.8   # wire groove under the lid, over the motor
SLOT_FIT = 0.4               # switch slot, per side
LID_NOTCH = 0.8              # lid to pod
LID_POD_Y = 14.0             # the lid's inner edge steps out round the pod here

# weapon details
HUMP_REAR_DEG = (180, 165, 150, 135, 120, 106)   # facets of the rounded rear corner
ARM_FRONT = 22.0
CORE_WALL_Y = 3.7            # core flanks start this far in, under the rounded corner
CORE_WALL_T = 1.4
CORE_END = 3.6               # flanks stop short of the front edge
LUG_R = 3.2
HT_DROP = 0.2                # cover screw block below its insert: the bore stays open
HT_PAD_SINK = 0.3
HT_RAMP = 3.4
HT_PAD_R = 2.4               # level seat under the head on the sloping roof
BRG_WALL = 1.8
PHASE_PORT_W, PHASE_PORT_L, PHASE_PORT_DEG = 4.6, 4.0, 38.0     # lead slot in the pod rim, degrees below level at the back
COVER_DISC_RUN = 1.6
HORN_WAIST = 2.05
HORN_RISE, HORN_HOLE_R, HORN_HOLE_Z = 6.3, 1.1, 9.3
STRAP_WAIST, STRAP_WAIST_DY, STRAP_WAIST_DZ = 0.62, 2.6, 1.6
HUB_WALL, HUB_CORE_R, HUB_CORE_IN = 1.8, 3.6, 0.4
SHAFT_FLAT = 1.0             # flat of the D shaft, from its axis



def guard_face(y):
    """Outer face of the guard's sloping arm."""
    slope = (GUARD_X1 - TUB_HALF_W - GUARD_FOOT) / (GUARD_FRONT - GUARD_KNEE - 1)
    return TUB_HALF_W + GUARD_FOOT + slope * (GUARD_FRONT - y)


COLLAR_R = 4.2              # flat rim round each of the guard's screw bores


def cover_seat():
    """Height of the level seat of the cover screws, taken at the uphill edge of its pad."""
    return roof(HT_SCREW[1] + HT_PAD_R)


def cover_land():
    """Height of the arm's level land for the cover insert: clear of the cover's sloping underside all round the bore."""
    return roof(HT_SCREW[1] - HT_SPOT_R) - COVER_T


def roof(y):
    """Height of the cover's roof as built: a straight run from the last facet of the rounded rear corner."""
    a, r = math.radians(HUMP_REAR_DEG[-1]), HUMP_ROUND
    y0, z0 = ARM_REAR - COVER_T + r * (1 + math.cos(a)), hump_top(HUMP_REAR_Y) - r * (1 - math.sin(a))
    return z0 + (hump_top(COVER_FRONT) - z0) * (y - y0) / (COVER_FRONT - y0)
