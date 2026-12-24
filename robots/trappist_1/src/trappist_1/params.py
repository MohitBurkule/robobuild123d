"""Trappist 1 masters and relations (mm, deg). X robot right, Y forward, Z up, arena floor Z = 0, Y = 0 midway between the axles.

PHOTO numbers come from a camera fit of aws63 (pose/solved_cameras.json: behind the robot, 50 deg up, 0.5 mm rms); the
5.7 mm heads of the plate's M3 button screws give the scale. CAT numbers are read from robot/catalog.py. Everything else is a
clearance, a wall or a relation.
"""
import math

from robot.catalog import find
from robot.cad.chassis import Gearmotor, Pack, Servo
from robot.cad.parts_lib import catalog_size as size

# ------------------------------------------------------------------------------------------------ catalogue picks
MOTOR_ID, SERVO_ID, BATTERY_ID = "bbb_n10_1000rpm", "servo_cs07", "lipo_2s_180"
ESC_ID, SWITCH_ID = "malenki_nano", "switch_slide_12x4"
MOT = Gearmotor.of(MOTOR_ID)                          # lies flat
SERVO = Servo.of(SERVO_ID, (-90, 0, 90))              # on its side, output to the left, ear plate upright
BATTERY, ESC, SWITCH = Pack.of(BATTERY_ID, -90), Pack.of(ESC_ID, 90), Pack.of(SWITCH_ID)

# ------------------------------------------------------------------------------------------------ photo masters
AXLE_Y = 25.6                                         # front axle; the rear one mirrors it
WHEEL_D = 15.4
WALL_OUT = 52.6                                       # outer face of the red side walls
WHEEL_X = 42.6
WHEEL_W = 12.2
PLATE_HW = 48.4                                       # carbon plate, wings between the wheels (photo 50; the rounding inside the red walls needs the gap)
PLATE_IN = 34.6                                       # plate edge beside the wheels
WING_F, WING_R = 9.3, -16.9                           # wing ends, ahead of and behind the outer screws
CUT_HW, CUT_R, CUT_F = 20.7, -23.0, 14.6              # centre cut-out: half width, rear edge, start of the 45 deg flare
HORN_FRONT = 27.0                                     # front tips of the plate, between flare and front wheel
SCREW_IN = 30.8, 15.4                                 # plate screws, right side; the left ones mirror them
SCREW_F, SCREW_R = (44.2, 4.3), (44.2, -12.9)
PANEL_SCREW_X, PANEL_SCREW_Z = 4.6, 7.0               # the two countersunk screws in the rear panel
PANEL_HOLES = (18.0, 31.0)                            # small open holes in the rear panel
WEDGE_SCREW_X = 29.1
PIVOT_Y = 7.2
ARM_L_X, ARM_R_X = -16.7, 14.5                        # mid planes of the two strips (the real ones splay: 15.9 to 18.0 and 14.0 to 15.2)
ARM_LEAN = 15.0                                       # strips lean forward in the photo; 23 fits the solved camera as well (STRUGGLES.md)
ARM_LEN, BOLT_S = 84.0, 42.0                          # pivot to tip, pivot to cross-bar bolts
WEDGE_SLOPE = 41.0

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 3.0                                            # red side walls
FLOOR_T = 1.0
SKIN = 1.2                                            # ribs and bulkheads
FIT = 0.15                                            # gap between stacked faces
POCKET = 0.46                                         # clearance per side round bought parts
LIFT = 0.6                                            # parts stand on pads, clear of the floor's rounded corners
SNUG = 0.18                                           # play of a clamped motor
GAP = 0.5                                             # static parts that must not touch
RUN = 1.0                                             # running clearance
EPS = 0.5                                             # boolean overshoot
BLEND, BLEND_UP, BLEND_LOW = 1.1, 1.18, 0.6           # inside corners: along floors, upright, where there is no room
MESH_TOL = 0.1

# ------------------------------------------------------------------------------------------------ heights
AXLE_Z = WHEEL_D / 2
MOTOR_W, MOTOR_H = MOT.width, MOT.height
MOTOR_TOP = AXLE_Z + MOTOR_H / 2
DECK_Z = AXLE_Z - MOTOR_H / 2 - LIFT                  # inside floor
BELLY_Z = DECK_Z - FLOOR_T
PLATE_T = 1.5                                         # carbon sheet
PLATE_Z0 = MOTOR_TOP + SNUG                            # the plate holds the motors down
TOP_Z = PLATE_Z0 + PLATE_T
REST_Z = PLATE_Z0 - FIT / 3                             # everything in the tub that carries the plate ends here
WALL_IN = WALL_OUT - WALL

