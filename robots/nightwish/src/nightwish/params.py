"""Nightwish master dimensions (mm, degrees). +X = robot's right, +Y = forward (forks), +Z = up, floor z = 0.

Numbers marked [photo] come from the landmark camera solve of the AWS 62 / 63 photos (calibration/solve.py): both
cameras and the dimensions are solved together, scaled by the 26 mm tyre. Everything else is a fit, a stock size or
derived from another parameter.
"""
import math

from robot import catalog

EPS = 0.5  # cutter overshoot
FIT = 0.2  # bought part in a printed pocket, per side
SNUG = 0.15  # hold-down pad above a bought part
PRESS = 0.05  # press fit, per side
UPRIGHT = 0.97  # z part of an edge's direction that still counts as vertical (the front wall leans 9 degrees)
PROBE = 0.05  # how far beside an edge the solid is sampled
RUN = 1.0  # clearance of anything that moves

# ---- bought parts
MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID, INSERT_ID = "malenki_nano", "switch_slide_12x4", "heatset_m2"
BAT_L, BAT_H, BAT_T = 28.0, 18.0, 10.0
ESC_L, ESC_H, ESC_T = 23.0, 16.0, 5.0
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0
SERVO_L, SERVO_W, SERVO_D = 23.0, 12.0, 22.7  # body: long axis, width, depth along the output axis
EAR_L, EAR_Z, EAR_T = 32.0, 6.9, 2.5  # mounting ears: span, centre along the output axis, thickness
SERVO_OUT = 5.5  # output axis off the body centre, along the long axis
MOTOR_W, MOTOR_H, GEARBOX_L = 12.0, 10.0, 9.0
MOTOR_FACE = 11.25  # catalogue origin -> gearbox face
MOTOR_TAIL = 11.2  # catalogue origin -> can end
SHAFT_D, SHAFT_TIP, SHAFT_FLAT = 3.0, 20.25, 1.0  # flat height above the axis
INSERT_D, INSERT_L = 3.2, 3.0
INSERT_BORE = INSERT_D - 0.2
SCREW_D, SCREW_HOLE = 2.0, 2.4

# ---- wheels
WHEEL_D, WHEEL_W = 26.0, 10.0  # [photo] scale reference: micro crawler tyre
WHEEL_Y = -37.5  # [photo]
WHEEL_OUT = 38.4  # [photo] outer face
AXLE_Z = WHEEL_D / 2
WHEEL_X = WHEEL_OUT - WHEEL_W / 2
RIM_D = 17.0
LUGS, LUG_DEPTH = 18, 1.2

# ---- body
WALL, SKIN = 2.0, 1.5
BELLY = 0.8  # ride height
FLOOR = BELLY + SKIN
FRONT_Y = 2.5  # [photo] lid front edge
REAR_Y = -49.4  # [photo]
HALF_W = 34.0  # [photo] glittered flank
LID_TOP, LID_T = 25.2, 2.0  # [photo]
TUB_TOP = LID_TOP - LID_T
REAR_HALF_W = WHEEL_OUT - WHEEL_W - RUN  # the rear narrows between the wheels
ARCH_Y = WHEEL_Y + WHEEL_D / 2 + 1.5  # front of the wheel arch
RIB = 1.6
SOFT_R = 1.1  # fillet of every inside corner that sees load
CORNER_R = 1.5

# ---- fork wedges and their bent aluminium faces
FORK_IN, FORK_OUT = 20.2, HALF_W  # [photo]
PLATE_T, PLATE_BEND_R = 1.0, 1.5
PLATE_CREASE = (11.0, 12.8)  # [photo]
PLATE_TIP = (36.0, 1.2)  # [photo]
RAMP_DEG = math.degrees(math.atan2(PLATE_CREASE[1] - PLATE_TIP[1], PLATE_TIP[0] - PLATE_CREASE[0]))
# the steep upper face starts at the tub's top front edge: its underside passes through (FRONT_Y, TUB_TOP)
_dy, _dz = PLATE_CREASE[0] - FRONT_Y, TUB_TOP - PLATE_CREASE[1]
UPPER_DEG = math.degrees(math.atan2(_dz, _dy) + math.asin(PLATE_T / math.hypot(_dy, _dz)))
PLATE_TOP_Z = 22.4  # [photo]
PLATE_TOP = (PLATE_CREASE[0] - (PLATE_TOP_Z - PLATE_CREASE[1]) / math.tan(math.radians(UPPER_DEG)), PLATE_TOP_Z)
PLATE_X = (FORK_IN + FORK_OUT) / 2
PLATE_W = FORK_OUT - FORK_IN
PLATE_SCREWS = (5.0, 15.5)  # [photo] down the ramp from the crease
FRONT_FOOT = 6.1  # [photo] the front wall slopes out to here at the floor
SKIRT = 3.0  # [photo] the flanks lean out by this at the floor, seen in both photos
SKIRT_TOP = TUB_TOP - 5.0  # below the lid screws
SKIRT_RUN = 2.0 * SKIRT  # the lean builds up over this length behind the wheel arch
WEDGE_NOSE = 30.0  # the print stops here; only the plate runs on to the floor

