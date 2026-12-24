"""PLA-ST master dimensions (mm). Frame: +X robot right, +Y forward, +Z up; floor at Z = 0, wedge tip at Y = 0.

Sizes come from fit/solve.py: the AWS 63, 65 and 67 photo cameras solved together, scale set by the M2 pan heads.
"""
from math import atan2, cos, degrees, hypot, radians, sin

FIT, SNUG = 0.2, 0.05                # clearance between parts, clearance a part is held by
THRU = 80.0                          # long enough to cut through anything
WALL, FLOOR, RIB = 1.2, 1.0, 1.2
FLOOR_Z0 = 2.0                       # ground clearance
IN_Z = FLOOR_Z0 + FLOOR

# ---- drive: a gearmotor beside every wheel, both of a pair tail to tail
WHEEL_R = 15.5
AXLE_Z = WHEEL_R
AXLE_F, AXLE_R = -56.0, -116.0
MOTOR = "bbb_n10_1000rpm"
MOTOR_HY, MOTOR_HZ = 6.0, 5.0        # half gearbox width and height
MOTOR_FACE, MOTOR_TAIL, MOTOR_CAN = 11.25, 12.75, 11.25   # catalog x of the gearbox face, reach of the solder tabs and of the can behind the origin
FACE_X = 27.6                        # gearbox face, |x|
TAB_GAP = 2.0
MOTOR_CX = FACE_X - MOTOR_FACE
MOTOR_Z0 = AXLE_Z - MOTOR_HZ

# ---- chassis: front box, cross box with a tower at each end, rear box
BOX_X = 24.2                         # outside of the front and rear boxes
BOX_TOP = AXLE_Z + MOTOR_HZ + SNUG   # the clear lids clamp the motors
FRONT_Y = -42.0
TOWER_X, TOWER_IN = 46.0, 23.0
TOWER_Y = (-98.2, -77.4)
TOWER_TOP = 28.2
REAR_Y = -134.6
LID_T = 0.75
POST_R, INSERT_R, INSERT_L, POST_H = 3.0, 1.5, 3.0, 5.5
CORE_R = 1.9                         # posts are hollow below the insert
POST_NEAR = 6.0                      # a post this close to a wall is joined to it
FRONT_LID_SCREWS = [(20.8, -73.8), (-20.8, -73.8), (0.0, -45.4)]
REAR_LID_SCREWS = [(20.8, -102.2), (-20.8, -102.2), (20.2, -125.0), (-20.2, -125.0)]
TOWER_SCREW_X = 41.8
TOWER_SCREW_Y = (TOWER_Y[0] + 4.2, TOWER_Y[1] - 4.2)
TOWER_INNER_SCREW = (29.0, TOWER_Y[1] - 3.0)      # third screw of the right lid, so it does not hang on two
RIGHT_LID_X0 = 5.0                   # the right lid reaches in over the battery leads (AWS 67)

# ---- pivot at the rear and the linkage: horn and arm lever are equal and parallel
PIVOT = (-133.6, 21.6)               # (y, z)
LEVER, LEVER_DEG = 11.0, 58.0
SERVO_OUT = (-90.2, 11.2)
ARM_MAX = 50.0


def lever_end(at, deg=LEVER_DEG):
    return at[0] + LEVER * cos(radians(deg)), at[1] + LEVER * sin(radians(deg))


ARM_PIN, HORN_PIN = lever_end(PIVOT), lever_end(SERVO_OUT)
LUG_X, LUG_R = 4.2, 4.0
POCKET_Y = -128.6                   # rear corners step down behind their lid screws, so a driver reaches the pivot bolt
NOTCH_X, NOTCH_Y, NOTCH_Z = 17.2, -122.0, 15.8      # the rear box steps down under the arm legs

# ---- arm: two rails, legs, pivot bosses and the front cross-piece in one print
RAIL_IN, RAIL_OUT = 4.4, 9.6
BOSS_OUT, BOSS_R, HEEL_R = 13.0, 3.9, 5.1       # the rail ends in a round heel, wider than the boss, so their corner can be rounded
RAIL_TOP = [(-45.4, 31.8), (-53.0, 34.6), (-71.0, 38.4), (-99.6, 41.4), (-128.0, 37.0), (-135.0, 33.6), (-137.8, 28.6)]
RAIL_BOTTOM = [(-125.6, 25.6), (-124.0, 29.8), (-118.6, 32.4), (-103.8, 34.8), (-64.0, 29.4), (-46.0, 24.4)]
RAIL_HOLES = [(-112.2, 40.0), (-97.7, 41.2), (-78.4, 39.2), (-59.0, 35.9)]    # (y, top z) of the row of blind holes
RAIL_HOLE_R, RAIL_HOLE_DEEP = 1.0, 2.6
RAIL_MID = (RAIL_IN + RAIL_OUT) / 2

# ---- wedge: one aluminium sheet with two bends; d runs up the slope from the tip, n outwards from the front face
WEDGE_T = 1.0
WEDGE_GAP = 0.35
WEDGE_LAND = 0.5                     # the front edge is filed blunt by this much, no knife edge
FOLD_X, FOLD_TOP = 20.5, (-26.7, 24.9)
WEDGE_DEG = degrees(atan2(FOLD_TOP[1], -FOLD_TOP[0]))
WEDGE_LEN = hypot(*FOLD_TOP)
OUT_FLOOR = (50.6, -24.0)            # outer front corner on the floor (x, y)
OUT_TOP = (42.6, -38.6)              # outer top corner (x, y)
BEND_R = 1.2
WEDGE_SCREWS = [(s * 7.1, d) for d in (29.6, 19.6) for s in (1, -1)]
WEDGE_HOLES = [(s * 7.1, 9.4) for s in (1, -1)]
WEDGE_HOLE_R = 1.5


