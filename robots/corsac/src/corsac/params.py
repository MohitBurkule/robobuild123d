"""Corsac dimensions. MASTERS come from the photos, the catalogue or the rules; RELATIONS follow from them.

Body frame: +X robot right, +Y forward, +Z square to the deck. Y = Z = 0 where the camera solve put its origin.
The robot stands nose down by PITCH_DEG (rear wheels lift the tail), see `world`. Millimetres.
PHOTO masters come from a joint pinhole solve of 24 marked points in all three photos (reference/cameras.json),
in photo units; SCALE turns them into millimetres. It is set so that N10 motors and a 9 g servo fit side by side.
"""
import math

from robot import catalog
from robot.cad import fastener_catalog as fc

SCALE = 1.05            # photo units (guards 96 apart) to mm


def mm(*v):
    out = tuple(SCALE * x for x in v)
    return out if len(out) > 1 else out[0]


# ================================================================================================= MASTERS
BIG = 200.0
PITCH_DEG = 11.8                        # PHOTO: deck slopes down to the front
WHEEL_D, WHEEL_Y, WHEEL_Z = mm(23.4), mm(-20.4), mm(-6.4)       # PHOTO: circle through six rim points
WHEEL_X0, WHEEL_X1 = mm(36.4, 43.4)     # PHOTO
DECK_Z = mm(7.1)                        # PHOTO: top of the lid
BELLY_FRONT_Z = mm(-8.9)                # PHOTO: lower front corner of the body
BELLY_REAR_Z = mm(-12.9)                # PHOTO: lower rear corner of the guard
NOSE_Y = mm(17.5)                       # PHOTO: front wall
NOSE_X = mm(35.0)                       # PHOTO: front corner
HIP_Y = mm(-2.6)                        # PHOTO: where the flared side meets the guard
BEAM_X0, BEAM_Y0, BEAM_Y1, BEAM_Z = mm(22.4, -39.4, -33.9, -6.2)    # PHOTO: rear beam
GUARD_X1 = mm(48.0)                     # PHOTO: outer face
GUARD_OUTLINE = [mm(*p) for p in ((-39.2, -12.4), (-39.2, -7.0), (-38.0, -5.4), (-8.0, 7.6), (-1.6, 3.2), (-1.6, -9.6))]  # PHOTO: (y, z)
GUARD_SCREWS = (mm(-36.05, -9.0), mm(-5.0, -5.4))       # PHOTO: (y, z) rear (moved 1.2 mm in for a 2 mm web) and lower front
GUARD_OPEN = mm(-5.0, 0.6)              # PHOTO: third hole, no screw in it
# --- arm
ARM_X0, ARM_X1 = mm(15.5, 21.5)         # PHOTO: rail and leg, |x|
RIDGE = mm(-30.2, 12.1)                 # PHOTO: (y, z) top of the leg
RAIL_Y, RAIL_Z = mm(-27.4, 10.8)        # PHOTO: rail starts below the ridge ...
RAIL_FRONT_Z = mm(15.1)                 # PHOTO: ... and is this high
RAIL_FRONT_Y = mm(-3.9)                 # PHOTO: front edge of the cross plate
VEE_Y = mm(-10.9)                       # PHOTO: notch in the rear edge of the cross plate
WING_Y = mm(-23.0)                      # PHOTO: where that edge meets the rails
LEG = [mm(*p) for p in ((-31.4, 11.8), (-38.8, -3.0), (-37.6, -7.4), (-32.6, -6.4), (-26.2, 5.8))]       # PHOTO: rear edge down, front edge up
# --- face
FACE_DEG = 30.8                         # PHOTO: slope against the deck
FACE_Z0 = mm(22.5)                      # PHOTO: height of the face plane at y = 0
FACE_TOP = [mm(*p) for p in ((7.15, 13.5), (21.6, -4.7), (35.0, 13.0))]        # PHOTO: notch, ear tip, cheek; (|x|, distance down the slope)
FACE_CHIN = mm(27.0, 44.0)              # PHOTO
SIDE_TEETH = [mm(*p) for p in ((30.6, 30.0), (34.5, 30.8), (31.0, 33.6), (33.7, 37.8), (28.2, 42.4))]     # PHOTO, AWS 74 and 76
TEETH_TIP_X = [mm(x) for x in (23.0, 14.5, 6.6, -6.6, -14.5, -23.0)]              # PHOTO
TEETH_TIP_Y = [mm(y) for y in (48.6, 51.2, 48.3, 48.3, 51.2, 48.6)]             # PHOTO
TEETH_RIDGE_X = (24.7, 16.4, 7.3, -7.3, -16.4, -24.7)      # PHOTO, AWS 76: every tooth has a sharp ridge that starts here on the chin line (mm)
FACE_SCREWS_PLAIN = (mm(18.3, 7.2), mm(18.4, 12.6))     # PHOTO: (|x|, slope distance); AWS 72 has both screws in each ear
FACE_SCREWS = FACE_SCREWS_PLAIN[1:]                     # PHOTO: AWS 74 has only the lower one
# --- paws
PAW_REAR, PAW_REAR_R = mm(40.0, 2.5, -3.6), mm(6.0)     # PHOTO
PAW_FRONT, PAW_FRONT_R = mm(39.6, 15.5, -2.8), mm(8.2)  # PHOTO
CLAWS = [mm(*p) for p in ((38.5, 31.2, -4.9), (41.4, 28.9, -4.9), (43.8, 27.1, -5.0), (46.1, 25.3, -5.3))]              # PHOTO: tips
SPIKE = mm(31.3, 30.9, -5.0)            # PHOTO: tip of the single tooth on the front wall
SPIKE_X0, SPIKE_X1 = mm(27.0, 34.4)     # PHOTO: its root
# --- brass rod
ROD_D = 1.5
ROD_AT, ROD_TIP = mm(21.5, -30.0, 10.4), mm(34.4, -29.3, 10.1)       # PHOTO: where it leaves the leg; free end