# ---- drive motors
WALL_M = 1.4  # motor face wall
MOTOR_X = REAR_HALF_W - WALL_M - FIT / 2 - MOTOR_FACE
MOTOR_Y0, MOTOR_Y1 = WHEEL_Y - MOTOR_W / 2, WHEEL_Y + MOTOR_W / 2

# ---- arm (crescent), its servo and pivot
ARM_T = 7.0
ARM_X = 12.5  # [photo] 12.1: the arm stands right of centre, beside the servo
SERVO_FACE = ARM_X - ARM_T / 2 - 0.4
SERVO_X = SERVO_FACE - SERVO_D / 2
SERVO_Y = FRONT_Y - WALL - FIT - SERVO_W / 2
SERVO_Z = FLOOR + EAR_L / 2 + RUN
PIVOT_Y, PIVOT_Z = SERVO_Y, SERVO_Z + SERVO_OUT
OUTER_C, OUTER_R = (12.7, 39.2), 21.5  # [photo] circle through the outer edge, 0.4 mm rms
INNER_C, INNER_R = (15.8, 38.1), 13.6  # [photo] circle through the inner edge
TIP_DEG = 25.0  # [photo] tip cut, as an angle about the inner centre
ARM_REAR = (-10.4, 51.6)  # [photo] rear top corner
ARM_HOLES = ((-3.1, 45.7, 3.9), (3.7, 52.7, 3.5), (10.9, 55.7, 2.7), (18.0, 55.4, 2.0), (22.9, 53.5, 1.6),
             (26.6, 51.0, 1.2))  # [photo] y, z, radius
HUB_R = 5.5  # clears the servo wall behind it
SPLINE_D = 4.8
WELL_DROP = HUB_R + RUN + 3.2  # the well's front lip clears the root when the arm is down
ARM_UP = 10.7  # [photo] AWS 63 holds the arm this much higher than AWS 62; the parked pose
ARM_DOWN = 62.0  # swing from the photo pose down to the floor between the forks
WELL_X0, WELL_X1 = ARM_X - ARM_T / 2 - RUN - 0.2, ARM_X + ARM_T / 2 + RUN
FORK_FLARE = FORK_IN - WELL_X1  # [photo] ~3: each wedge widens inward at the body, flush with the arm well's side

# ---- horns (spike pair) on the arm's crest
HORN_T = 2.4
HORN_Y = 5.0  # [photo]
HORN_BASE = (HORN_Y, OUTER_C[1] + math.sqrt(OUTER_R ** 2 - (HORN_Y - OUTER_C[0]) ** 2))  # on the crest
HORN_LEAN = 115.0  # [photo] direction in YZ from +Y
HORN_L, HORN_SPREAD, HORN_W, HORN_TIP = 18.0, 14.0, 5.0, 1.6  # [photo]
HORN_TAB = 2.0  # stops short of the holes under it
HORN_SEAT = 1.0  # the V starts clear of the crest's slope

# ---- cowl over the servo [photo: glittered block left of the arm]
COWL_T = 1.4
LEAD_W, LEAD_GAP = 4.0, 1.8  # channel for the servo lead down the servo's left face
COWL_TOP = SERVO_Z + EAR_L / 2 + SNUG + COWL_T
COWL_X0, COWL_X1 = SERVO_X - SERVO_D / 2 - FIT - LEAD_GAP - COWL_T, SERVO_X + EAR_Z + EAR_T / 2 + FIT + COWL_T
COWL_Y0, COWL_Y1 = SERVO_Y - SERVO_W / 2 - FIT - COWL_T, FRONT_Y
COWL_SCREWS = ((-6.2, COWL_Y0 - 5.0), (6.2, COWL_Y0 - 5.0))  # between the wing roots, clear of the servo wall

