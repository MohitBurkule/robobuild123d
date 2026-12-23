"""Tip: named dimensions and the relations between them (mm). Frame: +x robot right, +y forward, z = 0 floor.

The outline comes from one joint fit of three cameras and the mirrored shape to 51 marks on the AWS73, AWS74 and AWS76
photos (mean miss about 1 mm). A photo has no scale: the shell is taken 80 mm wide, which makes the side screw's head 3.3 to
3.8 mm, an M2. The rest is a clearance, a wall or a bought part's size.
"""
import math

# --- printing and fits
WALL = 1.6            # cheeks
RIB = 1.2             # inner walls, deck, posts
FLOOR_T = 1.2
SNUG = 0.2            # printed pocket clearance per side
RUN = 1.0             # round anything that turns
BLEND = 1.0

# --- outline, from the photos
HALF_W = 40.0
PRONG_IN = 28.9       # inner edge of the prongs
TIP_Y = 47.8
TIP_CUT = 3.0         # chamfered outer corner of a prong
TIP_Z = 1.2           # tip thickness
BAR_Y = 24.9          # front face of the crossbar
BAR_Z = 4.3           # its top front edge
SLOPE = 0.332         # deck and cheek top rise per mm to the rear
LIP = 0.9             # the cheeks stand this much above the deck
LIP_Y = 20.0          # and start here
HOUSE_Y = -43.0       # rounded wheel housings
HOUSE_R = 12.2
DECK_BACK = -25.6
OPEN_X = 22.3         # half width of the opening round the plate
OPEN_Y = 14.4
SLOT_W, SLOT_H = 4.6, 11.0
CLEAR_Z = 1.0         # flat bottom above the floor

# --- the tipping plate
HINGE_Y, HINGE_Z = 10.9, 6.6                        # the screw seen in each cheek
PLATE_W2 = OPEN_X - 0.6
PLATE_L = 59.2
PLATE_T = 3.0         # edge thickness
SKIN = 1.6            # behind the rim
RIM = 2.4
BARREL_R = 2.4
BARREL_L = 10.0
ANGLE = 37.3          # as photographed in AWS74 and AWS76
ANGLE_REST = 23.2     # as photographed in AWS73
HINGE_BOSS_R = 2.2

# --- hooks beside the plate
HOOK_X0, HOOK_X1 = 24.2, 33.0
HOOK_T = 2.0
HOOK_TIP_Y, HOOK_TIP_Z = -11.6, 34.2
HOOK_ROOT_Y = -25.5

# --- bought parts
MOTOR_H, MOTOR_W = 10.0, 12.0                       # N10 gearbox lying flat
MOTOR_FACE_X = MOTOR_REAR_X = 10.55
MOTOR_TIP_X = 19.55
SHAFT_R, SHAFT_FLAT = 1.5, 1.0
SHAFT_HOLE_R = 2.2
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
RX_L, RX_W, RX_H = 32.0, 19.0, 2.5
SERVO_L, SERVO_T, SERVO_H = 23.0, 12.0, 22.7        # SG90 frame, lying on its side, output to the front
EAR_L, EAR_T, EAR_AT = 32.0, 2.5, 6.9
SERVO_SHAFT = 5.5                                   # output axis off the middle of the case
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0

# --- heights
FLOOR_TOP = CLEAR_Z + FLOOR_T
WHEEL_R = 14.0
AXLE_Z = WHEEL_R
COVER_Z = AXLE_Z + MOTOR_H / 2 + SNUG / 2           # underside of the cover over the gearmotors
COVER_TOP = COVER_Z + RIB


def lip_z(y):
    """Top of the cheeks."""
    return BAR_Z + SLOPE * (BAR_Y - y)


def deck_z(y):
    return lip_z(y) - LIP


# --- drive: wheels between cheek and inner wall
WELL_X = 26.0                                       # outside of the inner walls
WELL_Y = HOUSE_Y + WHEEL_R + RUN                    # front of the wheel wells
WHEEL_X0, WHEEL_X1 = 28.0, HALF_W - WALL - RUN
TYRE_T = 3.0
HUB_X0 = WELL_X + RUN / 2
MOTOR_X = WELL_X - RIB - SNUG - MOTOR_FACE_X
REAR_Y = -54.6

# --- under the deck
SERVO_X, SERVO_FRONT = -8.0, -10.7
SERVO_Y = SERVO_FRONT - SERVO_H / 2
SERVO_Z = FLOOR_TOP + SERVO_T / 2 + SNUG / 2
SERVO_TOP = SERVO_Z + SERVO_T / 2
EAR_Y = SERVO_Y + EAR_AT
HORN_X = SERVO_X + SERVO_SHAFT
HORN_L, HORN_R, HORN_TIP_R, HORN_T = 13.0, 3.4, 1.8, 3.0
BAT_X = HALF_W - WALL - SNUG - BAT_L / 2
BAT_Y = -7.0 - BAT_W / 2
BAT_Z = FLOOR_TOP + SNUG / 2 + BAT_H / 2
RX_Y = REAR_Y + RIB + SNUG + RX_W / 2
RX_Z = FLOOR_TOP + SNUG / 2 + RX_H / 2
SW_X, SW_Y = -15.0, -1.6

# --- screws
BOSS_R = 2.4
FRONT_SCREW = (30.0, 3.0)
MID_SCREW = (WELL_X - RIB - BOSS_R + 0.4, WELL_Y - RIB - BOSS_R)
REAR_SCREW = (MID_SCREW[0], REAR_Y + RIB + BOSS_R - 0.4)
STRAP_T = 2.0


def arm_angle(plate_deg):
    """Servo horn angle (deg above level) at which its round tip touches the plate skin from below."""
    a = math.radians(plate_deg)
    back = HINGE_Y - (SERVO_FRONT + HORN_T / 2)
    skin = HINGE_Z + back * math.tan(a) + (BARREL_R - SKIN) / math.cos(a)
    return math.degrees(math.asin((skin - HORN_TIP_R - SNUG - SERVO_Z) / HORN_L))


COL_SHELL, COL_PLATE, COL_TYRE = "#2f35a8", "#17181a", "#e8b48c"