MOTOR_ID, SERVO_ID = "bbb_n10_1000rpm", "servo_cs07"
BATTERY_ID, ESC_ID, SWITCH_ID = "lipo_2s_180", "bbb_malenki_nano", "switch_slide_12x4"

FLOOR_T, WALL, LID_T = 1.5, 1.6, 1.5
FACE_T, PLATE_T, GUARD_T = 3.0, 3.0, 2.0
GAP = 0.3
LIFT_MAX_DEG = 60.0

# =============================================================================================== RELATIONS
MOTOR = catalog.find(MOTOR_ID)
SHAFT_ROOT, SHAFT_L, SHAFT_D = MOTOR.shaft["at"][0], MOTOR.shaft["len"], MOTOR.shaft["dia"]
MOTOR_Y, MOTOR_H, GEAR_L = 12.0, 10.0, 9.0      # CAT: gearbox lies flat
MOTOR_FACE = 11.25
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7            # CAT: body
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2                   # output axis one half width in from the body end
EAR_X0, EAR_X1, EAR_L = 5.65, 8.15, 32.0                # CAT: ear slab along the output axis, ear span
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
ESC_L, ESC_W, ESC_H = 32.0, 19.0, 2.5
SW_L, SW_W, SW_H, SW_LIFT = 11.8, 3.8, 4.0, 0.8

M2, CLEAR_D = 2.0, 2.4
BTN_D, BTN_H = fc.head(M2, "button")
CSK_D, CSK_H = fc.head(M2, "csk")
CSK_SEAT_D = 4.4
INSERT_D, INSERT_L = 3.2, 3.0                           # CAT heatset_m2
BORE_D = INSERT_D - 0.2
R_BOSS = INSERT_D
SCREW_ROOM = 1.2

HIP_X = GUARD_X1 - GUARD_T                              # PHOTO 48.1
FLOOR_FRONT_Z = BELLY_FRONT_Z + FLOOR_T
FLOOR_REAR_Z = BELLY_REAR_Z + FLOOR_T
LID_Z = DECK_Z - LID_T
PITCH = math.radians(PITCH_DEG)
WHEEL_W = WHEEL_X1 - WHEEL_X0


def world(p):
    """Body frame point in the world: nose down about the axle, wheels standing on Z = 0."""
    x, y, z = p
    dy, dz, c, s = y - WHEEL_Y, z - WHEEL_Z, math.cos(PITCH), math.sin(PITCH)
    return (x, c * dy + s * dz, -s * dy + c * dz + WHEEL_D / 2)


def turn(d):
    """Body frame direction in the world."""
    a, b = world(d), world((0, 0, 0))
    return tuple(a[i] - b[i] for i in range(3))


def floor_z(y, above=0.0):
    """Body frame height of the arena floor at y."""
    return WHEEL_Z + (above - WHEEL_D / 2 + math.sin(PITCH) * (y - WHEEL_Y)) / math.cos(PITCH)


