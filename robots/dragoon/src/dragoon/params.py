"""Master dimensions of Dragoon. Frame: +x robot right, +y forward, +z up, floor at z = 0, mm.

Proportions come from a camera fit to the AWS72 and AWS74 photos (corner points of the lid, bevel, pod plates, tines,
motor pod and ring); the absolute scale is set by the 12 mm motor-screw circle on the pod's end cap.
Swap MOTOR, BATTERY, RECEIVER or WEAPON_ESC by catalogue id: tub, lid and spec follow (robot/cad/chassis).
"""

import math

from robot.cad.chassis import Gearmotor, Pack

# --- bought parts, by catalogue id
MOTOR = "n10_2200rpm_6v"
BATTERY = "lipo_2s_450"       # the smallest pack that holds 3.3 V per cell at 20 A
RECEIVER = "malenki_nano"
WEAPON_ESC = "bbb_ant_esc"
MOT, PACK = Gearmotor.of(MOTOR, upright=True), Pack.of(BATTERY, 180)


def on_edge(part_id):
    """(x, y, z) size of a board that stands on its long edge along y."""
    long, short, thick = Pack.of(part_id).size
    return thick, long, short


# --- running gaps and walls
WALL = 1.6            # 4 perimeters of a 0.4 mm nozzle
FIT = 0.2             # printed slip fit, per side
RUN = 1.0             # gap to anything that turns
EPS = 0.01

# --- blue body
FLOOR_Z = 4.0
FLOOR_TOP = FLOOR_Z + WALL
DECK_Z = 27.0  # top of the lid
LID_T = 1.6
RIM_EDGE = 0.6        # the same on the inner edge of the tub rim
LID_EDGE = 0.9        # upright land along the lid sides instead of a knife edge
TUB_TOP = DECK_Z - LID_T
REAR_Y = -45.0
BREAK_Y = 2.5         # bevel starts
LID_Y1 = 1.5          # lid ends; the tub keeps a flat land in front of it
FRONT_Y = 20.0
BEVEL_Z = 15.0        # bevel height at the front face
BODY_HW = 43.0  # half width in front of the wheels
DECK_HW = 37.0  # half width of the deck: the shoulder leans in
SHOULDER_Z = 22.0
REAR_HW = 33.0  # half width between the wheels
BEVEL_SLOPE = (DECK_Z - BEVEL_Z) / (FRONT_Y - BREAK_Y)

# --- drive: N10 gearmotors straight on 30 mm wheels
WHEEL_R = 15.0
WHEEL_W = 8.0
WHEEL_Y = -37.0
WHEEL_X = REAR_HW + RUN + WHEEL_W / 2
WELL_R = WHEEL_R + 1.2
MOTOR_BODY_END = MOT.face  # gearbox face from the part origin
MOTOR_H = MOT.height
MOTOR_D = MOT.width
MOTOR_X = REAR_HW - WALL - FIT - MOTOR_BODY_END
MOTOR_IN_X = MOTOR_X + MOT.tail
SHAFT_SLOT = 4.0
HOLD_W = 3.0          # lid posts that press parts down

# --- weapon: GR1507 cantilevered in the pod, far shaft end in a bearing in the cheek
AXLE_Y = 14.5
AXLE_Z = 42.0
WMOTOR_X = -10.0
CAP_X = WMOTOR_X + 6.7        # bell face (catalogue gr1507)
STATOR_X = WMOTOR_X - 10.4    # stator base
SHAFT_LO = -10.4              # motor shaft ends, motor frame
SHAFT_HI = 18.7
SHAFT_R = 2.5
THREAD_L = 8.0
THREAD_PITCH = 0.8
THREAD_ROOT_R = 2.2
BELL_R = 9.8
DISC_T = 3.0
DISC_X = CAP_X + DISC_T / 2
RING_R = 26.0
HUB_R = 8.0
SPOKE_ROUND = 2.0
SPOKE_TILT = -12.0            # degrees from vertical
# teeth, axle at (0, 0), tooth up: points from the root over the tip; the last one runs tangent to the rim
HOOK = ((0.0, 22.0), (0.0, 32.5), (1.5, 32.5))                                # AWS72, AWS74
TALL = ((-17.5, 16.0), (-18.0, 30.5), (-24.0, 36.5), (-12.0, 42.0))           # AWS76
SWEEP_R = 39.0                # reach of the tallest tooth from the axle once balanced; one tub takes every weapon
TOP_HOLE_R = 4.5              # GR1507 bell: 4 x M2 on 9 mm
TOP_HOLE_PHASE = -54.889
BASE_HOLE_R = 6.0             # GR1507 base: 4 x M2 on 12 mm
M2_CLEAR_R = 1.15

