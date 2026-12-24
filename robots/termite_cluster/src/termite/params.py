"""Named dimensions (mm) of Defiant, one of the two bots of Termite Cluster.

X = robot right, Y = forward (the end whose lip rests on the floor), Z = up, Z = 0 at the axles.
Photo sizes come from a two-photo camera fit (reference/camera_fit.py), scaled so the N10 gearboxes under the clear lid
are 9 mm long: that puts the whole bot, lips included, just inside the 150 mm square.
"""
import math

# ------------------------------------------------------------------ bought parts
MOTOR_ID, ESC_ID, BATTERY_ID, SWITCH_ID = "n10_2200rpm_6v", "bbb_malenki_nano", "lipo_1s_300", "switch_slide_12x4"
MOTOR_FACE, MOTOR_BACK = 10.55, 10.55      # from the motor origin to the gearbox face / can end
SHAFT_SLOT = 3.8                  # shaft drops in from above
GEARBOX_L, GEARBOX_W, MOTOR_H = 9.1, 12.0, 10.0
SHAFT_D, SHAFT_FLAT, BOSS_D = 3.0, 1.0, 4.0                   # flat height above the axis
BAT_L, BAT_W, BAT_H, BAT_PORT = 30.0, 13.0, 8.0, 8.5
ESC_L, ESC_W, ESC_H = 32.0, 19.0, 2.5
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0

# ------------------------------------------------------------------ general
RUN_GAP = 1.3                    # wheel to anything fixed
FIT = 0.15                       # printed pocket clearance per side
WALL = 1.2
FLOOR = 0.9
BITE = 0.1                        # overlap that merges two solids
THROUGH = 20.0                    # cutter length that clears the bot's height
FILLET = 1.2
IN_R = 1.05                       # inside corners

# ------------------------------------------------------------------ central body
BODY_X, BODY_Y = 27.5, 43.3       # half sizes
BODY_Z0, BODY_Z1 = -MOTOR_H / 2 - 0.1 - FLOOR, 6.1
DECK_Z = BODY_Z0 + FLOOR
LID_Z = MOTOR_H / 2 + FIT         # underside of the lid
LID_T = 0.5
LID_GAP = 0.15
LID_X, LID_Y = BODY_X - WALL - LID_GAP, BODY_Y - WALL - LID_GAP         # half sizes (camera fit gives 25.2 x 41.6)

WINDOW_R = 2.0                    # floor windows: corner radius
WINDOW_RIB = 5.0                  # floor left between two windows
MOTOR_WINDOW = (10.0, 6.5)        # floor opening under each motor, the case still rests on its rim

# ------------------------------------------------------------------ drive
MOTOR_X = LID_X - FIT - MOTOR_FACE          # gearbox face stays under the lid
MOTOR_Y = 34.6
WHEEL_R, HUB_R, HUB_RIM_R = 10.0, 7.0, 7.9
WHEEL_W, TYRE_W = 7.8, 6.0
WHEEL_X = BODY_X + 1.0 + WHEEL_W / 2
BLOCKS, SLOT_W, SLOT_DEPTH = 10, 1.0, 1.3
HUB_WALL, HUB_BOSS_R = 1.2, 3.2

# ------------------------------------------------------------------ wheel frames
FRAME_X = 40.4                    # half width over the rails
RAIL_T = 1.6
RAIL_X = FRAME_X - RAIL_T
CROSS_T = 5.4                     # block that joins each rail to the body
SKIN = 1.0
# front frame: its lip rests on the floor
F_END_Y, F_END_Z0, F_END_Z1 = 13.5, BODY_Z0, 2.4
F_TOP_Y, F_TOP_Z = 47.4, 3.0
F_TIP_Y, F_TIP_Z0, F_TIP_Z1 = 54.0, BODY_Z0, -3.6
F_LOW_Y = BODY_Y                  # belly skin runs back into the body
# rear frame: the same wedge the other way up, so the bot also works inverted
R_END_Y, R_END_Z0, R_END_Z1 = 11.0, BODY_Z0, 2.2
R_PANEL_Y, R_PANEL_Z = 50.8, 5.4
R_TIP_Y, R_TIP_Z0, R_TIP_Z1 = 62.0, 4.4, 6.8
R_LOW_Y, R_LOW_Z, R_LOW_FLAT = 47.0, BODY_Z0, 1.2

