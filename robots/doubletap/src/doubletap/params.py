"""Doubletap masters and relations (mm, deg). X robot right, Y forward with Y = 0 at the wheel axle, Z up, arena floor Z = 0.

Change the masters in the first block; everything below follows from them, from catalogue sizes (CAT) or from a fit rule.
"""
import math

from robot.cad.chassis import Gearmotor, Pack
from robot.cad.parts_lib import polar
from robot.catalog import find

# ------------------------------------------------------------------------------------------------ masters
MOTOR_ID, WEAPON_ID, BATTERY_ID = "bbb_n10_1000rpm", "brotherhobby_tc1404_3800kv", "lipo_2s_180"
ESC_ID, WESC_ID, SWITCH_ID = "bbb_malenki_nano", "bbb_ant_esc", "switch_bbb_ant_rvrn2"
WHEEL_D, WHEEL_W = 40.0, 8.0             # drum and wheels share one height, so it fights the same upside down
DISC_R, DISC_T = 17.5, 3.0               # two hardened steel discs with two teeth each
DISC_X = 20.5                            # inner face of a disc
PLATE_T = 3.0                            # carbon side plates that carry the drum
REAR_Y, FRONT_Y = -45.4, 50.5
BELLY = 5.0
WALL, FLOOR_T, LID_T, RIB = 1.3, 1.1, 1.1, 1.1
R_BIG, R_SMALL = 10.0, 8.0               # belt centre line on drum and motor
RING_ID, RING_CS = 35.0, 2.0             # stock O-ring

# ------------------------------------------------------------------------------------------------ fits
FIT, SNUG, RUN = 0.15, 0.35, 1.1         # printed part next to a fixed part, next to a square bought part, next to a moving part
SHAFT_FIT, TOUCH = 0.03, 0.05            # radius of a bore that slides on a shaft; two faces that lie on each other
M2_CLEAR, M2_HEAD_R, M2_HEAD_H, TAP_R = 2.4, 1.75, 1.3, 0.8
EPS, OVER, FAR = 0.5, 1.0, 200.0         # root of a feature, overrun of a cutter, beyond the robot
BLEND_MIN, BLEND = 1.02, 1.1             # radius of the inside corners; the smaller one for tight spots
BLENDS = BLEND_MIN, 1.05, BLEND, 1.15     # tried in turn on what the kernel left sharp

# ------------------------------------------------------------------------------------------------ drive
DECK = BELLY + FLOOR_T
AXLE_Z = WHEEL_D / 2
MOTOR = Gearmotor.of(MOTOR_ID)
LEAD_ROOM = 3.0                                         # half the gap between the two gearmotors, for their leads
MOTOR_X = LEAD_ROOM - MOTOR.back
MOTOR_PLAY = 0.1                                        # at both ends of a gearmotor
STOP_HW, STOP_X = 1.5, MOTOR_X + MOTOR.tail - MOTOR_PLAY    # stop between the cans, between their terminals
STAND_REAR, STAND_FRONT, STAND_T, STAND_LIP = 5.0, 5.0, 1.6, 2.0    # stands: behind the motor's middle, behind its face; thickness; past the axle
WELL_X0 = MOTOR_X + MOTOR.face + MOTOR_PLAY                # wall between motor and wheel
WELL_X1 = WELL_X0 + WALL
WHEEL_X = WELL_X1 + RUN + WHEEL_W / 2
GUARD_X0 = WHEEL_X + WHEEL_W / 2 + RUN
BODY_HW = GUARD_X0 + WALL
WELL_R = WHEEL_D / 2 + 1.2
WELL_Y = WELL_R + WALL
SLOT_GAP = 0.4                                          # round the bushing on the gearbox
TYRE_T, RIB_N, RIB_H = 2.4, 32, 0.7
HUB_R = WHEEL_D / 2 - TYRE_T
BORE_FIT = -0.02                                        # press fit on the D shaft

# ------------------------------------------------------------------------------------------------ body
LID_Z0 = AXLE_Z + MOTOR.height / 2 + FIT
LID_Z1 = LID_Z0 + LID_T
CORNER = 16.0                                           # 45 degree rear corners
REAR_IN = REAR_Y + WALL
BOX_HW = WELL_X1                                        # front box between the side plates; its walls run on from the wheel wells'

# ------------------------------------------------------------------------------------------------ weapon motor and belt
WM = find(WEAPON_ID).props
BELL_R, WM_BASE, WM_FACE = WM["bell_r"], WM["body_x"][0], WM["body_x"][1]
WM_PCD, WM_BORE, BELL_PCD, BELL_BORE = WM["mount_holes"][0][0], 2.2, WM["top_holes"][0][0], 2.0
WM_X = -BOX_HW + WALL - WM_BASE                          # screwed on the box's left wall
BELL_X = WM_X + WM_FACE
WM_Y, WM_Z = 37.95, DECK + BELL_R + 0.4
CUP_WEB, CUP_BORE, CUP_L, CUP_BELT = 4.0, 5.3, 13.0, 9.8    # motor pulley: web as thick as the motor's shaft stub, bore, length, belt from the bell
BELT_X = BELL_X + CUP_BELT
LID_SLOT_Y = FRONT_Y - 11.0                             # the belt rises through the lid from here on
BELT_ROOM = 1.6                                         # air round the belt in its slot

