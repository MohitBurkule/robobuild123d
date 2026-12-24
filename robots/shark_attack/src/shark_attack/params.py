"""Shark Attack dimensions. MASTERS come from the photos, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0, arm lying at rest. Millimetres, degrees.
PHOTO masters come from one camera + shape solve over the three AWS photos (reference/cameras.json). Scale: the front
plate is as wide as the 4 inch cube allows; that also gives the right size for the M2 heads and makes the robot with its
arm down and forks on exactly one cube long.
"""
import math

from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, Pack, Servo

# ================================================================================================= MASTERS
BODY_X = 43.0                       # PHOTO: outside of the clear side panels; tub, lid, plate, forks and wheels follow it
PLATE_BOT = (BODY_X + 7.5, 56.3, 0.8)           # PHOTO: lower outer corner of the front plate (x, y, z)
PLATE_TOP = (BODY_X - 0.7, 34.8, 24.3)          # PHOTO: upper outer corner
PLATE_T = 2.5                       # PHOTO: seen on the plate's end
NOTCH = (11.2, 10.5, 19.8)          # PHOTO: half width at the top, half width at the bottom, floor height
PLATE_SCREWS = ((20.7, 18.0), (20.7, 13.9))     # PHOTO: |x|, z on the plate face
HUMP_X = (10.5, BODY_X - 9.5, BODY_X - 6.0)     # PHOTO: inner face, outer top edge, outer foot
HUMP_Y = (-11.2, -9.4, 32.2, 33.4)  # PHOTO: rear foot, rear top, front top, front foot
HUMP_Z = 33.0                       # PHOTO: hump roof
LID_SCREW = (BODY_X - 4.4, 29.7)    # PHOTO: front lid screws
PAD_TOP = 27.6                      # PHOTO: seat of the front lid screws
HINGE = (26.3, 25.3)                # PHOTO: arm pivot (y, z)
ARM_MID_X = 2.4                     # PHOTO: arm and post sit right of the centre plane
KNUCKLE_R = 5.7                     # PHOTO: three discs on the pivot
MID = (-4.5, 25.8)                  # PHOTO: front blade screw
MID_R = 3.8
REAR = (-27.6, 25.0)                # PHOTO: rear blade screw
REAR_R = 3.9
PANEL_TOP, PANEL_BOT = 23.0, 2.2    # PHOTO: clear side panels
PANEL_X = BODY_X
PANEL_CORNER_Y = -8.4               # PHOTO: the panel folds in by 45 degrees here ...
PANEL_FOLD = 8.0                    # ... for this far along x and y, which sets the rear of the body
PANEL_SCREWS = ((14.6, 7.8), (31.2, 6.8))       # PHOTO: (y, z), aws72 / aws74
PANEL_CHAMFER_Z, PANEL_CHAMFER_Y = 15.5, 31.0   # PHOTO: upper front corner cut off
TINE_X, TINE_W = (14.9, BODY_X - 2.2), 10.6             # PHOTO: centres and width of the four clear forks
TINE_TIP_Y = 70.3                   # PHOTO
BARB_X, BARB_T = 25.0, 2.5          # PHOTO: grey barbed forks of aws76
BARB_SLOT_Z = 12.8                  # PHOTO: top of the slot they stand in

# bought parts by catalogue id: swap one here and the tub, the inner deck and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
SERVO = "servo_cs07"
BATTERY = "lipo_2s_180"
RECEIVER = "bbb_malenki_nano"
SWITCH = "switch_slide_12x4"
WHEEL_D, WHEEL_W = 18.0, 6.5

BELLY_Z = 2.4           # ground clearance under the tub floor
TUB_TOP = 24.5          # lid seat, just above the front plate's top edge
FLOOR_T = 1.4
WALL = 1.5
RIB = 1.6
LID_T = 1.6
HUMP_T = 1.4
PANEL_T = 1.5           # polycarbonate sheet
COMB_T = 1.5            # polycarbonate sheet
BLADE_T = 2.0           # polycarbonate sheet
GAP = 0.3               # printed slip gap per side
RUN = 1.0               # running clearance
SNUG = 0.1
STRIKE_DEG = 180.0      # arm travel, rest to strike

