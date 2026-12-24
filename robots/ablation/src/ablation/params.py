"""Master dimensions of Ablation and the relations between its parts. World frame: +x right, +y front, floor at z = 0.

Proportions come from a least-squares camera fit over the three reference photos (cameras.json); the scale is the one
free choice, set so the robot just fits the AWS 150 mm square with the arm at rest."""

from dataclasses import dataclass
from math import cos, radians, sin, sqrt

DOWN = (0, 0, -1)

# --- printing and fits
WALL, FLOOR_T, LID_T, RIB = 1.6, 1.2, 1.4, 1.4
FIT = 0.12                         # gap round a bought part in its seat
PLAY = 0.4                         # total foam gap round the battery
SEAM = 0.2
FUSE = 0.3                         # overlap of two bodies that print as one piece
BOSS_R = 2.6

# --- drive
WHEEL_R, WHEEL_W, WHEEL_X = 12.0, 6.5, 42.85
AXLE_Y = 15.6                      # +front idler, -rear driven
AXLE_Z = WHEEL_R
STAR_R, CORE_R, LOBE_R = 9.2, 6.6, 2.1
PULLEY_R, FLANGE_R, BELT_CS = 4.5, 5.0, 1.0   # belt centreline radius, flange, O-ring section
BELT_ID = 26                       # stock O-ring
BELT_X = 37.9
GROOVE_GAP = 0.05
HUB_IN, HUB_OUT = 36.4, WHEEL_X + WHEEL_W / 2
AXLE_HEAD_X = 42.6                 # idler screw head seat, sunk in the hub like the photo
AXLE_BORE_R, SHAFT_BORE_R, AXLE_HEAD_R = 1.62, 1.53, 3.05
TYRE_EDGE = 0.8

# --- body
BODY_HW = 36.0
BODY_Y0, BODY_Y1 = -25.5, 30.0
BODY_Z0, DECK_Z = 2.0, 22.0
LID_Z = DECK_Z + LID_T
FLOOR_Z = BODY_Z0 + FLOOR_T
NOTCH_HW, NOTCH_Y = 7.2, -15.5     # rear slot the arm lies over
PLATE_X0, PLATE_X1 = -17.0, 10.8   # centre lid (carries the arm pivot)
LID_REAR_X = 18.0                  # the rear lid strips overlap the lids to here
LID_EDGE = 2.2                     # lid screw to body edge
FRONT_ZONE = 20.0                  # posts beyond this y hang from the front wall
POST_Z = 14.0                      # underside of the hanging posts
LID_SCREWS_R = ((31.0, BODY_Y0 + LID_EDGE), (25.0, BODY_Y1 - LID_EDGE))
LID_SCREWS_L = ((-31.0, BODY_Y0 + LID_EDGE), (-31.8, 8.0))
PLATE_SCREWS = ((-14.0, -6.0), (8.4, -12.8), (0.4, BODY_Y1 - LID_EDGE), (-7.0, BODY_Y1 - LID_EDGE))

# --- drive motor (bbb_n10_1000rpm): gearbox face against the side wall
MOTOR_FACE, MOTOR_TAIL, MOTOR_SHAFT = 11.25, -11.25, 20.25
TERMINAL_L = 1.5                   # solder tabs behind the motor can
MOTOR_X = BODY_HW - WALL - MOTOR_FACE
MOTOR_W, MOTOR_H = 12.0, 10.0
PAD_HW, TERMINAL_CLEAR = 3.0, 1.8
SHAFT_SLOT = 2.2                   # half width of the drop-in slot for the shaft boss
MOTOR_RIB_X = (20.0, 26.0)

# --- idler axle: M3 screw threaded into a printed boss
AXLE_BOSS_R, AXLE_BOSS_X = 3.6, 27.0
COLLAR_R, COLLAR_X = 3.2, HUB_IN - 0.1

