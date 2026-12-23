"""Masters and relations for Relativity (AWS 67-76 shufflebot undercutter by Jake Randell). Units mm, floor z = 0.

Frame: origin on the weapon axis at floor level, +x robot right, +y forward, +z up. The shape masters were measured by
solving the three photo cameras together (18 shared points, 2.6 px rms) with the 1806 base's 12 / 16 mm screw cross on
the nose as the ruler; DESCRIPTION.md section 0 has the numbers.
"""
import math

# ------------------------------------------------------------------ bought parts
WEAPON_MOTOR = "bbb_be1806_2300kv__fixed"
WEAPON_BELL = "bbb_be1806_2300kv__bell"
DRIVE_MOTOR = "bbb_n10_1000rpm"
SERVO = "servo_cs07"
BATTERY = "lipo_2s_450"
WEAPON_ESC = "bbb_brushless_esc_20a"
DRIVE_RX = "bbb_malenki_nano"
SWITCH = "switch_slide_12x4"

# ------------------------------------------------------------------ general
WALL = 2.0            # tub walls
FLOOR_T = 1.5         # tub floor
CLR = 0.3             # printed pocket clearance per side
RUN = 1.0             # running clearance round spinning parts
BELLY_Z = 11.0        # underside of nose and tub
FLOOR_IN = BELLY_Z + FLOOR_T

# ------------------------------------------------------------------ nose + weapon (axis at x = y = 0)
NOSE_R = 16.8
NOSE_TOP = 30.5
NOSE_T = 3.4          # plate the motor hangs from
MOTOR_LEN = 18.5      # base face to bell face
MOTOR_BASE_H = 3.5
BELL_R = 11.5
WELL_R = 14.0         # bell well in the nose
MOTOR_Z = NOSE_TOP - NOSE_T - MOTOR_LEN / 2
BELL_FACE = MOTOR_Z - MOTOR_LEN / 2
MOUNT_PITCH = (12.0, 16.0)
MOTOR_YAW = 45.0      # the screw cross sits diagonally on the nose
WASHER_T = 0.5
SHAFT_R = 1.0
BEARING = dict(od=5.0, bore=2.0, w=2.5)   # MR52ZZ in the nose plate, second support above the motor

BLADE_T = 3.0
BLADE_Z = BELL_FACE - BLADE_T            # underside
ARM_W = 12.0          # long arm of the blade
ARM_R = 49.4          # end of the fishtail
FISH_W = 24.8
FISH_FLARE = 11.0     # length of the flare
FISH_SAG = 1.5        # concave end
ARM_HOLES = (18.5, 29.4)
ARM_HOLE_D = 4.0
CRES_R = 35.6         # outer arc of the crescent end
CRES_TIP = (23.0, 27.3)
CRES_HOLE_X = 22.6
BLADE_NECK = 15.0
BLADE_YAW = 139.0     # long arm direction at rest, as stopped in the AWS 72 photo
PHOTO_YAW = {"aws74": 34.7, "aws76": 279.5}   # the same, in the other two photos (camera solve)
TIP_R = math.hypot(ARM_R, FISH_W / 2)
BELL_PCD = 9.0
BELL_BITE = 1.6       # thread used in the bell cap: 0.8 d, short of the stator behind it

HUB_R = 14.0
HUB_Z0 = 0.0          # the disc doubles as the front skid: the robot rests on it and the lowest feet
HUB_H = BLADE_Z - HUB_Z0
BLADE_SCREW_LEN = 6.0
HUB_GRIP = BLADE_SCREW_LEN - BELL_BITE - BLADE_T   # hub left under each screw head

# ------------------------------------------------------------------ plan outline (right half)
LID_Y0 = -14.0        # front edge of the lid
SHOULDER_X = 23.0     # flank at the lid front
GUARD_Y0 = -45.5      # front edge of the wheel guard
FLANK_X = 43.5        # flank where it meets the guard
WELL_X0 = 27.4        # inner front corner of the well
CREASE_Y = -71.0
REAR_X = 19.7         # half width of the tub between the wells
REAR_Y = -94.0

# side heights
LID_T = 1.8
LID_KINK_Y = GUARD_Y0 - 2 * WALL      # the ramp runs on past the guard's front edge, so that corner lies on one plane
LID_Z = {LID_Y0: NOSE_TOP + LID_T, LID_KINK_Y: 41.9, CREASE_Y: 44.0, REAR_Y: 44.6}   # lid top face

