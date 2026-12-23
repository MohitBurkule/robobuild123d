"""Named dimensions (mm) of Defiant, one of the two bots of Termite Cluster.

X = robot right, Y = forward (the end whose lip rests on the floor), Z = up, Z = 0 at the axles.
Photo sizes come from a two-photo camera fit (reference/landmarks.py), scaled so the N10 gearboxes under the clear lid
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
BODY_Z0, BODY_Z1 = -MOTOR_H / 2 - 0.1 - FLOOR, 6.2
DECK_Z = BODY_Z0 + FLOOR
LID_Z = MOTOR_H / 2 + FIT         # underside of the lid
LID_T = 0.5
LID_GAP = 0.15
LID_X, LID_Y = 25.2, BODY_Y - WALL - LID_GAP         # half sizes (camera fit)

WINDOW_R = 2.0                    # floor windows: corner radius
WINDOW_RIB = 5.0                  # floor left between two windows
MOTOR_WINDOW = (14.0, 8.0)        # floor opening under each motor, the case still rests on its rim

# ------------------------------------------------------------------ drive
MOTOR_X = BODY_X - WALL - MOTOR_FACE - 0.05
MOTOR_Y = 34.6
WHEEL_R, HUB_R, HUB_RIM_R = 10.0, 7.0, 7.9
WHEEL_W, TYRE_W = 7.8, 6.0
WHEEL_X = BODY_X + 1.0 + WHEEL_W / 2
BLOCKS, SLOT_W, SLOT_DEPTH = 10, 1.0, 1.3
HUB_WALL, HUB_BOSS_R = 1.2, 3.2

# ------------------------------------------------------------------ wheel frames
FRAME_X = 40.4                    # half width over the rails
RAIL_T = 2.0
RAIL_X = FRAME_X - RAIL_T
CROSS_T = 6.0                     # block that joins each rail to the body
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

# ------------------------------------------------------------------ lips: clear PC sheet in a slot, two cross screws each
LIP_T = 0.5
LIP_X = 41.0                      # half width at the joint
LIP_FLARE = 1.5                   # wider at the edge
LIP_IN_F, LIP_IN_R = 7.6, 11.0      # length inside the slot
SLOT_GAP = 0.1
LIP_FLOOR = 0.4                   # edge above the floor
F_LIP_Y, F_LIP_Z = 73.5, -WHEEL_R + LIP_FLOOR + LIP_T / 2
F_SLOT_Z = F_TIP_Z0 + 1.2
R_LIP_Y, R_LIP_Z = 73.5, 9.2
R_SLOT_Z = R_TIP_Z0 + 0.9
F_LIP_A = math.degrees(math.atan2(F_SLOT_Z - F_LIP_Z, F_LIP_Y - F_TIP_Y))
R_LIP_A = math.degrees(math.atan2(R_LIP_Z - R_SLOT_Z, R_LIP_Y - R_TIP_Y))
LIP_SCREW_X = 20.0
LIP_BOSS_W = 6.4
LIP_SCREW_IN_F, LIP_SCREW_IN_R = 5.4, 8.4        # screw from the tip, along the sheet
M2_CLEAR, M2_PILOT, M2_HEAD_D, M2_HEAD_H = 2.3, 1.6, 3.8, 1.3
BOSS_R = 3.0
LIP_SCREW_L = 5.0
HEAD_SKIN_F, HEAD_SKIN_R = 0.8, 2.2          # print between the screw head and the slot


def lip_head_z(front):
    """Screw head seat below the sheet's mid-plane, in the lip frame."""
    return -LIP_T / 2 - SLOT_GAP - (HEAD_SKIN_F if front else HEAD_SKIN_R)

# ------------------------------------------------------------------ lid screws
LID_SCREW_Y, LID_SCREW_L = LID_Y - 3.3, 5.0
LID_BOSS_L, LID_BOSS_H = 5.6, 7.0

# ------------------------------------------------------------------ electronics (photo: battery and switch left, receiver right)
POST_T = 1.2
CAN_STOP = 4.0                    # can-end ribs sit this far off the axis, clear of the terminals
ESC_X, ESC_Y, ESC_Z = LID_X - FIT - POST_T - ESC_W / 2, 0.0, LID_Z - 0.1 - ESC_H / 2
BAT_X, BAT_Y, BAT_Z = -5.0, 0.0, LID_Z - 0.1 - BAT_H / 2
SW_X, SW_Y, SW_Z = -BODY_X + WALL + SW_W / 2 + 2.5, 11.0, LID_Z - 0.1 - SW_H / 2
SW_HOLE_L, SW_HOLE_W, SW_HOLE_DY = 8.0, 4.4, 2.6     # open over the slider, the lid still holds the other end


def lip_in(front):
    """(tongue length inside the slot, screw distance from the bar's tip)."""
    return (LIP_IN_F, LIP_SCREW_IN_F) if front else (LIP_IN_R, LIP_SCREW_IN_R)
