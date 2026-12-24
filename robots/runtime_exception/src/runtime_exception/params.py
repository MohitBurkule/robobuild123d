"""Runtime Exception numbers: X robot right, Y forward, Z up, floor Z = 0, arm shut. Units mm and degrees.

PHOTO: solved from the four wiki photos (aws69, 70, 72, 74) with one pinhole camera per photo, see SOLVE.md.
CAT: catalogue. Everything else is a relation or a print / fit rule.
"""
import math

from robot.cad.parts_lib import catalog_size as size


MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID, INSERT_ID = "malenki_nano", "switch_bbb_ant_rvrn2", "heatset_m2"
BLACK, CLEAR, METAL, STEEL_C, FOAM = "#26282b", "#a9d3bd", "#b9b4a8", "#9a9da0", "#6a625b"

# ---------------------------------------------------------------------------------------- print and fit rules
EPS = 0.05
ROOT = 0.5                      # how far an added feature runs into the wall or floor it grows from
REACH = 6.0                     # overshoot of an open cut
FAR = 80.0                      # half-space cutter
WALL, FLOOR_T = 1.6, 1.0
FIT = 0.2                       # printed part next to a printed or bought part
SNUG, LIFT = 0.5, 0.42          # room beside and below a square bought part: its corner clears the rounded roots
RUN = 0.8                       # moving next to fixed
BLEND, ROOT_R = 1.2, 1.05       # inside corners seen from above, all the other inside corners
KEY_DIGITS = 3                  # position match of edges, 1 um
POST_T = 1.8                    # free-standing posts and stops
CUT_GAP = 0.4                   # clear sheet to the edges round it
M2_CLEAR, M2_HEAD = 2.4, 3.5
INSERT_R, INSERT_L, BOSS_R = 1.45, 3.0, 3.2
SCREW_L, SCREW_LONG, SCREW_CAP, SCREW_CLIP = 4.0, 5.0, 6.0, 6.0

# ---------------------------------------------------------------------------------------- body (PHOTO)
BODY_HW, REAR_Y = 49.1, -24.7   # over the clear guard; the side clips of aws72 / aws74 have to fit the 4 inch cube too
SHOULDER_Y = 12.3               # the side turns into the front chamfer
NOSE_X, NOSE_Y = 28.5, 39.0     # low front edge of the tub
BELLY_Z, PLATE_Z1 = 1.5, 15.9
PLATE_T, GUARD_T = 1.0, 1.0     # clear polycarbonate
PLATE_Z0 = PLATE_Z1 - PLATE_T
DECK_Z = BELLY_Z + FLOOR_T
TUB_HW, TUB_REAR = BODY_HW - GUARD_T, REAR_Y + GUARD_T
FRONT_WALL = 29.2               # outer face of the wall behind the hinge


def chamfer_x(y, inset=0.0):
    """Half width of the front chamfer line at `y`."""
    k = (TUB_HW - NOSE_X) / (NOSE_Y - SHOULDER_Y)
    return TUB_HW - (y - SHOULDER_Y) * k - inset * math.hypot(1, k)


# ---------------------------------------------------------------------------------------- wheels and motors
WHEEL_R, WHEEL_W = 12.0, 7.6                                    # PHOTO
AXLE_Y, AXLE_Z = -10.6, WHEEL_R                                 # PHOTO (-9 +- 2)
WHEEL_X0 = 39.2                                                 # PHOTO, inner face
WHEEL_X = WHEEL_X0 + WHEEL_W / 2
TYRE_EDGE = 0.8
HUB_R, RIM_T, HUB_BOSS_R, WEB_T = 8.0, 1.6, 3.4, 2.0
SHAFT_R, FLAT_Z, BORE_FIT = 1.5, 1.0, 0.0                       # CAT: 3 mm D shaft
MOTOR_FACE, MOTOR_BACK, MOTOR_PORT = 11.25, -12.75, -12.75      # CAT: gearbox face, terminal end
MOTOR_W, MOTOR_H, GEARBOX_L, NOSE_R = 12.0, 10.0, 9.0, 2.0      # CAT
WAIST_HW = WHEEL_X0 - 1.2                                       # tub between the wheels
MOTOR_X = WAIST_HW - WALL - MOTOR_FACE
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
WELL_Y = AXLE_Y + WHEEL_R + 1.0                                 # rear face of the front half, clear of the tyre
MOTOR_Y0, MOTOR_Y1 = AXLE_Y - MOTOR_W / 2, AXLE_Y + MOTOR_W / 2
CAP_T, CAP_GAP, CAP_X0 = 1.2, 0.32, 21.9
CAP_EAR = 2.6                                                   # screw centre to the strap's end
CAP_X1 = WAIST_HW
CAP_SCREW_X = 35.3
CAP_COL = 2.4                                                   # screw centre to the inner face of its column
CAP_SCREW_OUT = CAP_GAP + CAP_T + ROOT_R + FIT + M2_HEAD / 2                   # head clears the root of the strap
CAP_SCREW_YF, CAP_SCREW_YR = MOTOR_Y1 + CAP_SCREW_OUT, MOTOR_Y0 - CAP_SCREW_OUT

