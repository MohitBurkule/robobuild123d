"""Duck(ling) dimensions. MASTERS come from the photos, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0. Millimetres, degrees.
Photo masters come from a camera solve over the three AWS photos (reference/cameras.json), scaled to body width 100.
"""
import math

from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, Pack, Servo

# ================================================================================================= MASTERS
BODY_W = 100.0          # PHOTO scale: outside of the side walls
OVERALL_L = 134.0       # PHOTO: metal lip tip to the rearmost point of the rounded side walls (fit: 134 +- 8)
WEDGE_L = 34.0          # PHOTO: lip tip to the top edge of the coral wedge plate
NOSE_H = 9.6            # PHOTO: height of the ramp where wedge plate and deck meet
DECK_DEG = 13.5         # PHOTO: slope of the deck
RAIL_H = 4.4            # PHOTO: side walls stand proud of the deck as rails
REAR_R = 17.5           # PHOTO: radius of the rounded rear of the side walls
PANEL_W = 53.0          # PHOTO: flipper panel width (0.53 of the body)
PANEL_T = 3.0           # PHOTO: panel thickness, lying proud on the deck
PANEL_U0 = 14.0         # PHOTO: panel front edge, along the slope from the wedge plate
LIP_SIDE = 3.0          # PHOTO: metal strip sticks out past the body on both sides
HOOK_W = 11.0           # PHOTO: C hook width
HOOK_R = 8.5            # PHOTO: C hook mid radius
HOOK_T = 2.4            # PHOTO: C hook strip thickness
WHEEL_D = 30.0          # PHOTO: tyre top just under the rail top
WHEEL_W = 8.0           # PHOTO: tyre width seen in the rear gap

MOTOR_ID = "bbb_n10_1000rpm"             # a swap by catalogue id: the tub and the spec follow (robot/cad/chassis)
BATTERY_ID = "lipo_2s_180"
ESC_ID = "bbb_malenki_nano"
SERVO_ID = "servo_cs07"
SWITCH_ID = "switch_slide_12x4"

BELLY_Z = 2.25          # ground clearance under the tub floor
FLOOR_T = 1.4
WALL = 2.0              # side walls
RIB = 1.6               # inner walls, cradles
DECK_T = 1.6
WEDGE_T = 2.2
LIP_T = 0.8             # aluminium sheet
GAP = 0.3               # printed slip gap per side
POCKET_GAP = 0.35       # gearbox to the rounded corner of its pocket
RUN = 1.0               # running clearance
FLIP_MAX_DEG = 50.0     # flipper travel

# =============================================================================================== RELATIONS
HALF_W = BODY_W / 2
LIP_Y = OVERALL_L / 2
NOSE_Y = LIP_Y - WEDGE_L
REAR_Y = LIP_Y - OVERALL_L
A = math.radians(DECK_DEG)
FLOOR_Z = BELLY_Z + FLOOR_T


def slope(u, v=0.0):
    """World (y, z) of a deck-frame point: u back along the deck from the nose, v out of the deck's top face."""
    return (NOSE_Y - u * math.cos(A) + v * math.sin(A), NOSE_H + u * math.sin(A) + v * math.cos(A))


def deck_z(y, v=0.0):
    """Height of the deck plane shifted by v along its normal, at world y."""
    return NOSE_H + (NOSE_Y - y) * math.tan(A) + v / math.cos(A)


def u_at(y):
    """Deck-frame u of the deck-top point at world y."""
    return (NOSE_Y - y) / math.cos(A)


NORMAL = (0.0, math.sin(A), math.cos(A))
INTO_DECK = (0.0, -math.sin(A), -math.cos(A))

