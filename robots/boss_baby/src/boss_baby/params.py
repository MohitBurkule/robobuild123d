"""Boss Baby dimensions, mm. X = robot right, Y = forward, Z = up, Z 0 = wheel axle.

The sizes marked (photo) come from a pinhole camera solve on 25 marked points of reference/boss_baby.aws72.webp
(residual 1 to 2 mm); scale from the 136 mm overall width."""
import math

from robot.cad.chassis import Gearmotor, Pack, Plan

# ---- bought parts, by catalogue id: the tub follows them
MOTOR_ID = "n10_2200rpm_6v"
BATTERY_ID = "lipo_2s_180_turnabot"
RECEIVER_ID = "c_malenki_nano_antweight_esc_receiver"
WEAPON_ESC_ID = "c_bbb_antweight_spinner_brushless_esc"
MOTOR = Gearmotor.of(MOTOR_ID, lying=False)
BATTERY, RECEIVER, WEAPON_ESC = Pack.of(BATTERY_ID), Pack.of(RECEIVER_ID), Pack.of(WEAPON_ESC_ID, 270)

# ---- pods
POD_X0, POD_X1 = 14.4, 67.8          # inner and outer side (photo)
POD_Y = 30.0                         # half depth (photo: 59 deep)
TOP_Z, BELLY_Z = 11.0, -8.0          # lid top, underside (photo)
WALL, LID_T = 1.4, 2.0
FLOOR_Z = BELLY_Z + WALL
LID_Z0 = TOP_Z - LID_T
CORNER_R, CORNER_R_BIG = 1.5, 6.0    # pod corners; the left pod's rear outer corner is rounder (photo)
FIT = 0.25                           # per side round bought parts
FIT_END = 0.1                        # at the ends of a gearmotor

# ---- drive
WHEEL_R, WHEEL_W = 11.0, 8.0
FLOOR = -WHEEL_R
WHEEL_X, WHEEL_Y = 57.0, -14.0       # (photo)
SLOT_W, SLOT_L, SLOT_R = WHEEL_W + 2.4, 2 * WHEEL_R + 2.6, 1.2
HUB_R, RIM_R, WEB_T = 4.0, 8.0, 3.0   # wheel: hub, inside of the rim, web
SHAFT_R, SHAFT_FLAT, BORE_SQUEEZE = MOTOR.shaft_r, MOTOR.flat, 0.1   # gearmotor shaft: radius, axis to flat; press fit of the hub
TREADS, TREAD_W, TREAD_D = 30, 1.1, 0.6             # tyre ribs
SHAFT_GAP = 2.2                      # half width of the slot for the shaft
WELL_X = WHEEL_X - SLOT_W / 2        # inner side of the wheel well
MOTOR_X = WELL_X - WALL - 2 * FIT_END - MOTOR.face
CHEEK_GAP = 2.4                      # between the cheeks and the wall in front of the motor, both with round feet
WELL_R = 2.0                         # corner of the well in the slot's corner: more than SLOT_R, so that the slot alone shapes it
SEAT_W = 8.0                         # the motor stands on this much, between the round feet of its cheeks
CAN_STOP = (1.2, 3.0)                # stop behind the can: thickness, how far its top is below the terminals' axis

