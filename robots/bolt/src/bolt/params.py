"""Bolt master dimensions (mm, degrees) and the relations between them.

Frame: +X = robot right, +Y = forward (scoop end), +Z = up, floor Z = 0, Y = 0 = rear face of the central body.
Source: a two-camera solve on the AWS 60 and AWS 63 photos (22 named points, residual about 5 px in 1000), scaled so
the body is 98 mm wide. The tyre then fits a 26 mm circle: the ribbed 25 mm DuraHubs wheel. Hidden parts are our design.
Swap a bought part by its catalogue id: the tub, the panels and the spec follow (robot/cad/chassis).
"""
import math

from robot.cad.chassis import Gearmotor, MotorSeat, Pack, Servo

# --- bought parts, by catalogue id --------------------------------------------------------------
WHEEL_ID = "durahubs_25"
MOTOR_ID = "pololu_hpcb6v_30to1"
SERVO_ID = "servo_cs07"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "bbb_malenki_nano"
SWITCH_ID = "switch_slide_12x4"

# --- process fits -------------------------------------------------------------------------------
WALL = 1.6          # printed wall
FLOOR_T = 1.5       # printed floor
FIT = 0.2           # printed pocket clearance per side
RUN = 1.0           # running clearance of moving parts
EPS = 0.5           # cutters pass the face they open
INSERT_BORE = 3.1   # M2 heat-set (3.2 OD) bore
INSERT_L = 3.0
INSERT_LEAD = 0.6   # depth of the lead-in cone, half as wide per side
ROOT_R = 1.0        # fillet at loaded inside corners
BOSS_D = 6.4        # 2 x insert OD
M2_CLEAR = 2.4

# --- body envelope (photos) ---------------------------------------------------------------------
BODY_W = 98.0
HALF_W = BODY_W / 2
DECK_Z = 22.0       # top of the cyan panels
BASE_Z = 1.5        # underside of the tub
PANEL_T = 1.5
POD_Y0 = -7.0       # rear face of the corner pods
POD_Y1 = 2.0
TIP_Y = 102.0       # prong tips
TIP_X = 40.6        # prong tip, outer face
TIP_W = 3.0
TIP_Z = 3.5
TAPER_Y = 48.0      # side walls start to toe in
SLOPE_Y = 54.0      # side walls start to drop
FRONT_Y = 67.0      # front bulkhead, just ahead of the panels
TOE_Y = 79.0        # front edge of the low floor between the prongs
FLOOR_Z = BASE_Z + FLOOR_T
LEDGE_Z = DECK_Z - PANEL_T

# --- drive --------------------------------------------------------------------------------------
WHEEL_D, WHEEL_W, WHEEL_BOSS = 25.0, 6.0, 2.0
AXLE_Y, AXLE_Z = 15.6, WHEEL_D / 2
WHEEL_X = 44.2
WELL_Y1 = 31.2                                 # front wall of the wheel well
MOTOR = Gearmotor.of(MOTOR_ID)
CAN_L = 15.0
STOP_T = 1.3                                   # inboard end stop, between the motor terminals
LIP_T = 1.2
LIP_X1 = WHEEL_X - WHEEL_W / 2 - WHEEL_BOSS - RUN   # outboard stop in front of the gearbox face
MOTOR_X = MotorSeat.x_at_wall(MOTOR, LIP_X1, LIP_T, FIT / 2)
MOTOR_BED_X = MOTOR_X + MOTOR.tail + CAN_L / 2    # the bed carries the gearbox and the front half of the can
SILL_Z = AXLE_Z - 2.5                          # the wheel well is open above this
SHAFT_CLEAR_D = 5.0
TAB_INSET = 0.1
MOTOR_TAB = (round(MOTOR.back + TAB_INSET, 2), -3.0, 0.0)      # solder tab in the motor's own frame

