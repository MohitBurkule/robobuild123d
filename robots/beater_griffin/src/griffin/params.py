"""Beater Griffin masters (mm). Shape numbers come from a 2-photo camera solve (aws67, aws70; see DESCRIPTION.md), scaled by
the BE1806's 23 mm bell. Frame: +x robot right (weapon motor side), +y forward (beater), +z up, z = 0 on the floor."""
import math

FIT = 0.15                 # sliding fit between made parts
GAP = 0.05                 # drawn gap between parts that rest on each other
WALL = 1.2
FAR = 120.0                # cutter length past any part

# ---- body: white tub, its side walls run forward as the two cheeks
BODY_X = 31.0              # outer face of side walls and cheeks
BODY_WALL = 1.3
FRONT_Y = 9.6              # front wall, outer face
REAR_Y = -49.0
FLOOR_Z = 3.0              # underside
FLOOR_T = 1.2
LID_TOP = 33.2
LID_T = 1.6
LID_X = 31.4
LID_Y0, LID_Y1 = -40.5, 10.0
REAR_TOP_Z = 22.0          # rear wall top; the back slopes from here up to the lid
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
BUSH_R = 2.4               # hole round the gearbox nose

# ---- weapon: one steel beater on the BE1806's bell, M4 stub axle in a 684 bearing on the left
AXIS_Y, AXIS_Z = 32.0, 21.2
CHEEK_IN = 25.6            # inner face of both cheeks
MOTOR_HALF = 9.25          # catalogue BE1806: base to bell top is twice this
WMOTOR_X = CHEEK_IN - GAP - MOTOR_HALF
BELL_TOP = WMOTOR_X - MOTOR_HALF
BELL_R = 11.5
BASE_BC = ((12.0, 0.0), (16.0, 90.0))    # mount bolt circles and their phase
BELL_BC = 9.0
BEATER_X0, BEATER_X1 = -23.4, 19.6
BEATER_H = 34.8            # over both bars
BEATER_T = 7.6             # plate thickness it is cut from
BAR_W = 4.4
WEB_T = 2.8                # the two cross webs
WINDOW_R = 2.6
NOTCH_R = 1.1              # corner beside the bell
BEVEL = 2.6
BEATER_POSE = 35.0         # rest pose: as stopped in aws67
AXLE_R = 2.0
AXLE_HEAD = (3.2, 1.2)
SPACER_R = 3.2
BEARING = dict(od=9.0, bore=4.0, w=4.0)

# ---- cheek side view (y, z): top edge level with the lid, round nose
CHEEK_NOSE_Y = 45.0
CHEEK_TOP_Y = 34.0         # nose curve starts
CHEEK_BOT_Z = 6.5
CHEEK_BOT_Y = 37.5
CHEEK_ROOT = 3.0
CHEEK_SKIN = 2.4          # the outer face is pocketed to this, hidden by the pod; rim and motor / bearing seat stay full
CHEEK_RIM = 2.0
MOTOR_SEAT_R = 11.0
BEARING_SEAT_R = 7.0
SCREW_PAD_R = 3.0
LEAD_Z = AXIS_Z            # phase leads leave the motor base rearwards at axis height
LEAD_H, LEAD_D = 4.6, 3.0  # channel in the cheek's outer face, covered by the pod
LEAD_IN_Y = 3.0            # leads turn into the tub here
WMOTOR_LEAD = 9.6          # edge of the motor base from the axis

# ---- orange pods
POD_X0 = BODY_X + 2 * GAP
POD_X1 = 45.5
POD_WALL_X = 39.6          # inner face of the outer wall
POD_REAR = -49.5
POD_POCKET = (-43.0, 6.0)  # wheel pocket (y)
POD_TOP = ((POD_REAR, 21.6), (26.0, 32.6))   # top edge line in side view
POD_NOSE = ((34.5, 31.0), (41.5, 25.5), (44.4, 18.5), (43.6, 12.5), (39.5, 8.5))
POD_BOT = ((22.0, 6.0), (0.0, 3.4), (POD_REAR, 2.2))
POD_TAPER = ((14.0, 45.5), (32.0, 41.5), (44.4, 35.5))   # plan outline of the nose (y, x)
POD_CH_TOP = (4.0, 5.0)    # long top bevel: across, down
POD_CH_BOT = (4.0, 11.0)
POD_SKIN = 1.3
LEG_X = (31.4, 35.4)
LEG = ((36.5, 10.5), (42.3, 10.5), (45.4, 1.2), (45.1, 0.4), (42.4, 0.4))

# ---- electronics
BAT = dict(size=(45.0, 16.0, 12.0), at=(0.0, -36.2))
RX = dict(size=(32.0, 19.0, 2.5), at=(-9.0, -13.0))
WESC = dict(size=(22.0, 11.0, 4.0), at=(14.0, 1.6))
LINK = dict(size=(5.0, 7.0, 20.0), at=(21.6, 0.4), z0=25.0)
LINK_HOLE = 0.5
RIB = 2.6                  # locator height

# ---- screws
LID_SCREW_X, LID_SCREW_Y = 27.6, (4.6, -37.1)
BOSS_R = 3.2
BOSS_L = 6.0
POD_SCREW_Y = 12.6
POD_SCREW_Z = (9.5, 27.0)
POD_CBORE = 1.5
POD_REAR_SCREW = (-46.2, 12.0)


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
