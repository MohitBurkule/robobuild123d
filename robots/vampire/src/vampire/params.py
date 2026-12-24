"""Vampire masters, in mm. X robot right (the VAMPIRE side), Y forward, Z up, floor at Z = 0.

Outline numbers come from one bundle adjustment over the three reference photos (35 landmarks, mirror symmetry,
three pinhole cameras; see BUILD_NOTES.md). Scale: body width = 101.6 (the 4 inch cube it was built for), which puts the
motor bell at 27.7, the 27.5 mm of the BrotherHobby Tornado T2 in the photos. Everything else is a relation.
"""
import math

# ---- photo landmarks, right half (x, y); the left half mirrors them
A = (50.8, 24.7)            # wall crease, side facet to front facet
B = (50.8, -8.9)            # wall crease, side facet to rear diagonal
C = (21.8, -42.8)           # wall crease, rear diagonal to rear facet
T = (40.0, 39.0)            # front tip of the front facet
WALL_H = 18.5
TOP_DROP = 0.5              # plate top below the wall's rim
STANDOFF = (30.8, -20.6)    # the button screws in the clear plate
FRONT_NUT = (39.8, 29.2)    # nut on the carbon beside the front facet
BASE_FRONT = [(30.6, 35.0), (21.3, 34.6), (11.6, 45.2), (4.0, 42.7)]   # bat-wing front edge
MOTOR_Y = 24.7
AXLE_Y = 8.35
WHEEL_X0, WHEEL_W = 41.2, 6.8
WHEEL_D = 23.6

# ---- hardware
M2_NUT_H, M2_NUT_AF = 1.6, 4.0

# ---- sheet stock and bends
WALL_T = 1.0                # aluminium
BASE_T = 1.0                # carbon
PLATE_T = 1.0               # polycarbonate
BAR_T = 2.0                 # titanium; 2.0 to 2.2 measured on the bar edge in aws74 and aws76
SHIM_T = 0.3                # brass shim stock, keeps the bell screws out of the windings
WALL_R = WALL_T             # inside bend radius
PLATE_R = PLATE_T
CUT_R = 0.6                 # corner radius of cut outlines
FIT = 0.2
EPS = 0.05

# ---- drive
MOTOR_ID = "bbb_n10_1000rpm"
GB_FACE, GB_L = 11.25, 9.0  # gearbox output face and length in the motor's frame
CAN_BACK = 12.75
GB_W, GB_H, CAN_R = 12.0, 10.0, 6.0
BUSH_R = 2.0
MOTOR_LIFT = 0.1            # gearbox above the carbon
SHAFT_R, FLAT_Z = 1.5, 1.0
BORE_FIT = 0.05

# ---- heights
AXLE_Z = WHEEL_D / 2
BASE_Z1 = AXLE_Z - GB_H / 2 - MOTOR_LIFT
BASE_Z0 = BASE_Z1 - BASE_T
WALL_Z0 = BASE_Z0 - WALL_T  # the wall's foot tabs lie under the carbon
WALL_Z1 = WALL_Z0 + WALL_H
PLATE_Z1 = WALL_Z1 - TOP_DROP
PLATE_Z0 = PLATE_Z1 - PLATE_T

# ---- wheel: rubber ribbed tyre on a printed hub
RIB_N, RIB_H = 40, 0.6
TYRE_T = 2.2
HUB_R = WHEEL_D / 2 - TYRE_T
RIM_T, BOSS_R, WEB_T = 1.5, 4.0, 1.6
WHEEL_X = WHEEL_X0 + WHEEL_W / 2

# ---- prints
NOTCH_TURN = 30.0           # degrees: a fold this sharp is a corner
SOFT_R = 1.15               # every inside corner of a print

# ---- gearmotor bracket: gearbox screwed by its face to the cheek, an arch over it, an ear with a nut at each end
BR_X1 = 38.1                # outboard face
CHEEK_T = 1.3
BR_WALL = 0.95
BR_H = 12.4
BR_AIR = SOFT_R + EPS       # room round the gearbox for the rounded inside corners
EAR_T, EAR_R = 3.0, 3.5
EAR_PITCH = 2 * (GB_W / 2 + BR_AIR + BR_WALL + SOFT_R + EPS + M2_NUT_AF / 2)
MOTOR_X = BR_X1 - CHEEK_T - GB_FACE - EPS
BR_X0 = MOTOR_X + GB_FACE - GB_L - FIT
FACE_SCREW, FACE_CLEAR = 4.5, 1.8   # M1.6 screws into the gearbox face, either side of the shaft
EAR_X = (BR_X0 + BR_X1) / 2
GAP = 0.15                  # assembly gap round bought parts

# ---- wall foot tabs, one per screw
TAB_HALF = 4.0
TAB_EDGE = 3.2              # tab beyond the screw centre
BASE_GAP = WALL_R + 0.1     # carbon edge to the wall's inner face, clear of the tab bends
TIP_H = 2.4                 # wall height left at the front tip

# ---- clear plate (photo: wheel and bracket notches, two legs folded down beside the motor)
PLATE_GAP = 0.4
NOTCH_Y0, NOTCH_X, BLOCK_Y = -1.6, 39.0, 11.4
LEG_X0, LEG_X1, LEG_Y = 17.8, 27.7, 17.9
LEG_DEG, LEG_END_Z = 75.0, 4.4 - 1.8 + BASE_Z1
MOTOR_EDGE = (12.0, 9.8)   # plate edge behind the motor