# ---------------------------------------------------------------------------------------- flipper arm (PHOTO)
RAIL_X0, RAIL_X1 = 7.6, 21.2
RAIL_X = (RAIL_X0 + RAIL_X1) / 2
RAIL_TOP, RAIL_FRONT, RAIL_KINK = 20.7, 27.0, -18.0
TAIL_Y, TAIL_TOP, TAIL_FLAT = -22.5, 24.4, 1.2
RAIL_Z0 = PLATE_Z1 + 0.1                                        # the shut arm rests on the plate
SHEET_ROW_X, SHEET_ROW_Y = 16.9, (14.5, 2.2, -10.2)
HOLE_ROW_X, HOLE_ROW_R = 10.9, 1.0                              # PHOTO: spare inner hole row (aws72)
WINDOW_X1, WINDOW_Y0 = 5.6, 5.0                                 # PHOTO: opening of the clear plate between the rails (aws72)
PIVOT_Y, PIVOT_Z = 33.0, 8.0                                    # hinge pin
PIN_R, BARREL_R = 1.0, 3.4
PIN_X = 26.5
ARM_TRAVEL = 33.0
FRONT_Y, FRONT_Z = 30.8, 19.6                                   # top edge of the plough
TIP_GAP = 0.65
PLOUGH_T, BEND_R = 1.0, 2.5
SLOPE = math.radians(32.0)
SY, SZ = math.cos(SLOPE), -math.sin(SLOPE)                      # down the slope
NY, NZ = math.sin(SLOPE), math.cos(SLOPE)                       # out of the slope
PLOUGH_LEN = (FRONT_Z - PLOUGH_T * NZ - TIP_GAP) / -SZ
FOLD_X, FOLD_DEG = 31.8, 35.0
SIDE_LEN, SIDE_EDGE = 24.0, 7.5
PAD_T, PAD_LEN, WEB_S = 4.6, 12.6, 5.0                          # screw pad; the web between the pads starts at WEB_S
FRONT_SCREW_S = 8.6                                             # from the top edge, along the slope
FRONT_SCREW_X = (10.6, 16.9)
FORK_T, FORK_X0, FORK_X1, FORK_LEN = 2.0, 6.4, 21.4, 34.0

# ---------------------------------------------------------------------------------------- top sheet (PHOTO)
SHEET_T = 0.8
SHEET_REAR, SHEET_HW, SHEET_NOTCH_Y = -18.0, 34.0, 6.6
SHEET_WING_X, SHEET_WING_Y = 49.0, 14.0
SHEET_FRONT_X, SHEET_FRONT_Y = 35.5, 26.2

# ---------------------------------------------------------------------------------------- servo linkage
SERVO_L, SERVO_W, SERVO_H = size(SERVO_ID)                      # L over the ears
SERVO_CASE = 23.0                                               # CAT
EAR_Z, EAR_T = 6.9, 2.5                                         # CAT
SERVO_FACE = -9.0
SERVO_X = SERVO_FACE - SERVO_H / 2
SERVO_Y = FRONT_WALL - 1.1 - SNUG - SERVO_L / 2
SERVO_Z = DECK_Z + LIFT + SERVO_W / 2
SHAFT_Y = SERVO_Y + (SERVO_CASE - SERVO_W) / 2                  # CAT: output axis 5.5 off centre
EAR_X = SERVO_X + EAR_Z
LEVER_X0, LEVER_X1 = -RAIL_X0, -4.4                             # fin under the left rail that the horn lifts
LEVER_Z, LEVER_REAR = 13.8, 1.0
HORN_X0, HORN_X1 = SERVO_FACE + 0.2, LEVER_X1
HORN_R, HORN_ROLL, HORN_HUB_R = 12.5, 1.7, 3.2
HORN_REST = math.degrees(math.asin((LEVER_Z - 0.1 - HORN_ROLL - SERVO_Z) / HORN_R))


