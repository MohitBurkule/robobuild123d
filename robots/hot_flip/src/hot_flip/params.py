"""Hot Flip masters and relations (mm, deg). X robot right, Y forward with Y = 0 at the wheel axle, Z up, floor Z = 0.

PHOTO values are read from AWS 71 at 100 mm overall width. The works (drive, servo, bays, horn) come from robot/cad/servo_lifter.py.
The shell is a faceted solid cut by planes: front slope, top, rear, two rear corners, and on each side an upright plate with a
leaning facet over it that runs from the lip's corner to the top of the slope.
"""
import math

from robot.cad.servo_lifter import OVER, Core

# ------------------------------------------------------------------------------------------------ masters
HALF_W, REAR_Y = 50.0, -38.0
LID_Z = 22.0
TOP_Z = 57.0                      # PHOTO: flat top
TOP_Y, TOP_HW = -1.0, 34.0        # PHOTO: front edge of the top, its half width
LIP_Y, LIP_Z = 63.5, 0.4
SIDE_BACK = (-14.6, 30.0)         # PHOTO: rear end of the edge between side plate and facet (y, z)
REAR_HW = 36.0                    # PHOTO: half width of the rear wall
SHELL_T = 1.3
RAIL_W, RAIL_UP = 2.4, 1.4        # PHOTO: rails beside the panel: width, height over it
PANEL_T, PANEL_GAP = 2.4, 0.5     # panel; its running gap to the rails
PANEL_TOP = 3.4                   # from the top of the slope to the knuckle

A = math.atan2(TOP_Z - LIP_Z, LIP_Y - TOP_Y)
TAN, SIN, COS = math.tan(A), math.sin(A), math.cos(A)
SLOPE_L = math.hypot(TOP_Z - LIP_Z, LIP_Y - TOP_Y)


def on_slope(s, v=0.0):
    """(y, z) at s down the slope from the top's edge and v out of the rails' face."""
    return TOP_Y + s * COS + v * SIN, TOP_Z - s * SIN + v * COS


def slope_z(y, v=0.0):
    """Height of the slope at y, v out of the rails' face."""
    return TOP_Z - (y - TOP_Y) * TAN + v / COS


def slope_y(z, v=0.0):
    return TOP_Y + (TOP_Z - z + v / COS) / TAN


# ------------------------------------------------------------------------------------------------ hinge
KNUCKLE_R = 3.4
PANEL_V = -RAIL_UP                # the panel's face under the rails' face
HINGE_S = PANEL_TOP + KNUCKLE_R   # the panel starts over the hinge, so the knuckle is all that turns behind it
HINGE = on_slope(HINGE_S, PANEL_V - KNUCKLE_R)
PIN_D, PLAY, PRESS = 3.0, 0.1, 0.03
CHEEK = (28.6, 6.0)               # inner face of the shell's hinge cheek, half its length
KNUCKLE_X, SEAT_L = CHEEK[0] - 0.6, 9.0      # knuckle ends; the dowel reaches this far into it

# ------------------------------------------------------------------------------------------------ works
CORE = Core(half_w=HALF_W, rear_y=REAR_Y, lid_z=LID_Z, servo=(0.0, 28.0, 10.0), battery=(0.0, -27.15), esc=(0.0, -16.0, LID_Z + 1.3), hinge=HINGE,
            shaft_front=True, horn_r=14.0, horn_rest=180.0, lift=27.0, wheel_d=26.0, wheel_w=7.0, battery_across=True, esc_across=True, from_below=True,
            screws=((40.6, 18.4), (-40.6, 18.4), (27.0, -32.0), (-27.0, -32.0)))
LID_TOP = LID_Z + CORE.lid_t
FIT, RUN, WALL, BLEND = CORE.fit, CORE.run, CORE.wall, CORE.blend
UNDER_GAP = 0.5                   # keeps the panel's edges off the rounded corners of its bed
UNDER_V = PANEL_V - PANEL_T - UNDER_GAP       # what lies under the panel ends here
SWITCH = (-14.0, -14.0)
LEVER_X = (CORE.horn_x[1] + 0.5, CORE.horn_x[1] + 3.0)
LEVER_ROOT = 4.4

# ------------------------------------------------------------------------------------------------ tub and lid
NOSE = 1.0                        # the lip's blunt edge
TOE_Z = CORE.deck + 1.6           # flat top of the front wall
TOE_Y = slope_y(TOE_Z, UNDER_V)
RAIL_Y = slope_y(CORE.belly + 2.4)          # front end of the rails
LID_FRONT = slope_y(LID_TOP, UNDER_V) - 0.6
SLOT_X = (CORE.horn_x[0] - 1.0, LEVER_X[1] + 1.0)
SLOT_Y = 5.0
WIRE_WAY = (-7.0, 7.0, -3.0, 3.0)      # hole in the lid for the leads to the board on the lid

# ------------------------------------------------------------------------------------------------ shell
BLOCK = 3.9                       # half width of the shell's screw pillars
LOADED = 9.0                      # corners this near to a screw are rounded at every height
PILLAR_Y = 14.5                   # rear end of the front pillars, solid out to the facet
BLUNT = 1.2                       # height of the shell's front end
CHEEK_DROP = 11.0                 # from the hinge down to the cheek's inner bottom edge
RIDGE = 3.2                       # depth of the bar under the front edge of the top
SCREW_L = 25.0
SW_WINDOW, SW_POST, SW_HOLE, TAP_R = (11.3, 6.5), 2.3, 7.5, 0.8
SW_POST_L = 6.2

MINT, SHADE = "#2fe0b8", "#17a085"