# ---- weapon
WMOTOR_ID = "emax_eco2207_1900kv"
WMOTOR_BASE, WMOTOR_CAP = -10.3, 10.3       # catalogue: base face and bell cap on the motor axis
WMOTOR_HOLE = 8.0                           # 16 x 16 mounting square
WMOTOR_SHAFT_R = 2.5
WMOTOR_Z = BASE_Z1 - WMOTOR_BASE
BAR_Z = WMOTOR_Z + WMOTOR_CAP + SHIM_T
ARM_L, ARM_W2 = 65.5, 7.9                   # long arm, half width
FLARE_U, FLARE_W2 = 60.0, 10.4
PAD_U0, PAD_U1, PAD_U2, PAD_L = 39.0, 41.4, 53.0, 56.2   # shoulder, full width, corner cut, end
PAD_W2, PAD_END_W2, SHOULDER_W2 = 14.9, 8.0, 10.0
BAR_SCREW = 3.3                             # half side of the four-screw square
LOCATE_U, LOCATE_R = 6.0, 1.6
STUB_R = 1.5                # shaft end seen in the bar
SHAFT_ID = 3.4
SHAFT_AIR = 1.1             # carbon clear of the turning shaft
SHIM_R = 8.5
ANGLES = {"aws71": 118.0, "aws74": 84.0, "aws76": 109.7}   # long arm in each photo, degrees from +X

# ---- electronics
BATTERY_ID = "lipo_2s_180_turnabot"
BAT = (36.0, 18.0, 11.0)
BAT_Y = -31.0
RX_ID = "malenki_nano"
RX = (23.0, 16.0, 5.0)
RX_X, RX_Y = -12.5, -7.5
ESC_ID = "bbb_ant_esc"
ESC = (22.0, 11.0, 4.0)
ESC_X = 13.5
ESC_Y = RX_Y + RX[1] / 2 - ESC[1] / 2     # front edges in line
LEAD_X = MOTOR_X - CAN_BACK - 2.2     # left motor leads come to the tags from inboard, behind the curtain
LEAD_Z = BASE_Z1 + 2.0       # ESC leads run at its mid height
SWITCH_ID = "switch_bbb_ant_rvrn2"
SW_X, SW_Y = 24.2, -24.8
SW_FACE, SW_HOLE, SW_FLANGE_T = 2.25, 7.5, 0.5
SW_Z = BASE_Z1 + SW_FACE
LEVER = (7.0, 4.2)          # slot in the carbon

# ---- printed cradle: a frame under the clear plate; posts reach the carbon round each part, pads sit above it
DECK_T = 1.2
DECK_Z1 = PLATE_Z0 - 0.1
DECK_Z0 = DECK_Z1 - DECK_T
POST_T, POST_W, STOP_W = 1.2, 3.0, 2.2      # posts beside a part: thickness, width; narrow stops between two leads
RAIL_W = 3.0
COLLAR_W, COLLAR_H = 1.4, 3.0
FOOT_GAP = 0.05             # posts above the carbon
STEP = POST_T + GAP         # outer face of a post from its part
BAT_POST_X = 12.0           # posts either side of the battery's plug
BAT_PAD_Y = 6.0
RX_POST_X = 7.5
RX_SIDE_W = 5.0             # fills the side between its battery and motor leads
ESC_POST_X = 6.0
RX_ESC_STOP = RX_Y - 0.4    # between the weapon signal lead and the motor leads
SHIELD_X1 = BR_X0 - 0.4     # the outer front posts run on to the brackets and hide the boards from the wheel openings
CURTAIN_Y1, CURTAIN_W2 = MOTOR_EDGE[1] - 0.2, MOTOR_X - CAN_BACK - 0.35   # wall behind the weapon motor: no straight view of the electronics
CAN_SHIELD_Y0 = AXLE_Y + CAN_R + 0.6             # walls in front of the drive motor cans: they carry the brackets' black front faces
CAN_SHIELD_Y1 = CAN_SHIELD_Y0 + POST_T           # on to the weapon motor, under the clear plate's folded legs
WIRE_GATE = (5.0, 4.5)      # half width and height of its opening for the three motor leads

# ---- fasteners
STANDOFF_R = 2.9
M2_CLEAR, M3_CLEAR, M3_TAP = 2.2, 3.2, 2.5


def unit(p, q):
    d = math.dist(p, q)
    return ((q[0] - p[0]) / d, (q[1] - p[1]) / d)


def inward(p, q):
    """Unit normal of the right-half facet p -> q that points into the robot (facets run front to rear)."""
    ux, uy = unit(p, q)
    return (uy, -ux) if uy * p[0] - ux * p[1] < 0 else (-uy, ux)


HOLES = {FRONT_NUT: M2_CLEAR, STANDOFF: M3_CLEAR}   # screws through the wall's feet and the carbon
CREASE_FLAT = 2.0           # the front facet stays full height this far past the crease


def outer(size, centre, axis, side):
    """Outer face of a post on that side of a boxed part."""
    return centre + side * (size[axis] / 2 + STEP)
