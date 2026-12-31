"""Alpha masters and relations (mm, deg). X robot right, Y forward with Y = 0 at the wheel axle, Z up, floor Z = 0.

PHOTO values are read from AWS 72 at 96 mm overall width. The works (drive, servo, bays, horn) come from robot/cad/servo_lifter.py.
"""
import math

from robot.cad.servo_lifter import Core

# ------------------------------------------------------------------------------------------------ masters
HALF_W = 48.0                     # PHOTO scale: outside of the green side walls
REAR_Y = -21.0
LID_Z = 25.0
HINGE = (-13.6, 33.0)             # PHOTO: ears at the rear corners, over the lids
PLATE_TOP = (34.8, 30.6)          # PHOTO: underside of the plate's top edge (y, z)
LIP = (83.2, 1.0)                 # PHOTO: underside of its lower edge (y, z), turned up a little from the floor
LIP_L, LIP_UP, BEND_R = 7.2, 5.0, 1.5      # PHOTO: the lower strip is bent forward and up: length, slope, inside radius
PLATE_HW, PLATE_T = 39.2, 1.5     # PHOTO: half width; aluminium sheet under the dragon sticker
PLATE_CORNER = (6.2, 9.0)         # PHOTO: cut corners at the top, across and down
ARM_X = (23.5, 31.0)              # PHOTO: the two side arms
ARM_UP = 2.5                      # PHOTO: the arms stand this much over the hinge at the rear
KNEE_X = 16.0                     # PHOTO: the cross bar climbs to the arms from here
BAR_X = (-1.5, 1.5)               # PHOTO: flat bar in the middle, bolted between two lugs
LUG_T, LUG_GAP, LUG_UP, LUG_R = 5.0, 0.1, 9.0, 3.4     # PHOTO: lugs, their gap to the bar, bolt over the hinge, their radius
SKIRT_X = 40.3                    # PHOTO: inside of the side skirts that flank the plate
SKIRT = ((30.2, 25.0), (31.8, 25.0), (37.0, 29.5), (39.5, 29.5), (64.0, 12.5))      # PHOTO: their top edge (y, z)
REAR_NOTCH = (5.4, 22.7)          # PHOTO: round notch in the rear wall between the lids: radius, height of its middle
SKIN_T = 0.8                      # green second colour of the side walls
NOSE_Y = 71.0
TOE_L = 4.0                       # solid front end of the tub
NOSE_RIB = (23.0, 62.0)           # rib behind the plate: x, rear end
LANE_WALL = (5.0, 3.4, 43.6)      # wall ahead of the bar's end, left, right, rear face: covers the servo's lead
SKIRT_NOSE = 5.0                  # solid front end of a skirt
SKIRT_OPEN = 11.0                 # the skirts are open to the bay below this height
LINK_Y, LINK_X0 = 7.0, 3.5         # PHOTO: red plug pair in the gap between the lids: middle, inner side
LINK = (23.3, 4.0, 6.6)           # CAT jst_rcy_pair: length, thickness, depth
LEAD_BATTERY = [[25.5, 20.0, 10.5], [12.0, 17.5, 11.5], [6.5, 16.8, 12.5], [5.5, 16.4, 15.5]]      # turns back under the plug pair and leaves under the right lid's shelf
LEAD_ESC = [[8.5, -7.0, 23.2], [11.6, -5.4, 22.8], [14.0, 0.0, 22.0], [16.0, 7.5, 21.0], [25.0, 13.0, 20.0], [32.0, 19.0, 10.0]]
LEAD_MOTOR_L = [[27.0, 58.0, 6.0], [0.0, 55.0, 6.0], [-28.5, 47.0, 6.0], [-29.0, 12.0, 19.0], [-13.0, 7.5, 20.0]]
LEAD_MOTOR_R = [[28.0, 17.0, 6.0], [17.0, 9.0, 6.0], [11.5, 8.0, 9.0]]

# ------------------------------------------------------------------------------------------------ works
HORN_X1 = BAR_X[0] - 0.5
CORE = Core(half_w=HALF_W, rear_y=REAR_Y, lid_z=LID_Z, servo=(HORN_X1 - 1.75 - 22.7 / 2, 20.0, 13.0), battery=(13.7, 37.2), esc=(34.1, 40.4),
            hinge=HINGE, horn_r=17.0, horn_rest=-25.0, lift=22.0, wheel_d=26.0,
            screws=((42.0, 18.7), (-42.0, 18.7), (15.5, -15.0), (-15.5, -15.0)))
LID_TOP = LID_Z + CORE.lid_t
FIT, RUN, WALL, BLEND = CORE.fit, CORE.run, CORE.wall, CORE.blend

# ------------------------------------------------------------------------------------------------ plate
_up = math.radians(LIP_UP)
BEND = (LIP[0] - LIP_L * math.cos(_up), LIP[1] - LIP_L * math.sin(_up))      # underside of the bend, just over the floor (y, z)
A = math.atan2(PLATE_TOP[1] - BEND[1], BEND[0] - PLATE_TOP[0])
TAN, SIN, COS = math.tan(A), math.sin(A), math.cos(A)
PLATE_L = math.dist(PLATE_TOP, BEND)
PLATE_GAP = 0.5                   # to the ribs of the nose
PLATE_SCREW = (29.8, 4.0)         # x; from the top edge down the slope
BLOCK_T, BLOCK_L = 6.0, 13.0      # arm end under the plate: thickness, length down the slope
BLOCK_X = 36.5                    # outer side of the arm's end
BLOCK_ROOT = 2.0                  # where its underside starts, down the slope


def on_plate(s, v=0.0):
    """(y, z) at s down the slope from the top edge and v out of the plate's underside."""
    return PLATE_TOP[0] + s * COS + v * SIN, PLATE_TOP[1] - s * SIN + v * COS


