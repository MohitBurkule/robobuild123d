"""For Box Sake numbers: X robot left (image right is -X), Y forward, Z up, floor Z = 0. Units mm and degrees.

PHOTO: solved from the one wiki photo (aws71) with a pinhole camera, see SOLVE.md. CAT: catalogue.
Everything else is a relation or a print / fit rule. Swap a bought part by its catalogue id: the floor, the shell and the
spec follow (robot/cad/chassis).
"""
import math

from robot.cad.chassis import Gearmotor, Pack

MOTOR_ID, BATTERY_ID, ESC_ID = "n10_2200rpm_6v", "lipo_2s_180", "malenki_nano"
SWITCH_ID, INSERT_ID = "switch_bbb_ant_rvrn2", "heatset_m2"
MOT, PACK, BOARD = Gearmotor.of(MOTOR_ID), Pack.of(BATTERY_ID), Pack.of(ESC_ID)
CLEAR, INNER, FOAM, RIM, STEEL_C = "#b4b8bb", "#8f9499", "#26282b", "#3a3d42", "#c9ccd0"

# ---------------------------------------------------------------------------------------- print and fit rules
EPS = 0.05
ROOT = 0.5                      # how far an added feature runs into the wall or floor it grows from
SKIN, DECK_T, RIB = 1.6, 1.6, 1.2
FIT = 0.2                       # printed part next to a printed part
SNUG, LIFT = 0.35, 0.55         # room beside and below a square bought part
RUN = 0.8                       # moving next to fixed
BLEND, ROOT_R = 1.2, 1.05       # inside corners along Z, all the other inside corners
APART = 2.5                     # features closer than this would leave no room for their two fillets

# ---------------------------------------------------------------------------------------- outline (PHOTO)
BODY_HW = 35.8                  # flat top between the wheels
TOP_Z, BELLY_Z = 16.5, 1.2
CREASE_Y = 1.6                  # flat top folds into the front slope
TIP_Y, TIP_Z, TIP_T = 21.0, 0.6, 0.9        # leading edge, worn blunt
TAB_HW = 45.2                   # side blocks between the wheels
NOSE_HW, NOSE_LEAN = 50.6, 0.36 # half width at the floor; the ends lean in going up (dx/dz)
NOSE_R, TAB_R, PLAN_R, BACK_R = 4.0, 1.2, 2.0, 1.0
SLOPE = (TOP_Z - TIP_Z - TIP_T) / (TIP_Y - CREASE_Y)                    # dz/dy
SLOPE_LEN = math.hypot(1, SLOPE)
LIP_Y = 18.0                    # solid lip ahead of this drops from the belly to the tip

# ---------------------------------------------------------------------------------------- wheels and motors
WHEEL_R, WHEEL_W, WHEEL_X0 = 9.5, 9.4, 36.9                     # PHOTO
AXLE_Z, AXLE_FY, AXLE_RY = WHEEL_R, -5.0, -38.9                 # PHOTO
AXLES = (AXLE_FY, AXLE_RY)
WHEEL_X = WHEEL_X0 + WHEEL_W / 2
TYRE_EDGE = 2.0
HUB_R, RIM_T, HUB_BOSS_R, WEB_T = 6.4, 1.3, 3.2, 2.0
SHAFT_R, FLAT_Z = MOT.shaft_r, MOT.flat
MOTOR_W, MOTOR_H = MOT.width, MOT.height                        # lying flat
SHAFT_ROOM = 2.3                                                # slot half width round the shaft and its collar
MOTOR_X = BODY_HW - SKIN - 2 * SNUG - FIT - MOT.face              # square gearbox edges stay clear of the rounded wall roots
SADDLE_L = 10.8                                                 # length of the cradle, from the wall inward: gearbox and end of the can
SADDLE_X = MOTOR_X + MOT.face - SADDLE_L
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
TAB_Y1 = AXLE_FY - WHEEL_R - RUN                                # side blocks fill the space between the tyres
TAB_Y0 = AXLE_RY + WHEEL_R + RUN
NOSE_Y0 = AXLE_FY + WHEEL_R + RUN
REAR_Y = AXLE_RY - MOTOR_W / 2 - SNUG - FIT - SKIN