# --- bought parts
MOT, PACK, BOARD, LIFT_SERVO = Gearmotor.of(MOTOR_ID), Pack.of(BATTERY_ID), Pack.of(ESC_ID, 90), Servo.of(SERVO_ID)
SHAFT_D = 2 * MOT.shaft_r
MOTOR_W, MOTOR_H, MOTOR_BACK = MOT.width, MOT.height, -MOT.tail      # the can's back face behind the origin
MOTOR_TAIL = 0.25 - MOT.back                          # solder tabs behind the origin, with their solder
SERVO_L, SERVO_W, SERVO_H = LIFT_SERVO.body.size
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2                 # output axis one half width in from the body end
EAR_PITCH = 13.75                                     # CAT: ear hole from the body centre
EAR_X0, EAR_X1 = LIFT_SERVO.ears[0].lo[2], LIFT_SERVO.ears[0].hi[2]      # ear slab along the output axis
EAR_L = LIFT_SERVO.ears[1].hi[0] - LIFT_SERVO.ears[0].lo[0]
BAT_L, BAT_W, BAT_H = PACK.size
ESC_W, ESC_L, ESC_H = BOARD.size
SW_L, SW_W, SW_LIFT = 11.8, 3.8, 0.8                  # lifted so the slider ends flush with the belly

M2 = 2.0
CLEAR_D = 2.4
CSK_D, CSK_H = fc.head(M2, "csk")
CSK_SEAT_D = 4.4                                      # STD: ISO 10642 theoretical M2 head
BTN_D, BTN_H = fc.head(M2, "button")
INSERT_D, INSERT_L = 3.2, 3.0                         # CAT heatset_m2
BORE_D = INSERT_D - 0.2
BOSS_D = 2 * INSERT_D
TAP_D = 1.7

# --- flipper: servo output is the hinge. Everything about the hinge is in the deck frame
HINGE_U = PANEL_U0 + 60.0                             # PHOTO: seam between moving panel and fixed rear plate
HINGE_DROP = 1.0                                      # lets a full-thickness panel end sweep past the servo corner
HINGE_V = -(SERVO_W / 2 + HINGE_DROP)
HINGE_Y, HINGE_Z = slope(HINGE_U, HINGE_V)
PANEL_V0 = GAP                                        # panel lies on the deck
PANEL_V1 = PANEL_V0 + PANEL_T
SWEEP_R = math.hypot(PANEL_V1 - HINGE_V, 3.0)         # rear end of the panel is an arc about the hinge
SERVO_CLEAR_R = math.hypot(SERVO_W / 2, SERVO_W / 2) + 0.4
SERVO_X = 0.0
ARM_X0 = SERVO_H / 2 + 0.25                           # inner face of the arms
ARM_T = 3.0
ARM_BLOCK_W = BOSS_D
ARM_HUB_R = 3.4
ARM_BLOCK_U = (HINGE_U - 19.0, HINGE_U - 4.2)
ARM_BLOCK_T = 4.8
ARM_SCREW_U = (HINGE_U - 15.5, HINGE_U - 7.5)
ARM_SCREW_X = ARM_X0 + ARM_BLOCK_W / 2
IDLER_D = 3.0
IDLER_POST_X0 = ARM_X0 + ARM_T + 0.5
IDLER_POST_T = 5.0
IDLER_HORN = 2.8                                      # slot walls above the axis; inside the panel's cleared radius
IDLER_NECK = 2.8                                      # the 3 mm pin clicks past this into its 3.2 mm seat

# --- opening in the deck for servo, arms and their sweep
OPEN_X = ARM_X0 + ARM_BLOCK_W + RUN
OPEN_U = (HINGE_U - SERVO_OUT - EAR_L / 2 - 0.7, HINGE_U + 7.0)
PANEL_TAIL = 3.0                                      # panel runs this far behind the hinge
SWEEP_SLOT_U = (HINGE_U - 5.0, HINGE_U + 11.4)             # full panel width: its tail dips below the deck when it lifts

