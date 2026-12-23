"""Wendsleydale master dimensions (mm). Frame: floor z = 0, +x robot right, +y front, +z up.

Read from the photos (AWS 63 / 65 / 68), scaled on the 96 mm width over the clear side plates. Everything in the
"derived" block follows from the masters, so moving a master moves its neighbours.
"""
import math

# ---------------------------------------------------------------------------------------------- bought-in parts
MOTOR_ID = "bbb_n10_1000rpm"
SERVO_ID = "servo_cs07"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "bbb_malenki_nano"
SWITCH_ID = "switch_bbb_ant_rvrn2"
PRINT_MAT = "petg"

# ------------------------------------------------------------------------------------------------- walls, fits
WALL = 1.6          # printed wall
FLOOR_T = 1.4
SKIN = 2.0          # lid and flipper skin
RUN = 0.8           # gap between moving and fixed prints
FIT = 0.15          # pocket clearance per side
CUT = 100.0         # "through everything" length for cutting tools
R_IN = 1.2          # inside corner fillet

# -------------------------------------------------------------------------------------------------- side plates
PLATE_T = 1.5
PLATE_IN = 46.0                         # inner face, |x|
PLATE_OUT = PLATE_IN + PLATE_T
TIP_Y = 53.0
TIP_Z = 0.8
TIP_R = 0.8
PLATE_Z0 = 1.6
PLATE_REAR_Y = -42.0
PLATE_TOP_Z = 31.5
PLATE_R_TOP = 6.0
PLATE_R_LOW = 6.0

# ------------------------------------------------------------------------------------------------------- wheels
WHEEL_R = 13.5
AXLE_Y = -34.0
AXLE_Z = WHEEL_R
TYRE_T = 3.6
TYRE_X0 = 28.0
TYRE_X1 = 40.5
HUB_X1 = 44.6
HUB_R = WHEEL_R - TYRE_T
HUB_WALL = 1.4
WEB_X0 = 37.0       # hub disc starts here: outboard of the gearbox face
WEB_X1 = 40.0
BOSS_R = 3.6
SPOKE_R = 6.4       # two windows in the hub face (AWS 63)
SPOKE_HOLE_R = 1.7
GROOVES = 3
GROOVE_W = 1.0
GROOVE_D = 0.7

# -------------------------------------------------------------------------------------------- drive motor (N10)
MOTOR_X = 24.4      # catalog origin, |x|
MOTOR_BACK = 12.0   # origin to can back
MOTOR_FACE = 11.25  # origin to gearbox face
MOTOR_W = 12.0      # along y
MOTOR_H = 10.0      # along z
SHAFT_D = 3.0
SHAFT_FLAT = 1.0    # axis to the D flat
MOTOR_WALL = 1.2

# ------------------------------------------------------------------------------------------------- rear housing
HOUSE_X = 25.0
HOUSE_REAR = -47.0
HOUSE_Z0 = 2.0
HOUSE_TOP = 32.6
EAR_X0 = 16.8       # ears either side of the flipper root
EAR_FRONT = -27.6
HOUSE_R_LOW = 8.0
HOUSE_R_TOP = 9.0
WINDOW_Z = 14.0     # sill of the rear window the servo shows through

# ----------------------------------------------------------------------------------------- hinge, servo, flipper
HINGE_Y = -34.0
HINGE_Z = 24.5
PIN_D = 3.0
PIN_L = 10.0
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7
SERVO_OUT = 5.5     # output axis from the case centre, along its length
SERVO_X = -0.5
SERVO_Y = HINGE_Y + SERVO_OUT
SERVO_TOP = HINGE_Z + SERVO_W / 2
SERVO_BOT = HINGE_Z - SERVO_W / 2
TAB_X = SERVO_X + 5.65          # inboard face of the mounting ears
TAB_T = 2.5
TAB_HOLE = 13.75
TAB_HALF = 16.0

ARM_X = 16.0
CHEEK_X = 13.3
HUB_R_ARM = 3.8
LIFT_DEG = 48.0                 # AWS 63 shows the arm at about this angle
HORN_X0, HORN_X1 = 11.2, 14.2
HORN_R = 3.6
HORN_L = 12.0
HORN_W = 4.6

# --------------------------------------------------------------------------------------------------------- lids
LID_REAR = (-27.0, 29.0)        # (y, z) top line: rear edge, crease, front edge
LID_CREASE = (0.0, 21.8)
LID_FRONT = (37.0, 7.6)
LID_X0 = 16.9
LID_X1 = PLATE_IN - 0.2
PAD_L = 14.5                    # orange pad, along the slope
PAD_T = 2.6

# --------------------------------------------------------------------------------------------- flipper top line
HUMP = ((-31.0, 34.0), (-20.0, 35.4), (-9.4, 33.0))      # arc over the servo: start, crest, end
ARM_LOW = (3.0, 21.4)
TEE_Y0 = 37.9
TEE_Y1 = 48.0
TEE_X = PLATE_IN - RUN
TEE_Z0 = 0.8
LIP_T = 0.8
TAB_FRONT_L = 3.0
TAB_FRONT_W = 6.0
TAB_FRONT_X = 37.0
RIB_H = 4.0                     # stiffening rib under the arm edges
RIB_T = 1.8