# =============================================================================================== RELATIONS
SLOPE = math.atan2(PLATE_TOP[2] - PLATE_BOT[2], PLATE_BOT[1] - PLATE_TOP[1])      # plate against the floor
PLATE_IN = (0.0, -math.sin(SLOPE), -math.cos(SLOPE))        # into the robot, normal to the plate
UP_SLOPE = (-math.cos(SLOPE), math.sin(SLOPE))
FLOOR_Z = BELLY_Z + FLOOR_T
TUB_X = PANEL_X - PANEL_T
PLAN_CUT = PANEL_T * math.tan(math.radians(22.5))           # mitre of a 45 degree fold


def plate(z, depth=0.0):
    """World (y, z) on the plate: the face point at height z, moved `depth` into the robot along the normal."""
    y = PLATE_BOT[1] - (z - PLATE_BOT[2]) / math.tan(SLOPE)
    return (y + depth * PLATE_IN[1], z + depth * PLATE_IN[2])


# --- bought parts
MOT = Gearmotor.of(MOTOR)
SHAFT_D, SHAFT_FLAT = 2 * MOT.shaft_r, MOT.shaft_r - MOT.flat
MOTOR_W, MOTOR_H, MOTOR_BACK = MOT.width, MOT.height, -MOT.tail         # the can can end behind the origin
SERVO_BOX = Servo.of(SERVO, (90, 0, 90))                    # on its side, output axis along X, ears fore and aft
SERVO_H, SERVO_L, SERVO_W = SERVO_BOX.body.size
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2                       # output axis one half width in from the body end
EAR = SERVO_BOX.ears[1]                                     # front ear
EAR_PITCH = EAR.center[1]                                   # ear hole from the body centre
EAR_X0, EAR_X1 = EAR.lo[0], EAR.hi[0]                       # ear slab along the output axis
PACK, BOARD, SLIDE = Pack.of(BATTERY, 90), Pack.of(RECEIVER, 90), Pack.of(SWITCH)
BAT_W, BAT_L, BAT_H = PACK.size
ESC_W, ESC_L, ESC_H = BOARD.size
SW_L, SW_W, SW_H = SLIDE.size
SW_LIFT = 0.8

M2 = 2.0
CLEAR_D = 2.4
BTN_D, BTN_H = fc.head(M2, "button")
INSERT_D, INSERT_L = 3.2, 3.0                               # CAT heatset_m2
BORE_D = INSERT_D - 0.2
BOSS_R = INSERT_D
BORE_EXTRA = 1.2                                            # bore beyond the insert, takes the screw tip
BORE_LONG = 2.2                                             # ... under the raised front lid pads
TAP_D = 1.7

# --- drive
WHEEL_X = BODY_X - 10.9
NECK_ROOM = 1.9                                             # motor face to wheel: end stop and running gap
WHEEL_Y = -2.2
AXLE_Z = WHEEL_D / 2
MOTOR_FACE_X = WHEEL_X - WHEEL_W / 2 - NECK_ROOM
MOTOR_X = MOTOR_FACE_X - MOT.face

# --- arm: two knuckles astride the tub's post, the left one is the gear
POST_W = 4.6
KNUCKLE_W = 4.0
SIDE_PLAY = 0.25
ARM_X = POST_W / 2 + SIDE_PLAY + KNUCKLE_W                  # half width of the arm, about ARM_MID_X
PIN_D = 3.0
PIN_X = (-5.6, 10.0)                                        # PHOTO: the pin stands out on both sides
ARM_TOP, ARM_LOW = 28.0, 23.0
CHEEK_TOP, CHEEK_LOW = 27.4, 23.6
SLOT_W = BLADE_T + 0.2
SLOT_Y = 1.0                                                # front end of the blade slot