# --- slot between the blocks
SLOT_L = -7.2
SLOT_R = 2.7
SLOT_REAR = AXLE_Y - math.sqrt(SWEEP_R**2 - (AXLE_Z - DECK_Z)**2) - RUN
SLOT_FLOOR_Y = AXLE_Y - math.sqrt((SWEEP_R + RUN)**2 - (AXLE_Z - FLOOR_TOP)**2) - RUN / 2   # the floor bridges the slot up to here

# --- motor pod (robot left) and cheek (robot right)
POD_CAP_T = 3.0
POD_R = 13.6
POD_BORE = BELL_R + 1.8 * RUN  # the bell may wobble on a hard hit
POD_X0 = STATOR_X - POD_CAP_T
POD_X1 = CAP_X - 1.8
LEG_X1 = SLOT_L - WALL - FIT
LEG_X0 = LEG_X1 - 9.7
CHEEK_X0 = SLOT_R + WALL + FIT
CHEEK_X1 = CHEEK_X0 + 7.2
CHEEK_R = 6.2
CHEEK_SIT = 0.6               # the wide upper cheek starts this far above the bevel
POST_Y0 = 10.2  # both posts share one side profile below the axle
POST_Y1 = FRONT_Y - WALL - FIT
POST_Z0 = FLOOR_TOP + WALL        # stands on the socket floor
POST_EASE = 0.4               # chamfer that clears the rounded socket corners
BEARING_OD = 8.0
BEARING_W = 2.5
LEAD_W = 5.0
LEAD_R = 7.6                  # catalogue gr1507: radius where the phase leads leave the base

# --- front pods with tines
PLATE_T = 3.2
PLATE_Y1 = FRONT_Y + PLATE_T
PLATE_Z0 = 5.0
PLATE_Z1 = 17.0
PLATE_HW = 46.5
TINE_W = 8.5
TINE_X = (20.7, PLATE_HW - TINE_W / 2)
TINE_ROOT_Z = 11.0
TINE_LIP = 1.5                # printed lip in front of which the steel tip butts
TINE_TOE = 1.05                # height of a tine's front end, under the metal tip
TIP_T = 1.5
TIP_L = 14.0
TIP_DEG = 30.0
TIP_Y = 52.5
TIP_Z = 0.3
TIP_EASE = 0.7
TIP_NUT_GRIP = 1.6            # tine plastic between tip and captive nut
NUT_M2_H = 1.6
TIP_LAND = 0.35               # blunt edge left by the grind

# --- front pods with one flat-cut fork each, standing on edge in a printed slot (AWS74, AWS76)
FORK_LAND = 0.6              # blunt edge at the point
RIB_GRIP = 0.9                # share of the blade height the ribs cover
WINDOW_R = 2.1                # lets the head of a cross screw through the outer web of a wedge pod
FORK_ROUND = 0.5              # inner corners of the laser cut
LEDGE_T = 1.2
WEDGE_TOE = 7.4               # height of the wedge webs at their front edge
WEDGE_PAD = 1.9               # extra floor in the outer pocket, just clear of the screw heads
WEDGE_WEB = 3.0               # outer webs of the wedge pods
WEDGE_WEB_IN = {1.0: 3.6, -1.0: 3.0}   # inner webs; the right one fills the space up to the driver path of the mounting screw
SKIRT_T = 1.2                 # wall that ties the pod floor to the plate over its full width
LEDGE_Z = 0.8

