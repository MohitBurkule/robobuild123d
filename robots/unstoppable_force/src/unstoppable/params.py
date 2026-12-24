"""Unstoppable Force masters (mm). Plan sizes come from a joint camera solve of the three photos (reference/landmarks.json, DESCRIPTION.md),
scaled so the side-to-side width is 96. Frame: +x robot right, +y forward (weapon), +z up, z = 0 on the floor.
The nut side in the AWS 71/72 photos is the robot's LEFT. `use(build)` picks the fight.

The first block holds the masters: catalogue ids and body sizes. Tub, lid and spec follow from them (robot/cad/chassis); try a change with
`python3 -m robot.cad.chassis.variant robots/unstoppable_force HALF_W=50`."""
import math

from robot.cad.chassis import Gearmotor, Pack

# ---- masters
MOTOR = "bbb_n10_1000rpm"
BATTERY = "c_typical_2s_300mah_lipo_lihv_betafpv_tbs_"
RECEIVER = "bbb_malenki_nano"
WEAPON_ESC = "bbb_ant_esc"
SLIDER = "switch_slide_12x4"
HALF_W = 48.0              # tub plan, right half: straight side from SIDE_YR to SIDE_YF, slanted corners to the front and rear edges
SIDE_YF = 27.4
SIDE_YR = -17.8
FRONT_X = 32.4
FRONT_Y = 44.4
REAR_X = 32.3
REAR_Y = -32.7
FLOOR_Z = 4.0
FLOOR_T = 1.3
TOP = 29.8
LID_T = 1.6
WHEEL_R = 19.5
WHEEL_Y = 3.8
WHEEL_W = 9.0

FIT = 0.15                 # sliding fit between made parts
GAP = 0.05                 # drawn gap between parts that rest on each other
WALL = 1.3
CORNER_R = 1.1             # every inside corner of a print is rounded to this
UPRIGHT_R = 1.3
WALL_END_R = 0.6           # upright corners of wall ends
CORNER_TURN = 44.0         # degrees; flatter creases stay
CORNER_RETRY = 0.6
APART = 2 * CORNER_R + 0.4 # walls closer than this leave no room for their floor fillets
EPS = 0.01
FAR = 120.0                # cutter length past any part

# ---- body: black tub, eight-sided in plan, lid sunk into its rim
FRONT, SIDE_F = (FRONT_X, FRONT_Y), (HALF_W, SIDE_YF)      # plan corners (x, y) of the right half, front to back
SIDE_R, REAR = (HALF_W, SIDE_YR), (REAR_X, REAR_Y)
RIM = 1.2                  # wall beside the lid
OUTER = 2.4                # wall under the lid; guard wall outside the wheels
IN_Z = FLOOR_Z + FLOOR_T
BODY_TOP = TOP - LID_T
LID_Z = BODY_TOP + GAP     # underside of the lid
POCKET_Y = 36.0            # front wall, outer face
TIP_BLUNT = 2.0            # step at the front ends of the slanted walls
LID_BACK = 0.8             # lid stops this short of the front, clear of the arms' rounded roots
POCKET_X = 25.0            # lid's front edge steps here, beside the arms

# ---- wheels, inside the side walls, proud of the lid and the floor so it drives either way up
WHEEL_X1 = HALF_W - OUTER - 1.4
WHEEL_X0 = WHEEL_X1 - WHEEL_W
TYRE_T = 2.6
HUB_WEB_T = 1.4
HUB_RIM_T = 1.2
HUB_BOSS_R = 3.6
WELL_X = WHEEL_X0 - 1.2
WELL_Y = (WHEEL_Y - WHEEL_R - 2.7, WHEEL_Y + WHEEL_R + 2.1)
MOT = Gearmotor.of(MOTOR)
SHAFT_R, SHAFT_FLAT = MOT.shaft_r, MOT.flat
IN_X = WELL_X - WALL       # inner face of the bulkhead
MOTOR_X = IN_X - GAP - MOT.face
BUSH_R = MOT.collar_r + FIT    # hole round the gearbox nose
SHUTTER_GAP = 0.1          # tabs on the lid shut the motor slots down to this far above the gearbox nose
LID_SLOT = 0.12            # the wheel slots in the lid are this much wider than the wells
CRADLE_X = MOTOR_X - 2.8   # inner end of the motor cradle
SILL_T, SILL_W = 1.4, 7.0   # post under each motor can
LID_X = WHEEL_X1 + 0.2     # the lid ends here beside the wheel slots, else its corners taper to knife edges
STOP_W = 3.4               # tab under the lid behind each motor, between its terminals

# ---- weapon arms: thick upright plates printed flat, each with a tongue inside the front corner
AXIS_Y, AXIS_Z = 54.3, 19.0
ARM_X0, ARM_X1 = 24.2, 32.0
ARM_R = 9.6
ARM_Z0, ARM_Z1 = 0.7, 37.3
TONGUE_T = 6.0             # thickness square to the slanted wall it lies on
TONGUE_L = 10.0            # length along that wall
LEAD_Y0 = 34.0
TONGUE_LIFT = CORNER_R + 0.1
ARM_SCREW_Y = 40.0         # where the arm screws cross the slanted corner wall
ARM_SCREW_Z = (9.6, 24.0)
CSK_CLEAR = 0.7            # countersinks this much wider than the head