# ---- electronics
BAT_Y = SERVO_Y - SERVO_W / 2 - RIB - 2 * FIT - BAT_T / 2  # its front face leans on the servo wall
BAT_Z = FLOOR + BAT_H / 2
ESC_X = WELL_X1 + RIB + FIT + ESC_T / 2
ESC_WIRE = 3.6  # room for the leads ahead of the board
ESC_Y = FRONT_Y - WALL - ESC_WIRE - ESC_L / 2
ESC_Z = FLOOR + ESC_H / 2
SW_X, SW_Y = -24.5, -5.4
SW_Z = TUB_TOP - SNUG - SW_H / 2

# ---- bat wings
WING_T = 2.0
WING_BOSS_R = 2.5
WING_GAP = 2.3  # stand-offs lift the wing clear of the tyre
WING_Z = LID_TOP + WING_GAP
WING_SCREWS = ((14.5, -18.4), (23.0, -17.5))  # [photo] two holes, moved up to 3 mm so the bosses fit at the root
WING_ROOT = ((8.0, -16.8), (24.0, -12.4))  # [photo] inner and outer root corners
WING_EDGE = ((31.0, -16.0), (36.0, -26.0), (38.0, -38.0))  # [photo] smooth outer edge
WING_CLAWS = ((36.0, -47.0), (22.5, -40.5), (11.5, -36.5), (8.0, -27.0))  # [photo] tips, rear to root
CLAW_R = 0.7  # blunted claw tips: a sharper point does not print
WING_SCALLOP = 3.0  # depth of the bites between the claws

# ---- lid
LID_SCREWS = ((30.6, -3.3), (21.5, REAR_Y + 2.6))  # [photo] front screw; both mirrored
BOSS_R = 3.0
BOSS_ROOM = SOFT_R + 0.4  # tub clearance round the lid's bosses and their root fillets
LID_BOSS = INSERT_L + 0.5 - LID_T  # depth of the bosses under the lid


def pivot_rel(y, z):
    return y - PIVOT_Y, z - PIVOT_Z


def ramp_point(s, lift=0.0):
    """(y, z) on the outer ramp face, `s` mm down from the crease, `lift` along its normal."""
    a = math.radians(RAMP_DEG)
    return (PLATE_CREASE[0] + s * math.cos(a) + lift * math.sin(a),
            PLATE_CREASE[1] - s * math.sin(a) + lift * math.cos(a))


for _id, _want in ((BATTERY_ID, 12.5), (ESC_ID, 3.5), (SERVO_ID, 9.0)):
    assert abs(catalog.find(_id).mass_g - _want) < 1.0, f"{_id} changed in the catalogue"


# ---- small features, named once
BORE_EXTRA = 0.8  # insert bore runs past the insert
TERMINALS = 2.5  # motor tabs behind the can
CAN_RIB = 3.0  # can rib in from the motor tail
FACE_RIB = 3.0  # pad under the gearbox, off the face wall
MOTOR_BOSS_D = 4.0
RAIL = 6.0  # length of the battery's corner rails
ESC_LIP = 0.0  # from the board's mid plane outward: the board's end stops hold its outer edge only
SW_LIP, SW_LEVER_W, SW_THROW = 0.8, 2.2, 8.0
PAD_MOTOR, PAD_ESC = (5.0, 7.0), (3.0, 5.0)  # hold-down pads under the lid, x by y
PAD_ESC_Y = 6.5
SW_REACH = 0.6  # access window past the switch body, so its rounded corner leaves the slider's end open
SW_SLOT_R = 1.05  # slot corners; just under half the slot's width
HUB_DISH, HUB_BOSS_R, RIM_T, SHAFT_END = 4.0, 4.0, 2.0, 0.4
TREAD_LAND, TREAD_GAP = 1.0, 0.4  # centre rib half width; gap share of the pitch
SPLINE_DEPTH = 3.2
ROOT_FRONT = (6.6, 6.5)  # [photo] front of the arm's root block, pivot frame
INNER_START_Z = 45.1  # [photo] the inner edge leaves the root block here
CREST_RUN = 3.0