# ------------------------------------------------------------------------------------------------ drum
AY, AZ = FRONT_Y + 2.0 + DISC_R, AXLE_Z
AXLE_R, AXLE_TAP = 2.5, 5.4                             # fixed 5 mm axle, M3 thread in both ends
BEARING = dict(code="MF85ZZ", ri=2.5, ro=4.0, w=2.5, flange_r=4.6, flange_t=0.6)
SPACER_T, SPACER_R = 1.5, 3.0
CORE_GAP = 1.1                                          # core to side plate
CORE_END = BOX_HW - CORE_GAP
BEARING_X = BOX_HW - SPACER_T                           # outer face of the bearing, sunk in the core's end
FLANGE_ROOM = 0.4                                       # round the bearing's flange
SPIGOT_R, CORE_R, CHEEK_R, CHEEK_T = 5.95, 6.0, 11.5, 5.8  # the disc sits on the spigot against the cheek
LOCK_R = 1.3                                            # hole of the 2 mm lock pin in side plate and disc
RING_W = 5.0                                            # belt ring on the core
DISC_HUB, TOOTH_HW, TOOTH_ROOT = 13.3, 4.0, 1.5
DISC_SCREWS = 4
DISC_PCR = 9.7
WASHER_R, WASHER_T = 4.0, 1.0

# ------------------------------------------------------------------------------------------------ side plates, (y, z)
PLATE_REAR = WELL_Y + 0.5
PLATE_WEB = PLATE_T + M2_CLEAR / 2 + TOUCH              # edge of the carbon to the middle of a screw hole: one thickness of web
EYE_R, ARM_Y, ARM_HW = 9.0, AY - 3.0, 8.4                # eye round the axle; the arm runs into it here, half as high
PLATE = ((PLATE_REAR, LID_Z0), (PLATE_REAR, BELLY), (FRONT_Y, BELLY), (ARM_Y, AZ - ARM_HW), (ARM_Y, AZ + ARM_HW), (FRONT_Y, LID_Z0))
PLATE_LOW = BELLY + PLATE_WEB                           # screws below the motor, which lifts out upwards
PLATE_SCREWS = ((PLATE_REAR + PLATE_WEB, PLATE_LOW), (48.7, PLATE_LOW))   # both sides
PLATE_TOP = (PLATE_REAR + PLATE_WEB, LID_Z0 - PLATE_WEB)   # third one on the right; on the left the motor's four screws hold the plate too
SKID_Z, SKID_Y, SKID_HW, SKID_R = 1.0, FRONT_Y + 0.5, 3.0, 1.5   # foot of the plate, above and below: the nose lands on it, not on the discs
PLATE_WINDOW_R = 6.5                                    # saves weight in the right plate
PLATE_ROOT = 1.0                                        # inside corners of the plate
PLATE_BOSS_R, PLATE_BOSS_L = 2.2, 8.2                   # M2 cut into nylon

# ------------------------------------------------------------------------------------------------ boxes for the electronics
PAD = 1.3                                               # foam under pack and boards
TRAY_RUN, FOOT_W = 5.0, 1.6
BATTERY, ESC, WESC = Pack.of(BATTERY_ID, yaw=90), Pack.of(ESC_ID, yaw=90), Pack.of(WESC_ID, yaw=180)
SIDE_BY_SIDE = REAR_IN + SNUG + ESC.size[1] / 2          # battery and drive board, their inner stops are one block
BAT_BOX = BATTERY.at(10.6, SIDE_BY_SIDE, DECK + PAD)
ESC_BOX = ESC.at(-10.4, SIDE_BY_SIDE, DECK + PAD)
WESC_BOX = WESC.at(12.0, PLATE_SCREWS[0][0] + PLATE_BOSS_R + SNUG + WESC.size[1] / 2, DECK + PAD)    # its rear stop is flush with the boss
HOLD_L = 18.0                                           # ribs of the lid over the pack
SW_FLANGE_Z, SW_FLANGE_T, SW_HOLE = 1.75, 0.5, 7.5      # CAT
SW_BODY = (10.6, 5.8)                                   # CAT
WINDOW = 0.35                                           # round the switch body
SWITCH_X, SWITCH_Y = -10.0, REAR_Y + 12.0
SWITCH_Z = LID_Z1 - SW_FLANGE_Z

# ------------------------------------------------------------------------------------------------ screws
M3_CLEAR, M3_HEAD_R, M3_HEAD_H, M3_TAP_R = 3.4, 2.85, 1.65, 1.25
INSERT_R, INSERT_L, BOSS_R = 1.45, 3.0, 3.2
LID_PAIRS = ((29.0, -26.2), (20.0, 14.3))               # right side; the left is the mirror image
LID_FRONT = (9.0, FRONT_Y - 3.7)
LID_SCREW_L, SWITCH_SCREW_L, DISC_SCREW_L, WM_SCREW_L, CUP_SCREW_L, PLATE_SCREW_L, AXLE_SCREW_L = 5.0, 6.0, 8.0, 6.0, 6.0, 8.0, 6.0
LID_BORE = LID_SCREW_L - LID_T + 0.5


def ring(n, r, start=0.0):
    """n points on a circle in the (y, z) plane."""
    return [polar(r, start + 360 * k / n) for k in range(n)]


def foot_x(body):
    """How far beside its middle a box has its feet and end stops."""
    return (body.size[0] / 2 + SNUG) / 2


BELT_C = math.hypot(AY - WM_Y, AZ - WM_Z)
BELT_L = 2 * BELT_C + math.pi * (R_BIG + R_SMALL) + (R_BIG - R_SMALL) ** 2 / BELT_C
BELT_STRETCH = BELT_L / (math.pi * (RING_ID + RING_CS)) - 1

# ------------------------------------------------------------------------------------------------ looks
BODY, DARK, TITAN, STEEL, TYRE = "#20303c", "#33505f", "#b9bfc6", "#9a9da1", "#f2b632"
