"""Master dimensions of Ablation and the relations between its parts. World frame: +x right, +y front, floor at z = 0.

Proportions come from a least-squares camera fit over the three reference photos (cameras.json); the
scale is the one free choice, set so the robot just fits the AWS 150 mm square with the arm at rest."""

from math import cos, radians, sin

# --- drive
WHEEL_R, WHEEL_W = 12.0, 7.5
WHEEL_X = 44.4
AXLE_Y = 15.2                      # +front idler, -rear driven
AXLE_Z = WHEEL_R
STAR_R, CORE_R, LOBE_R = 9.2, 6.6, 2.1
PULLEY_R, FLANGE_R, BELT_CS = 4.8, 5.3, 1.0   # belt centreline radius, flange, O-ring section
BELT_ID = 26                       # stock O-ring
BELT_X = 38.9
HUB_IN, HUB_OUT = 38.0, WHEEL_X + WHEEL_W / 2
AXLE_HEAD_X = 44.4                 # idler screw head seat, sunk in the hub like the photo

# --- body
WALL, FLOOR_T, LID_T = 1.6, 1.4, 1.5
BODY_HW = 36.0
BODY_Y0, BODY_Y1 = -25.5, 30.0
BODY_Z0, DECK_Z = 2.0, 20.0
LID_Z = DECK_Z + LID_T
FLOOR_Z = BODY_Z0 + FLOOR_T
NOTCH_HW, NOTCH_Y = 9.0, -15.5     # rear slot the arm lies over
SEAM = 0.2
FUSE = 0.3                         # overlap of two bodies that print as one piece
PLATE_X0, PLATE_X1 = -17.0, 10.8   # centre lid (carries the arm pivot)
BOSS_R = 2.6

# --- drive motor (bbb_n10_1000rpm): gearbox face against the side wall
MOTOR_FACE, MOTOR_TAIL = 11.25, -12.75
MOTOR_X = BODY_HW - WALL - MOTOR_FACE
MOTOR_W, MOTOR_H = 12.0, 10.0

# --- arm drive: servo -> 1:1 printed gear pair -> arm on an M3 screw
ARM_Y, ARM_Z = 0.5, 27.7
AXLE_BOSS_R, AXLE_BOSS_X = 3.6, 28.0   # printed boss that takes the idler axle thread
GEAR_M, GEAR_N = 1.4, 10
GEAR_W = 4.0
PIN_Y, PIN_Z = 3.0, 13.75
SERVO_Y = PIN_Y + 5.9              # SG90 output sits 5.9 mm off the case centre
SERVO_AT = (-(GEAR_W / 2 + 0.6) - 11.35, SERVO_Y, PIN_Z)
SERVO_ROT = (90.0, 0.0, 90.0)
BEAR_X0, BEAR_X1, BEAR_R = 5.5, 10.0, 6.4

# --- arm and weapon head
ARM_L, ARM_DEG = 51.6, 4.0
ARM_X0, ARM_X1 = -1.0, 5.0         # beam; its outer part is notched to HEAD_X0 for the head plate
ARM_H = 7.4
HEAD_X0, HEAD_T, HEAD_R = 2.0, 2.0, 8.6   # carbon motor plate, bolted to the arm by its tongue
TONGUE_L = 16.4
WPN = (HEAD_X0 - 6.0, ARM_Y - ARM_L * cos(radians(ARM_DEG)), ARM_Z + ARM_L * sin(radians(ARM_DEG)))
BELL_R, SHAFT_R = 9.1, 0.75
CUP_IR, CUP_R = BELL_R + 0.15, BELL_R + 1.55
CUP_END = WPN[0] - 6.0             # bell cap face
CUP_CAP = 1.4
FLANGE_X0, FLANGE_X1 = -3.0, -1.0
FLANGE_LIP = 2.0
DISC_T, RING_R = 1.5, 18.3
EAR_R, EAR_BOSS = 14.8, 2.7
TIP_R = 30.0
LOCK_R, LOCK_PIN_R = 14.6, 1.1
HEAD_REACH = TIP_R - 4.0             # weapon axis to the end of the printed beam
TONGUE_SCREWS = (TIP_R + 3.6, TIP_R + 10.0)   # clear of the hook


def on_arm(d):
    """(y, z) of the point on the arm centreline `d` mm forward of the weapon axis."""
    return WPN[1] + d * cos(radians(ARM_DEG)), WPN[2] - d * sin(radians(ARM_DEG))


# --- wedges and forks
WEDGE_HW, WEDGE_IN_TOE, WEDGE_IN_TOP = 43.2, 10.0, 6.8
WEDGE_TOE_Y, WEDGE_TOP_Y = 43.0, 30.6 + 0.6
WEDGE_Z0, WEDGE_Z1 = 0.7, 23.8
WEDGE_T = 1.6
WEDGE_BACK = BODY_Y1 + 0.05
FACE_SCREWS = ((32.6, 17.4), (14.0, 17.4))   # (x, z), right wedge
FACE_SEAT_Y = WEDGE_BACK + 2.5
FACE_HOLE = (25.5, 8.0, 5.6)
FORK_T, FORK_H, FORK_TIP_Y = 2.0, 2.7, 78.0
FORK_ROOT = 7.4                    # height of the clamped root
CLAMP_IN = 6.6                     # rib that takes the fork screw thread
FORK_X = (39.95, 13.9)             # outer, inner (right side)
FORK_SCREW = (33.6, 4.6)

# --- electronics
BATT_W, BATT_L, BATT_H = 17.0, 36.0, 11.0
BATT_AT = (11.7, 10.0, FLOOR_Z + BATT_H / 2 + 0.1)
WESC_AT = (-14.2, 8.0, FLOOR_Z + 2.1)
RXESC_AT = (-21.9, 23.1, FLOOR_Z + 8.1)
SWITCH_AT = (25.4, 1.3, LID_Z - 1.05)
LEAD_HOLE = (-6.0, -10.2)

EYE_AT, EYE_T = (25.0, 17.3), 0.4   # (x, z) on the sloped face, inlay depth

BLACK, GREY, YELLOW, GREEN, STEEL, WHITE = "#1b1d1c", "#26292a", "#c9cf2e", "#23452f", "#a9aeb0", "#f1f2ee"