# --- clear side plates
GUARD_T = 1.5
GUARD_X0 = BODY_HW
GUARD_YZ = ((19.5, 5.0), (19.5, 14.0), (7.5, 26.0), (-10.0, 27.5), (-14.5, 19.0), (-45.0, 17.0), (-45.0, 6.0))

# --- wheel: a soft ribbed tyre on a printed hub with three kidney windows; only the colours change between the fights
TREAD_RIBS = 24
TREAD_D = 0.6
TYRE_IN_R = 11.0              # photo: the hub is about three quarters of the wheel
TYRE_FILL = 0.5               # soft tyre: thin skins over sparse infill
HUB_RIM = 1.6
HUB_WEB = 3.0                 # thickness of the plate with the three holes
HUB_BOSS_R = 3.6
HUB_HOLES, HUB_HOLE_R, HUB_HOLE_AT = 3, 2.4, 6.6
HUB_HOLE_SWEEP = 20.0         # degrees a window runs on to each side
D_BORE_R = MOT.shaft_r           # line to line on the 3 mm gearmotor shaft
D_FLAT = MOT.flat                # its flat, from the axis

# --- electronics
BAT = PACK.size
BAT_X = BODY_HW - FIT - BAT[0] / 2
BAT_Y = -1.9                  # between the wheel well and the cheek socket
BAT_Z = FLOOR_TOP + FIT / 2 + BAT[2] / 2
RX = on_edge(RECEIVER)
ESC = on_edge(WEAPON_ESC)     # beside it
ESC_X = SLOT_L - WALL - FIT - ESC[0] / 2          # against the slot wall
RX_X = ESC_X - ESC[0] / 2 - WALL - 2 * FIT - RX[0] / 2
BOARD_Y = LID_Y1 - FIT - RX[1] / 2               # under the lid opening, so both boards lift straight out
RX_Z = FLOOR_TOP + FIT / 2 + RX[2] / 2
ESC_Z = FLOOR_TOP + FIT / 2 + ESC[2] / 2
SWITCH_Z = 14.0
SWITCH_SEAT = 1.75            # switch origin to the underside of its flange
SWITCH_EAR = 7.5
SWITCH_BOSS = 2.2
SWITCH_HOLE = (11.0, 6.2)
SWITCH_FLANGE_T = 0.5

# --- screws
M2_BOSS_R = 3.0
ROUND = 1.05          # inner corners in the load paths
CSK_CLEAR = 0.6               # room for the 0.3 mm rim of a real countersunk head
LID_SIDE = (28.8, WHEEL_Y + 10.8)
LID_POST_HALF = 2.65         # square posts, run into the well wall beside them
LID_REAR = (0.0, REAR_Y + 2.9)
POD_SCREW_Z = 11.0
POD_SCREW_X = 33.6
GUARD_SCREWS = ((14.8, 8.8), (-4.0, 20.9))
GUARD_BOSS_R = 2.0            # slim: it sits between the pack and the shoulder
FOOT_Y = (POST_Y0 + POST_Y1) / 2
SCREW_SPLIT = 1.5       # front and floor screws of a post pass each other, each this far off its centre  # floor screw into each post
LEG_X = (LEG_X0 + LEG_X1) / 2
CHEEK_X = (CHEEK_X0 + CHEEK_X1) / 2
LEAD_HOLE = (-29.0, -4.0)     # phase leads go down through the lid here
LEAD_SLOT = (6.0, 3.6)        # just the three leads, so nothing else shows through

AWG_POWER, AWG_RX, AWG_DRIVE, AWG_SIGNAL = 22, 24, 26, 28
WIRE_SLACK = 6.0