# ------------------------------------------------------------------------------------------------ drive
SHAFT = find(MOTOR_ID).shaft
BULK_X0, BULK_X1 = PLATE_IN - SKIN, PLATE_IN          # wall between gearbox and wheel, its open slot under the carbon
MOTOR_X = BULK_X0 - POCKET - MOT.face
MOTOR_BACK = MOTOR_X + find(MOTOR_ID).ports["terminals"][0]
SHAFT_SLOT = 4.6
SHAFT_R = MOT.shaft_r
SHAFT_TIP = MOTOR_X + SHAFT["at"][0] + SHAFT["len"]
FLAT_Z = MOT.flat                                     # D flat height over the shaft axis
BORE_FIT = -0.02
TYRE_T = 2.2
HUB_R = WHEEL_D / 2 - TYRE_T
STOP_W, STOP_UP = 3.0, 4.0                            # post behind each motor, this far up the can: below its terminals
RIB_Y = AXLE_Y - MOTOR_W / 2 - POCKET                 # inboard side of a motor pocket
END_Y = AXLE_Y + MOTOR_W / 2 + POCKET                 # outboard side of a motor pocket
WELL_Y = WHEEL_D / 2 + 1.7                            # half length of a wheel opening

# ------------------------------------------------------------------------------------------------ rear panel
REAR_Y = -(END_Y + SKIN)                              # outside of the tub's rear wall
PANEL_T = 2.0
PANEL_Y = REAR_Y - PANEL_T
PANEL_POST = 7.6, 9.4                                 # half width and depth of the post the panel screws bite in

# ------------------------------------------------------------------------------------------------ servo and arm
SERVO_H, SERVO_CASE, SERVO_W = SERVO.body.size         # along X, Y (without the ears) and Z
SERVO_X = 0.6
SERVO_Y = PIVOT_Y - (SERVO_CASE - SERVO_W) / 2
SERVO_Z = 10.0
SERVO_BOTTOM, SERVO_TOP = SERVO_Z - SERVO_W / 2, SERVO_Z + SERVO_W / 2
EAR_POST = 2.4
CASE_GAP = 0.6
STRIP_T, STRIP_W = 1.5, 6.6                           # painted aluminium strips
TIP_R = 2.4
HORN_X1 = SERVO_X - SERVO_H / 2 - 0.2                 # horn face next to the servo
HORN_X0 = ARM_L_X + STRIP_T / 2                       # horn face under the left strip
HORN_R, HORN_ARM_T = 4.0, 2.2
HORN_W = 5.6
HORN_BOLTS = (7.0, 16.0)                              # along the strip
HORN_LEN = 19.0
PIN_R = 1.5
PIN_X0 = SERVO_X + SERVO_H / 2 + 0.4
POST_X0 = ARM_R_X + STRIP_T / 2 + 0.6
POST_X1 = CUT_HW - FIT
POST_HY = 4.0
ARM_BACK, ARM_FWD = -55.0 - ARM_LEAN, 55.0 - ARM_LEAN  # travel from the photo pose; the end stops are angles from upright
BAR_W = 6.0
BAR_T = 1.0                                           # bent cross-bar
BAR_DROP = 6.4                                        # web below the bolts, toward the pivot
BAR_LEG = 3.6                                         # leg past the bolts
BAR_R = 1.0
BLOB = 3.0, 4.8, 4.6                                  # half sizes of the clear tips (x, across the strip, along it)
BLOB_R = 2.0
BLOB_S = ARM_LEN - BLOB[2] + 1.4                       # 1.4 mm of rubber over the strip's end
M2_CLEAR, M3_CLEAR, M25_CLEAR = 2.4, 3.4, 2.9
M3_TAP, M25_TAP = 2.5, 2.1
NUT_M3, NUT_M2 = size("nut_m3_alu")[2], size("nut_m2")[2]
BAR_SCREW_L, HORN_SCREW_L = 6.0, 6.0
KEY_R = 1.0                                           # hole in each strip that keys the clear tip

# ------------------------------------------------------------------------------------------------ black deck
DECK_HW = PLATE_IN + CASE_GAP                          # the deck also covers the shaft slots of the front motors
DECK_FIT, TONGUE_FIT = 0.4, 0.7                       # gap to the carbon round the deck, and where the rounded tongue root is
OPEN_X0, OPEN_X1 = -18.8, 16.6                        # opening round servo and strips
OPEN_Y0 = -16.0
_fwd = math.radians(ARM_LEAN + ARM_FWD)
OPEN_Y1 = PIVOT_Y + (TOP_Z - SERVO_Z) * math.tan(_fwd) + STRIP_W / 2 / math.cos(_fwd) + RUN      # just clear of the strips fully forward: hides the front motors
STRAP_X0, STRAP_X1 = SERVO_X - SERVO_H / 2 + 0.4, SERVO_X + SERVO_H / 2
STRAP_Y1 = 2.4
STRAP_T = 1.4
STRAP_Z = SERVO_TOP + FIT
TONGUE_HW, TONGUE_Y, TONGUE_T = 7.0, -28.0, 1.6       # tongue under the carbon plate

