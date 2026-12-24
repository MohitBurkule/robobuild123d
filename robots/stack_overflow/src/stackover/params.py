"""Stack Overflow dimensions, mm.

Frame: X robot right, Y forward, Z up, floor Z = 0, arm down. PHOTO values come from one camera and shape solve over
aws66 and aws67 together (SOLVE.md, about 3 px rms), scaled to a 98 mm wide box: 101.6 mm (4 in cube) over the green plates' screws.
CAT = catalogue part, STD = shop standard, GUESS = not visible.
"""
import math

EPS = 0.01
FAR = 200.0

# ================================================================================================= box
HALF_W = 49.0                        # PHOTO: outer face of the clear side
SIDE_T = 1.5                         # PHOTO
IN_X = HALF_W - SIDE_T
GREEN_T = 0.8                        # STD: thinnest FR4 sheet that is still stiff
SIDE_REAR, SIDE_TOP, SIDE_Z0 = -18.3, 25.2, 3.0            # PHOTO
FRONT_TOP_Y, FRONT_LOW_Y = 33.0, 44.0                      # PHOTO: the front leans back
FLOOR_T, LID_T, FRONT_T = 1.0, 1.0, 1.5
FLOOR_Z = SIDE_Z0 + FLOOR_T          # top of the floor sheet
POST_TOP = SIDE_TOP - LID_T
FIT = 0.1
GAP = 0.2
CUT_R = 0.5                          # STD: waterjet inside corner
POST_R = 1.1                        # the same where a catalogue part's corner sits close by
SOFT_R = 1.25                        # rounded inside corners of the prints

F_LEN = math.hypot(SIDE_TOP - SIDE_Z0, FRONT_LOW_Y - FRONT_TOP_Y)
F_N = ((SIDE_TOP - SIDE_Z0) / F_LEN, (FRONT_LOW_Y - FRONT_TOP_Y) / F_LEN)      # outward normal of the front (y, z)
FRONT_IN_X = 19.6                    # PHOTO: inner end of each front piece, the wedge fills the middle


def front_y(z, inset=0.0):
    """Y of the leaning front at height z, `inset` square under its outer face."""
    return FRONT_LOW_Y + (z - SIDE_Z0) * (FRONT_TOP_Y - FRONT_LOW_Y) / (SIDE_TOP - SIDE_Z0) - inset / F_N[0]


LIFT_NOTCH = 31.2                    # PHOTO: on the left the notch also clears the end of the lift motor
LID_REAR = -20.0                     # PHOTO: lid pieces, (x, y) corners
LID_X0, LID_X1, LID_WHEEL_X = 17.5, 18.9, 32.0
LID_WHEEL_Y = 1.6
STUB_NOTCH = (29.0, 3.6, 22.4)       # x1, y0, y1: the lid goes round the two printed barrels

REAR_X, REAR_Y, REAR_T = 34.0, -22.0, 1.0                  # PHOTO: aluminium rear plate, inner face at REAR_Y
REAR_Z0, REAR_Z1 = 4.0, 26.8
REAR_NOTCH = (2.2, 6.6, 2.2)         # PHOTO: x centre, width, depth of the worn notch in its top edge
REAR_SCREW_X, REAR_SCREW_Z = 24.6, (6.5, 22.5)            # PHOTO

# ---- corner posts
M2_CLEAR, M2_TAP, M2_HEAD = 2.4, 1.6, 4.0
M16_CLEAR = 1.8
POST_X0, MID_X0 = 39.4, 39.8
MID_Y0, MID_Y1 = 1.6, 9.4            # PHOTO
CORNER_Y0 = 28.2
CORNER_BACK = 24.0                   # the post reaches back over the battery for its lid screw
LEDGE, LEDGE_GAP = 1.2, 0.4            # ledges over the battery, high enough for a rounded root
LID_SCREWS = ((42.7, 4.4), (41.6, 28.8), (21.2, -6.6))     # PHOTO (x, y), the last one moved ahead of the motor
SIDE_SCREWS = ((5.5, 14.3), (34.8, 14.0))                  # PHOTO (y, z)
FRONT_SCREW_X, FRONT_SCREW_Z = 43.6, (9.9, 19.8)           # PHOTO
POST_FLOOR_SCREWS = ((42.7, 5.5), (41.0, 31.6))
SCREW_L, SIDE_SCREW_L, ARM_SCREW_L = 6, 8, 10             # STD: M2 lengths
SCREW_TIP = 0.7