def slope(d, n=0.0, x=0.0):
    """World point `d` up the wedge from its tip and `n` in front of its face."""
    a = radians(WEDGE_DEG)
    return x, -d * cos(a) + n * sin(a), WEDGE_GAP + d * sin(a) + n * cos(a)


# ---- wedge mount: plate behind the wedge with a tongue under the arm's cross-piece
MOUNT_X, MOUNT_T, MOUNT_D = 11.0, 4.0, (15.0, 36.4)
CROSS_BREAK = 1.5                    # lower front edge of the cross-piece, clears the round corner of the tongue
CROSS_N, CROSS_T, CROSS_D = -2.5, 3.4, (37.4, 48.0)
TONGUE_T, TONGUE_D, LEG_GAP = 3.6, (25.3, 44.4), 0.9
TONGUE_CLEAR = 1.0                   # gap between the step of the tongue and the cross-piece
ARM_SCREW = (7.3, 41.2)              # (x, d) of the two screws in the cross-piece
WINDOW_RIM = 3.0                     # material left round the mount's front pocket
WINDOW_X, WINDOW_D = 3.6, (33.0, 40.0)

# ---- link and horn
LINK_X, HORN_X, HORN_HUB_X = (-0.8, 4.2), (-6.4, -1.7), -14.5
EYE_X, EYE_R, BAR_R, PIN_EYE_R, HUB_R = 4.2, 3.4, 2.5, 2.9, 3.6
PIN_R, PIN_HEAD_R, PIN_HEAD, PIN_LEN = 1.0, 2.0, 1.3, 9.8
M2_CLEAR_R, M3_CLEAR_R, M2_TAP_R, M3_TAP_R, HORN_SCREW_R = 1.15, 1.65, 0.8, 1.25, 1.1

# ---- bought parts
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7
SERVO_FACE = -14.8                   # output face
SERVO_X0 = SERVO_FACE - SERVO_H
SERVO_AT = (SERVO_FACE - SERVO_H / 2, SERVO_OUT[0], SERVO_OUT[1] + SERVO_L / 2 - SERVO_W / 2)
SERVO_Z0 = SERVO_AT[2] - SERVO_L / 2
SERVO_RIB_UP = 5.0                   # ribs reach this far above the servo's middle
BATTERY = (28.0, 18.0, 10.0)
BATTERY_AT = (24.5, sum(TOWER_Y) / 2 - 0.9, IN_Z + BATTERY[1] / 2)   # on its long edge, leads up
ESC = (32.0, 19.0, 2.5)
ESC_TAB, ESC_GRIP, ESC_FRONT_X = 2.0, 3.0, 13.0      # half width of the fences, how far the pads reach under the board, x of the front fences
ESC_AT = (0.0, -66.4, MOTOR_Z0 - SNUG - ESC[2] / 2)
BAY_WALL_X1 = 4.5                    # the cross wall behind the ESC ends here, the wires to the rear pass beside it
SWITCH_X, SWITCH_Z, SWITCH_EAR = 15.0, 8.4, 7.5
SWITCH_FLANGE, SWITCH_BLOCK = 0.6, 6.8
SWITCH_HOLE = (5.75, 3.4)            # half width and height of the body hole
WIRE_LANE = (6.6, 8.2)                      # x of the free lane between the link and the battery
SWITCH_AT = (SWITCH_X, REAR_Y + 2.25 - SWITCH_FLANGE, SWITCH_Z)

# ---- battery saddle: thin frame between the pack and the clear lid
SADDLE_SKIRT = 5.0                   # the back panel reaches down behind the pack
SADDLE_X, SADDLE_T, SADDLE_RAIL = (9.4, 37.8), 1.2, 2.4

# ---- side skirts: clear sheet, flared out below a bend
SKIRT_T, SKIRT_Y = 0.75, (-133.0, -40.5)
SKIRT_TOP, SKIRT_BEND, SKIRT_LOW, SKIRT_OUT = 25.0, 9.0, 1.5, 5.0
SKIRT_SCREWS = [(-95.6, 17.0), (-79.6, 12.4)]     # (y, z)
SKIRT_CUT = 10.0                     # corners cut off the top front and top rear
SKIRT_BOSS = 5.0

# ---- mecanum wheel: 8 barrel rollers at 45 degrees between two star plates
ROLLERS, ROLLER_D, ROLLER_L = 8, 12.4, 14.0       # count, distance of the roller axis from the axle, length
WHEEL_IN, WHEEL_OUT = 30.2, 43.8
STAR_T, LOBE_R, STAR_ROOT = 1.4, 13.2, 9.2
RING = (7.6, 9.9)                    # core that ties the rollers together
RING_W = 5.0
DRUM_R, DRUM_T, HUB_CORE_R = 7.6, 1.2, 3.2
BORE_R, FLAT, BORE_LEN = 1.45, 1.1, 7.0
LOBE_TIP, LOBE_FOOT, LOBE_FOOT_IN = 1.6, 2.4, 3.2    # radius at the tip and foot of a lobe, how deep the foot sits in the plate
VENT_AT, VENT_R, VENTS = 5.4, 1.4, 6    # lightening holes in the hub web

EASE, EASE_REACH = (1.15, 1.03), 5.0  # radii tried on inside corners, distance from a screw that counts as loaded
CORNER_R = 1.3
