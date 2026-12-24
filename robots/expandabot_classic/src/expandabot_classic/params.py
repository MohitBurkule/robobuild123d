"""Expandabot Classic (Team Bits Everywhere) parametric dimensions.

Matches the classic expanding-pincer build:
  - Black 3D-printed chassis tub & front bulkhead with central white nose stud
  - Dark-green 2 mm PC outer side plates
  - One-piece carbon-fiber T-shaped top plate with rear wheel cutouts & open front corner bays
  - Grooved translucent-grey TPU rear wheels protruding above and below the body
  - Central 3D-printed forked front wedge with steel crossbar
  - Two pale-mint G10/PC expanding side wings on dark-grey printed corner hinge brackets
  - Blue SG90-class servo under the CF deck with white printed horn in the front-left bay

Coordinate frame:
  +X  left (outboard toward left wheel / left side plate / left wing)
  +Y  forward (toward forked wedge)
  +Z  up (floor at Z = 0)
"""
import importlib.util
import math
import os

from robot import catalog
from robot.cad import bay as bay_lib
from robot.cad import fastener_catalog as fc

_HW_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "revron", "src", "revron", "hw.py")
_spec = importlib.util.spec_from_file_location("revron_hw", os.path.abspath(_HW_PATH))
hw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hw)

# =================================================================================================== MASTERS
RULE_ERA = "aws_2025"
FOOTPRINT_SQUARE = 150.0
MASS_LIMIT_G = 150.0

DRIVE_MOTOR_ID = "n10_300rpm_6v"
SERVO_ID = "servo_cs07"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "malenki_nano"
SWITCH_ID = "switch_bbb_ant_rvrn2"

WHEEL_D = 27.0
WHEEL_W = 9.0
WHEEL_PROUD = 2.0
WHEEL_NOTCHES = 12
WHEEL_NOTCH_D = 1.2
WHEEL_NOTCH_W = 2.0

SHEET_T = 2.0
TOP_T = 1.5
WALL = bay_lib.DEFAULT_WALL        # 1.6 mm
CLEAR = bay_lib.PRINTED_FIT_CLEARANCE  # 0.2 mm
RUN_CLEAR = 1.0                    # 1.0 mm wheel running clearance

SCREW_D = 2.0
SCREW_HEAD = "button"
PRINT_MAT = "pla"
WEDGE_MAT = "petg"                 # tough, not brittle
SHEET_MAT = "pc"
TOP_MAT = "cf_plate"

# ================================================================================================= RELATIONS
MOTOR_SHAFT = catalog.find(DRIVE_MOTOR_ID).shaft
_, MOTOR_W, MOTOR_H = hw.size(DRIVE_MOTOR_ID)
MOTOR_L = MOTOR_SHAFT["at"][0] - hw.reach(DRIVE_MOTOR_ID)["x0"]
MOTOR_ENV_Y = 5.0
MOTOR_ENV_Z = 6.0
MOTOR_FIT = 0.15

SERVO_L, SERVO_W, SERVO_H = hw.size(SERVO_ID)
SERVO_BB = hw._solid(SERVO_ID).bounding_box()
SERVO_LEN = SERVO_BB.max.X - SERVO_BB.min.X
SERVO_FACE_Z = SERVO_BB.max.Z
SERVO_CASE_L = 23.0                # case without its ears
SERVO_OUT_OFFSET = 5.5             # SG90 frame: the output is off centre, towards one end of the case
BAT_L, BAT_W, BAT_H = hw.size(BATTERY_ID)
ESC_L, ESC_W, ESC_H = hw.size(ESC_ID)

SCREW_CLEAR_D = fc.clearance(SCREW_D)
INSERT_OD, INSERT_L = fc.insert(SCREW_D)
INSERT_HALF_L = INSERT_L / 2

# --- heights (Z): floor at Z = 0
AXLE_Z = WHEEL_D / 2               # 13.5 mm -> wheel bottom Z = 0, top Z = 27.0
TUB_Z0 = 3.4
TUB_Z1 = 20.5                      # top of tub walls
TUB_H = TUB_Z1 - TUB_Z0            # 20.0 mm
TOP_Z1 = TUB_Z1 + TOP_T            # 23.5 mm