# --- gears: 20 tooth sector on the servo, 11 teeth on the arm; 99 degrees of servo throw the arm through 180
MODULE, Z_ARM, Z_SERVO = 1.0, 11, 20
CENTRES = MODULE * (Z_ARM + Z_SERVO) / 2
RATIO = Z_ARM / Z_SERVO
SERVO_REAR_Y = WHEEL_Y + MOTOR_W / 2 + 5.2                  # room for the ear post behind the servo
SERVO_Y = SERVO_REAR_Y + SERVO_L / 2                        # body centre
AXIS_Y = SERVO_Y + SERVO_OUT
AXIS_Z = HINGE[1] - math.sqrt(CENTRES ** 2 - (AXIS_Y - HINGE[0]) ** 2)
SERVO_TOP_X = ARM_MID_X - ARM_X - 4.6                                # output face of the servo
SERVO_X = SERVO_TOP_X - SERVO_H / 2
SECTOR_X = (ARM_MID_X - ARM_X + 0.2, ARM_MID_X - POST_W / 2 - 0.5)

# --- electronics
CRADLE_FRONT, CRADLE_RIB = 2.2, 1.0
BAT_X, BAT_Y = 16.7, WHEEL_Y + MOTOR_W / 2 + GAP / 2 + CRADLE_RIB + SNUG + BAT_L / 2
DECK_Z = max(AXLE_Z + MOTOR_H / 2, AXIS_Z + SERVO_W / 2) + 0.6        # inner deck clears motors and servo
DECK_T = 1.5
ESC_X, ESC_Y = -23.1, 8.6                                  # under the left hump, long side along Y
ESC_FOOT = 2.6                                              # rails under the ESC: above the wheel, leads pass between them
ESC_Z = DECK_Z + DECK_T + ESC_FOOT + 0.1 + ESC_H / 2
SW_X, SW_Y = 13.6, 36.5
LEAD_Z = FLOOR_Z + BAT_H + 1.25                             # leads run over the battery, under the deck
UNDER_ESC = DECK_Z + DECK_T + 1.3                           # ... and between the ESC's rails
LEADS = {                                                   # way points; all go down through the gap behind the deck
    "w_sw_esc": ((11.0, 31.0, LEAD_Z), (11.0, 6.5, LEAD_Z), (1.5, 0.0, LEAD_Z), (0.0, -6.0, LEAD_Z), (-8.0, -10.5, LEAD_Z), (-15.0, -10.5, 16.5)),
    "w_esc_mr": ((-23.0, 22.0, UNDER_ESC), (-23.0, -8.7, UNDER_ESC), (-19.0, -10.0, 15.0), (-8.0, -11.0, 11.5), (-1.0, -6.5, 11.5)),
    "w_esc_ml": ((-26.2, -8.6, 19.0), (-24.0, -8.6, 13.5), (-8.0, -10.5, 9.0)),
    "w_esc_servo": ((-21.0, 22.0, UNDER_ESC), (-21.0, -8.7, UNDER_ESC), (-17.0, -11.0, 13.5), (-8.0, -10.0, 13.5), (-1.5, -5.5, 13.5),
                    (-1.5, 6.5, 14.2), (-8.0, 7.0, 14.6), (-16.0, 7.0, 14.6)),
}
DECK_SCREWS = ((12.4, -11.4), (7.6 - BODY_X, PANEL_SCREWS[0][0]), (BODY_X - 10.4, PANEL_SCREWS[0][0]))

# --- lid
LID_REAR = (23.2, -13.2)                                    # rear lid screws
LID_FRONT_Y = HUMP_Y[3]
CHANNEL_X = HUMP_X[0]                                       # gap between the humps
BRIDGE = (HUMP_Y[0] + HUMP_T, 20.0, 21.8)                          # strip under the arm that joins the lid's halves: front y, z, z