# ------------------------------------------------------------------ guards
GUARD_T = 2.4
AXLE_PAD = 0.5        # raised seat under the axle screw head
GUARD_SIDE = ((-45.5, 6.0), (-45.5, 47.5), (-86.5, 47.5), (-95.0, 35.0), (-95.0, 15.0), (-88.0, 6.0))   # (y, z)
GUARD_X = ((GUARD_Y0, 44.7), (-67.0, 47.4), (-95.0, 44.4))   # (y, x) of the bowed outer face
CORNER_Y = -86.5      # rear wall leaves the guard here

# ------------------------------------------------------------------ shuffle drive
CAM_Y, CAM_Z = -67.0, 35.75
ECC = 2.0
CAM_R = 5.0
FOOT_N = 3
FOOT_T = 3.0
FOOT_GAP = 0.15
GEAR_FACE_X = 25.5
SLOT_CLR, SLOT_R = 0.42, 1.01            # side play and corner round of the gearbox slot (the round clears the box corner)
GEAR_BOX = (9.0, 12.0, 10.0)             # N10 gearbox: length, width, height
PRESS = 0.2                              # snug slot clearance under and over the gearbox
CAM_X0 = GEAR_FACE_X + 0.8               # first eccentric, just off the gearbox boss
FOOT_PITCH = FOOT_T + FOOT_GAP           # one eccentric per foot, all three keyed on the D-shaft
CAM_X1 = CAM_X0 + FOOT_N * FOOT_PITCH
SHAFT_D_R = 1.5                          # the N10's 3 mm shaft
SHAFT_FLAT = 1.0                         # axis to the D's flat
MOTOR_X = GEAR_FACE_X - 11.25            # catalogue frame: gearbox face at x 11.25
MOTOR_TAIL_X = MOTOR_X - 11.25            # rear face of the can
MOTOR_SHAFT_END = GEAR_FACE_X + 9.0
RING_R = 8.2
RING_CLR = 0.2
LEG_W = 9.0
GUIDE_DROP = 16.0     # guide pin below the cam axis
GUIDE_Z = CAM_Z - GUIDE_DROP
SLOT_W = 3.4
SOLE_R = GUIDE_Z - ECC                   # the lowest foot just touches z = 0
SOLE_HALF_DEG = 27.0
BOSS_R = 4.0
BOSS_X = CAM_X1 + 0.35       # guard boss: thrust face for the stack
GUIDE_SEAT_X = 25.2          # outer face of the drive rib: gearbox cradle and thread of the guide screw
AXLE_SCREW = "M3x12"
GUIDE_SCREW = "M3x30"
M3_TAP_R, M3_CLEAR_R = 1.25, 1.7
M2_TAP_R, M2_CLEAR_R = 0.8, 1.1
M3_CSK_R = 3.0
SKIN = 0.6             # plastic left past a blind tap bore

# ------------------------------------------------------------------ srimech (left side)
SERVO_SIZE = (23.0, 12.0, 22.7)
SERVO_EAR = (32.0, 2.5, 6.9)             # span, thickness, height of the ear plane over the servo centre
SERVO_EAR_PITCH = 27.5
SERVO_SHAFT_OFF = 5.5
SERVO_Y, SERVO_Z = -75.35, 22.7
ARM_PIVOT = (SERVO_Y - SERVO_SHAFT_OFF, SERVO_Z)
SERVO_X = -(REAR_X - WALL - 0.5) + SERVO_SIZE[2] / 2
ARM_X = (-REAR_X - 6.2, -REAR_X - 1.4)   # side arm, outboard to inboard
ARM_H = 5.0
HORN_GAP = 0.1        # horn to servo face
HORN_W = 5.0          # square horn shank; its end sits in an upright slot in the arm, which lifts straight off
KEY_H, KEY_R = 1.8, 1.05
KEY_EDGE_R = 1.4      # long edges: larger than the end round that runs over them
ARM_PATH = (ARM_PIVOT, (-77.5, 47.6), (-46.0, 44.0), (LID_Y0 - 0.4, 37.0))   # (y, z) centre line
ARM_BAR_X = 21.0      # free right-hand end of the front bar
ARM_MAX_DEG = 110.0

# ------------------------------------------------------------------ electronics
BATTERY_SIZE = (36.0, 20.0, 13.0)
BATTERY_AT = (0.0, -42.9, FLOOR_IN + 0.2 + BATTERY_SIZE[2] / 2)
ESC_SIZE = (23.0, 12.0, 4.0)
RX_SIZE = (19.0, 32.0, 2.5)          # as turned in the robot
FENCE_CLR = 0.45      # leaves room for the rounded rib roots
FENCE_T, FENCE_H = 1.2, 1.4             # low printed ribs that key the boards and the pack on the floor
ESC_AT = (0.0, -24.6, FLOOR_IN + 0.2 + 2.0)
RX_AT = (0.0, -73.0, FLOOR_IN + 0.2 + 1.2)
SWITCH_Y = -44.0
EYE_AT, EYE_SIZE = (9.0, -29.5), (4.6, 6.0)   # sticker eyes: centre, half axes
SWITCH_BODY = (11.8, 3.8)
SHAFT_Z0 = 2.0        # the 2 mm shaft ends inside the hub
LOCK_D = 3.2          # safety pin: through the blade's crescent hole into the bay floor