# --- widths (X)
BODY_W = 88.0                      # outside-to-outside of dark green side plates
SIDE_X = BODY_W / 2 - SHEET_T / 2  # ±47.0 mm
TUB_W = BODY_W - 2 * SHEET_T       # 92.0 mm (X in [-46, +46])
WHEEL_X = TUB_W / 2 - WHEEL_W / 2 - RUN_CLEAR   # just inside the side plate
MOTOR_ROOT_X = WHEEL_X - WHEEL_W / 2 - RUN_CLEAR - 1.0  # 31.0 mm (1.0 mm solid wall to wheel well)
MOTOR_INNER_X = MOTOR_ROOT_X - MOTOR_L
CHANNEL_HALF_W = MOTOR_INNER_X - WALL

# --- lengths (Y)
BODY_Y0 = -48.4
BODY_Y1 = 24.0                     # front bulkhead outer face
BODY_L = BODY_Y1 - BODY_Y0         # 68.0 mm
WHEEL_Y = BODY_Y0 + MOTOR_ENV_Y + WALL  # -27.9 mm

# --- side plates (2 mm dark green PC)
SIDE_Y0 = -48.0
SIDE_Y1 = BODY_Y1 - 6.0            # 18.0 mm: stops cleanly behind front corner wing hinge
SIDE_Z0 = TUB_Z0 + 0.5
SIDE_Z1 = TUB_Z1 - 0.5
SIDE_R = 8.0
SIDE_SCREW_YS = (-20.0, -8.0, 6.0)   # the front one sits behind the servo ear
SIDE_SCREW_Z = 11.0

# front top corner of plate and tub wall, sloped down to the bulkhead (y, z)
SLOPE_Y0, SLOPE_Y1, SLOPE_Z = -1.0, 9.0, 14.5

# bulkhead belly: only the middle reaches down, both ends are bevelled underneath (y, z)
BEVEL_X0, BEVEL_X1 = 27.0, 39.0
BEVEL_Y0, BEVEL_Z1 = 19.5, 12.0
BEVEL_FILL = 2.5                   # thickens the inside corner behind the bevel

# --- top panel (1.5 mm CF one-piece T-deck)
TOP_X_MAX = TUB_W / 2              # 45.0 mm
TOP_REAR_Y0 = BODY_Y0 + WALL / 2    # over the motors, onto the pockets' rear wall
TOP_FRONT_Y1 = 11.0      # 22.4 mm (stops just behind front bulkhead lip)
TOP_BAY_Y0 = -2.0                   # front corner bays open for Y > 0.0
TOP_TONGUE_HALF_X = 14.5           # central tongue width 48 mm over front electronics
LEAD_GAP = 2.8                     # room for the leads behind each motor
TOP_REAR_NOTCH_HALF_X = MOTOR_INNER_X - LEAD_GAP - WALL
TOP_REAR_NOTCH_Y1 = -32.5
TOP_WHEEL_SLOT_X0 = WHEEL_X - WHEEL_W / 2 - RUN_CLEAR
TOP_WHEEL_SLOT_X1 = WHEEL_X + WHEEL_W / 2 + RUN_CLEAR
TOP_WHEEL_SLOT_Y0 = WHEEL_Y - WHEEL_D / 2 - RUN_CLEAR
TOP_WHEEL_SLOT_Y1 = WHEEL_Y + WHEEL_D / 2 + RUN_CLEAR
TOP_POCKET_X1 = 26.0               # deck cut back over the servo, from the tongue out to here
TOP_POCKET_Y = -4.5
BOX_Y1 = TOP_FRONT_Y1     # walls that close the electronics box under the deck's front edge
TOP_SCREWS_XY = (
    (-18.0, -31.0), (18.0, -31.0),
    (-28.0, -8.5), (31.0, -9.5),
    (-9.0, 7.8), (9.0, 7.8),
)

