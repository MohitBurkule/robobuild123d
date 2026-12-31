"""Beater Griffin masters (mm). Shape numbers come from a 2-photo camera solve (aws67, aws70; see DESCRIPTION.md), scaled by
the BE1806's 23 mm bell. Frame: +x robot right (weapon motor side), +y forward (beater), +z up, z = 0 on the floor."""
import math

FIT = 0.15                 # sliding fit between made parts
GAP = 0.05                 # drawn gap between parts that rest on each other
WALL = 1.2
CORNER_R = 1.1             # every inside corner of a print is rounded to this
UPRIGHT_R = 1.3            # upright corners a little more, else three equal fillets mesh with slivers
CORNER_TURN = 44.0         # degrees; flatter creases stay
EPS = 0.01
FAR = 120.0                # cutter length past any part

# ---- body: white tub
BODY_X = 31.0              # outer face of side walls and cheeks
BODY_WALL = 1.3
FRONT_Y = 9.6              # front wall, outer face
REAR_Y = -49.0
FLOOR_Z = 3.0              # underside
FLOOR_T = 1.2
LID_TOP = 33.2
LID_T = 1.4
LID_X = BODY_X
LID_Y0, LID_Y1 = -40.5, 9.6
REAR_TOP_Z = 22.0          # lower end of the lid's sloped tail; behind LID_Y0 the lid bends down to here
BODY_TOP = LID_TOP - LID_T
IN_X = BODY_X - BODY_WALL
IN_Z = FLOOR_Z + FLOOR_T

# ---- wheels: printed orange hub, ribbed rubber tyre; they stand proud of the lid so it drives either way up
WHEEL_R = 20.5
WHEEL_Y = -15.6
WHEEL_X0, WHEEL_X1 = 32.2, 38.5
TYRE_T = 1.9
RIB_N, RIB_H, RIB_W = 40, 0.6, 1.0
HUB_WEB_T = 1.4
HUB_RIM_T = 1.2
HUB_BOSS_R = 3.6
HUB_HOLES, HUB_HOLE_R = 5, 4.0
SHAFT_R = 1.5
SHAFT_FLAT = 1.0           # flat to axis
MOTOR_FACE = 11.25         # catalogue N10: gearbox face from its origin
MOTOR_SIZE = (24.0, 12.0, 10.0)
MOTOR_SCREW_Y = 4.5
MOTOR_X = IN_X - GAP - MOTOR_FACE
REAR_LAND = 0.85           # of the rear wall's top left sloped under the lid's tail
SHUTTER_Z = WHEEL_R + 2.6  # a tab on the lid shuts the motor slot down to here
BUSH_R = 2.4               # hole round the gearbox nose

# ---- weapon: one steel beater on the BE1806's bell, M4 stub axle in a 684 bearing on the left
AXIS_Y, AXIS_Z = 32.0, 21.2
CHEEK_IN = 25.6            # inner face of both cheeks
MOTOR_HALF = 9.25          # catalogue BE1806: base to bell top is twice this
WMOTOR_X = CHEEK_IN - GAP - MOTOR_HALF
BELL_TOP = WMOTOR_X - MOTOR_HALF
BELL_R = 11.5
BAND_T = 0.1               # black printed label wrapped round the magenta bell (aws67)
BAND_X = (BELL_TOP + 1.7, BELL_TOP + 10.0)
BAND_SEAM = 0.5            # open joint where the strip's ends meet
BASE_BC = ((12.0, 0.0), (16.0, 90.0))    # mount bolt circles and their phase
BELL_BC = 9.0
BEATER_X0, BEATER_X1 = -23.4, 19.6
BEATER_H = 34.8            # over both bars
BEATER_T = 7.6
BAR_W = 4.4
WEB_T = 3.1                # the two cross webs
WINDOW_R = 2.6
NOTCH_R = 1.1              # corner beside the bell
BEVEL = 2.6
BEATER_POSE = 35.0         # rest pose: as stopped in aws67
AXLE_R = 2.0
AXLE_HEAD = (2.5, 1.0)
SPACER_R = 2.6
BEARING = dict(od=8.0, bore=4.0, w=3.0)      # MR84
BEARING_LIP = 2.4          # cheek lip outside the bearing: a side hit pushes the outer race against it
BEARING_LIP_R = 3.5

