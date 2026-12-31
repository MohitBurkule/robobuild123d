"""Masters and relations for Delta V (150 g AWS 2025), all in mm.

Frame: +x = robot right, +y = forward, +z = up, floor z = 0, y = 0 is the front face of the body where the wedges bolt on.

The outside sizes come from solving the camera of the three reference photos together (13 to 18 landmarks each, residual a
few pixels) with the body width as unit. The scale comes from the weapon motor: the four tower screws measure as two pairs,
18.9 and 14.9 units apart, which is the 16 / 12 mm bolt pattern of a BE1806.
"""

from __future__ import annotations

import math

from robot.cad.chassis import Gearmotor, Pack

# --- bought parts by catalogue id; swap one here and the tub, the lid and the spec follow (robot/cad/chassis)
MOTOR = "n10_2200rpm_6v"
BATTERY = "lipo_2s_450"
RECEIVER = "malenki_nano"
WEAPON_ESC = "bbb_ant_esc"

# --- body outside
HALF_W = 42.0                      # over the side plates
PLATE_T = 1.2
TUB_HALF_W = HALF_W - PLATE_T
Z_BOT = 1.0                        # ground clearance
Z_TOP = 22.8
Z_KNEE = 15.5                      # crease between the wedge and the eye facet
Y_CREST = -9.2                     # crease between the eye facet and the lid
Y_REAR = -70.2
CAP_R = (Z_TOP - Z_BOT) / 2        # round rear end of the side plates
WALL = 1.0
FLOOR_T = 1.0
SKIN = 1.2                         # facet skin
Z_FLOOR = Z_BOT + FLOOR_T
Z_PAD = Z_FLOOR + 1.2               # thicker floor under the uprights' feet
LID_T = 1.1
Z_LID = Z_TOP - LID_T
LEDGE = 1.2                        # shelf under the lid's front edge, width and thickness
LID_GAP = 0.3                      # clears the round corner of the seat
CORNER_R = 1.5                     # inside corners of the bays

# --- drive
WHEEL_R = 12.5
WHEEL_GAP = 1.0
WHEEL_Y = Y_REAR + WHEEL_R + 0.2
TYRE_HALF = 3.0                    # DuraHubs 25: 6 mm tyre, 2 mm hub boss on one side (turned outboard)
WELL_X = 30.2                      # outer face of the wall between motor and wheel
WELL_WALL = 1.2
WELL_Y = WHEEL_Y + WHEEL_R + 1.5   # front wall of the wheel well
WHEEL_X = WELL_X + WHEEL_GAP + TYRE_HALF
MOT = Gearmotor.of(MOTOR, lying=False)      # stands on its narrow side
SLIP = 0.1                         # play in front of, behind and under the motor
MOTOR_X = WELL_X - WELL_WALL - SLIP - MOT.face

# --- weapon
AXLE_Y, AXLE_Z = -17.6, 35.7
DISC_T = 2.5
DISC_X0 = -1.5                     # left face of the disc
DISC_X1 = DISC_X0 + DISC_T
DISC_R = 21.8                      # rim circle; aws72 and aws74 trace to 22.7, the weight limit stops it here
TIP_R = 32.3
RUN_GAP = 1.2                      # air round the spinning weapon
SWEEP_R = TIP_R + RUN_GAP
BELL_R = 11.5                      # BE1806
MOTOR_BASE, MOTOR_FACE = 9.25, 9.25  # stator base / bell face from the motor origin
WM_X = DISC_X1 - MOTOR_FACE
WM_ROLL = 45.0                     # bolt pattern as in the photo, leads down and back
SLEEVE_R = BELL_R + 1.7            # hub sleeve between bell and disc bore
HUB_T = 3.0                        # an M2x5 then stops short of the windings
HUB_X1 = DISC_X1 + HUB_T
LUG_PCD_R = 16.4
LUG_R = 3.2
HUB_CAP_R = 14.6
BELL_HOLE = 3.18                   # 4x M2 on 9 mm in the bell face
SHAFT_D = 5.0
HUB_BORE = 4.0
PILOT_D = 2.0                      # through the BE1806 bore
BEARING_D, BEARING_W = 10.0, 4.0   # MR105 (5 x 10 x 4)
BEARING_X0 = HUB_X1 + 5.0

# --- weapon supports
TOWER_R = 14.4
TOWER_WALL = 1.4
TOWER_WAIST_Z = 18.6               # below this the plate is only as wide as its feet
TOWER_X1 = WM_X - MOTOR_BASE       # inner face of the motor plate
TOWER_T = 3.1
TOWER_X0 = TOWER_X1 - TOWER_T
TOWER_RIM_X = -5.5                 # drum rim stops short of the disc bolts
STEADY_R = PILOT_D / 2 + 0.05       # plain nylon bore that steadies the pilot behind the motor
POST_X0 = 8.0
POST_T = 3.0
HOUSING_R = BEARING_D / 2 + 1.7
POST_HALF_Y = 7.5
FOOT_SCREW = 3.9                    # screw line from the back of the plate, clear of it
FOOT = 6.3                         # screw feet of both uprights
FOOT_H = 8.8
TOWER_FOOT_DY = (-14.5, 4.0)       # the feet drop in behind the facet lip and spread the tower's tipping load
POST_FOOT_DY = (-10.5, 4.5)
TOWER_RIM_Z = 18.6                 # the drum rim starts above the pit pin
FIT = 0.15