# ---------------------------------------------------------------------------------------- base and shell
DECK_Z = BELLY_Z + DECK_T
FLOOR_Y1 = CREASE_Y + (TOP_Z - (SKIN + FIT) * SLOPE_LEN - BELLY_Z - TIP_T) / SLOPE     # blunt front edge of the floor
CEIL_Z = MOTOR_TOP + FIT                                        # the thick top itself holds the gearboxes down
TOP_EXTRA = TOP_Z - SKIN - CEIL_Z
TOP_INSET = (TAB_R + SKIN) / 2                                  # the lid plate ends inside the skin: clear of its rounded edge and of the inner wall faces
ROW_Y = (AXLE_FY + AXLE_RY) / 2                                 # battery and board sit between the motor rows
ROW_HW = (AXLE_FY - AXLE_RY) / 2 - MOTOR_W / 2 - SNUG - RIB      # faces of the cradle ribs: the pack fits exactly between them

M2_CLEAR, M2_HEAD, M2_K = 2.4, 3.5, 1.3
INSERT_R, INSERT_L, BOSS_R = 1.45, 3.0, 3.0

# dome screws on 5 mm washers (PHOTO heads 5 mm wide at x +-33, y -11.5 and -32.5: moved to the nearest spot clear of the gearboxes)
WASHER_R, WASHER_BORE, WASHER_T = 2.5, 1.2, 0.5                 # laser cut from stock sheet
DOME_L = 12.0
DOME_X = BODY_HW - SKIN - FIT - BOSS_R - RIB / 2                 # bore clear of the bevel under the shell's post
DOME_DY = (AXLE_FY - AXLE_RY) / 2 - MOTOR_W / 2 - SNUG - BOSS_R
DOMES = [(DOME_X, ROW_Y + DOME_DY), (DOME_X, ROW_Y - DOME_DY)]
DOME_BOSS_Z = TOP_Z + WASHER_T - DOME_L + 0.2 + INSERT_L        # the tip shows 0.2 mm below the insert

# front screws sit deep in the two holes of the slope (PHOTO)
CSK_R, CSK_K = 1.9, 1.2                                         # ISO 14581 M2
FRONT_L = 6.0
HOLE_X, HOLE_Y, HOLE_R, HOLE_WALL = 19.6, AXLE_FY + MOTOR_W / 2 + SNUG + BOSS_R + 0.9, 2.1, 1.0
FRONT_BOSS_Z = 5.6
SEAT_T = 2.7
RIM_R = 0.4                     # broken edge round each hole
FRONT_HEAD_Z = FRONT_BOSS_Z + SEAT_T                            # top of the countersunk head

# ---------------------------------------------------------------------------------------- electronics
BAT_L, BAT_W, BAT_H = PACK.size
ESC_L, ESC_W, ESC_H = BOARD.size
LANE = DOME_X - BOSS_R - SNUG                                   # half width free between the bosses
BAT_X, BAT_Y, BAT_Z = -(LANE - BAT_L / 2), ROW_Y, DECK_Z + LIFT + BAT_H / 2
ESC_X, ESC_Y, ESC_Z = LANE - ESC_L / 2, ROW_Y, DECK_Z + LIFT + ESC_H / 2
PACK_STOP, MOTOR_STOP = BAT_L / 8, MOTOR_W / 6                   # half width of the stop behind the pack and behind a motor's can
STOPS_X = (APART - SADDLE_X, SADDLE_X - APART)                  # the pack's and the board's cheeks end here, clear of the motor cradles
BOARD_X0 = ESC_X - ESC_L / 4
BAT_PAD, ESC_PAD = (16.0, 10.0), (9.0, 8.0)
SW_FLANGE_L, SW_FLANGE_W, SW_FLANGE_T, SW_FLANGE_Z = 20.0, 5.8, 0.5, 1.75   # CAT
SW_HOLE, SW_LEVER, SW_BACK, SW_PINS = 7.5, 5.45, 5.75, 3.5      # CAT, the last two: end and half length of the row of pins
SW_MARGIN, SW_SCREW_L = 1.2, 4.0
SW_X, SW_Y = 0.0, ROW_Y + BAT_W / 2 + SNUG + SW_MARGIN + SW_FLANGE_L / 2
SW_SEAT = BELLY_Z + 0.5 + SW_LEVER - SW_FLANGE_Z - SW_FLANGE_T  # lever tip stays 0.5 mm inside the belly
SW_Z = SW_SEAT + SW_FLANGE_Z + SW_FLANGE_T
SW_BLOCK_W = 7.6
SW_SLOT = 5.0, 10.0             # finger slot in the belly round the lever