# ---- cheek side view (y, z): top edge level with the lid, round nose
CHEEK_NOSE_Y = 45.0
CHEEK_TOP_Y = 34.0         # nose curve starts
CHEEK_BOT_Z = 8.0          # chin, fitted between aws67 and aws70: the beater's lower bar shows ahead of it
CHEEK_BOT_Y = 36.0
CHEEK_T = BODY_X - CHEEK_IN
TONGUE_LIFT = CORNER_R + 0.1   # keeps the tongue clear of the rounded floor corner
TONGUE_Y0 = -5.6           # each cheek is a flat-printed plate; its tongue slides through the front wall and bolts to the tub's side
TONGUE_WALL = 1.75         # side wall under the countersinks
TONGUE_RAMP = 1.5
TONGUE_X1 = BODY_X - TONGUE_WALL - GAP
LEAD_SKIN = 1.3
TONGUE_SCREWS = ((-2.4, 9.0), (-2.4, 24.6), (5.6, 13.0))   # (y, z)
CHEEK_SKIN = 2.4           # web left behind the left cheek's pockets; the pod hides them
CHIN_RIM = (1.5, 2.1)      # rim left round the chin pocket: ahead, below
CHEEK_POCKETS = ((17.2, 24.0, 8.0, 29.5), (25.6, CHEEK_BOT_Y - CHIN_RIM[0], CHEEK_BOT_Z + CHIN_RIM[1], 13.2))      # (y0, y1, z0, z1)
LEAD_Z = AXIS_Z            # phase leads leave the motor base rearwards at axis height
LEAD_H = 4.6               # channel in the cheek's outer face, covered by the pod and the tub wall
LEAD_IN_Y = (1.0, 5.4)     # leads turn into the tub between these
WMOTOR_LEAD = 9.6          # edge of the motor base from the axis

# ---- orange pods
POD_X0 = BODY_X + 2 * GAP
POD_X1 = 45.5
POD_WALL_X = 39.6          # inner face of the outer wall
POD_REAR = -49.5
POD_POCKET = (-42.6, 6.0)  # wheel pocket (y)
POD_TOP = ((POD_REAR, 21.6), (26.0, 32.6))   # top edge line in side view
POD_NOSE = ((34.5, 31.0), (41.0, 25.5), (42.9, 18.5), (42.1, 13.0), (38.5, 9.0))
POD_BOT = ((22.0, 6.0), (0.0, 3.4), (POD_REAR, 2.2))
POD_TAPER = ((10.0, 45.5), (31.0, 40.8), (44.4, 35.3))   # plan outline of the nose (y, x)
POD_CH_TOP = (4.0, 5.0)    # long top bevel: across, down
POD_CH_BOT = (4.6, 12.0)   # bottom bevel at the nose tip ...
POD_CH_BOT_REAR = 0.35     # ... and its share left at the rear: in aws67 the lower edge stands out fuller there
POD_REAR_R = 5.0           # rounded outer corner at the rear, in plan
POD_SKIN = 1.2
POD_OPEN_Y, POD_FILL_Z = 34.6, 12.0   # hollow is open below behind this; ahead of it the nose is solid up to here, where the leg roots
LEG_X = (31.4, 35.4)
LEG = ((36.5, 10.5), (42.3, 10.5), (45.4, 1.2), (45.1, 0.4), (42.4, 0.4))

# ---- electronics
BAT = dict(size=(45.0, 16.0, 12.0), at=(0.0, -39.0))
RX = dict(size=(32.0, 19.0, 2.5), at=(-4.0, -14.8))
WESC = dict(size=(22.0, 11.0, 4.0), at=(13.6, 1.8))
LINK = dict(size=(5.0, 7.0), at=(22.0, 0.6), z=32.0)   # centre of its lower half
LINK_HOLE = 0.3
PAD = CORNER_R + 0.1       # foam / hook-and-loop pad under each board and the battery
RIB = 2.6                  # locator height

# ---- screws
LID_SCREW_X, LID_SCREW_Y = 27.6, (4.6, -37.1)
WALL_STEP = CORNER_R + 0.1  # side wall stops this short of the front, room for the cheek's rounded shoulder
CORNER_RETRY = 0.6         # share of CORNER_R tried where the full radius does not fit
BOSS_R = 3.2
BOSS_L = 4.1               # the insert bore runs through
TONGUE_BOSS_L = 8.0
POD_SCREW_Y = 12.6
POD_SCREW_Z = (9.5, 28.0)
POD_REAR_SCREW = (-44.4, 12.0)


def rad(d):
    return math.radians(d)


def pod_top(y):
    (y0, z0), (y1, z1) = POD_TOP
    return z0 + (y - y0) * (z1 - z0) / (y1 - y0)


def rotor_dir(a, b, deg=BEATER_POSE):
    """World (y, z) of beater-section coordinates: a = plate normal, b = towards a bar."""
    c, s = math.cos(rad(deg)), math.sin(rad(deg))
    return (a * c - b * s, a * s + b * c)


def rotor_point(x, a, b):
    y, z = rotor_dir(a, b)
    return (x, AXIS_Y + y, AXIS_Z + z)