# ================================================================================================= drive
WHEEL_D, WHEEL_W, WHEEL_X = 29.8, 6.6, 39.5                # PHOTO
AXLE_Y, AXLE_Z = -15.5, WHEEL_D / 2                        # PHOTO
MOTOR_ID = "bbb_n10_1000rpm"
GB_FACE, GB_W, GB_H, MOTOR_L = 11.25, 12.0, 10.0, 24.0     # CAT
MOTOR_FACE_X = 33.0
MOTOR_X = MOTOR_FACE_X - GB_FACE
FACE_SCREW = 4.5                                           # CAT
BUSH_R, SHAFT_R, FLAT_Z = 2.0, 1.5, 1.0                    # CAT
CHEEK_T = 1.4
BLOCK_X0, BLOCK_X1 = 17.7, MOTOR_FACE_X + EPS + CHEEK_T
BLOCK_FRONT, BLOCK_AIR = 1.4, 0.9        # air: the gearbox corners clear the rounded pocket
LUG_X1, LUG_Y1 = 25.4, -3.4                                # lug ahead of the motor for the lid screw
BLOCK_FLOOR_SCREWS = ((21.0, -12.4), (29.5, -12.4))
HUB_R, RIM_T, WEB_T, BOSS_R, BORE_FIT = 12.2, 1.4, 1.8, 3.6, 0.05
HUB_WINDOWS, WINDOW_R = 6, 2.4
RIB_N, RIB_H = 40, 0.6                                     # PHOTO

# ================================================================================================= arm and gears
PIVOT_Y, PIVOT_Z = 17.3, 36.0        # PHOTO
MODULE, GEAR_N, PINION_N = 1.25, 15, 9                     # PHOTO: coarse teeth, count GUESS
CENTRES = MODULE * (GEAR_N + PINION_N) / 2
BARREL_Y = 12.0                      # PHOTO: axis of the two barrels
LIFT_Z = PIVOT_Z - math.sqrt(CENTRES ** 2 - (PIVOT_Y - BARREL_Y) ** 2)
MESH_DEG = math.degrees(math.atan2(LIFT_Z - PIVOT_Z, BARREL_Y - PIVOT_Y))
BACKLASH = 0.25
GEAR_X = 6.4                         # half width of the gear between the towers
PINION_X = 6.3
TOOTH_DEG = 360 / GEAR_N
GEAR_END = MESH_DEG % 360 + 1.5 * TOOTH_DEG
GEAR_SPAN = (GEAR_END - 9 * TOOTH_DEG, GEAR_END)          # PHOTO: teeth behind the arm only; degrees from +Y, cut in the tooth gaps
GEAR_HUB_R = 7.2
PIN_R, PIN_RUN = 1.5, 0.15
LIFT_ID = "n10_300rpm_6v"
LIFT_FACE, LIFT_BACK = 10.55, 10.55                        # CAT: gearbox face and can end from the origin
LIFT_AIR, LIFT_SEAT = 0.4, 0.45       # round the gearbox, so its corners clear the rounded bore
LIFT_FACE_X = -9.2                   # the motor points to +X, its face sits against the left tower's cheek
ARM_X = 0.9                          # PHOTO: arm centre at the pivot
ARM_W = 11.0                         # PHOTO
ARM_T = 4.0
ARM_YAW = -3.0                       # PHOTO: the arm points a little to the robot's left
ARM_TOP = ((24.9, 38.3), (50.0, 40.6), (98.0, 9.8))        # PHOTO: (y, z) along the arm's top
ARM_BEND_R = 6.0
ARM_SCREWS = (27.7, 35.0, 42.3)      # PHOTO: y
TONGUE_T, TONGUE_END = 6.5, 45.4
SLEEVE_T = 1.2                       # PHOTO: black sleeve, from SLEEVE[0] to SLEEVE[1] along the finger
SLEEVE = (13.0, 53.5)
ARM_UP = 75.0

