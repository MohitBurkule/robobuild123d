"""Flippant masters and relations (mm, deg). X robot right, Y forward with Y = 0 at the wheel axle, Z up, floor Z = 0.

PHOTO values are read from AWS 69 at 100 mm overall width. The works (drive, servo, bays, horn) come from robot/cad/servo_lifter.py.
"""
import math

from robot.cad.servo_lifter import OVER, TOUCH, Core

# ------------------------------------------------------------------------------------------------ masters
HALF_W, REAR_Y = 50.0, -17.0
LID_Z = 24.5
PANEL_Y, PANEL_DEG, PANEL_T = 29.5, 28.0, 2.0      # PHOTO: top edge of the front panel, its slope; thickness
PANEL_L = 41.0                    # PHOTO: length down the slope
LIP_Z = 0.4                       # tip of the printed lip
LIP_T = 1.2                       # its blunt end
HINGE = (31.5, 31.0)              # PHOTO: steel pin behind the bar, over the seam of lid and panel
WALL_UP = 0.6                     # side walls stand proud of lid and panel
RAIL_W, RAIL_Y = 8.8, 40.5        # solid rail under the panel's sides: width with the wall, rear end
PANEL_SCREWS = (17.5, 24.5, 31.5)      # PHOTO: down the slope
SCREW_X = 44.2

# ------------------------------------------------------------------------------------------------ hoops
BAR_HW = 43.0                     # PHOTO: the bar spans nearly the whole width
BAR_R, BAR_REACH = 3.4, 6.0       # boss round the pin; the bar lies this far ahead of it
HOOP_R, HOOP_T, HOOP_YAW = 15.0, 3.4, 35.0      # PHOTO: middle radius, thickness, turn away from straight ahead
HOOP_UP = 1.0                     # middle of the arc over the hinge
HOOP_ARC = (182.0, -35.0)         # PHOTO: root to tip, over the top
HOOPS = ((35.0, 10.0), (10.0, 7.0), (-12.0, 11.0))     # PHOTO: x of the root, width
FIN = (0.0, 5.0, 45.0, 150.0)     # PHOTO: the thin crescent that points back: x, width, arc

# ------------------------------------------------------------------------------------------------ works
CORE = Core(half_w=HALF_W, rear_y=REAR_Y, lid_z=LID_Z, servo=(-4.9, HINGE[0], 10.0), battery=(23.4, 32.0), esc=(-28.8, 34.2), hinge=HINGE,
            shaft_front=True, horn_r=13.0, horn_rest=138.0, lift=76.0, wheel_d=28.0, tread=(3.0, 20, 1.4),
            screws=((SCREW_X, 17.9), (-SCREW_X, 17.9), (12.0, -13.0), (-12.0, -13.0)))
LID_TOP = LID_Z + CORE.lid_t
FIT, RUN, WALL, BLEND = CORE.fit, CORE.run, CORE.wall, CORE.blend
SWITCH = (19.0, 12.0)

# ------------------------------------------------------------------------------------------------ panel and lip
A = math.radians(PANEL_DEG)
TAN, SIN, COS = math.tan(A), math.sin(A), math.cos(A)
LIP_Y = PANEL_Y + (LID_TOP - LIP_Z - LIP_T) / TAN


def on_panel(s, v=0.0):
    """(y, z) at s down the slope from the panel's top edge and v out of its top face."""
    return PANEL_Y + s * COS + v * SIN, LID_TOP - s * SIN + v * COS


def under_panel(y):
    """Height of the rails' top under the panel."""
    v = -PANEL_T - TOUCH
    return LID_TOP + v / COS - (y - PANEL_Y) * TAN


LIP_BACK = on_panel(PANEL_L + FIT)[0]
BODY_Y = LIP_BACK - 1.0            # front end of the walls, inside the lip's root
BEVEL = 1.1                       # lower side edges of the panel clear the rounded corner of the rails
TOE_L = 8.0                       # solid behind the lip's root
LID_FRONT = PANEL_Y - 0.6

# ------------------------------------------------------------------------------------------------ hinge
PIN_D = 3.0
EAR_R, EAR_T, EAR_FOOT = 4.0, 4.0, 5.0      # ear on the side wall: radius, thickness, half length of its root
EAR_DOWN = 12.0                   # its root reaches this far below the lid
EAR_ROOT = 1.6                    # lid and panel clear the rounded root of an ear
PROUD_Y = 42.0                    # the walls stand proud ahead of this
EAR_GAP = 1.2                     # between lid or panel and an ear
PLAY, PRESS = 0.1, 0.03           # dowel in its bore and in the ear, radius
SEAT_L = 9.0                      # the dowel reaches this far into the bar
LEVER_X = (CORE.horn_x[1] + 0.5, CORE.horn_x[1] + 3.0)
SLOT_X = (CORE.horn_x[0] - 1.2, LEVER_X[1] + 2.2)          # opening of lid and panel round horn and lever
SLOT_Y = (HINGE[0] - 13.2, HINGE[0] + 12.0)

# ------------------------------------------------------------------------------------------------ lid
SW_WINDOW, SW_POST, SW_HOLE, TAP_R = (11.3, 6.5), 2.3, 7.5, 0.8      # window; post round a screw; screws; their thread hole
SW_POST_L = 7.5
BOSS_WEB = 2.5
POD_GAP = 0.9                     # lid to tyre, over the wheel pod's walls

# ------------------------------------------------------------------------------------------------ stickers
STICKER_T = 0.1
STRIP = (0.0, 36.5, 86.0, 7.0)    # PHOTO: blue tape: x, middle down the slope, length, width
LABEL = (-6.0, 23.0, 40.0, 11.0)  # PHOTO: white FLIPPANT label
SMILEY = (-22.0, 9.0, 11.0)       # PHOTO: x, y, radius

NATURAL, WHITE, GREEN = "#e4e6df", "#f3f3ef", "#58c06f"
BLUE, YELLOW, PAPER = "#0f6fd0", "#f0cf2e", "#fbf5f5"