BLUE, BLACK, CLEAR, STEEL, RUST = "#0a7fd6", "#26272a", "#bfe6dc", "#b9bcc2", "#7d6a5c"
WHITE, HUB_BLUE, DARK_METAL = "#dfe5e2", "#1c5f9e", "#5d6263"


def bevel_z(y, drop=0.0):
    """Height of the bevel at y, lowered by `drop` measured normal to it."""
    return DECK_Z - BEVEL_SLOPE * (y - BREAK_Y) - drop * math.hypot(1.0, BEVEL_SLOPE)


def neck_foot():
    """The point of the disc rim (rim centre at the origin) where the tooth's neck edge TOOTH[0]-TOOTH[1] leaves it."""
    (y0, z0), (y1, z1) = TOOTH[:2]
    ey, ez = y1 - y0, z1 - z0
    a, b, c = ey * ey + ez * ez, y0 * ey + z0 * ez, y0 * y0 + z0 * z0 - RING_R**2
    t = (-b + math.sqrt(b * b - a * c)) / a
    return y0 + t * ey, z0 + t * ez


# --- the three fights the robot was photographed at: same body, other front and weapon
BUILDS = {
    # four tines with bolted steel tips, hook ring parked tooth forward
    "aws72": {"FRONT": "tines", "TOOTH": HOOK, "TOOTH_RIB": 0.0, "SPOKE_W": 8.5, "SPOKE_SHIFT": 3.0, "RING_IN": 22.1, "REST_DEG": -60.0, "TYRE": BLACK, "HUB": BLACK, "DISC_COLOR": RUST},
    # flat ledges, zig-zag blades, hook ring parked tooth to the rear top
    "aws74": {"FRONT": "ledge", "TOOTH": HOOK, "TOOTH_RIB": 0.0, "SPOKE_W": 8.5, "SPOKE_SHIFT": 3.0, "RING_IN": 22.1, "REST_DEG": 74.0, "TYRE": WHITE, "HUB": HUB_BLUE, "DISC_COLOR": DARK_METAL,
              "NOSE_L": 24.0, "NOSE_CUT": 8.0, "NOSE_IN": 0.0, "NOSE_HW": 42.0, "FORK_X": 22.0, "FORK_H": 4.3, "FORK_T": 3.0, "RIB_T": 1.7, "FORK_BOLT": "M2x10",
              # (y, z) of the cross screws; TANG is the hidden lower edge that leaves metal round them
              "FORK_SCREWS": ((26.2, 11.3), (36.0, 7.6)), "TANG": ((20.2, 7.9), (30.0, 7.9), (33.0, 4.2), (39.0, 4.2)),
              "FORK": ((FRONT_Y + FIT, 11.0), (27.0, 11.0), (32.0, 6.5), (37.0, 6.5), (52.0, 0.3), (60.0, 0.3))},
    # hollow wedges, long bowed prongs on a deep tang, tall tooth with a window
    "aws76": {"FRONT": "wedge", "TOOTH": TALL, "TOOTH_RIB": 4.0, "SPOKE_W": 8.0, "SPOKE_SHIFT": 3.5, "RING_IN": 22.7, "REST_DEG": -10.0, "TYRE": WHITE, "HUB": HUB_BLUE, "DISC_COLOR": DARK_METAL,
              "NOSE_L": 12.0, "NOSE_CUT": 0.0, "NOSE_IN": 4.0, "NOSE_HW": 39.0, "FORK_X": 26.2, "FORK_H": 3.5, "FORK_T": 2.0, "RIB_T": 2.0, "FORK_BOLT": "M2x8",
              "FORK_SCREWS": ((25.8, 10.6), (28.2, 5.85)), "TANG": ((20.2, 3.1), (33.5, 3.1)),
              "FORK": ((FRONT_Y + FIT, 12.5), (27.0, 11.5), (35.0, 7.6), (45.0, 4.3), (54.0, 2.0), (62.0, 0.3))},
}


def use(build):
    """Make `build` the current one: its front and weapon dimensions join the shared ones above."""
    globals().update(BUILDS[build], BUILD=build)


use("aws72")