# ------------------------------------------------------------------ screws
LID_SCREW = "M2x8"
LID_POST_R = 3.0
LID_POST_H = 9.0
LID_SCREWS_FRONT = (38.0, -43.0)
LID_SCREWS_REAR = (17.4, -90.3)     # tight in the corner: the servo lifts out past the left one


# ------------------------------------------------------------------ relations
def lid_top(y):
    """Height of the lid's top face at y (straight between the measured stations)."""
    st = sorted(LID_Z.items())
    y = min(max(y, st[0][0]), st[-1][0])
    for (y0, z0), (y1, z1) in zip(st, st[1:]):
        if y0 <= y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    raise ValueError(y)


def lid_slope(y):
    """Tilt of the lid face about x at y, degrees (negative: rises to the rear)."""
    d = 0.5
    return math.degrees(math.atan2(lid_top(y + d) - lid_top(y - d), 2 * d))


def flank_x(y):
    """Half width of the body outline between the lid front and the guard."""
    f = (LID_Y0 - y) / (LID_Y0 - GUARD_Y0)
    return SHOULDER_X + f * (FLANK_X - SHOULDER_X)


def mount_holes():
    """Weapon motor base screws in world xy: 12 mm pair and 16 mm pair, 90 degrees apart."""
    out = []
    for k, pitch in enumerate(MOUNT_PITCH):
        a = math.radians(motor_port_deg() + 90.0 * k)
        out += [(s * pitch / 2 * math.cos(a), s * pitch / 2 * math.sin(a)) for s in (1, -1)]
    return out


def motor_port_deg():
    """World direction of the phase leads: backwards and to the right, along the 12 mm hole pair."""
    return -MOTOR_YAW


def foot_phase(i):
    """Cam angle of foot i, degrees from straight down; at rest both banks stand on their first foot."""
    return 360.0 / FOOT_N * i


def foot_pose(i):
    """(ring centre dy, dz, foot tilt in degrees about x) at rest."""
    a = math.radians(foot_phase(i))
    dy, dz = ECC * math.sin(a), -ECC * math.cos(a)
    return dy, dz, -math.degrees(math.atan2(dy, GUIDE_DROP + dz))


def motor_box():
    """Gearbox section with pocket clearance: half width along y, bottom z, top z."""
    _, width, height = GEAR_BOX
    return width / 2 + SLOT_CLR, CAM_Z - height / 2 - PRESS, CAM_Z + height / 2 + PRESS


def servo_pad_x():
    """Face of the wall pads the servo ears are screwed to."""
    return SERVO_X - SERVO_EAR[2] - SERVO_EAR[1] / 2


def servo_screw_y():
    return [SERVO_Y + s * SERVO_EAR_PITCH / 2 for s in (1, -1)]


def lock_hole():
    """Tub hole that lines up with the blade's crescent hole in the rest pose."""
    a = math.radians(BLADE_YAW + 180.0)
    return CRES_HOLE_X * math.cos(a), CRES_HOLE_X * math.sin(a)


def foot_x(i):
    return CAM_X0 + i * FOOT_PITCH + FOOT_GAP / 2


def guard_circle():
    """(centre x, centre y, radius) of the bowed outer face: circle through the three plan stations."""
    (y1, x1), (y2, x2), (y3, x3) = GUARD_X
    a = [[2 * (y2 - y1), 2 * (x2 - x1)], [2 * (y3 - y1), 2 * (x3 - x1)]]
    b = [y2 ** 2 - y1 ** 2 + x2 ** 2 - x1 ** 2, y3 ** 2 - y1 ** 2 + x3 ** 2 - x1 ** 2]
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    cy = (b[0] * a[1][1] - a[0][1] * b[1]) / det
    cx = (a[0][0] * b[1] - b[0] * a[1][0]) / det
    return cx, cy, math.hypot(y1 - cy, x1 - cx)


def guard_face_x(y):
    """Outer face of the guard at y."""
    cx, cy, r = guard_circle()
    return cx + math.sqrt(r * r - (y - cy) ** 2)


def rear_wall_y(x):
    """Rear wall line from the guard corner to the back of the tub."""
    x0 = guard_face_x(CORNER_Y)
    f = min(max((abs(x) - REAR_X) / (x0 - REAR_X), 0.0), 1.0)
    return REAR_Y + f * (CORNER_Y - REAR_Y)