# --- wheels and motors
AXLE_Z = WHEEL_D / 2
WHEEL_Y = REAR_Y + WHEEL_D / 2 + 1.5
WHEEL_X = HALF_W - WALL - RUN - WHEEL_W / 2
WELL_X = WHEEL_X - WHEEL_W / 2 - RUN                  # wheel-well inner wall, outer face
MOTOR_FACE_X = WELL_X - RIB - POCKET_GAP
MOTOR_X = MOTOR_FACE_X - MOT.face
WELL_Y1 = WHEEL_Y + WHEEL_D / 2 + RUN
BODY_REAR_Y = WHEEL_Y - MOTOR_W / 2 - POCKET_GAP - RIB       # outside of the tub's rear wall between the wheel wells
RAIL_Z = 32.5                                         # PHOTO: flat top of the rail over the wheels
DECK_U1 = u_at(BODY_REAR_Y)

# --- fixed rear plate (same colour as the panel in the photos)
COVER_GAP = 0.5
COVER_U0 = 6.3                                        # front edge behind the hinge: blunt, not a knife over the sweep
COVER_SCREW_X = MOTOR_X - MOTOR_TAIL - BOSS_D / 2 - RUN       # inboard of the motors, which drop in from above
COVER_SCREW_U = DECK_U1 - BOSS_D / 2 - 1.0

# --- hooks
HOOK_X = PANEL_W / 2 + 0.4 + HOOK_W / 2
HOOK_U = u_at(-35.0)                                  # PHOTO: centre of the C
HOOK_V = HOOK_R + HOOK_T / 2
HOOK_BASE_U0 = HOOK_U - 21.0
HOOK_SCREWS = ((-2.2, HOOK_U - 18.0), (-2.2, HOOK_U - 11.0), (2.3, HOOK_U - 14.5))   # (dx towards the panel, u)
HOOK_BASE_T = 2.4

# --- wedge plate, lip and nose screws
N_NOSE = 8                                            # PHOTO: row of 8 screws
NOSE_PITCH = 12.0                                     # PHOTO: evenly spread over the width
NOSE_SCREW_D = 3.4                                    # screw row ahead of the plate top edge
LIP_GROUND = 0.3                                      # lip edge just off the floor
WEDGE_DEG = math.degrees(math.atan2(NOSE_H - WEDGE_T - LIP_T - LIP_GROUND, WEDGE_L))
W = math.radians(WEDGE_DEG)
LIP_BAND = 9.0
NOSE_LAND = 8.6                                       # tub ledge under the wedge plate

# --- electronics
BAT_Y = -5.9
ESC_X, ESC_Y = -(OPEN_X + 12.5), -11.0
SW_X, SW_Y = 32.0, -4.0

# --- deck front corner screws
CORNER_X = HALF_W - WALL - BOSS_D / 2
CORNER_U = 6.5
DECK_HALF = HALF_W - WALL - GAP
MID_U = u_at(WELL_Y1 + BOSS_D / 2 + RIB)


def wedge(d, v=0.0):
    """World (y, z) of a wedge-frame point: d forward along the plate from the nose, v out of its top face."""
    return (NOSE_Y + d * math.cos(W) + v * math.sin(W), NOSE_H - d * math.sin(W) + v * math.cos(W))


WEDGE_IN = (0.0, -math.sin(W), -math.cos(W))
WEDGE_RUN = WEDGE_L / math.cos(W)


def hinge(d, h):
    """World (y, z) of a servo-frame point: d forward of the hinge along the slope, h along the deck normal."""
    return slope(HINGE_U - d, HINGE_V + h)