def plate_under(y):
    return PLATE_TOP[1] - (y - PLATE_TOP[0]) * TAN


# ------------------------------------------------------------------------------------------------ hinge and frame
PIN_D = 3.0
EAR_R = 4.0
EAR_EDGE = 1.6                    # flat ground between the ear and the wheel
TOWER_X = (ARM_X[1] + 0.6, CORE.well_x1 - EAR_EDGE)
CROSS = 3.4                       # half side of the cross bar that joins the arms on the hinge line
BOLT = (HINGE[0], HINGE[1] + LUG_UP)
BOLT_L = 16.0
PLAY = 0.1                        # dowel in its bore, radius
PRESS = 0.03                      # dowel in the ear, radius
SEAT_L = 5.0                      # the dowel reaches this far into the cross bar
FOOT = (0.0, 1.0, 1.3)           # foot of the ear: behind and ahead of the hinge, middle over the tub
TOWER_Y = HINGE[0] + 8.0            # the tower's own corners end behind this
TOWER_STEP = 1.8                  # the block is flat this far ahead of the ear
SADDLE_R = 0.6
BAR_FRONT, BAR_REAR = (8.0, -2.0, 4.0), (-6.4, -1.0, 2.5)     # the bar grips round the cross bar: (y, z from the hinge, radius)
BAR_ROOT = 3.4

MOTOR_WALL = (9.2, 24.5, 16.5)     # wall behind each motor that hides it from the open gaps at the rear: x from (inside the motor's stop), to, height

# ------------------------------------------------------------------------------------------------ lid
LID_FRONT, TONGUE = 29.0, (23.0, 39.0)      # front edge; tongue under the plate: half width, front edge
TAB = (37.2, 40.1, 36.0)          # small tongues under the plate's cut corners: from, to, front edge
SHIELD = (19.8, 16.0)             # wall beside the slot that covers pack and leads: rear end, lower edge
EAR_ROOT = 1.6                    # the lid clears the rounded root of an ear
EAR_GAP = 0.3                     # beside the rounded root of an ear
LUG_ROOT = 1.2                    # the bar clears the rounded roots of the lugs
ARM_LIFT = 0.6                    # arms over the lid
ARM_BEND = 4.0                    # they bend down this far behind the lid's edge
ARM_R = 3.2
LID_REAR = ((18.6, -18.5), (27.0, -7.0))      # PHOTO: the lids' cut rear corners, from and to
GAP = {1: ((7.7, 6.4), (14.0, 14.5), 28.5), -1: ((6.2, 6.4), (11.5, 13.6), 28.0)}        # PHOTO: open gap between the right and left lid: half width and where it widens; wide from; closed ahead of
SCREEN_T = 1.2                    # walls under the lids' edges along the gap: they cover servo, motors and pack from the side
SCREEN_Z = (CORE.servo_top + FIT, CORE.deck + CORE.pad + CORE.battery_size[2] + FIT)      # their lower edges, flush with the lids' ribs: left over the servo, right over the pack
SCREEN_REAR = 1.5                 # the left one starts ahead of the motor's stop
SLOT = (4.5, 2.6)                 # ahead of the gap the lids leave this much for horn and bar: left, right
SHELF = {1: (LINK_X0 + LINK[1] + 0.7, 14.5, 20.0), -1: (SLOT[0], 9.3, 17.5)}      # shelves at the screens' feet: right over the battery lead, left over the servo's rear: x from, y from, to
SCREEN_FRONT = (GAP[-1][2], CORE.battery[1] + CORE.rib / 2)          # and they end here: left, right
NOTCH = 6.6                       # the lid's notch round an ear ends this far ahead of the hinge
CLIP_X = (LINK_X0 - 1.0, LINK_X0 + LINK[1] + 1.2)               # walls that grip the plug pair
CLIP_Y = ((3.2, 6.2), (11.0, 14.0))
BAFFLE = ((CLIP_X[1], 14.5, 11.0, 12.2), (-14.5, -4.2, 7.65, 9.15))      # low walls in the gap that cover the right motor's leads and the servo's rear end: x from, to, y from, to
LINK_Z = LID_Z - 0.7                # top of the plug pair, under the lids' top face
CLIP_GRIP, CLIP_PRESS = 4.6, 0.05   # height of the grip; its walls stand this much too close on each side
BOSS_WEB = 2.5                    # half thickness of the webs that tie the screw bosses to the walls

# ------------------------------------------------------------------------------------------------ dragon sticker: eye in the plate's face (x, distance from the top edge)
EYE = ((31.0, 10.5), (27.6, 11.9), (29.0, 18.8), (28.6, 24.3), (26.2, 26.4), (22.0, 25.9), (20.4, 23.0), (20.0, 18.3), (17.4, 23.7), (17.0, 28.6), (24.6, 29.9), (31.4, 28.5),
       (35.3, 22.5), (35.6, 17.5), (33.9, 13.0))                      # PHOTO: open ring round the dark pupil
PUPIL = EYE[1:8]                                                      # its inner side, round the pupil
GLINT = (26.7, 16.4, 1.7)                                             # PHOTO: middle and side of the white spot in the pupil
NOSTRIL = (11.5, 36.8), (7.3, 39.5), (4.6, 42.0), 1.0                 # PHOTO: blue stroke, its width
IRIS_W = 2.7                      # PHOTO: bright inner edge of the eye, round the pupil
STICKER_T = 0.15                  # vinyl film with its glue

EYE_GREEN, IRIS, WHITE, BLUE, RED = "#a9b98c", "#e0df9a", "#f2f2f2", "#4f78c8", "#d8322f"
GREEN, BLACK, DARK, PLATE = "#17a35c", "#1b1c1f", "#26292d", "#3b3440"