# --- arm drive: servo -> 1:1 printed gear pair -> arm on an M3 screw
ARM_Y, ARM_Z = 0.5, 29.0
GEAR_M, GEAR_N, GEAR_W = 1.4, 10, 4.0
GEAR_ROOT = GEAR_M * (GEAR_N / 2 - 1.25)
PIN_Y = 3.0
PIN_Z = ARM_Z - sqrt((GEAR_M * GEAR_N) ** 2 - (PIN_Y - ARM_Y) ** 2)   # shafts one pitch diameter apart
SERVO_Y = PIN_Y + 5.9              # SG90 output sits 5.9 mm off the case centre
SERVO_AT = (-(GEAR_W / 2 + 0.6) - 11.35, SERVO_Y, PIN_Z)
SERVO_ROT = (90.0, 0.0, 90.0)
SERVO_HW, SERVO_RIB_HL, SERVO_RIB_Y = 6.0, 11.0, (9.0, 11.5)
EAR_X, EAR_T, EAR_Y, CHEEK_UP = 6.9, 2.5, (11.7, 14.6), 5.0   # servo ears: plane, thickness, reach
BEAR_X0, BEAR_X1, BEAR_R, BEAR_FOOT = 5.5, 10.0, 6.4, 1.3
PIVOT_NUT_T = 2.45
PIVOT_BORE_R, GEAR_BORE_R = 1.6, 3.2
GEAR_SLOT_HW, GEAR_SLOT_Y = GEAR_W / 2 + 0.6, (ARM_Y - 6.9, PIN_Y + 5.0)   # opening in the centre lid
CURTAIN_Y = (-11.0, 10.4)          # wall under the lid between gear slot and battery
ARM_GAP = 0.1                      # arm hub to pivot block, each side

# --- arm and weapon head
ARM_L, ARM_DEG = 51.6, 2.2
ARM_SWING = -152.0                 # rest to strike: the disc stops just clear of the front deck edge
ARM_X0, ARM_X1 = -1.0, 5.0         # beam; its outer part is pocketed to HEAD_X0 for the head plate
ARM_H, ARM_EDGE = 9.8, 0.5
HEAD_X0, HEAD_T, HEAD_R = 2.3, 2.0, 8.6   # carbon motor plate, bolted in the arm pocket by its tongue
TONGUE_L, TONGUE_H, TONGUE_R = 15.2, 7.0, 2.0
MOTOR_BASE = 6.0                   # weapon motor origin to its base face
WPN = (HEAD_X0 - MOTOR_BASE, ARM_Y - ARM_L * cos(radians(ARM_DEG)), ARM_Z + ARM_L * sin(radians(ARM_DEG)))
BELL_R, SHAFT_R, BASE_BORE_R = 9.1, 0.75, 2.2
CUP_IR, CUP_R = BELL_R + 0.15, BELL_R + 1.55
CUP_END = WPN[0] - 6.0             # bell cap face
CUP_CAP = 1.4
BASE_PCR, CAP_PCR = 4.5, 2.55      # motor screw circles: base, bell cap
FLANGE_X0, FLANGE_X1 = -3.4, -1.8
FLANGE_LIP = 2.0
DISC_T, RING_R = 1.5, 18.3
EAR_R, EAR_BOSS = 14.8, 2.7
TIP_R = 30.0
DISC_CORNER_R = 0.6
LOCK_R, LOCK_PIN_R = 14.6, 1.1
HEAD_REACH = TIP_R - 4.0           # weapon axis to the end of the printed beam
TONGUE_SCREWS = (TIP_R + 3.0, TIP_R + 8.6)   # clear of the hook
NUT_M2 = 0.8                       # half height


def on_arm(d):
    """(y, z) of the point on the arm centreline `d` mm forward of the weapon axis."""
    return WPN[1] + d * cos(radians(ARM_DEG)), WPN[2] - d * sin(radians(ARM_DEG))


# --- wedges and forks
WEDGE_TOE_Y, WEDGE_TOP_Y = 45.0, 31.6
WEDGE_Z0, WEDGE_Z1 = 0.7, 24.5
WEDGE_T = 1.5
WEDGE_BACK = BODY_Y1 + 0.05
SLOPE = (WEDGE_TOE_Y - WEDGE_TOP_Y) / (WEDGE_Z1 - WEDGE_Z0)
FACE_SCREWS = ((33.2, 17.4), (15.6, 17.4))   # (x, z), right wedge: the outer insert boss ends on the side wall
FACE_SEAT_Y, FACE_BOSS_R = WEDGE_BACK + 2.5, 3.5
INSERT_L, INSERT_BOSS_R, INSERT_BOSS_L = 3.0, 2.8, 3.0
FACE_HOLE_X, FACE_HOLE_Z, FACE_HOLE_R = 28.0, 7.2, 2.8
FORK_H = 2.7
FORK_ROOT = 7.4                    # height of the clamped root
FORK_GAP, FORK_COVER = 0.1, 1.8
CLAMP_IN, CLAMP_Y = 7.6, 40.0      # rib that takes the fork screw thread
FORK_SCREW = (33.6, 4.6)
FORK_SCREW_L, FORK_BITE = 10.0, 5.05  # M2 screw length, thread in the nylon (2.5 d and a little)
FORK_SEAT = 0.8                    # inner fork screw: head seat milled this far into the slanted cheek
EYE_AT, EYE_T = (23.7, 17.3), 0.4  # (x, z) on the sloped face, inlay depth
EYE_RING, EYE_RIM = 0.95, 1.0      # widths of the black ring and of the white rim round it