# --- lifter frame (arms, rear plate, scoop) -----------------------------------------------------
ARM_X, ARM_W = 29.0, 7.5
ARM_TOP_Z = 30.0
ARM_BOT_Z = DECK_Z + 0.6
ARM_Y0 = -1.0                                  # rear end of the arms = front face of the rear plate
LUG_Y1 = 6.4
PIVOT_Y, PIVOT_Z = 2.7, 10.0
PIVOT_D = 3.0
LUG_R = 3.7
LUG_WALL_Y = LUG_Y1 + 0.8                      # wall between the lug well and the motor
SCOOP_T = 1.5
SCOOP_EDGE_Y, SCOOP_EDGE_Z = 109.0, 0.3
SCOOP_DEG = 31.0
SCOOP_L = 54.0
SCOOP_HALF_W = 37.5
SCOOP_REAR_HALF_W = 30.0
SCOOP_CORNER_L = 8.0
ARM_NOSE_Y = 81.0
ARM_NOSE_T = 7.5                               # arm depth under the scoop, square to it
SCOOP_SCREW_S = (39.0, 48.0)                   # along the scoop from its front edge
PLATE_T = 4.0
PLATE_SCREW_Z = (24.2, 17.8)
PLATE_HALF_W = ARM_X + ARM_W / 2
PLATE_Z0, PLATE_Z1 = 12.4, 28.6                # end tabs
PLATE_BAR_Z1 = 20.0                            # low bar between the tabs
LIFT_DEG = 25.0

# --- link and servo (four-bar: frame - link - horn) ----------------------------------------------
SERVO = Servo.of(SERVO_ID, (90, 0, 90))        # on its side, output inboard
SERVO_D, SERVO_L, SERVO_H = SERVO.body.size    # along X, Y, Z as mounted
SERVO_SHAFT_IN = 5.9                           # SG90 datasheet: output axis from the case end
SERVO_FACE_X = -8.2                            # output face
SERVO_Y = 43.2
SERVO_Z = FLOOR_Z + FIT + SERVO_H / 2
SERVO_X = SERVO_FACE_X - SERVO_D / 2
HORN_Y = SERVO_Y - SERVO_L / 2 + SERVO_SHAFT_IN
HORN_Z = SERVO_Z
HORN_R, HORN_T = 17.0, 2.0
HORN_X = SERVO_FACE_X + 1.6                    # centre of the horn blade
LINK_W, LINK_H = 4.0, 5.5
LINK_X = HORN_X + HORN_T / 2 + 0.6 + LINK_W / 2
KNUCKLE_D = 9.0
KNUCKLE_Y, KNUCKLE_Z = ARM_Y0 - KNUCKLE_D / 2, 28.4     # flush with the plate front: that face prints on the bed
KNUCKLE_T = 4.0
KNUCKLE_GAP = 0.4
LINK_BEND_Y = 47.0
PIN_D = 3.0
HORN_PIN_D = 2.0

# --- slot in the panels that the arm noses dip through -------------------------------------------
SLOT_X0, SLOT_X1 = ARM_X - ARM_W / 2 - RUN, ARM_X + ARM_W / 2 + RUN
SLOT_Y0 = 57.0

# --- electronics ---------------------------------------------------------------------------------
BATTERY, ESC = Pack.of(BATTERY_ID, 90), Pack.of(ESC_ID, 90)
BAT_W, BAT_L, BAT_H = BATTERY.size               # along X, Y, Z as they lie
ESC_W, ESC_L, ESC_H = ESC.size
ESC_X = 1.5
ESC_Y = WALL + FIT + ESC_L / 2
ESC_Z = FLOOR_Z + FIT / 2 + ESC_H / 2
BAT_X0 = ESC_X + ESC_W / 2 + WALL + 2 * FIT      # fence right beside the ESC
BAT_Y0 = SLOT_Y0 - RUN - 2 * FIT - BAT_L         # behind the arm shelf, so the pack lifts straight out
BAT_X, BAT_Y, BAT_Z = BAT_X0 + BAT_W / 2, BAT_Y0 + BAT_L / 2, FLOOR_Z + FIT / 2 + BAT_H / 2
SWITCH_L, SWITCH_W, SWITCH_H = 11.8, 3.8, 4.0
SWITCH_X, SWITCH_Y = 6.0, 57.0
SWITCH_Z = DECK_Z - 4.0