# ---------------------------------------------------------------------------------------------- printed details
FUSE = 0.5              # overlap that joins two features of one part
TALL = 50.0             # above everything; trimmed by the deck
FIL = 1.1               # corner radius in load paths
ARC_MID = math.radians(45)
RAIL_U0 = 20.0          # ramp point of the side-wall outline
SCREW_ROOM = 1.6        # bore below an insert
SCREW_TIP = 0.4         # ... in the thin flipper arms
BRACKET_H = 6.5         # rear plate screw bracket
CRADLE_GAP = 0.15
CRADLE_SADDLE = (3.0, 5.0)      # saddle distance from the motor's back stop, from the well wall
CRADLE_WALL = 1.0               # the wall in front of the motor ends this far below the shaft
STOP_T = 2 * RIB                # end stop between the solder tabs: narrow, so it is thick
SHAFT_CLEAR = 0.85              # passes the 4 mm boss on the gearbox face
POST_T, POST_T_REAR, POST_W = 5.4, 4.2, 7.0       # servo ear posts
POST_BORE = POST_W + 1         # right through the post
POST_DROP = (0.6, 3.2)          # front post, rear post: the panel tail sweeps over the rear one
FENCE_T, FENCE_GAP = 1.2, 0.2
FENCE_BAT, FENCE_ESC, FENCE_SW = 4.0, 2.5, 3.0
SW_SLOT = (8.0, 2.8)            # slider slot in the belly
SW_RELIEF = (2.4, 0.4)          # thumbnail relief at the switch end: length, margin round the body
HOOK_BOSS_L = 2.6
HOLD_CLEAR = 0.1                # deck ribs over motors and battery
HOLD_MOTOR_Y = (4.0, 1.0)       # behind, ahead of the axle
HOLD_MOTOR_W = 3.5
HOLD_BAT_X = 8.0
HOLD_SINK = 0.8                 # ribs reach into the deck plate
SLOT_SIDE = 0.7
WEDGE_BACK, WEDGE_EDGE = 3.5, 1.0       # plate stops this far short of the lip edge, with this edge thickness
WEDGE_TAPER = 5.0
SKIRT_Z = 1.2                   # side skirts of the wedge plate over the floor
SKIRT_BACK = 1.5
BUTT = 0.15                     # wedge plate to tub nose
CSK_OVER = 0.4
LIP_IN = 0.6                    # lip body inside the skirts
LIP_TIP = 0.8                   # lip band overlap
LIP_WEBS, LIP_WEB_W = 4, 5.0
LIP_WINDOW_R, LIP_TIP_R = 1.5, 2.0
TEETH, TOOTH_GAP, TOOTH_D = 24, 1.4, 1.6
WHEEL_HOLES, WHEEL_HOLE_PCR, WHEEL_HOLE_R = 6, 8.4, 3.1
SHAFT_FIT, SHAFT_FLAT = 0.05, 0.5
HOOK_TIP = math.radians(130)    # PHOTO: the C is open to the front
HOOK_HEEL = 4.5                 # foot runs this far behind the C
ARM_WEB = ((-1.5, 3.0), (1.0, -3.2))    # web roots on the hub, servo frame
FACE_U, FACE_R, RIM_T = PANEL_U0 + 20.2, 18.5, 1.4      # PHOTO: round drawing on the panel
INK, KEY = 1.0, 0.25            # inlay depth, extra key into the panel
EYE_Y, EYE_TIE = 7.6, (5.6, 1.4)
POST_X = EAR_X0 - 0.05          # mounting face of the servo ears
POST_D = (SERVO_OUT + SERVO_L / 2 + GAP, SERVO_OUT - SERVO_L / 2 - GAP)     # post faces along the servo
DECK_BEVEL = 0.7                # clears the rounded corner between rail and boss
POCKET_FIL = 1.05

# --------------------------------------------------------------------------- fork-bar loadout (photo AWS71)
FORK_L = 32.0           # PHOTO: camera solve, bar rear edge to tine tips
FORK_BAR = 11.0         # PHOTO: depth of the bar
FORK_ROOT_W, FORK_TIP_W = 9.0, 7.0      # PHOTO: tine width
FORK_TIP_T = 1.4
FORK_FIL = 3.0
FORK_BEVEL = FIL + 0.3  # clears the rounded corner between ledge and nose
FORK_HOLES, FORK_SPAN = 9, 86.0         # PHOTO: nine evenly spread holes, screws in first, middle and last