# --- arm hinge = servo output
SERVO_LIFT = 0.6                        # servo stands on two pads over the rounded foot of its bay
HINGE_Z = FLOOR_REAR_Z + SERVO_LIFT + SERVO_W / 2 + 0.05
HUB_R = 4.4
MOTOR_BACK_Y = WHEEL_Y - MOTOR_Y / 2
HINGE_Y = MOTOR_BACK_Y - HUB_R - 1.1    # hinge tube clears the motors
SERVO_FACE = SERVO_H / 2                       # body between the two motor cans
HUB_X = SERVO_FACE + 0.15
SERVO_X = SERVO_FACE - SERVO_H / 2
SERVO_Y = HINGE_Y + SERVO_OUT
EAR_IN, EAR_OUT = SERVO_X + EAR_X0, SERVO_X + EAR_X1
PIN_D, PIN_NECK = 3.0, 2.8
POST_X0, POST_X1 = -(ARM_X0 - 0.6), -(ARM_X0 - 0.6 - 3.0)       # idler seat beside the left leg
# --- drive
MOTOR_X = WHEEL_X0 - 2.6 - MOTOR_FACE   # shaft bracket stands between gearbox and wheel
BRACKET_X0 = MOTOR_X + MOTOR_FACE + 0.6
BRACKET_X1 = WHEEL_X0 - 0.75
HUB_DEPTH = MOTOR_X + SHAFT_ROOT + SHAFT_L - WHEEL_X0 + 0.3
WHEEL_X = (WHEEL_X0 + WHEEL_X1) / 2
MOTOR_TOP = WHEEL_Z + MOTOR_H / 2
# --- face plane
FT = math.radians(FACE_DEG)
FACE_DOWN = (0.0, math.cos(FT), -math.sin(FT))
FACE_OUT = (0.0, math.sin(FT), math.cos(FT))
FACE_IN = (0.0, -math.sin(FT), -math.cos(FT))
RAIL_SLOPE = (RAIL_FRONT_Z - RAIL_Z) / (RAIL_FRONT_Y - RAIL_Y)
RAIL_T = 5.0


def face_pt(x, s, drop=0.0):
    """Body frame point on the face plane, `drop` below it along its normal."""
    return (x, s * FACE_DOWN[1] + drop * FACE_IN[1], FACE_Z0 + s * FACE_DOWN[2] + drop * FACE_IN[2])


# ---------------------------------------------------------------------------------------------- screws and bays
LID_SCREWS = ((38.6, -4.2),)                    # PHOTO, moved 3 mm off the wheel
TAIL_SCREW = (-3.6, HINGE_Y - 11.4)             # behind the servo
TAIL_Y = TAIL_SCREW[1] - R_BOSS
TAIL_HALF = 13.4
TONGUE_HALF = 13.4                              # lid runs back over the servo
BAT_X, BAT_Y = -19.5, -1.4
ESC_X, ESC_Y = 13.4, 0.3
SW_Y = 13.6
CAP_X0, CAP_X1 = MOTOR_X + MOTOR_FACE - GEAR_L + 0.2, MOTOR_X + MOTOR_FACE - 1.2       # white motor cap over the gearbox
CAP_REAR_Y = mm(-18.6)                          # PHOTO
CAP_Z = DECK_Z + 1.0                            # PHOTO: white block stands just above the lid
FLANGE_T = 1.5
FUSE, HOLD, POST_GAP, FENCE_T, FENCE_GAP = 0.5, 0.1, 0.25, 1.2, 0.2
FIL, BORE_FIL = 1.1, 1.1
SHAFT_CLEAR, SHAFT_FIT, SHAFT_FLAT = 0.85, 0.05, 0.5
SW_SLOT, SW_RELIEF = (8.0, 4.2), (3.4, 0.7)
TEETH, TOOTH_GAP, TOOTH_D = 28, 1.1, 0.8        # PHOTO: ribbed tread
DIVIDE_Y = MOTOR_BACK_Y + MOTOR_Y + 0.4         # wall between motors and front bay
CRADLE_Z = WHEEL_Z + 2.0                        # motor walls end above the axle
LEG_Y = HINGE_Y + 9.6                           # floor is open behind this under the legs: they swing down through it
TAIL_Z = HINGE_Z                                # rear block is low: the photos show daylight there
POST_Z = HINGE_Z + SERVO_W / 2                  # idler post
EAR_RIB_Z = POST_Z - 1.0
PASS_X, PASS_Z = TONGUE_HALF + FIL + GAP, FLOOR_FRONT_Z + 1.0
CLAW_R, CLAW_TIP_R, SPIKE_H, PAW_LIFT = 2.2, 0.5, 4.0, 0.8
SW_X = 0.0
RAIL_FOOT_Z = DECK_Z + 1.8                      # rails deepen into a foot that takes the face screws
PIN_ROOT = ARM_X1 - 1.2
ROD_IN = 5.0
TOE_LIFT, TOE_T, TOE_W, TOE_SIDE = 0.3, 1.2, 1.0, 0.9       # teeth end blunt on the floor; ridge and side height
TEETH_ROOT_X = [mm(*p) for p in ((27.0, 17.8), (17.8, 9.9), (9.9, 0.0), (-4.4, -11.1), (-11.1, -18.9), (-18.9, -27.0))]     # PHOTO: every tooth leans to the robot's right
JAW_BACK, JAW_LIP, JAW_EDGE = 2.0, mm(4.0), 1.0   # between the teeth the chin slopes down to an edge this thick
PAPER_T, PAPER_RIM, PEN_W = 0.1, 0.5, 0.35      # PHOTO: fox print, its white rim, its lines
KNIFE_R, STEP = 0.16, 0.062                     # print outlines: corner radius; steps the outline is walked in
HOLE_STEPS, CRUMB = 9, 0.1                      # facets per quarter hole; smallest piece (mm2)
RIM_T, DISH, WHEEL_HUB_R, WHEEL_BOSS = 2.8, 2.0, 4.0, 1.0
STEP_Y = WHEEL_Y + WHEEL_D / 2 + 0.7            # body steps in here to clear the wheel