# --- front plate, comb, barbs
STACK = PLATE_T + COMB_T                                    # tub nose sits this deep behind the plate face
NOSE_T = INSERT_L + 0.2                                     # takes the plate screws' inserts
POST_FRONT = 5.2                                            # front face of the arm post ahead of the pivot
NOSE_R = 2.5
NOSE_FOOT_Z = 6.2                                           # nose wall stands upright inside up to here
NOSE_TOP = 20.3                                             # the nose wall ends here, above the inserts; the plate goes on
NOSE_X = LID_SCREW[0] - BOSS_R        # ... between the lid posts, so that servo and deck lift out
GEAR_SLOT_Z = 14.0                                          # slot in the nose wall for the sector's teeth, height on the plate face
WINDOW_Z = (12.5, 24.0)                                     # opening for the servo's front ear, heights on the plate face
COMB_TOP_Z = 21.0                                           # comb tabs reach over both screw rows
COMB_TAB_W = 12.0
COMB_BAND = 7.5                                             # band along the slope
TINE_A = math.radians(12.0)                                 # tines slope down to the floor
TINE_TIP_Z = 0.25
TINE_SLOT_Z = 9.0                   # PHOTO: slots in the plate's lower edge (dark gaps beside the forks in aws74)
BEND_R = 1.6
BAND_BACK = 0.8
COMB_FIL = 1.2
BACK_X = 32.0            # the barbed build's plate is thicker by the missing comb sheet up to here
TANG_D = 1.0                        # tang depth behind the plate
TANG_END = BARB_T / 2               # rounding of the pocket's bottom behind the tang
TANG_Z = (8.5, 16.5)                # heights where it meets the plate's back
BARB_FOOT_Z = 2.0
BARB_FIL = 0.8

# ---------------------------------------------------------------------------------------------- printed details
BIG_Z = 60.0
FUSE = 0.5              # overlap that joins two features of one part
CORNER_R = BEND_R + 0.1  # tub corner inside the folded side panel
FIL = 1.1               # corner radius in load paths
PRESS = 0.05
SHAFT_FIT = 0.05
PIN_PLAY = 0.12
TIP_WALL = 1.4
FOOT_X, FOOT_Z = 6.3, 15.0      # PHOTO: the post has a wider foot on its right
EAR_POST = SECTOR_X[0] - RUN / 2 - SERVO_X - EAR_X1
EAR_POST_L = 4.6         # ear posts stand between the ears and the gear sector
DRIVER_L = 16.0
DRIVER_R = 1.35         # hole through the arm post for the driver of the servo's centre screw
NECK_T = 1.0
SADDLES = (1.5, 16.0)
TAB_DROP = 1.5
FENCE_T, FENCE_H = 1.2, 4.0
PIN_OUT = ARM_MID_X + ARM_X - PIN_X[0] + 1        # the pin is out of both knuckles after this far
SW_BACK = 6.0           # the switch slides back this far to come out from under the sloping nose
SW_PLAY = 0.8           # pocket beyond the switch's ends, clears its round corners
SW_END = (3.2, 5.0)     # wider ends of the slot, to push the glued switch out again
SW_SLOT = (8.0, 2.8)    # slider travel
WELL = 9.6              # half length of the wheel slots in the floor
CURTAIN_X, CURTAIN_T, CURTAIN_Z = 11.0, 1.2, 30.6           # wall of the inner deck between the arm and the electronics
BLUNT = 1.0             # flat on edges that would end in a knife
RAIL_IN = 6.0            # ESC rails in from its long edges
IDLE_TEETH = (6, 9)     # arm gear teeth that bound its solid rear
DECK_PLAY = 1.0         # deck to the walls around it
PAD_Y, PAD_OUT = 7.0, 2.0       # battery pads: from the pack's middle, width
HUMP_R = 1.2            # hump corners
DECK_RIGHT_X = 4.9
REST_W = 4.0
WEB = 2.0
BACKLASH = 0.2
# cut in the middle of tooth gaps
SECTOR_DEG = (-117.0, 9.0)
FAN_R = 20.0
HUB_R = 4.0
HEAD_SINK = 1.6         # counterbore of the servo centre screw
SINK_R = 3.3
FENCE_Y0 = WHEEL_Y + WHEEL_D / 2 + 1.5  # outer battery fence starts ahead of the wheel
GEAR_FACE = 4.2         # the arm's beam joins the gear only behind this distance from the pivot
TEETH, TOOTH_GAP, TOOTH_D = 18, 1.4, 1.2
WHEEL_HOLES, WHEEL_HOLE_PCR, WHEEL_HOLE_R = 6, 5.4, 1.7
