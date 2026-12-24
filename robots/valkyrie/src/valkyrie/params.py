"""Valkyrie masters (mm). Shape numbers come from a 3-photo camera solve (aws70, aws71, aws74; see DESCRIPTION.md),
scaled so the shell is 104 wide. Frame: +x robot right (the VALKYRIE lettering side), +y forward (drum), +z up,
z = 0 at the drive axle.

The printed tray and the lid come from the shared chassis (robot/cad/chassis): swap MOTOR, BATTERY, ESC or RADIO by catalogue
id, or move a part, and its saddles, walls and ways out follow; what does not fit raises `ChassisUnfit`."""
import math

from robot.cad.chassis import Gearmotor, Pack, Plan

# ---- bought parts of the tray, by catalogue id
MOTOR = "n10_2200rpm_6v"
BATTERY = "tattu_2s_300_75c_hv"
ESC = "bbb_ant_esc"
RADIO = "bbb_malenki_nano"
DRIVE = Gearmotor.of(MOTOR, roll=90)      # lies on its side, so the mount bridge fits under the lid
RADIO_PACK = Pack.of(RADIO, 90)

# ---- shell: one 0.8 mm aluminium strip, folded at the two rear chamfers
HALF_W = 52.0
SHELL_T = 0.8
SHELL_BEND = 5.0          # inside bend radius
REAR_Y = -50.0
CHAMFER_Y = -33.0         # side wall ends, chamfer starts
CHAMFER_X = 36.0          # chamfer ends, rear wall starts
FRONT_TOP_Y = 32.5
FRONT_BOT_Y = 36.5
SHELL_TOP = 9.7
SHELL_BOT = -10.5
FIT = 0.15                # sliding fit between made parts

# ---- drive
WHEEL_R = 12.5
WHEEL_Y = -16.0
BULK_X = 39.9             # inner face of the wheel bulkhead = motor face
BULK_T = 1.2
MOTOR_W, MOTOR_H = DRIVE.width, DRIVE.height
WHEEL_X = BULK_X + BULK_T + 1.0 + 5.0   # hub boss runs 1 mm clear of the bulkhead
WELL_R = WHEEL_R + 1.0

# ---- tray (printed floor + bulkheads)
FLOOR_T = 1.0
FLOOR_Z = SHELL_BOT + FLOOR_T
INNER_W = HALF_W - SHELL_T - FIT
TRAY_FRONT_Y = 18.6
TRAY_WALL_Y = 12.3         # low wall under the lid fold
WALL = 1.2

# ---- lid: 1 mm polycarbonate, front edge folded down
LID_T = 1.0
LID_TOP = 7.7
LID_BOT = LID_TOP - LID_T
LID_FOLD_Y = 5.0
LID_FOLD_DEG = 70.0
LID_BEND = 1.2
LID_FACE_L = 9.4         # sloped face length
LID_FACE_HALF_W = 42.0
NOTCH_Y0, NOTCH_Y1 = -29.7, -2.3
LID_POST = (39.5, -36.9)

# ---- front clip: one bent strip, two tabs lean over the lid's folded face
CLIP_T = 1.0
CLIP_X0, CLIP_X1 = 22.8, 30.1
CLIP_BEND = 1.0
CLIP_SHELF_Z = -4.9
CLIP_TAB_TOP = 9.2
CLIP_SCREW_X = 14.0

# ---- drum + two outrunners
AXIS_Y, AXIS_Z = 28.3, 4.1
BLOCK_T = 4.2
BLOCK_X1 = HALF_W - SHELL_T           # outer face against the shell
BLOCK_X0 = BLOCK_X1 - BLOCK_T         # motor base face
BELL_X = BLOCK_X0 - 12.0              # bell top plane (TC1404: 12 mm base to bell top)
CAP_FLANGE_T = 1.5
CAP_SPIGOT_L = 4.7
CAP_SPIGOT_R = 5.0
DRUM_HALF_L = BELL_X - CAP_FLANGE_T
DRUM_B = 18.0                          # section across the tooth faces
DRUM_A = 12.5                          # section through the windows
DRUM_CHAMFER = 3.0
DRUM_POSE_DEG = 45.0                   # rest pose: window face up and forward, as in aws74
WINDOW_X = (7.5, 22.2)
WINDOW_L = 9.2
WINDOW_B = 8.0
WINDOW_R = 1.2
TOOTH_X = (3.7, 23.3, DRUM_HALF_L - 2.6)
ROD_R = 0.75
DRUM_BORE_R = 2.6         # lightening bore; the tooth screws' tap holes open into it
ROD_END_GAP = 1.1         # rod end to the shell wall
MOTOR_BC = 9.0                         # stator base bolt circle
BELL_BC = 5.0
ROD_CATCH_R = 1.0                      # catch bore in the cheek blocks: the motors carry the drum, the block takes over when it flexes

# ---- cheek armour: 1 mm sheet, vertical plate + foot folded in under the motor
ARM_T = 1.0
ARM_BEND = 1.0
ARM_Y0 = 17.0
FOOT_GAP = 0.4            # tray floor stops this far behind the foot
FOOT_Z = -12.2         # the front rests on the two armour feet, just off the floor line
FOOT_X = 36.5
ARM_SCREWS = ((20.8, 6.4), (30.8, -4.6))
BLOCK_Y0 = 9.4             # rear edge of the cheek block
EAR_Y0, EAR_Y1 = 10.5, 16.4
EAR_X0 = 41.7
EAR_SCREWS_Z = (2.6, -2.2)   # above the low front wall, so their insert bores open into the tunnel

