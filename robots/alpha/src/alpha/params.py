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
PLATE_TOP = (31.0, 33.0)          # PHOTO: underside of the plate's top edge (y, z)
PLATE_DEG = 32.0                  # PHOTO: slope of the plate on the floor
PLATE_HW, PLATE_T = 39.2, 1.5     # PHOTO: half width; aluminium sheet under the dragon sticker
PLATE_CORNER = 7.0                # PHOTO: cut corners at the top
LIP_Z = 0.4
ARM_X = (23.5, 31.0)              # PHOTO: the two side arms
ARM_H = 7.0
BAR_X = (-1.5, 1.5)               # PHOTO: flat bar in the middle, bolted between two lugs
LUG_T, LUG_GAP, LUG_UP, LUG_R = 5.0, 0.1, 9.0, 3.4     # PHOTO: lugs, their gap to the bar, bolt over the hinge, their radius
SKIRT_X = 40.3                    # PHOTO: inside of the side skirts that flank the plate
SKIRT = ((30.2, 25.0), (31.8, 25.0), (37.0, 29.5), (39.5, 29.5), (64.0, 12.5))      # PHOTO: their top edge (y, z)
SKIN_T = 0.8                      # green second colour of the side walls
NOSE_Y = 74.0
TOE_L = 4.0                       # solid front end of the tub
NOSE_RIB = (23.0, 62.0)           # rib behind the plate: x, rear end
LANE_WALL = (5.0, 3.4, 43.6)      # wall ahead of the bar's end, left, right, rear face: covers the servo's lead
SKIRT_NOSE = 5.0                  # solid front end of a skirt
SKIRT_OPEN = 11.0                 # the skirts are open to the bay below this height
SWITCH = (13.5, 13.5)

# ------------------------------------------------------------------------------------------------ works
HORN_X1 = BAR_X[0] - 0.5
CORE = Core(half_w=HALF_W, rear_y=REAR_Y, lid_z=LID_Z, servo=(HORN_X1 - 1.75 - 22.7 / 2, 20.0, 13.0), battery=(13.9, 32.5), esc=(34.3, 40.4),
            hinge=HINGE, horn_r=17.0, horn_rest=-25.0, lift=22.0, wheel_d=26.0,
            screws=((42.0, 18.7), (-42.0, 18.7), (17.0, -14.8), (-17.0, -14.8)))
LID_TOP = LID_Z + CORE.lid_t
FIT, RUN, WALL, BLEND = CORE.fit, CORE.run, CORE.wall, CORE.blend

# ------------------------------------------------------------------------------------------------ plate
A = math.radians(PLATE_DEG)
TAN, SIN, COS = math.tan(A), math.sin(A), math.cos(A)
LIP_Y = PLATE_TOP[0] + (PLATE_TOP[1] - LIP_Z) / TAN
PLATE_GAP = 0.5                   # to the ribs of the nose
PLATE_SCREW = (32.0, 6.0)         # x; from the top edge down the slope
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

# ------------------------------------------------------------------------------------------------ lid
LID_FRONT, TONGUE = 29.0, (22.5, 39.0)      # front edge; tongue under the plate: half width, front edge
TAB = (37.2, 40.1, 36.0)          # small tongues under the plate's cut corners: from, to, front edge
SHIELD = (14.0, 16.0)             # wall beside the slot that covers pack and leads: rear end, lower edge
EAR_ROOT = 1.6                    # the lid clears the rounded root of an ear
EAR_GAP = 0.3                     # beside the rounded root of an ear
LUG_ROOT = 1.2                    # the bar clears the rounded roots of the lugs
ARM_LIFT = 0.6                    # arms over the lid
ARM_BEND = 4.0                    # they bend down this far behind the lid's edge
ARM_R = 3.2
REAR_STRIP = 2.0                  # the lid is whole over the rear wall
POD_REAR = -13.4                  # the lid covers the wheel pods behind this
SLOT = (4.5, 2.6, HINGE[0] + 1.0, 21.0)     # opening round bar and horn: left, right, rear end, start of the wider part for the horn
NOTCH = 6.6                       # the lid's notch round an ear ends this far ahead of the hinge
SW_WINDOW, SW_POST, SW_HOLE, TAP_R = (11.3, 6.5), 2.3, 7.5, 0.8      # window; post round a screw; screws; their thread hole
SW_POST_L = LID_TOP - SHIELD[1]
BOSS_WEB = 2.5                    # half thickness of the webs that tie the screw bosses to the walls

# ------------------------------------------------------------------------------------------------ dragon sticker: eye in the plate's face (x, distance from the top edge)
EYE = ((36.0, 12.0), (30.5, 10.5), (30.0, 21.0), (25.5, 22.5), (21.5, 19.5), (19.5, 26.0), (29.0, 27.5), (35.0, 23.5))      # PHOTO
STICKER_T = 0.1

EYE_GREEN = "#b9d36a"
GREEN, BLACK, DARK, PLATE = "#17a35c", "#1b1c1f", "#26292d", "#3b3440"