# ---- weapon: stator on the right pod, bell to the left, disc on the bell
AXIS_Y, AXIS_Z = 8.0, 19.3           # (photo)
DISC_R, TOOTH, DISC_T, TEETH = 29.0, 3.2, 3.0, 2
WIN_R0, WIN_R1, WIN_HALF = 12.5, 23.3, 71.0   # two crescent windows (photo aws73): radii and half angle
WIN_BLEND, TOOTH_R = 2.0, 0.8
PLATE_T = 5.4
PLATE_X = POD_X0 - PLATE_T           # stator seat
MOTOR_HALF = 7.4
WMOTOR_X = PLATE_X - MOTOR_HALF
BELL_X = WMOTOR_X - MOTOR_HALF       # bell face
MOTOR_R = 12.35
HUB_T, WHUB_R = 4.1, 10.5
DISC_X = BELL_X - HUB_T - DISC_T / 2
BOLT_R = 7.5
STATOR_ROLL = 15.0                   # motor turned on its mount: every stator screw head stays above the lid
STATOR_ANG = (90.0, 210.0, 330.0)    # motor taps, angle from +Y towards +Z
BELL_ANG = (75.0, 195.0, 315.0)
M3_CLEAR, M3_HEAD_R = 3.4, 2.75
CSK_R = 3.0
CSK_K, CSK_GAP = 1.7, 0.12          # screw head depth, clearance round it
CUP_R = 13.5                         # round top of the stator plate (photo)
PIN_OFF = 8.9                        # lock pin: this far behind and above the axis
PIN_R = 1.5
PIN_Y, PIN_Z = AXIS_Y - PIN_OFF, AXIS_Z + PIN_OFF
PIN_DEG = 135.0                      # same place as an angle
LOOSE = 0.1                          # per side on the lock pin
THRU = 40.0                          # any cutter that goes right through
STATOR_BORE = 2.8                    # clears the shaft end and circlip behind the stator
INSERT_R, INSERT_L, INSERT_CONE = 1.6, 3.1, 0.6   # M2 heat-set insert bore, blunt end
EAR_R, NECK_R = 1.8, 6.0             # lock pin ear: wall round the pin, hull circle on the axis
FOOT_TAP_L, FOOT_R = 7.4, 1.3
WINDOW = (5.0, 2.0, 2.5)             # opening in the left upright: half width, foot height, corner radius
PLATE_HALF = 12.0                    # half width of both uprights
UPRIGHT_T = 4.0
BEAR_R, BEAR_T = 3.5, 3.0
SHOULDER, SLIP, FLANK_PTS = 1.3, 0.02, 24   # bearing shoulder past the shaft; rotor bore on the shaft; points per disc flank
MSHAFT_R = 1.6                       # motor shaft as the catalog draws it
PLATE_BOLT_Y, PLATE_BOLT_Z = (0.0, 17.2), 0.5
PHASE_Y, PHASE_Z, PHASE_R = 12.6, 3.6, 2.0
FOOT_BOLT_Y = (0.0, 16.0)            # left upright, from below

# ---- rear beam joining the pods (hidden by the motor in the photo)
BEAM_Y = -21.5

# ---- inside the pods
RIB_TOP = 2.0
RIB_BACK, RIB_FRONT, RIB_END = (8.0, 28.0), (18.0, 34.0), 6.0     # battery ribs, from the battery's outer end
WELL_Y = WHEEL_Y + SLOT_L / 2
PLAN = Plan(((WELL_X, -POD_Y, 0), (WELL_X, WELL_Y, 0), (POD_X1, WELL_Y, 0), (POD_X1, POD_Y, CORNER_R)))     # both pods without their wheel wells
DUCT_DROP = 1.5                      # solid over the wire duct at the inner walls
SW_POCKET = (12.3, 4.15, 4.5)

# ---- front inner corner the right lid leaves open (photo)
CORNER = ((11.0, 0.0), (5.0, -4.0), (3.4, -17.0))   # x from the inner wall, y from the front
BEVEL = 1.3                          # lid bevel over the corner radius it clears

# ---- lid screws, right pod; the left pod mirrors them (photo)
LID_SCREWS = ((45.5, -26.6), (20.7, -26.6), (64.4, 0.9), (45.5, 26.6))
M2_CLEAR, M2_TAP, M2_BOLT = 2.4, 1.6, 2.2
LID_HEAD_R, LID_HEAD_D = 1.95, 1.3
BOSS_R, BOSS_L = 2.5, 7.5
BOSS_SKIN = 0.8                      # solid under the pilot hole
RIB_T = 1.2
RAIL_L, RAIL_Y, RAIL_T = 18.0, 3.6, 1.6   # lid rails over a gearmotor
BAT_RAIL_IN, BAT_RAIL_L = 4.0, 10.0        # lid rails over the battery
UPRIGHT = 1.12                       # upright corners a little rounder than floor corners, so three fillets can meet
SOFT_R = 1.05                        # inside corners of the prints