# ================================================================================================= frame
TOWER_X0, TOWER_X1 = 7.3, 18.6       # PHOTO
BOSS_R = 5.7                         # PHOTO
TOWER_REAR, TOWER_KNEE_Z = 3.8, 26.0                       # PHOTO: sloping back of the towers
TOWER_FRONT, TOWER_TOP = 36.6, 29.4                        # PHOTO
WALL, BASE_T = 1.2, 1.2
CHEEK = 1.6                          # the towers' inner walls, next to the gears
BARREL_X1 = 28.7                     # PHOTO
BARREL_R, BARREL_Z = 8.2, 23.0       # PHOTO: round top
BARREL_LOW = 19.4                    # right barrel: underside, over the board
FRAME_SCREWS = ((12.9, 8.2), (12.9, 32.9))
PAD_H, PAD_L = 8.6, 7.0
STUB_BORE, STUB_BORE_Z = 4.6, 25.0
FLARE, FLARE_N = 1.2, 3

# ---- wedge: centre face from the top edge down to the floor edge
WEDGE_T = 1.0
BEND_R = 1.2
WEDGE_TOP, WEDGE_TIP = (38.3, 35.2), (89.7, 1.35)           # PHOTO: (y, z)
FOLD_X = 15.0                        # PHOTO
WEDGE_CORNER = (49.0, 55.0, 6.0)     # PHOTO: rear outer corner of each side facet
EAR_D = (19.3, 42.3, 26.7)           # PHOTO: lower end of the ear's fold
EAR_A, EAR_B = (20.8, 34.2, 31.7), (25.3, 36.6, 25.8)      # PHOTO: the ear's free corners
WEDGE_SCREW_X, WEDGE_SCREW_Y = 10.6, (54.8, 66.8, 79.0)    # PHOTO, right side
WEDGE_LEFT_N = 2                     # GUESS: the arm hides the left side in both photos
ARM_SLOT_X, ARM_SLOT_Y = 7.6, 47.2   # the arm's tongue drops into a slot in the top edge
TAB_Y, TAB_L = 20.0, 8.0              # tab of the floor in a notch of each side sheet
NOSE_Z0 = 1.2                        # under the nose, ahead of the floor sheet
NOSE_END = 85.6
NOSE_X = 13.4
NOSE_SCREW_W = 6.4
W_LEN = math.hypot(WEDGE_TIP[0] - WEDGE_TOP[0], WEDGE_TOP[1] - WEDGE_TIP[1])
W_D = ((WEDGE_TIP[0] - WEDGE_TOP[0]) / W_LEN, (WEDGE_TIP[1] - WEDGE_TOP[1]) / W_LEN)         # down the face (y, z)
W_N = (-W_D[1], W_D[0])                                                                    # outward


def wedge_z(y, depth=0.0):
    """Height of the wedge's centre face at y, `depth` square under its outer face."""
    return WEDGE_TOP[1] + (y - WEDGE_TOP[0]) * W_D[1] / W_D[0] - depth / W_N[1]


# ================================================================================================= electronics
BATTERY_ID, BAT = "lipo_2s_180", (28.0, 18.0, 10.0)
BAT_X, BAT_Y = (TOWER_X1 + IN_X) / 2, 18.8
BAT_Z = FLOOR_Z + BAT[2] / 2 + EPS
ESC_ID, ESC = "bbb_malenki_nano", (32.0, 19.0, 2.5)
ESC_Y, TAPE = 18.3, 0.05              # PHOTO: under the right lid, above the battery
SHELF_W, SHELF_T, SHELF_Y = 5.6, 1.0, (27.4, 34.3)         # ledge on the right tower that carries the board
SHELF_Z = FLOOR_Z + BAT[2] + 0.6
ESC_X = TOWER_X1 + SOFT_R + ESC[1] / 2
ESC_Z = SHELF_Z + SHELF_T + TAPE + ESC[2] / 2
SWITCH_ID = "switch_bbb_ant_rvrn2"
SW_X, SW_Y = 43.6, 16.6              # PHOTO: under the left lid by its outer edge (drawn on the right, mirrored)
SW_FACE, SW_HOLE, SW_FLANGE = 2.25, 7.5, 0.5               # CAT
SW_Z = POST_TOP - SW_FACE
SW_LEVER, SW_LEVER_AT = (6.4, 3.8), 0.25
SEAT_HALF, SEAT_RAMP = 9.8, 0.7      # half length of the lowered seats under the ears, and their sloping end
SW_BODY, SW_W = 10.6, 5.8             # CAT
