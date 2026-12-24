"""Every dimension of Tip and Pit, in mm. Wheel axle = X axis, floor = -WHEEL_R.

Outside proportions come from a camera solve on both photos (lid screws, lid corners, wheel rims and flap corners), which
fixes everything but the scale. Scale: the lid screw heads are M2 countersunk, which makes the wheels 29 mm."""
import math

from robot.cad.chassis import Gearmotor, Pack

# ---- masters: change one line here and the tub, the lid and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
RECEIVER = "bbb_malenki_nano"
SWITCH = "switch_slide_12x4"
HALF_W = 36.0             # body half width; the wheels, motors, screws, switch and flap move with it
HALF_H = 9.0              # body half height, well inside the wheels, so it drives either way up
FRONT_Y = 28.8            # front face; the pack, the receiver, the front screws and the flap move with it

EPS = 0.01
FIT = 0.2                 # gap per side round a bought part in its printed seat
SLIDE = 0.15              # gap under a lid rib that holds a part down
RUN = 1.0                 # air between turning and fixed parts

# ---- outside, from the photos
WHEEL_R = 14.6
WHEEL_W = 8.0
WHEEL_IN = HALF_W + RUN   # inner face of a wheel
FLOOR_Z = -WHEEL_R
BARREL_R = 11.8           # round back of the body, on the wheel axle; it stands above the lid
REAR_Y = -BARREL_R
SCREW_X = HALF_W - 3.1
SCREW_YF = FRONT_Y - 3.4
SCREW_YR = 1.6             # 0.8 mm ahead of the photo solve, so the countersink clears the rounded step
STEP_Y = -1.9             # the flat lid ends here in a step up to the round back

# ---- shells
WALL = 1.6
FLOOR_T = 1.6
LID_T = 1.8
RIB = 1.2
ROOT = WALL / 2            # ribs and bosses run this deep into the wall they stand on
IN_X = HALF_W - WALL
IN_F = FRONT_Y - WALL
IN_BOT = -HALF_H + FLOOR_T
LID_Z = HALF_H - LID_T     # underside of the lid = top of the tub walls
SPLIT_Y = -4.6             # behind this line the lid wraps down over the back to the axle height
LIP = 2.0                  # lid locating rib depth

# ---- drive
MOT = Gearmotor.of(MOTOR)
SHAFT_OUT = 0.5            # the shaft's end stands this far out of the body, inside the hub
MOTOR_X = HALF_W + SHAFT_OUT - MOT.tip
PLATE_X = MOTOR_X + MOT.face         # inner face of the plate the gearbox bears on
MOTOR_GAP = 2 * (MOTOR_X + MOT.back)  # between the two motors: one slides in by this, then lifts out with its shaft clear of the screw column
PLATE_T = 1.5
COLLAR_ROOM = 0.35         # round the raised ring on the gearbox face
PLATE_TOP = 4.8
COLUMN_X = SCREW_X - 2.9   # inner face of the rear screw column

# ---- wheels
HUB_R = 12.0               # AWS62: the tyre is a thin ring, its bore 0.82 of its diameter
RIM_T = 1.4
WEB_T = 1.8                # disc that closes the outer end of the hub
MARK_T = 0.8               # black inlay in that disc: a thin ring at its edge and a three-armed mark in the middle
RING_T = 1.0
SLOT_ARMS = ((90.0, 1.8, 4.6), (210.0, 3.0, 5.4), (330.0, 1.8, 4.6))   # arms of the mark: angle, width, reach
BOSS_R = 4.0
SPIGOT_R = 2.6             # hub boss reaches through the end wall to grip the shaft
SPIGOT_IN = PLATE_X + PLATE_T + 0.4
SPIGOT_HOLE = SPIGOT_R + 0.5
HUB_RECESS = 1.6           # the hub sits back from the tyre's outer face, as in the AWS63 photo
BORE_FIT = 0.0             # line to line: a printed bore comes out a little small and grips
TYRE_FIT = 0.1             # tyre bore is this much smaller than the hub

# ---- electronics
SIT = 0.02                 # a part stands this far above the tub's floor
BAT_PACK = Pack.of(BATTERY, 180)     # its lead leaves towards the motors
BAT_L, BAT_W, BAT_H = BAT_PACK.size
BAT_Y = IN_F - 1.0 - BAT_W / 2       # wall and air to the flap in front, room for the switch leads behind
BOARD = Pack.of(RECEIVER)
ESC_L, ESC_W, ESC_T = BOARD.size
ESC_Y = IN_F - FIT - ESC_W / 2
ESC_Z = IN_BOT + SIT + BAT_H + SLIDE + ESC_T / 2
SLIDER = Pack.of(SWITCH, 90)
SW_W, SW_L, SW_H = SLIDER.size
SW_FIT = 0.1
SW_X = PLATE_X - 0.3 - RIB - SW_FIT - SW_W / 2      # beside the pack, just inside the motor plate
SW_Y = 15.0
SW_LIP = 1.0               # the top of the switch stands this far out of its box
SW_SLOT_L, SW_SLOT_W = 8.0, 2.6
SW_SLOT_END = 1.0          # the slot widens to the case at its front end for a fingernail
CORNER_LAP = 2.4           # the walls round the pack's corners reach this far along each side
FINGER = 2.05              # half width of the lid's finger behind a motor, between its solder tabs
RIB_L = 6.0                # length of a lid rib across a motor
PRESS_OUT = 0.41           # these ribs stand over the saddles: this share of the motor's length from its middle