# --- internal electronics
BAT_X = 0.0
BAT_Y = -21.0
BAT_Z = TUB_Z0 + WALL + BAT_H / 2
ESC_X = -1.3
ESC_Y = -3.5
ESC_Z = TUB_Z0 + WALL + ESC_H / 2
HORN_HUB_L = 3.5                   # hub on the output, along the servo axis
HORN_GAP = 0.5                     # horn to bulkhead
SERVO_OUT_Y = BODY_Y1 - 2 * WALL - HORN_GAP - HORN_HUB_L   # output face of the case, output pointing forward
SERVO_X = 24.0       # case beside the battery
SERVO_Y = SERVO_OUT_Y - SERVO_FACE_Z
SERVO_Z = TUB_Z0 + WALL + SERVO_W / 2 + 0.2
SERVO_OUT_X = SERVO_X + SERVO_OUT_OFFSET
SWITCH_X = -22.0
SWITCH_Y = -15.0
SWITCH_Z = TUB_Z1 - 2.25
SW_LEVER_TRAVEL = float((catalog.find(SWITCH_ID).props or {}).get("lever_travel_mm", 3.0))

# --- central forked front wedge + crossbar
HINGE_R = 2.7                      # knuckles round the wedge hinge pin
HINGE_PIN_D = 2.0
HINGE_GAP = 0.7                    # knuckle to bulkhead
WEDGE_Y0 = BODY_Y1 + HINGE_GAP + HINGE_R   # hinge axis
WEDGE_Y1 = 71.5                    # 46.6 mm forward reach
WEDGE_W0 = 50.0                    # across the arms at the hinge
WEDGE_W1 = 51.0                    # across the arms where the tips start
WEDGE_ARM_IN = 19.5                # inner face of each arm; the bay between the arms is open to the bulkhead
WEDGE_ARM_T = 5.4                  # arms are deeper than the plate that joins them
WEDGE_PLATE_Y0, WEDGE_PLATE_Y1 = 47.0, 56.0   # plate across the arms
WEDGE_NOTCH_X = 13.0               # half width of the notch between the tips, at the plate
WEDGE_TIP_X_IN = 21.5
WEDGE_TIP_X_OUT = 25.5
WEDGE_WIN_R = 4.0
WEDGE_TIP_R = 1.6                  # rounded tips
WEDGE_Z0 = 9.8
WEDGE_Z1 = 2.2                     # tip Z above floor (bottom face > 0.7 mm above floor)
WEDGE_T = 3.0                      # printed wedge thickness
CROSSBAR_Y = 38.0
CROSSBAR_D = 3.0
CROSSBAR_Z = (WEDGE_ARM_T - WEDGE_T) / 2   # middle of the arms, in the wedge's hinge frame
CROSSBAR_L = WEDGE_W0 - 1.0         # through both arms, ends just inside them
WEDGE_LIFT_MAX = 24.0              # hinge travel from the floor pose
WEDGE_LIFT_SHOWN = 22.0            # drawn in spec_lifted.json
WEDGE_REST_DEG = math.degrees(math.atan2(WEDGE_Z1 - WEDGE_Z0, WEDGE_Y1 - WEDGE_Y0))
LUG_W = 3.0                        # hinge lugs on the bulkhead: one each side of each arm
LUG_GAP = 0.4
LUG_OUT_X = WEDGE_W0 / 2 + LUG_GAP + LUG_W / 2
LUG_IN_X = WEDGE_ARM_IN - LUG_GAP - LUG_W / 2
HINGE_PIN_L = 2 * LUG_OUT_X + LUG_W

# --- lifter drive: the horn tip presses the wedge's tail down behind the hinge, so the fork tips rise
HORN_LEN = 8.0                    # output axis to tip centre
HORN_W = 3.0
HORN_T = 2.5
HORN_HUB_R = 3.5
HORN_TIP_R = 3.0
TAIL_W = 3.5
TAIL_X = WEDGE_ARM_IN + TAIL_W / 2    # under the horn tip
TAIL_T = 3.0
TAIL_TOP = 2.5                     # top of the tail above the hinge axis
TAIL_END_Y = SERVO_OUT_Y + 0.9     # clear of the servo case
TAIL_GAP = 0.05                    # horn tip to tail, as drawn
TAIL_WIN_GAP = 1.0                 # bulkhead window round the tail
HORN_Y1 = SERVO_OUT_Y + HORN_HUB_L
HORN_Y0 = HORN_Y1 - HORN_T