# ------------------------------------------------------------------------------------------------ front: bar, floor lip, wedge
FRONT_Y = END_Y + SKIN                                # tub bulkhead ahead of the front motors
BAR_Y0 = FRONT_Y + 2 * FIT
BAR_HW = BULK_X0 - GAP
WEDGE_T = 0.8                                         # stainless sheet
SLOPE_Y = 34.4                                        # where the wedge's underside meets the plate's top face (photo 31; the front motors need this)
S, C, TAN = (f(math.radians(WEDGE_SLOPE)) for f in (math.sin, math.cos, math.tan))
FLOOR_GAP = 0.3                                       # wedge edge over the floor
WEDGE_L = (TOP_Z - FLOOR_GAP) / S
WEDGE_TOP_HW, WEDGE_LOW_HW = 53.2, 51.0               # fold lines of the corner cheeks
CHEEK_FOLD, CHEEK_W = 62.0, 11.0
WEDGE_SCREW_S = 7.5                                   # down the slope from the top edge
WEDGE_SCREW_L = 8.0
BOSS_R = 3.6
LIP_TOP = DECK_Z + 2.0                                # round pads that sink the floor screws
PAD_HW, PAD_Y1 = 3.8, 41.0                              # half width and front end of these pads
FLOOR_SEAT = BELLY_Z + 1.55
CBORE_R = 2.7
CHEEK_SHAPE = (0.45, 0), (1, 0.45), (0.9, 0.62)      # corner flap, fractions of its width and the slope length
LIP_Y = 43.0                                          # floor lip under the bar
BAR_NOSE = 43.0
FLOOR_SCREW = 21.5, 35.6
FLOOR_SCREW_L = 8.0
BAR_SKIN = 1.6
RED_Y = AXLE_Y + WELL_Y                         # red cross pieces ahead of the front wheels
RED_Y1 = RED_Y + 1.8                                  # their front face, clear of the edge where the wedge's slope starts


def slope_z(y):
    """Height of the wedge's underside."""
    return TOP_Z - (y - SLOPE_Y) * TAN


# ------------------------------------------------------------------------------------------------ packing
BAT_W, BAT_L, BAT_H = BATTERY.size
ESC_W, ESC_L, ESC_H = ESC.size
SW_L, SW_W, SW_H = SWITCH.size
BAY_Y0 = WELL_Y - AXLE_Y                              # front face of the rear motors' ribs
BAT_X = -(CUT_HW + GAP + BAT_W / 2)                   # just under the carbon
STEP_R, STEP_F = BAY_Y0 - SKIN, -BAY_Y0               # where the tub widens between the wheels
SILL_Z = DECK_Z + 2 * SKIN                            # wall between a rear wheel and the bays, no higher: the wheel turns over it
LEDGE_X = BULK_X1 + 2 * BLEND_UP + FIT                # ledge behind the ESC: the battery lead passes it, and both feet can be rounded
BAT_Y = BAY_Y0 + GAP / 2 + BAT_L / 2
RAIL_SHARE = 0.4                                      # share of a pack's inboard side that has a rail
PAD_X0, PAD_X1 = -41.8, -(PLATE_IN + GAP)             # soft corner pad over the pack's front corner, in the carbon's wheel notch
PAD_T = 1.4
BAT_Z = DECK_Z + LIFT + BAT_H / 2
ESC_X = BAT_W + CUT_HW + GAP - ESC_W / 2              # outer face level with the pack's
ESC_Y = WING_F - FIT - ESC_L / 2                      # front end level with the carbon's, room for the leads behind
ESC_Z = DECK_Z + LIFT + ESC_H / 2
SW_X, SW_Y = 0.0, AXLE_Y
SW_Z = DECK_Z + LIFT + SW_H / 2
SLOT_L, SLOT_W = 11.4, 3.0                            # finger slot under the switch
SLOT_DX, SLOT_DY = 1.5, 0.6
POST_R = 3.2                                          # columns for the plate screws
PLATE_SCREW_L, PANEL_SCREW_L = 10.0, 10.0

RED, BLACK, CARBON, STEEL, CLEAR, WHITE, TYRE = "#d8201c", "#141416", "#26282b", "#b9b7ae", "#e9e2d8", "#e8e8e8", "#1b1c1e"