def swing(p, deg):
    """Body frame point of the arm after it turned by `deg` about the hinge (up is positive)."""
    x, y, z = p
    a = math.radians(deg)
    dy, dz = y - HINGE_Y, z - HINGE_Z
    return (x, HINGE_Y + math.cos(a) * dy - math.sin(a) * dz, HINGE_Z + math.sin(a) * dy + math.cos(a) * dz)


RAMP = (STEP_Y + 2 * FIL - DIVIDE_Y - WALL) / (BELLY_FRONT_Z - BELLY_REAR_Z)      # floor steps down gently, from just ahead of the wheel step to the divider
STOP_X = SERVO_H / 2 + GAP                      # rib between the servo and each motor's back
STOP_T, STOP_HALF, STOP_Z = 1.1, MOTOR_Y / 4, HINGE_Z - 2.5
HOLD_X = (-26.0, -12.0)                         # lid ribs over the battery
HOLD_W = 1.6
LID_REAR_Y = STEP_Y + POST_GAP                  # PHOTO -9.2: rear edge of the deck, in line with the wheel step
CAP_GAP, FLANGE_IN = FIL, 2.2                   # the block's inside corners are rounded by this much
BAT_Z = FLOOR_FRONT_Z + BAT_H
POINT_R = 0.7                                   # side teeth end blunt
WORLD_PARTS = ("arm", "arm_plain", "hinge_pin")


def unworld(p):
    """Inverse of `world`."""
    x, y, z = p
    dz, c, s = z - WHEEL_D / 2, math.cos(PITCH), math.sin(PITCH)
    return (x, WHEEL_Y + c * y - s * dz, WHEEL_Z + s * y + c * dz)

SEAT_Y = [SERVO_Y + k * SERVO_L / 4 for k in (-1, 1)]        # two pads under the servo
SEAT_HALF = 1.0
CLAW_ROOT = [tuple(b + d for b, d in zip(PAW_FRONT, off)) for off in ((-3.0, 3.0, -0.5), (-1.0, 2.3, -0.5), (1.0, 1.7, -0.5), (3.0, 1.0, -0.5))]
SIDE_TIP_X = min(p[0] for p in SIDE_TEETH[1::2]) - POINT_R      # side tooth points lie outside this
RAIL_HORN = 2.0                                 # rail rises this much behind the face, round the upper screw
FOOT_GAP = 0.75                                 # clears the rounded inside corner at a servo or motor edge
TIP_T = 1.4                                     # rail foot ends blunt under the face
PAD_Y = NOSE_Y + 2.0                            # the face is a thick wedge from here to the chin, clear of the front wall
PAD_HALF, PAD_FLARE = mm(21.0), mm(32.0)        # half width behind; from here it widens to the whole chin
PAD_RAMP = 0.9                                  # rear of the jaw pad slopes, so it makes no notch
TOOTH_T = 5.5                                   # teeth are deep ridged pyramids, thicker than the plate
SERVICE_DEG = LIFT_MAX_DEG                      # arm is lifted this far to take the lid off ...
LID_UP = 9.0                                    # ... which first rises this much, then slides forward
BREAK_Y, NOSE_SLOPE = 5.0, 0.75                 # trough in the deck under the face (hidden in the photos): room for the face's rib and the rail ends
SLOPE_T = LID_T * math.hypot(1, NOSE_SLOPE)
RIB_TOP, RIB_HALF = mm(13.7), ARM_X0 - 0.8      # the rib starts below the notch, between the rails
RIB_GAP = 0.5
TROUGH_X = ARM_X1 + LID_T + 1.0                 # outer half width of that trough
POCKET_X, POCKET = 0.5, 0.38                                   # play round the servo that its rounded pocket corners need


def rest_angle():
    """Degrees the arm drops below its AWS 74 pose until the plain face's chin stands on the floor."""
    chin = [face_pt(0, FACE_CHIN[1], drop) for drop in (0.0, FACE_T)]
    lo, hi = -20.0, 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if min(world(swing(p, mid))[2] for p in chin) > TOE_LIFT else (mid, hi)
    return hi


def deck_z(y):
    """Top of the lid at y."""
    return DECK_Z - NOSE_SLOPE * max(0.0, y - BREAK_Y)
