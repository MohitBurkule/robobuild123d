"""Tip: named dimensions and the relations between them (mm). Frame: +x robot right, +y forward, z = 0 floor.

The outline comes from one joint fit of three cameras and the mirrored shape to 51 marks on the AWS73, AWS74 and AWS76
photos (mean miss about 1 mm). A photo has no scale: the shell is taken 80 mm wide, which makes the side screw's head 3.3 to
3.8 mm, an M2. The rest is a clearance, a wall or a bought part's size.
"""
import math

# --- printing and fits
WALL = 1.2            # cheeks
RIB = 1.0             # inner walls, deck, posts
FLOOR_T = 1.0
SNUG = 0.36           # pocket clearance per side: a square case still fits a bay with PLAN_R corners
MOTOR_GAP = 0.48      # wider: the gearmotor's top corners sit in a corner rounded three ways
EASY = 0.1            # what the cover leaves above a part it holds down
RUN = 1.0             # round anything that turns
BLEND = 1.1
PLAN_R = 1.2          # bay corners in plan, a touch larger so that roof and wall blends can meet

# --- outline, from the photos
HALF_W = 40.0
PRONG_IN = 28.9       # inner edge of the prongs
TIP_Y = 47.8
TIP_CUT = 3.0         # chamfered outer corner of a prong
TIP_Z = 1.2           # top of the tip
TIP_GAP = 0.2         # its underside above the floor
BAR_Y = 24.9          # front face of the crossbar
BAR_Z = 4.3           # its top front edge
SLOPE = 0.332         # deck and cheek top rise per mm to the rear
LIP = 0.9             # the cheeks stand this much above the deck
LIP_Y = 20.0          # and start here
HOUSE_Y = -43.0       # rounded wheel housings
HOUSE_R = 11.7
HOUSE_Z = 13.8
DECK_BACK = -25.6
OPEN_X = 22.3         # half width of the opening round the plate
OPEN_Y = 14.4
SLOT_W, SLOT_H = 6.6, 16.0          # window in the cheek, the hub shows through it
CLEAR_Z = 1.0         # flat bottom above the floor

# --- the tipping plate
HINGE_Y, HINGE_Z = 10.9, 6.6                        # the screw seen in each cheek
PLATE_W2 = OPEN_X - 0.6
PLATE_L = 59.2
PLATE_T = 3.0         # edge thickness
SKIN = 1.0            # behind the rim
RIM = 2.0
BARREL_R = 2.4
BARREL_L = 8.0
ANGLE = 40.0          # as photographed in AWS74 and AWS76 (camera fits give 37 to 43)
ANGLE_REST = 24.9     # AWS73 fits 23.2 plus or minus 1; the rest is air over the battery
HINGE_BOSS_R = 2.2

# --- hooks beside the plate
HOOK_X0, HOOK_X1 = 24.2, 33.0
HOOK_T = 2.0
HOOK_TIP_Y, HOOK_TIP_Z = -11.6, 35.0
HOOK_ROOT_Y = -25.5

# --- bought parts
MOTOR_H, MOTOR_W = 12.0, 10.0                       # N10 gearbox standing on edge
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
COVER_Z = AXLE_Z + MOTOR_H / 2 + MOTOR_GAP           # underside of the cover over the gearmotors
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
TYRE_T = 2.0
HUB_X0 = WELL_X + RUN / 2
MOTOR_X = WELL_X - RIB - MOTOR_GAP - MOTOR_FACE_X
LABEL_X = MOTOR_X
REAR_Y = -55.6

# --- under the deck
SERVO_X, SERVO_FRONT = -6.5, -10.7
SERVO_Y = SERVO_FRONT - SERVO_H / 2
SERVO_Z = FLOOR_TOP + SERVO_T / 2 + EASY
SERVO_TOP = SERVO_Z + SERVO_T / 2
EAR_Y = SERVO_Y + EAR_AT
HORN_X = SERVO_X + SERVO_SHAFT
HORN_IDLE = 5.0                                     # degrees the horn drops below the resting plate
HORN_L, HORN_R, HORN_TIP_R, HORN_T = 17.0, 3.4, 1.8, 3.0
BAT_X = HALF_W - WALL - SNUG - BAT_L / 2
BAT_Y = WELL_Y + RIB + SNUG + BAT_W / 2
BAT_Z = FLOOR_TOP + EASY + BAT_H / 2
RX_Y = REAR_Y + RIB + SNUG + RX_W / 2
RX_Z = FLOOR_TOP + EASY + RX_H / 2
SW_X, SW_Y = -29.4, 6.0

# --- screws
BOSS_R = 2.2
PAD_R, PAD_T, SINK = 3.2, 2.7, 1.4                  # floor pads that swallow the screw heads
FRONT_SCREW = (33.2, -3.1)
MID_SCREW = (WELL_X - RIB - BLEND - 2 * EASY - PAD_R, WELL_Y - BOSS_R - RIB)
MID_SCREW_L = (-FRONT_SCREW[0], WELL_Y + RIB + BLEND + 2 * EASY + PAD_R)      # clear of the wires beside the servo
REAR_SCREW = (MID_SCREW[0], REAR_Y + RIB + BLEND + 2 * EASY + PAD_R)
FLOOR_SCREWS = {"front_r": FRONT_SCREW, "front_l": (-FRONT_SCREW[0], FRONT_SCREW[1]), "mid_r": MID_SCREW, "mid_l": MID_SCREW_L,
                "rear_r": REAR_SCREW, "rear_l": (-REAR_SCREW[0], REAR_SCREW[1])}
STRAP_T, STRAP_R = 1.6, 3.1                         # upright across the back, its screws point forward
STRAP_Z = COVER_TOP - STRAP_R
LABEL_L, LABEL_W, LABEL_T = 8.0, 5.0, 0.1           # the white ON sticker beside the right tower
PIN_R, PIN_HEAD_R, PIN_HEAD_T = 1.0, 2.0, 1.2                   # hinge: the plain end of a long M2 screw
PIN_BITE = 0.05                                     # it cuts its own thread in the shell
PIN_IN = 6.0                                        # how far it reaches into the plate

CEILING_Z = 6.6                                     # inner ceiling over the front wires
CEILING_Y0, CEILING_Y1 = -5.6, 6.8


def arm_angle(plate_deg):
    """Servo horn angle (deg above level) at which its round tip touches the plate skin from below."""
    a = math.radians(plate_deg)
    back = HINGE_Y - (SERVO_FRONT + HORN_T / 2)
    skin = HINGE_Z + back * math.tan(a) + (BARREL_R - SKIN) / math.cos(a)
    return math.degrees(math.asin((skin - HORN_TIP_R - SNUG - SERVO_Z) / HORN_L))


COL_SHELL, COL_PLATE, COL_TYRE = "#2f35a8", "#17181a", "#e8b48c"