def lift_at(alpha):
    """Arm angle (deg) with the horn at `alpha` deg above the rear horizontal: roller tangent to the lever."""
    dy = SHAFT_Y - HORN_R * math.cos(math.radians(alpha)) - PIVOT_Y
    dz = SERVO_Z + HORN_R * math.sin(math.radians(alpha)) - PIVOT_Z
    return math.degrees(math.acos((LEVER_Z - PIVOT_Z - HORN_ROLL) / math.hypot(dy, dz)) - math.atan2(-dy, dz))


HORN_TRAVEL = next(a for a in range(20, 130) if lift_at(HORN_REST + a) >= ARM_TRAVEL)

# ---------------------------------------------------------------------------------------- electronics
BAT_L, BAT_W, BAT_H = size(BATTERY_ID)
BAT_X, BAT_Y = 22.5, 12.3
BAT_Z = DECK_Z + LIFT + BAT_H / 2                                 # low: 3 mm under the moving arm
BAT_PAD = 16.0, 10.0                                            # foam block between the pack and the plate
ESC_L, ESC_W, ESC_H = size(ESC_ID)
ESC_PAD, ESC_PAD_Y = (9.0, 8.0), -15.5                          # block between the board and the plate
ESC_X, ESC_Y, ESC_Z = 0.0, TUB_REAR + WALL + SNUG + ESC_W / 2, DECK_Z + LIFT + ESC_H / 2      # against the rear wall
SW_FLANGE_L, SW_FLANGE_T, SW_FLANGE_Z = 20.0, 0.5, 1.75         # CAT
SW_HOLE, SW_LEVER = 7.5, 5.45  # CAT
SW_MARGIN = 1.2
SW_X = MOTOR_X + MOTOR_FACE - GEARBOX_L - SNUG - WALL - SW_MARGIN - SW_FLANGE_L / 2      # clear of the motor cradle
SW_BLOCK_Y0, SW_BLOCK_Y1 = ESC_Y + ESC_W / 2 + SNUG, BAT_Y - BAT_W / 2 - SNUG           # stops the board and the pack too
SW_Y = (SW_BLOCK_Y0 + SW_BLOCK_Y1) / 2
SW_SEAT = BELLY_Z + 0.5 + SW_LEVER - SW_FLANGE_Z - SW_FLANGE_T                          # lever tip stays 0.5 mm inside the belly
SW_Z = SW_SEAT + SW_FLANGE_Z + SW_FLANGE_T
SW_SLOT = 10.0, 5.0             # finger slot in the belly round the lever

# ---------------------------------------------------------------------------------------- screws in the tub
INSERT_BORE = INSERT_L + 0.6
CAP_BORE = SCREW_CAP - PLATE_T - CAP_T + 0.6
PLATE_SCREWS = [(35.4, 25.1), (44.4, 8.4)]
CAP_SCREWS = [(CAP_SCREW_X, CAP_SCREW_YF), (CAP_SCREW_X, CAP_SCREW_YR)]
GUARD_SIDE = ((8.4, 4.7), (8.4, 9.0))         # PHOTO: (y, z), two screws one above the other (aws74)
CLIP_T, CLIP_BEVEL = 1.6, 1.0
CLIP = ((11.6, 2.0), (11.6, 14.2), (3.6, 14.8), (0.6, 8.6), (4.4, 2.0))          # PHOTO: (y, z) of the black side clip
GUARD_REAR = (25.0, 11.2)       # (x, z)
GUARD_Z0, GUARD_Z1, GUARD_Y1 = 1.4, 15.3, SHOULDER_Y - 0.3
GUARD_BEND = 2.0
SIDE_BLOCK = 7.4                # depth of the corner block both corner screws go into
LUG_X0, LUG_X1 = RAIL_X1 + 0.4, RAIL_X1 + 4.0
LUG_TOP = 4.0                   # lug above the pin, at the front wall
FIN_WINDOW = 0.6                # room round the lever fin where it crosses the front wall
FIN_TOP = RAIL_TOP - 1.0