def tail_top(lift):
    """Highest Z of the wedge tail under the horn when the wedge is `lift` degrees above its floor pose."""
    a = math.radians(lift)
    y0 = TAIL_END_Y - WEDGE_Y0
    ends = []
    for y in (HORN_Y0 - WEDGE_Y0, HORN_Y1 - WEDGE_Y0):
        local = max((y + TAIL_TOP * math.sin(a)) / math.cos(a), y0)
        ends.append(local * math.sin(a) + TAIL_TOP * math.cos(a))
    return WEDGE_Z0 + max(ends)


def horn_angle(lift):
    """Horn angle above level that rests its tip on the tail at this wedge lift."""
    return math.degrees(math.asin((tail_top(lift) + TAIL_GAP + HORN_TIP_R - SERVO_Z) / HORN_LEN))



# --- expanding side wings (mint G10/PC) + dark-grey hinge brackets
BRACKET_L = 17.0
BRACKET_H = 9.0
BRACKET_W = 6.0
WING_PIVOT_X = TUB_W / 2 + BRACKET_W / 2 + 0.3  # ±48.3 mm (clear of tub wall & side plate)
WING_PIVOT_Y = BODY_Y1             # 23.0 mm (front-outer corner)
WING_PIVOT_Z = 11.0
WING_DEPLOY_DEG = 25.5             # deployed angle in default pose (swept forward & outward to corral, fits 150 mm square)
WING_FOLD_DEG = -39.0              # joint travel from deployed to folded: forward beside the wedge, toed in
WING_STOWED_DEG = WING_DEPLOY_DEG + WING_FOLD_DEG
WING_LEN = 56.0
WING_H = 15.0
WING_T = 2.0
WING_PIN_D = 2.0
WING_PIN_LEN = 17.0
WING_SCREW_DYS = (7.4, 13.6)

# --- front nose stud
NOSE_PIN_D = 3.2
NOSE_PIN_L = 4.0
NOSE_PIN_Z = 14.5

# --- tub & wing feature constants (for param.literals)
WING_ROOT_Y = 4.0
WING_TIP_CHAMFER = 4.0
WING_GAP = 0.05
PAD_R = 3.0
PAD_FRONT_H = 6.0
SIDE_BOSS_R = 3.2
SIDE_BOSS_L = 6.0
CLEVIS_R = 4.0
CLEVIS_T = 2.6
CLEVIS_Z_GAP = 1.65
SW_TRAY_W = 8.5
SW_TRAY_L = 14.0
SW_TRAY_H = 4.0
SW_TRAY_DZ = 8.0
SW_CUT_W = 6.4
SW_CUT_L = 21.0
SW_CUT_H = 12.0
SW_LEAD_W, SW_LEAD_L, SW_LEAD_H = 3.6, 7.5, 3.2     # slot the switch leads drop into, beside its tabs
SW_LEAD_DX = SW_CUT_W / 2 + CLEAR
SW_LEAD_DY = 1.25
SW_LEAD_DZ = 7.15
SKID_W = 8.0
SKID_L = 10.0
SKID_X = 14.0
SKID_Y = 18.0
WIRE_SLOT_W = 5.0
WIRE_SLOT_H = 4.0

# --- tolerances
EPS = 0.2
SKID_H = TUB_Z0 - EPS              # skids end just above the floor
SHELL_TOL = 0.15
SLOT_R = 0.25
CHAMFER_R = 1.0
BORE_FIT = 0.1                     # radial, printed bore on a steel shaft or pin
D_FLAT = 0.5                       # depth of the flat on the N10 D shaft


def check():
    problems = []
    if max(BODY_L + (WEDGE_Y1 - BODY_Y1), 2 * (WING_PIVOT_X + WING_LEN * math.sin(math.radians(WING_DEPLOY_DEG)) + (BRACKET_W / 2 + WING_GAP + WING_T) * math.cos(math.radians(WING_DEPLOY_DEG)))) > FOOTPRINT_SQUARE:
        problems.append("expanded footprint exceeds 150 mm square")
    if WEDGE_Y1 - (WHEEL_Y - WHEEL_D / 2) > FOOTPRINT_SQUARE:
        problems.append('too long')
    if TOP_WHEEL_SLOT_X1 > SIDE_X - SHEET_T / 2:
        problems.append("wheel slot cuts through side plate")
    return problems
