"""Recycler's numbers in mm. Front = +y, wheel axles at z = 0, floor at z = -WHEEL_R.

`u` is the distance towards the robot's LEFT, so x = -u: the numbers below are in u, make_spec.py and tub.py turn them round.
"""

from robot.cad.bay import Box3
from robot.cad.chassis import Gearmotor, Pack, Servo

# ---- bought parts, by catalogue id: swap one here and its pocket, the lid's ribs and the spec follow (robot/cad/chassis)
DRIVE_MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_350"
RX_BOARD = "bbb_malenki_nano"       # receiver and drive ESC
WEAPON_ESC = "bbb_ant_esc"
SERVO = "servo_cs07"
SWITCH = "switch_bbb_ant_rvrn2"

# ---- body masters
WIDTH = 101.6                       # over the pods: the AWS 67 cube
Y0, Y1 = -8.5, 36.0                 # tub rear / front face
ZL = 12.5                           # lid seat
WHEEL_R, WHEEL_W = 16.5, 9.5
WALL, BASE_T, LID_T = 1.2, 1.2, 1.2
CORNER = 1.05                       # inside corner radius of printed parts
FIT = 0.25                          # printed pocket clearance per side
SNUG = 0.15                         # the same for a board between two rails
SLIP = 0.12                         # between a lid rib and what it holds down
CLR = 1.0                           # running clearance beside the wheels
HOLE_SKIN = 0.9                     # skin left behind the front-wall holes, so no wire is exposed
WHEEL_BAY = 13.3                    # tub side to pod face
BELLY = 2.2                         # tub underside above the ground

DRIVE, BAT_PACK, RX_PACK = Gearmotor.of(DRIVE_MOTOR), Pack.of(BATTERY), Pack.of(RX_BOARD)
SERVO_ROT = (90, 0, -90)            # on its side, output towards the robot centre
SERVO_PART = Servo.of(SERVO, SERVO_ROT)

FLOOR = -WHEEL_R
XO = WIDTH / 2                      # pod outer face
HX = XO - WHEEL_BAY                 # tub half width
ZB = FLOOR + BELLY                  # tub underside
ZF = ZB + BASE_T                    # tub floor
XI, YI1 = HX - WALL, Y1 - WALL   # inner faces of the side and front walls
POD_T = 1.6
POST_R, HEAD_IN = 3.0, 1.55         # screw posts of the pods, depth of the head recess
WX = HX + CLR + WHEEL_W / 2

# ---- drive motors (origin on the shaft): a saddle behind the gearbox, one at the can's rear with the end stop
MOTOR_SLIP = 0.27                   # gearbox face to wall
MX = XI - DRIVE.face - MOTOR_SLIP
SADDLE, CHEEK = 5.0, 1.15           # length of a saddle, its front cheek
STOP_T, STOP_UP = 1.5, 3.7         # end stop behind the can; it ends under the solder tabs
SHAFT_GAP = 0.4                     # round the bushing in the wall slot
TONGUE_IN, TONGUE_OVER = 0.2, 0.7   # lid tongue in the slot: how much wider than the bushing, room over it
LID_RIB = (6.0, 7.5)                # lid rib on the motor, behind and ahead of its middle
FLARE, FLARE_Z = 5.0, 1.6           # the slot opens this wide at the top, for the round root of the tongue

# ---- drum
DY, DZ, DR = 52.5, -0.3, 12.5
TIP_R = 14.7                        # hook tip radius
TOOTH_T = 1.0
ARM_R = (-HX - 8.5, -HX - 4.0)      # arm on the dead-shaft side (robot's right)
BRG_WALL = (HX - 10.4, HX - 6.5)    # wall between drum and motor, holds the left drum bearing
ARM_L = (BRG_WALL[0], HX + 7.0)     # arm on the housing side (robot's left)
DX0, DX1 = ARM_R[1] + 1.5, BRG_WALL[0] - 1.1        # drum ends
TOOTH_AT = (8.7, 9.9)               # first hook plate from the drum's right end, last one from its left end
TOOTH_X = tuple(DX0 + TOOTH_AT[0] + i / 3 * (DX1 - DX0 - sum(TOOTH_AT)) for i in range(4))     # rear face of each hook plate
TUBE_R = 10.9                       # drum bore
ROD_R, ROD_AT, LOBE_R = 1.0, 8.4, 2.9
NUT_M2_T = 1.6

# ---- weapon motor: TC1404, base 6 one way from its centre, bell face 6 the other; it sits in a cup outboard of the drum
CPL = (BRG_WALL[1] + 1.15, BRG_WALL[1] + 5.4)       # flexible coupling between drum shaft and motor shaft
BELL_X = CPL[1] + 0.05              # bell face
WMX = BELL_X + 6.0
CAP_L = (WMX + 6.05, WMX + 8.05)    # motor plate closing the cup
CUP_R = 10.2
MOT_PCD = 9.0
EAR_AT, EAR_R, EAR_LEN = 13.4, 2.6, 9.6   # screw ears of the motor plate
EAR_DEG = (70, -70, 225)

# ---- arms
ARM_Y0, ARM_TOP = 21.95, 9.4
SHAFT_R, SHAFT_OUT = 2.0, 4.0
SPIN_GAP = 1.1                      # air round anything that turns with the drum
JOURNAL_R = 0.75                    # the TC1404's own shaft
BRG = (4.0, 8.0, 3.0)               # MR84: bore, OD, width
SIDE_SCREWS = ((28.2, -10.5), (31.8, -4.9), (31.8, 2.1))   # (y, z), M2x20 through pod + arm into the tub
LEAD_Z = (4.3, 7.3)                 # phase-lead channel in the left arm
LEAD_Y = (23.2, 25.7)               # channel down the arm tab
LEAD_IN_Z = (-8.0, -3.4)            # where it enters the tub, under the receiver
PAD_Y0, PAD_TOP = 24.0, 6.0         # pad on the tub's right side under the arm