def face_y(z):
    """y of the sloped wedge face at height z."""
    return WEDGE_TOE_Y - (z - WEDGE_Z0) * SLOPE


@dataclass(frozen=True)
class Build:
    """What changed between the photographed versions of the robot. Pairs run (outer fork, inner fork)."""
    hw: float                   # half width over the wedges
    cheek: tuple         # x of the slanted inner cheek at toe and top
    fork_x: tuple       # tine centre planes
    fork_t: tuple         # sheet thickness
    fork_tip: tuple     # y of the ground tips
    outer_fork: tuple
    foot: float                  # rest foot below the motor plate, mm under the plate rim
    wrap: float                  # taped lead bundle on top of the arm, mm
    arm_pose: float              # arm angle the robot starts a match at, deg
    lead_up: tuple               # (x, y, z) the motor leads pass between the lid and the arm when it stands up
    photo: dict                  # joint angles in this build's own photo, deg (REFERENCE.json `pose`)

    def cheek_x(self, z):
        toe, top = self.cheek
        return toe + (z - WEDGE_Z0) / (WEDGE_Z1 - WEDGE_Z0) * (top - toe)

    @property
    def fork_sink(self):
        """How deep the outer fork screw's head sits in the side of the wedge, so enough of its thread bites behind the tine."""
        return max(0.0, self.hw - self.fork_x[0] + self.fork_t[0] / 2 + FORK_BITE - FORK_SCREW_L)

    @property
    def fork_seat(self):
        return self.cheek[0] + FORK_SEAT


BLACK, GREY, YELLOW, GREEN, STEEL, WHITE = "#1b1d1c", "#26292a", "#c9cf2e", "#23452f", "#a9aeb0", "#f1f2ee"
PLATE_FORK, PRINT_FORK, LONG_FORK = 2.0, 4.0, 97.7   # tine thicknesses, y of the long fork tip
# AWS 72 and 74 show the first; at AWS 76 it had wider wedges, long printed outer forks and a rest foot on the motor plate
BUILDS = {"main": Build(hw=45.2, cheek=(10.5, 7.1), fork_x=(41.9, 14.5), fork_t=(PLATE_FORK, PLATE_FORK), fork_tip=(81.0, 81.0),
                        outer_fork=("steel", "laser", STEEL), foot=0.0, wrap=0.0, arm_pose=0.0, lead_up=(), photo={}),
          "aws76": Build(hw=55.0, cheek=(8.9, 5.5), fork_x=(51.5, 12.9), fork_t=(PRINT_FORK, PLATE_FORK), fork_tip=(LONG_FORK, 79.8),
                         outer_fork=("nylon", "fdm", BLACK), foot=18.0, wrap=5.0, arm_pose=-65.0,
                         lead_up=((-6.5, -10.5, 38.0), (-3.5, 1.0, 46.5)), photo={"arm": -15.5, "pinion": 15.5, "cup": 79.0})}
# the long forks leave no room for the arm lying back: it starts raised, inside the 150 mm square, and swings out in the fight
FOOT_W, FOOT_TOE, FOOT_Y = 7.0, 7.0, 4.0        # shank width, toe length, shank forward of the weapon axis


# --- electronics
BATT_W, BATT_L, BATT_H = 17.0, 36.0, 11.0
BATT_AT = (13.6, 8.6, FLOOR_Z + BATT_H / 2 + 0.1)
FENCE_H, FENCE_Y, BATT_STOP_X = 7.0, ((-BATT_L / 2, -BATT_L / 2 + 2.6), (5.2, 11.0)), (4.0, 9.0)
BATT_RIB = (12.0, 18.5, 14.0, 16.0)          # lid rib over the pack: x0, x1, y0, y1
WESC_AT = (-14.2, 8.0, FLOOR_Z + 2.1)
RXESC_AT = (-21.5, 23.5, FLOOR_Z + 8.6)
RXESC_WIRE = 0.7                   # side wall thinned beside the board, room for its leads
SERVO_RIB = (-25.0, -19.0, 4.0, 8.0)         # lid rib that holds the servo down
RXESC_T, RXESC_L, GUIDE_H = 5.0, 23.0, 2.0
SWITCH_AT = (25.4, 1.3, LID_Z - 1.05)
SWITCH_HW, SWITCH_HL, SWITCH_BODY_HL = 3.1, 10.2, 5.5
SWITCH_FLANGE_Z, SWITCH_FRAME, SWITCH_BOSS, SWITCH_SCREWS, SWITCH_SEAT = 1.75, 1.3, 3.6, (-7.5, 7.5), 0.5
LEAD_HOLE, LEAD_HOLE_R = (-6.0, -10.2), 1.8