# --- panels (photo outline, right side; the left one mirrors it) ----------------------------------
PANEL_REAR_X = (6.0, 21.5)                     # rear edge
PANEL_REAR_CH = 3.5
CHANNEL_X0, CHANNEL_X1 = 5.6, 11.6             # half width of the open channel, rear and front
CHANNEL_Y0, CHANNEL_Y1 = 31.0, 38.0            # where it widens
PANEL_OUT_X0, PANEL_OUT_X1 = 46.5, 40.5        # outer edge at the wheel well and at the front
PANEL_GAP = ROOT_R + FIT / 2                   # seam along the outer edge, seen in the photos: clears the corner fillet
PANEL_FRONT_IN_Y, PANEL_FRONT_OUT_Y = 65.5, 66.5
POST_GAP = 0.6                                 # a boss further than this from a wall stands free
PANEL_SCREWS = ((15.7, 5.6), (37.8, WELL_Y1 + BOSS_D / 2))

# --- wheel guards --------------------------------------------------------------------------------
GUARD_T = 1.5
GUARD_Z0, GUARD_Z1 = 2.5, DECK_Z - 1.0
GUARD_Y1_TOP, GUARD_Y1_BOT = 42.0, 48.0
GUARD_SCREW_Y = (-2.6, WELL_Y1 + BOSS_D / 2 + 0.4)
GUARD_SCREW_Z = (16.6, 7.4)


# --- relations -----------------------------------------------------------------------------------
def scoop_point(s, n=0.0):
    """(y, z) at distance s up the scoop from its front edge, n mm above its underside."""
    a = math.radians(SCOOP_DEG)
    return (SCOOP_EDGE_Y - s * math.cos(a) + n * math.sin(a), SCOOP_EDGE_Z + s * math.sin(a) + n * math.cos(a))


def scoop_under_z(y):
    return SCOOP_EDGE_Z + (SCOOP_EDGE_Y - y) * math.tan(math.radians(SCOOP_DEG))


def side_x(y):
    """Outer face of the body side at y: straight, then toed in to the prong tip."""
    return HALF_W if y <= TAPER_Y else HALF_W - (HALF_W - TIP_X) * (y - TAPER_Y) / (TIP_Y - TAPER_Y)


def side_z(y):
    """Top of the side wall at y: deck height, then falling to the prong tip."""
    return DECK_Z if y <= SLOPE_Y else DECK_Z - (DECK_Z - TIP_Z) * (y - SLOPE_Y) / (TIP_Y - SLOPE_Y)


def panel_out_x(y):
    return PANEL_OUT_X0 + (PANEL_OUT_X1 - PANEL_OUT_X0) * (y - WELL_Y1) / (PANEL_FRONT_OUT_Y - WELL_Y1)


def turn(p, deg, about):
    """(y, z) point turned about an X axis (positive lifts the front)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    y, z = p[0] - about[0], p[1] - about[1]
    return about[0] + y * c - z * s, about[1] + y * s + z * c


HORN_TIP = (HORN_Y + HORN_R, HORN_Z)           # horn lies forward at rest: the link pushes near top dead centre
KNUCKLE = (KNUCKLE_Y, KNUCKLE_Z)
PIVOT = (PIVOT_Y, PIVOT_Z)
LINK_L = math.dist(HORN_TIP, KNUCKLE)


def four_bar(lift):
    """(horn angle, link angle) in degrees from rest for a lift angle: the servo turns the horn, the link follows."""
    ky, kz = turn(KNUCKLE, lift, PIVOT)
    d = math.dist((ky, kz), (HORN_Y, HORN_Z))
    inner = math.acos((HORN_R ** 2 + d ** 2 - LINK_L ** 2) / (2 * HORN_R * d))
    horn = math.atan2(kz - HORN_Z, ky - HORN_Y) - inner
    ty, tz = HORN_Y + HORN_R * math.cos(horn), HORN_Z + HORN_R * math.sin(horn)
    rest = math.atan2(HORN_TIP[1] - KNUCKLE_Z, HORN_TIP[0] - KNUCKLE_Y)
    return math.degrees(horn), math.degrees(math.atan2(tz - kz, ty - ky) - rest)


HORN_MAX_DEG, LINK_MAX_DEG = four_bar(LIFT_DEG)