# ---- weapon motor (BE1806) sunk in one arm, its bell carries the rotor; 5 mm axle in an MR105 bearing in the other arm
MOTOR_SINK = 1.6
SINK_R = 12.6              # recess round the bell
MOTOR_HALF = 9.25
BASE_R = 9.5
BELL_R = 11.5
BASE_BC = ((12.0, 0.0), (16.0, 90.0))
BELL_BC = 9.0
WMOTOR_X = ARM_X0 + MOTOR_SINK - GAP - MOTOR_HALF
BELL_TOP = WMOTOR_X - MOTOR_HALF
LEAD_H = 5.2
LEAD_X = 27.2              # depth of the lead channel in the arm's inner face
LEAD_Y1 = 46.0
AXLE_R = 2.5
BEARING = dict(od=10.0, bore=5.0, w=4.0)              # MR105
BEARING_LIP_R = 4.35
COLLAR_R = 9.5             # black ribbed collar beside the nut arm
COLLAR_BOSS_R = 3.3        # its boss reaches the inner race
COLLAR_GAP = 1.2
COLLAR_GROOVE = (1.0, 0.8)     # width, depth
WASHER_T = 0.8
NUT_H = 5.0
AXLE_END = 0.6             # thread standing out of the nut

# ---- rotor in its own frame: x along the axle, (y, z) as parked in the AWS 71 photo
ROTOR_X0, ROTOR_X1 = -19.4, 18.6
WEB_T = 3.0                # web on the bell
WEB_FAR = 4.4
NOTCH_R = BELL_R + 0.6
TIP_R = 16.2
S_LINE = ((-15.4, 5.2), (-10.6, 7.4), (-5.4, 5.2), (0.0, 0.0))    # half of the S centre line, tooth to axis; the rest is its half turn
S_T = (3.6, 7.6)           # thickness at the tooth and at the axis
WINDOW_R = 5.0             # window corners
WINDOW_REACH = 10.0        # window half height along the S
DRUM_R = 13.4
DRUM_T = 1.1
TAIL_ROOT = 40.0           # degrees round the drum from the tail's tangent point to its root
DRUM_WEB_HOLES = (4, 8.4, 2.4)       # number, circle radius, hole radius

# ---- electronics
BAT = Pack.of(BATTERY)
BAT_AT = (0.0, REAR_Y + 10.9)
RX = Pack.of(RECEIVER)
RX_AT = (0.0, -2.0)
WESC = Pack.of(WEAPON_ESC)
WESC_AT = (0.0, -1.2)      # stacked on the receiver
STACK = 1.0                # foam between the two boards
SWITCH = Pack.of(SLIDER)
SWITCH_PROUD = 0.6
SWITCH_PLAY = (0.6, 0.15)
PAD = CORNER_R + 0.1
BAT_Z = RX_Z = IN_Z + PAD  # undersides
WESC_Z = RX_Z + RX.size[2] + STACK
RIB = 2.6                  # locator height
RIB_L = 8.0                # locator length

BOSS_R = 3.0
BOSS_L = 5.5               # upright part; a 45 degree underside runs from there down to the wall
INSERT_R = 1.6             # bore for an M2 heat-set insert; bores run right through, no blind step

# REAR_ROUND: radius of the tub's side and rear corners in plan. DRUM_TURN: degrees the tails lean back from level.
MAIN = "aws71"
BUILDS = {
    # S-shaped aluminium blade, wide pocket, lid held at the arms and the rear corners, window in the lid, salmon tyres
    "aws71": {"ROTOR": "blade", "DEEP": None, "WINDOW": (15.9, 19.7, 7.6, 6.6), "SWITCH_AT": (-9.4, 22.0),
              "LID_SCREWS": ((ARM_X0 + 4.4, FRONT_Y - 5.1, "arm"), (HALF_W - 10.8, -21.8, "body")), "PARK": 0.0, "TYRE": "#d9674f",
              "COLLAR": "#26292c",
              "ROTOR_COLOR": "#b9b9b4", "REAR_ROUND": 0.0, "TYRE_ROUND": 0.0},
    # taped drum with two tails, red collar at the left end, narrow deep pocket, screws along the bulkheads,
    # rounded side and rear corners, black tyres with a round tread
    "aws69": {"ROTOR": "drum", "DEEP": (20.5, 11.5), "WINDOW": None, "SWITCH_AT": (-1.0, 3.8),
              "LID_SCREWS": ((IN_X - 7.3, 21.6, "body"), (IN_X - 3.7, -9.2, "body")), "PARK": 0.0, "TYRE": "#26272a", "COLLAR": "#c22536",
              "ROTOR_COLOR": "#b3a681", "DRUM_TURN": 25.0, "REAR_ROUND": 8.0, "TYRE_ROUND": 2.4},
}


def use(build):
    """Make `build` the current one: its pocket, lid and rotor join the shared numbers above."""
    globals().update(BUILDS[build], BUILD=build)


use(MAIN)


def rad(d):
    return math.radians(d)


def corner_normal():
    """Unit (x, y) pointing into the robot, square to the right front corner wall."""
    dx, dy = SIDE_F[0] - FRONT[0], SIDE_F[1] - FRONT[1]
    n = math.hypot(dx, dy)
    return dy / n, -dx / n


def corner_x(y, depth=0.0):
    """x on the right front corner wall at y, `depth` below its outer face."""
    nx, ny = corner_normal()
    t = (y - FRONT[1] - depth * ny) / (SIDE_F[1] - FRONT[1])
    return FRONT[0] + depth * nx + t * (SIDE_F[0] - FRONT[0])


def rear_x(y, depth=0.0):
    """x on the right rear corner wall at y, `depth` inside its outer face."""
    dx, dy = SIDE_R[0] - REAR[0], SIDE_R[1] - REAR[1]
    return REAR[0] + (y - REAR[1]) * dx / dy - depth * math.hypot(dx, dy) / dy