# ---- bays
BAT = dict(size=Pack.of(BATTERY).size, at=(12.0, -40.15))  # lead runs forward from the middle of the long side
RX = dict(size=RADIO_PACK.size, at=(-5.6, -14.5))          # lies beside the battery lead
WESC = dict(size=Pack.of(ESC).size, at=(26.8, -0.3))
SWITCH_AT = (0.0, 6.5)       # clear of the battery lead
PAD_X = (21.0, 31.0)                                       # block between battery and lid
SWITCH_SEAT_Z = -6.6
MOUNT_X0, MOUNT_X1 = 23.0, 37.0        # white motor mount blocks, 14 x 14 in the photos
MOUNT_HALF_Y = 7.3

# ---- small features (all named, so a change here moves every part that uses it)
GAP = 0.05                 # drawn gap between parts that rest on each other
SLIP = FIT + GAP           # pocket clearance round a bought part
LOW_WALL = 3.0             # locator height above the floor
BAY_WALL = 7.0             # battery bay wall height above the floor
SADDLES = (0.2, 0.8)       # ribs under the gearmotor, as shares of its length from the back
MOTOR_X = BULK_X - 2 * GAP - DRIVE.face
CRADLE_STOP_Z = -2.2
CRADLE_STOP_HALF = 5.0
SHAFT_GAP = 0.3            # round the shaft in the bulkhead
POST_R = 3.3               # insert boss radius
ESC_LOC_SHARE = 0.54       # how much of each long side of the weapon ESC has a wall
LEAD_HALF = 3.5            # gap for the battery lead in the bay wall
SWITCH_HALF_L = 10.5
SWITCH_PAD_Y1 = 9.5
EAR_BORE = 12.0
ROOF_X1 = 43.9             # front part of the tunnel roof, 3 mm short of the cheek block
SWITCH_EAR_T = 0.5         # the switch's mounting ears
LEVER_HALF_L, LEVER_HALF_W = 4.5, 1.9
PAD_DEPTH = 6.0
PAD_SHOULDER = 2.0         # the pad's tongue is this much narrower each side, so both ends hook on the wall
TUNNEL_X0 = 35.4           # printed tunnel between here and the ear: the phase leads rise inside it to the motor
TUNNEL_TOP = 7.0
TUNNEL_Y0, TUNNEL_Y1 = EAR_Y0, 18.1      # roof, from the lid's front edge to 1.1 mm off the bell
ROOT_R = 1.05              # foot of the printed tray's walls
PLAN_R = 1.6               # inside corners of the walls in plan; larger, so the flared foot can turn the corner
BORE_THROUGH = 10.0        # the rear insert bores run on through the boss; upright ones run through the floor
CROSS_WALL_X = 48.0        # walls round the tyre stop short of the shell
BLOCK_EDGE = 0.1           # cheek block to the shell's edge
BLOCK_RISE = 7.5           # rear slope of the cheek block
BLOCK_REAR_TOP = 2.0
ARM_TOP_DROP = 0.8
ARM_LEAN = 1.2
ARM_OVERHANG = 0.6         # the armour stands proud of the shell's front edge
FOOT_NOSE = (3.0, 4.0, 7.0)   # foot outline: nose x, nose y, nose depth
FOOT_HEEL = 6.0
BORE_RELIEF = 1.4          # drum bore behind the plug: room for the bell screw heads
PRESS = 0.02
CLIP_RELIEF = 0.4
FAR = 60.0                 # cutter length past any part


def body_plan(inset, front_y):
    """The shell's outline seen from above, moved in by `inset`, its open end at `front_y`."""
    r = SHELL_BEND + SHELL_T
    outer = Plan(((CHAMFER_X, REAR_Y, r), (HALF_W, CHAMFER_Y, r), (HALF_W, front_y + inset, 0.0)))
    return Plan(tuple(outer.corners(inset)[:len(outer.half)]))


def rad(d):
    return math.radians(d)


def drum_dir(a, b):
    """World (y, z) direction of drum-section coordinates (a = window normal, b = tooth normal)."""
    c, s = math.cos(rad(DRUM_POSE_DEG)), math.sin(rad(DRUM_POSE_DEG))
    return (a * c + b * s, a * s - b * c)


def drum_point(x, a, b):
    y, z = drum_dir(a, b)
    return (x, AXIS_Y + y, AXIS_Z + z)


def chamfer_frame(s):
    """(point on the outer chamfer face nearest the lid post, inward unit normal) on side s."""
    dx, dy = HALF_W - CHAMFER_X, CHAMFER_Y - REAR_Y
    n = math.hypot(dx, dy)
    nx, ny = -dy / n, dx / n                       # inward normal, right side
    px, py = LID_POST
    t = (px - HALF_W) * nx + (py - CHAMFER_Y) * ny  # depth of the post behind the face
    return (s * (px - t * nx), py - t * ny), (s * nx, ny), t