FOOT_RS = (SOFT_R, 0.95, 0.9, 0.8, 0.6)    # the same in the tub, where a low rib leaves no room

# ---- fork bracket and tines
TINE_X, TINE_T = (37.4, 45.4), 1.5   # (photo)
BR_X0, BR_X1 = 24.5, 58.5            # (photo)
BR_Z0, BR_Z1, BR_T = -5.0, 2.5, 2.4
BR_SCREW_X, BR_SCREW_Z = (27.8, 55.4), -1.2   # (photo)
LUG_T, LUG_L = 4.7, 13.8
LUG_Z0, LUG_Z1 = -8.4, -0.1
PIVOT_Y, PIVOT_Z = POD_Y + 9.0, -4.0
BR_CORNER_R, BR_BOSS_R, BR_TAP_L = 1.8, 3.0, 6.0
LUG_CORNER_R, SPACER_H = 3.0, 5.2
TINE_HI, TINE_LO = 2.8, -4.0         # tine root above and below the pivot
TONGUE_Y, TONGUE_Z1 = POD_Y + 0.4, 1.15   # tine tongue seated in a slot of the flange
LUG_HEAD = 1.8                       # lug under the bolt head: the head stands outside it
ROOT = 1.6                           # flange beside the lugs
TINE_ROOT_Y0, TINE_ROOT_Y1 = POD_Y + BR_T + 0.3, POD_Y + LUG_L
TINE_FIT = 0.1
TIP_Y, TIP_Z = 74.0, FLOOR + 0.5     # (photo)
STEP_AT, STEP_L, STEP_D, STEP_R, NOSE_H = 0.72, 0.03, 0.9, 0.6, 1.2          # notch along the tine (photo)

# ---- electronics
BAT_STOP = 2.7                       # room for the lid rib between the battery and the motor shaft end
BAT = BATTERY.size
BAT_RAIL_X = BAT[0] / 2 - BAT_RAIL_IN
BAT_X, BAT_Y = -(POD_X0 + UPRIGHT_T + BAT_STOP + LOOSE + BAT[0] / 2), 13.9
BAT_Z = FLOOR_Z + 0.15 + BAT[2] / 2
RX_X, RX_Y, RX_Z = 36.0, 12.0, FLOOR_Z + 1.35
WESC_X, WESC_Z = 58.15, FLOOR_Z + 2.15
SW_X, SW_Y, SW_Z = 30.6, -28.1, 1.0

# boards: on the floor between short stops, two pegs under the lid on each
STOP_TOP = FLOOR_Z + 2.0
STOP_L, STOP_T, STOP_GAP, PEG_R, PEG_SPLIT = 7.0, 1.2, 0.15, 1.5, 7.0
RX_SIZE, WESC_SIZE = RECEIVER.size, WEAPON_ESC.size
WESC_Y = WELL_Y + WALL + 0.6 + WESC_SIZE[1] / 2             # clear of the round foot of the wheel well's wall

# ---- battery lead on the right lid (photo)
LEAD_X, LEAD_Y = 36.0, -25.0
LEAD_BASE = (LEAD_X, LEAD_Y, TOP_Z)
SLEEVE_A, SLEEVE_B, PLUG_B = (44.4, -18.0, 26.3), (51.4, -19.0, 43.6), (59.4, -20.0, 61.0)
LEAD_R, SLEEVE_R, PLUG_W, PLUG_H = 1.5, 4.7, 7.6, 5.6
LEAD_BEND, KNOT_R, KNOT_L = 1.5, 2.6, 2.3    # bend above the lid; cable tie under it

BLACK, RED, STEEL, GREY, TYRE = "#1c1d20", "#c8202c", "#c9cdd3", "#8d9096", "#2a2b2e"


def on_axis(r, deg):
    """(y, z) of a point on a circle round the weapon axis."""
    a = math.radians(deg)
    return AXIS_Y + r * math.cos(a), AXIS_Z + r * math.sin(a)