# ---- fasteners
M2_CLEAR = 2.4
M2_LEN = 5.0
CSK_DK = 3.8
CSK_K = 1.2
CSK_FIT = 0.1             # countersink radius over the head's
INSERT_L, INSERT_BORE_R = 3.0, 1.45
INSERT_Z = LID_Z - 0.1 - INSERT_L / 2
BOSS_OD = 6.4
BOSS_H = 6.5               # height of the front corner bosses under the lid

# ---- flap: 0.8 mm aluminium, rolled round a 1.5 mm steel pin low on the front face
SHEET = 0.8
PIN_R = 0.75
EYE_RI = 0.9
EYE_RO = EYE_RI + SHEET
HINGE_GAP = 0.6
HINGE_Y = FRONT_Y + EYE_RO + HINGE_GAP
HINGE_Z = -5.4
FLAP_HW = HALF_W - 1.0
FLAP_LEN = 28.8
TIP_GAP = 0.2              # tip clear of the floor at rest, so the wheels stay the lowest point
CURL = 175.0               # degrees the sheet wraps round the pin before the straight hem; the body front stops the hem sliding off
HEM = 3.5                  # hem folded back under the sheet
LUG_R = 2.4
LUG_W = 6.0
LUG_X = HALF_W - 7.0
LUG_XS = (-LUG_X, 0.0, LUG_X)
LUG_GAP = 0.4
FLAP_UP = 85.0             # joint travel; the flap reaches the floor inverted at about 70 degrees


def tilt_of(length, eye_r):
    """Angle that puts the flap's lower front edge TIP_GAP above the floor."""
    drop = HINGE_Z - (FLOOR_Z + TIP_GAP)
    r = math.hypot(length, eye_r)
    return math.degrees(math.asin(drop / r) + math.atan2(eye_r, length))


FLAP_TILT = tilt_of(FLAP_LEN, EYE_RI)
FLAP_CORNER = 0.0          # round front corners of the sheet
FLAP_MATERIAL = "aluminium"

# ---- marker-pen pattern, printed as a black inlay
INK_T = 0.8                # pocket in the lid
INK_KEY = 0.25             # the ink runs this much deeper than the pocket, so the two colours fuse
INK_NOTE = 5.0             # spacing of the notes on the pocket's corner
INK_EDGE = 0.8             # white border left round the black field
INK_SIDE = -1              # black end of the lid: robot's left (-1) or right (+1)
INK_FLIP = False           # which way the saw teeth lean: slope from root to tip runs to the front (False) or to the back
INK_TEETH = 3
INK_ROOT, INK_TIP = 7.4, -2.9    # distance of the saw-tooth roots and tips from the middle, towards the black end
INK_FLAT = 1.6             # width of the blunt tooth ends
TOOTH_R = 0.4
BACK_T = 0.6               # the pattern runs on over the round back: depth of that pocket
BACK_KEY = 0.35
BACK_FLAT = 2.6            # its blunt tooth ends
BACK_R = 1.5               # and its corners, wide enough for the round floor of the pocket
# part: (host, first and last angle on the barrel from +Y, teeth). AWS63 shows Pit's back black down to 38 degrees under the axle.
INK_BACK = {"ink_back": ("lid", 107.0, 173.0, 2), "ink_low": ("tub", 186.0, 218.0, 1)}
INK_END = None             # (y0, y1, z0, z1) of a black end wall
PEN = 2.2                  # stroke width
PEN_R = 1.0                # round corners of the pen strokes
PEN_R_IN = 0.3
LETTER = 8.6               # height and width of a letter
# letter: centre on the lid, turn (the reader stands in front of the robot); AWS62 through the four lid screws
LETTER_AT = {"p": ((12.4, 5.2), 177.0), "i": ((24.7, 13.4), 155.0), "t": ((12.8, 22.0), 177.0)}
# strokes in letter units from the centre (1 = half a letter), corner to corner: x0, y0, x1, y1. The P is drawn open, like a "?"
LETTER_PEN = {"p": ((-1, 1, 1, 1), (1, 0, 1, 1), (-1, 0, 1, 0), (-1, -1, -1, 0)), "i": ((-0.15, -0.7, 0.15, 0.7),),
              "t": ((-1.2, 1, 1.2, 1), (0, -0.7, 0, 1))}

# ---- facts of the spec record
PAIR = 2                   # robots in the cluster
MASS_MAX, SQUARE_MAX = 150.0, 150.0      # AWS limits: grams for the whole cluster, mm for the footprint
CELLS = 2
AWG_POWER, AWG_MOTOR = 24, 26
PRINT_FILL = 1.0           # thin walls, printed solid
TYRE_FILL = 0.9
M2 = 2.0
PIN_PRESS, SHAFT_PRESS = 0.05, 0.08      # interference of the hinge pin and of the hub on its D shaft
INSERT_PRESS, INSERT_BITE = 0.15, 0.2    # insert knurl in its bore, and the overlap that leaves in the model

NOTCH_R = 1.05             # inside corners of the prints
NOTCH_STEP = 0.2           # and this much more where the kernel refuses that
NOTCH_TURN = 30.0          # degrees; flatter corners stay as they are

WHITE, WHEEL_WHITE, HUB_WHITE, INK, STEEL = "#ecebe6", "#dcd9d0", "#e9e7dc", "#1d1b26", "#8d8f92"
FLAP_COLOR = "#b9bdc2"