# --- slot for the disc
SLOT_HALF = 6.6


def slot_rear_y(z, extra=0.0):
    """45 degree rear wall of the slot, just outside the tooth sweep."""
    return -29.2 - extra * math.sqrt(2) - z


SLOT_REAR_TOP = -48.9

# --- front (AWS72; the sizes that differ on the other fronts are in FRONTS below)
WEDGE_L = 24.1
NOSE_Z = 5.4
WEDGE_WALL = 1.0
FORK_T = 1.5
FORK_X = (11.4, 38.4)
FORK_TIP_Y = 44.3
FORK_TIP_Z = 0.35
FORK_PITCH = 3.0                   # degrees, nose down
FORK_SHANK, FORK_BARB, FORK_TAIL = 2.2, 2.9, 5.6   # heights; the barb passes the slot from behind
FORK_TAIL_L = 3.4
WEDGE_SCREWS = ((17.3, 9.2), (32.0, 9.2), (24.5, 8.3))  # (x, z)
WEDGE_GRIP = 3.0
BOSS_R = 2.4                       # boss round an M2 thread
EYE_R = 4.6
EYE_X = 25.3

# --- inside
BAT_PACK = Pack.of(BATTERY, yaw=90)         # long side along y
BAT = tuple(BAT_PACK.size[k] for k in (1, 0, 2))
BAT_AT = (TUB_HALF_W - 0.2 - BAT[1] / 2, -23.5, Z_FLOOR + BAT[2] / 2 + 0.2)
RX = Pack.of(RECEIVER).size        # on edge against the left wall
RX_AT = (-(TUB_HALF_W - WALL - 0.8 - RX[2] / 2), -25.8, Z_FLOOR + RX[1] / 2 + 0.05)
ESC = Pack.of(WEAPON_ESC).size     # on edge between the receiver and the motor tower
ESC_AT = (-28.4, -24.0, Z_FLOOR + ESC[1] / 2 + 0.05)
SWITCH_AT = (-28.0, -29.5, Z_TOP - 0.2 - 2.25)
SWITCH_EAR = 7.5
LID_BOSS = 2.3
LID_SCREWS = tuple((s * x, y) for x, y in ((WELL_X - WELL_WALL - LID_BOSS, WELL_Y - LID_BOSS), (22.0, -66.2)) for s in (1, -1))
PLATE_SCREWS = {1: ((-14.5, 18.4), (-36.5, 18.4)), -1: ((-9.95, 6.0), (-39.9, 18.4))}   # side: (y, z), clear of pack and boards
LOCK_PIN = (-2.5, 14.0)            # (y, z) of the pit pin that stops the tooth


def facet_z(y):
    return Z_KNEE + (Z_TOP - Z_KNEE) * (y / Y_CREST)


def ramp_y(z):
    return WEDGE_L * (Z_KNEE - z) / (Z_KNEE - NOSE_Z)



# --- interchangeable fronts: every photo shows another one on the same body, with the tooth parked at another angle
FRONTS = {
    "aws72": dict(WEDGE_L=WEDGE_L, NOSE_Z=NOSE_Z, FORK_X=FORK_X, FORK_TIP_Y=FORK_TIP_Y, TOOTH_DEG=72.0),    # two wedge pods, four short forks
    "aws74": dict(WEDGE_L=18.9, NOSE_Z=7.5, FORK_X=(38.6,), FORK_TIP_Y=53.7, TOOTH_DEG=41.0),              # two horns, two long forks
    "aws76": dict(WEDGE_L=22.5, NOSE_Z=4.5, FORK_X=(), FORK_TIP_Y=FORK_TIP_Y, TOOTH_DEG=107.0),            # one wide wedge with a clear blade
}
FRONT = "aws72"
HORN_X = (28.0, 35.0)              # inner side of an aws74 horn at its plate and at its nose
BLADE_T, BLADE_TIP_Z = 1.5, 0.4    # aws76 blade, lies in a step of the ramp and runs down to the floor
BLADE_Y = 11.5                     # rear edge of the blade
BLADE_SCREWS, BLADE_SCREW_Y = (12.2, 38.4), 14.7
SLOT_END = 12.0                    # aws76: the disc slot runs this far into the wedge


def use(front):
    """Switch the masters to one of the fronts."""
    g = globals()
    g.update(FRONTS[front], FRONT=front)
    g["FORK_LEN"] = FORK_TIP_Y - 0.1
    g["FORK_AT"] = (0.1, FORK_TIP_Z + FORK_LEN * math.sin(math.radians(FORK_PITCH)))   # (y, z) of the lower rear corner


use(FRONT)