# ------------------------------------------------------------------ lips: clear PC sheet in a slot, two cross pins each
LIP_T = 0.5
LIP_X = 41.0                      # half width at the joint
LIP_FLARE = 1.5                   # wider at the edge
LIP_IN_F, LIP_IN_R = 8.2, 10.4      # length inside the slot
SLOT_GAP = 0.1
LIP_FLOOR = 0.4                   # edge above the floor
F_LIP_Y, F_LIP_Z = 73.5, -WHEEL_R + LIP_FLOOR + LIP_T / 2
F_SLOT_Z = F_TIP_Z0 + 1.2
R_LIP_Y, R_LIP_Z = 73.5, 9.2
R_SLOT_Z = R_TIP_Z0 + 1.0
F_LIP_A = math.degrees(math.atan2(F_SLOT_Z - F_LIP_Z, F_LIP_Y - F_TIP_Y))
R_LIP_A = math.degrees(math.atan2(R_LIP_Z - R_SLOT_Z, R_LIP_Y - R_TIP_Y))
# each sheet is pinned in its slot by two steel pins pressed in from below
PIN_X, PIN_D, PIN_L, PIN_PRESS = 20.0, 2.0, 5.0, 0.05
PIN_IN_F, PIN_IN_R = 5.8, 7.8                  # from the tip, along the sheet
PIN_LOW_F, PIN_LOW_R = 2.2, 3.2                # pin below the sheet's mid-plane
PIN_BLOCK = 5.0
M2_CLEAR, M2_PILOT = 2.3, 1.6


def lip_in(front):
    """(tongue length inside the slot, pin distance from the bar's tip, pin length below the sheet)."""
    return (LIP_IN_F, PIN_IN_F, PIN_LOW_F) if front else (LIP_IN_R, PIN_IN_R, PIN_LOW_R)

# ------------------------------------------------------------------ lid screws
LID_SCREW_Y, LID_SCREW_L = LID_Y - 4.7, 6.0
LID_BOSS_L, LID_BOSS_H = 6.8, 7.0

# ------------------------------------------------------------------ electronics (photo: battery and switch left, receiver right)
POST_T = 1.2
CAN_STOP = 4.0                    # can-end ribs sit this far off the axis, clear of the terminals
ESC_X, ESC_Y, ESC_Z = LID_X - FIT - POST_T - ESC_W / 2, 0.0, LID_Z - 0.1 - ESC_H / 2
BAT_X, BAT_Y, BAT_Z = -5.0, 0.0, LID_Z - 0.1 - BAT_H / 2
SW_X, SW_Y, SW_Z = -BODY_X + WALL + SW_W / 2 + 2.5, 11.0, LID_Z - 0.1 - SW_H / 2
SW_HOLE_L, SW_HOLE_W, SW_HOLE_DY = 8.0, 4.4, 2.6     # open over the slider, the lid still holds the other end

# ------------------------------------------------------------------ stickers on the lid
# Read off photo aws69 squared up on the lid's four corners; u right and v up as the reader in front of the bot sees them.
FILM_T = 0.1
KNIFE_R = 0.12, 0.14, 0.11, 0.17, 0.2, 0.1            # corner radii a knife can follow, best first
RELIEF_TURN = 24.0                                    # degrees; what the sheet cutting check still calls a corner
CORNER_TURN, MIN_EDGE, SAME = 12.0, 0.052, 1e-4         # degrees that count as a corner, shortest edge left, one point
STICKER_U = -SW_X - SW_HOLE_W / 2 - 2 * SLOT_GAP      # half width, up to the switch opening
STICKER_V0, STICKER_V1 = -32.0, 11.0
FACE_AT, FACE_R = (0.0, -10.0), 15.0
BITE_AT, BITE_R = (16.6, -4.6), 10.0                  # piece the saw has cut out of the face
SAW_AT, SAW_R, SAW_ROOT_R, SAW_HUB_R, SAW_TEETH = (3.5, -9.5), 10.6, 8.6, 7.2, 16
EYE_U, EYE_V, EYE = (-5.1, 3.9), -6.0, (1.35, 2.3)
SMILE_U, SMILE_END, SMILE_LOW, SMILE_W = -0.7, (9.4, -15.0), -21.6, 0.8
TICK, TICK_W = (1.6, 0.45), 0.6                       # crease across each end of the smile
WORD_SIZE, WORD_GAP = 5.0, 1.0
TEAM_R, TEAM_A = 18.4, 123.0                          # circle through the letters' middles, angle of the word's middle
TERMITE_R, TERMITE_A = 17.7, 295.0
LABEL_U, LABEL_V, LABEL_H, LABEL_R = 24.7, 18.7, 13.2, 2.0
NAME, NAME_SIZE = ("Termite Cluster", "Defiant"), 4.6
NAME_U, NAME_V = 1.2, (22.6, 17.2)