# ---- screws of the tub and the lid
PILOT_R, CLEAR_R = 0.8, 1.2         # M2 into the print, M2 through it
LID_SCREW_X, LID_SCREW_Y = HX - 5.3, 31.0
LID_SCREWS = ((LID_SCREW_X, LID_SCREW_Y), (-LID_SCREW_X, LID_SCREW_Y), (7.4, -3.7), (-7.4, -3.7))
LID_POST_R, LID_PILOT = 2.6, 8.0
COLUMN = (HX - 9.1, 28.4)           # front corner columns: inner side, rear face; take the side screws and a lid screw
COLUMN_LOW = (25.8, 5.2)            # their lower part: rear face, top

# ---- battery, receiver and weapon ESC
BAT_END, BAT_Y = 7.0, 16.0          # its left end, its middle
BAT = (BAT_END - BAT_PACK.size[0] / 2, BAT_Y, *BAT_PACK.size)       # u, y centre, size
RAIL_T, RAIL_UP, RAIL_LAP = 1.2, 4.0, 6.0
RAIL_OPEN = 3.0                     # the corner at the right column is open this far along the battery
ESC = (21.8, 16.5, *(Pack.of(WEAPON_ESC).size[i] for i in (0, 2, 1)))      # on its edge under the receiver: u, y centre, size
RX_Z = ZF + max(BAT[4], ESC[4]) + SLIP      # underside of the receiver, clear of the battery and the weapon ESC
RX = (18.95, 15.85, *RX_PACK.size)  # on two ribs above the weapon ESC
RIBS = ((BAT_END + FIT, 1.2), (HX - 6.6, 1.3))      # u, thickness
RIB_GAP = (12.0, 20.5)              # y range between the two pillars of a rib: the weapon ESC and its leads
RX_STOP = (0.13, 2.5, -3.35)        # end stop of the board: play, half width, from the board's middle
ESC_RAIL_UP, ESC_SHARE = 6.0, (1.0, 0.54)

# ---- servo and its self-righting arm
SX, SY, SZ = -16.65, 18.0, ZL - 0.1 - SERVO_PART.body.size[2] / 2
SERVO_BOXES = SERVO_PART.at(-SX, SY, SZ)
SERVO_BOX, EAR_LOW, EAR_HIGH = SERVO_BOXES.values()
EAR_FIT, EAR_T, EAR_GAP = 0.12, 1.6, 0.6            # slot clearance, printed thickness beside the ear, room to the body
EAR_SLOT = (-EAR_HIGH.hi[0] - EAR_FIT, -EAR_HIGH.lo[0] + EAR_FIT)     # u range
SR_Y, SR_Z = SY - 6.0, SZ
SR_X = (SX + SERVO_PART.body.size[0] / 2, SX + SERVO_PART.body.size[0] / 2 + 4.5)
SR_NOTCH = (0.3, 0.6, 1.5)          # notch in the front wall for the arm: play right and left, depth

# ---- front wall holes: (z, number) of each row
HOLES, HOLE_R, HOLE_PITCH = ((7.4, 7), (1.6, 6)), 2.4, 9.0

# ---- lid
BROW = 0.8                          # the lid's lip over the front wall
PASS = 3.0                          # how far a cutter with round edges starts outside the part
SWITCH_DROP = 1.74                  # centre of the switch below its ears
SW_AT = (20.0, 9.8)
SW_SEAT, SW_PITCH = 12.2, 15.0      # ear seat height in the lid recess, ear screw pitch
SW_TRAY = (12.6, 5.5, 1.4)          # tray under the ears: half length, half width, floor
SW_RECESS = (11.3, 4.1)             # half length and width of the ears' recess
SW_BODY = (5.6, 3.45, 9.0)          # half length and width of the body's way through, depth
SW_BOSS = (4.0, 2.6, 2.25, 6.2)     # inner end, past the screw, half width, depth
TROUGH = (SR_X[0] + 0.05, SR_X[1] + 0.6)    # arm slot in the lid and the trough under it
TROUGH_Y0, TROUGH_DEEP, TROUGH_FRONT = SR_Y - 10.2, 4.8, 1.6
BAT_PAD = (11.0, 22.0, 0.1)         # block on the battery: y range, overlap with the trough's floor
RX_POST = (2.0, 19.5, 24.0, 0.4)    # posts on the receiver: thickness, y range, the left one's shift
RX_END = (13.6, 18.0, 0.3)          # the receiver's right end stop: y range, above its underside
PANEL = (3.0, 25.0, 19.0, 31.0)     # raised name panel on the robot's left half
PANEL_UP = 0.8
WINDOW = (9.5, 1.5, 8.5, 8.0)       # over the servo label, from the servo's middle: right, left (from its end), rear, front


def standing(u, y, z0, size) -> Box3:
    """Box of a part that stands on z0 with its middle at (u, y), in the robot's frame."""
    a, b, c = size
    return Box3((-u - a / 2, y - b / 2, z0), (-u + a / 2, y + b / 2, z0 + c))


BAT_BOX = standing(*BAT[:2], ZF, BAT[2:])
RX_BOX = standing(*RX[:2], RX_Z, RX[2:])
ESC_BOX = standing(*ESC[:2], ZF, ESC[2:])