# ----------------------------------------------------------------------------------------------- servo cap (bar)
CAP_X = 21.4
CAP_IN_X = CHEEK_X - RUN
CAP_Y0 = HOUSE_REAR + 1.6
CAP_WING_Y1 = HINGE_Y - 5.6
CAP_Y1 = HINGE_Y + 1.6

# ------------------------------------------------------------------------------------------------------ fenders
FEND_R0 = WHEEL_R + 1.3
FEND_R1 = FEND_R0 + 4.4
FEND_A0, FEND_A1 = 74.0, 122.0  # deg about the axle from +y
FEND_SCREW_A = (82.0, 107.0)
FEND_PEG_A = 95.0
FEND_PEG_D = 3.0
FEND_PEG_L = 3.0

# ------------------------------------------------------------------------------------------- side guard brackets
GUARD_T = 2.4
GUARD_R = 20.6      # screw circle about the axle
GUARD_A = 22.0
GUARD_W = 4.6
GUARD_BOSS_R = 2.9

# ----------------------------------------------------------------------------------------------------- screws M2
SCREW_CLR = 2.4
SCREW_PILOT = 1.6
SCREW_L = 8.0
BOSS_OD = 6.0

# ---------------------------------------------------------------------------------------------------- the tub
TUB_FRONT = 36.2
WELL_Y = AXLE_Y + WHEEL_R + 1.2          # front of the wheel well
BAY_X = EAR_X0 + 0.2                     # inner bay wall, channel side
SIDE_X = PLATE_IN
FLOOR_Z = HOUSE_Z0 + FLOOR_T
WIRE_Y0, WIRE_Y1 = -8.0, 8.0             # wire doorway through both bay walls
WIRE_Z1 = 11.0


# ------------------------------------------------------------------------------------------------------- derived
def lerp(a, b, t):
    return a + (b - a) * t


def on_circle(cy, cz, r, deg):
    a = math.radians(deg)
    return (cy + r * math.cos(a), cz + r * math.sin(a))


def slope(p, q):
    """Angle of the falling line p -> q, degrees (positive = falls toward the front)."""
    return math.degrees(math.atan2(p[1] - q[1], q[0] - p[0]))


REAR_SLOPE = slope(LID_REAR, LID_CREASE)
FRONT_SLOPE = slope(LID_CREASE, LID_FRONT)


def lid_top(y):
    a, b = (LID_REAR, LID_CREASE) if y < LID_CREASE[0] else (LID_CREASE, LID_FRONT)
    return lerp(a[1], b[1], (y - a[0]) / (b[0] - a[0]))


def lid_slope(y):
    return REAR_SLOPE if y < LID_CREASE[0] else FRONT_SLOPE


# Lid screws (x, y): two at the rear, one at the inner front corner, two in the orange pad (AWS 68)
LID_SCREWS = ((26.5, -13.5), (40.0, -13.5), (21.4, 14.0))
PAD_SCREWS = ((21.4, 30.0), (33.0, 30.0))
# Side plate screws (y, z) besides the two through the guard and the two into the fender
PLATE_SCREWS = ((-10.5, 17.3), (31.0, 5.4))
GUARD_SCREWS = tuple(on_circle(AXLE_Y, AXLE_Z, GUARD_R, s * GUARD_A) for s in (1, -1))
FEND_SCREWS = tuple(on_circle(AXLE_Y, AXLE_Z, (FEND_R0 + FEND_R1) / 2, a) for a in FEND_SCREW_A)
FEND_PEG = on_circle(AXLE_Y, AXLE_Z, (FEND_R0 + FEND_R1) / 2, FEND_PEG_A)
CAP_SCREW = (19.0, HOUSE_REAR + 5.0)

# outlines as (y, z)
PLATE_SHOULDER_Y = AXLE_Y + 3.0         # where the plate's sloped top edge meets its short flat
TEE_BACK_Z = lid_top(LID_FRONT[0])
# lower edge of the arm's side walls, front to rear: thin rib, then deep cheeks that end at the hinge hub
ARM_UNDER = ((TEE_Y0, TEE_BACK_Z - RIB_H), (ARM_LOW[0], ARM_LOW[1] - RIB_H), (HUMP[2][0], HINGE_Z - RIB_H),
             (HINGE_Y, HINGE_Z - HUB_R_ARM), (HINGE_Y, HINGE_Z + HUB_R_ARM))
TEE_HOLLOW = ((TEE_Y0 + SKIN, 0.0), (TEE_Y1 - SKIN * 2, 0.0), (TEE_Y0 + SKIN, TEE_BACK_Z - 2 * SKIN))

# --------------------------------------------------------------------------------------------------- electronics
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
ESC_L, ESC_W, ESC_H = 32.0, 19.0, 2.5
BAT = (-33.8, 2.2, FLOOR_Z + BAT_H / 2)
ESC = (33.8, 4.4, FLOOR_Z + ESC_H / 2)
FENCE_H = 5.0                            # printed fence that locates the battery and the ESC on the floor
FENCE_T = 1.2
KEEP_T = 1.8                             # ribs under the lids that hold them down
KEEP_L = 12.0
KEEP_Y = 0.0
SWITCH_X, SWITCH_Y = 31.4, -5.0
SW_FLANGE = (20.0, 5.8, 2.25)            # flange length, width, height of its top above the catalog origin
SW_BODY = (10.6, 3.5)                    # body length, height
SW_LEVER = (2.9, 3.0, 1.75)              # lever length, width, offset
SW_TRAVEL = 3.0
