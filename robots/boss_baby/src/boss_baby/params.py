"""Boss Baby dimensions, mm. X = robot right, Y = forward, Z = up, Z 0 = wheel axle.

The sizes marked (photo) come from a pinhole camera solve on 25 marked points of reference/boss_baby.aws72.webp
(residual 1 to 2 mm); scale from the 138 mm overall width."""
import math

# ---- pods
POD_X0, POD_X1 = 14.4, 69.0          # inner and outer side (photo)
POD_Y = 30.0                         # half depth (photo: 59 deep)
TOP_Z, BELLY_Z = 11.0, -8.0          # lid top, underside (photo)
WALL, LID_T = 1.4, 2.0
FLOOR_Z = BELLY_Z + WALL
LID_Z0 = TOP_Z - LID_T
CORNER_R, CORNER_R_BIG = 1.5, 4.5    # pod corners; the left pod's rear outer corner is rounder (photo)
FIT = 0.25                           # per side round bought parts

# ---- drive
WHEEL_R, WHEEL_W = 11.0, 8.0
FLOOR = -WHEEL_R
WHEEL_X, WHEEL_Y = 57.0, -14.0       # (photo)
SLOT_W, SLOT_L = WHEEL_W + 2.4, 2 * WHEEL_R + 2.6
HUB_R, RIM_R, WEB_T = 4.0, 8.0, 3.0   # wheel: hub, inside of the rim, web
MOTOR_LEN, MOTOR_W, MOTOR_H = 21.1, 10.0, 12.0
SHAFT_L, SHAFT_R = 9.0, 1.5
MOTOR_X = WHEEL_X - WHEEL_W / 2 - 2.4 - MOTOR_LEN / 2

# ---- weapon: stator on the right pod, bell to the left, disc on the bell
AXIS_Y, AXIS_Z = 8.0, 18.5           # (photo)
DISC_R, TOOTH, DISC_T, TEETH = 28.0, 2.5, 3.0, 2
WIN_R0, WIN_R1, WIN_HALF = 13.0, 22.8, 68.0   # two crescent windows (photo aws73): radii and half angle
WIN_BLEND = 2.0
PLATE_T = 5.0
PLATE_X = POD_X0 - PLATE_T           # stator seat
MOTOR_HALF = 7.4
WMOTOR_X = PLATE_X - MOTOR_HALF
BELL_X = WMOTOR_X - MOTOR_HALF       # bell face
MOTOR_R = 12.35
HUB_T, WHUB_R = 4.5, 10.5
DISC_X = BELL_X - HUB_T - DISC_T / 2
BOLT_R = 7.5
STATOR_ANG = (75.0, 195.0, 315.0)    # motor taps, angle from +Y towards +Z
BELL_ANG = (75.0, 195.0, 315.0)
M3_CLEAR, M25_CLEAR, M25_HEAD_R = 3.4, 2.9, 2.25
CSK_R = 3.0
CSK_K, CSK_GAP = 1.7, 0.12          # screw head depth, clearance round it
CUP_R = 13.5                         # round top of the stator plate (photo)
PIN_OFF = 8.9                        # lock pin: this far behind and above the axis
PIN_R = 1.5
PIN_Y, PIN_Z = AXIS_Y - PIN_OFF, AXIS_Z + PIN_OFF
PLATE_HALF = 12.0                    # half width of both uprights
UPRIGHT_T = 4.0
BEAR_R, BEAR_T = 3.5, 3.0
MSHAFT_R = 1.6                       # motor shaft as the catalog draws it
PLATE_BOLT_Y, PLATE_BOLT_Z = (0.0, 17.2), 0.5
PHASE_Y, PHASE_Z, PHASE_R = 12.6, 3.6, 2.0
FOOT_BOLT_Y = (0.0, 16.0)            # left upright, from below

# ---- rear beam joining the pods (hidden by the motor in the photo)
BEAM_Y = -21.5

# ---- lid screws, right pod; the left pod mirrors them (photo)
LID_SCREWS = ((45.5, -26.6), (18.8, -26.6), (65.6, 0.9), (45.5, 26.6))
M2_CLEAR, M2_TAP = 2.4, 1.6
LID_HEAD_R, LID_HEAD_D = 1.95, 1.3
BOSS_R, BOSS_L = 2.5, 7.5
RIB_T = 1.2

# ---- fork bracket and tines
TINE_X, TINE_T = (37.4, 45.4), 1.5   # (photo)
BR_X0, BR_X1 = 24.5, 58.5            # (photo)
BR_Z0, BR_Z1, BR_T = -5.0, 2.2, 2.4
BR_SCREW_X, BR_SCREW_Z = (27.8, 55.4), -1.2   # (photo)
LUG_T, LUG_L = 4.4, 13.8
LUG_Z0, LUG_Z1 = -8.4, 0.4
PIVOT_Y, PIVOT_Z = (POD_Y + 6.6, POD_Y + 11.0), -4.0
LUG_CBORE = 2.3
TINE_ROOT_Y0, TINE_ROOT_Y1 = POD_Y + BR_T + 0.3, POD_Y + LUG_L
TIP_Y, TIP_Z = 74.0, FLOOR + 0.5     # (photo)
STEP_AT, STEP_D = 0.72, 0.9          # notch along the tine (photo)

# ---- electronics
BAT = (36.0, 18.0, 11.0)
BAT_X, BAT_Y = -(POD_X0 + UPRIGHT_T + 0.35 + BAT[0] / 2), 13.9
BAT_Z = FLOOR_Z + 0.15 + BAT[2] / 2
RX_X, RX_Y, RX_Z = 35.0, 12.0, FLOOR_Z + 1.3
WESC_X, WESC_Y, WESC_Z = 58.6, 11.3, FLOOR_Z + 2.05
SW_X, SW_Y, SW_Z = 29.0, -28.1, 1.0

# ---- battery lead on the right lid (photo)
LEAD_X, LEAD_Y = 36.0, -25.0
LEAD_BASE = (LEAD_X, LEAD_Y, TOP_Z)
SLEEVE_A, SLEEVE_B, PLUG_B = (45.2, -18.0, 26.0), (51.9, -19.0, 43.0), (59.1, -20.0, 60.0)
LEAD_R, SLEEVE_R, PLUG_W, PLUG_H = 1.5, 3.9, 7.6, 5.6

BLACK, RED, STEEL, GREY, TYRE = "#1c1d20", "#c8202c", "#c9cdd3", "#8d9096", "#2a2b2e"


def on_axis(r, deg):
    """(y, z) of a point on a circle round the weapon axis."""
    a = math.radians(deg)
    return AXIS_Y + r * math.cos(a), AXIS_Z + r * math.sin(a)
