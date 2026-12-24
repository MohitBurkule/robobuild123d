"""Hot Flip masters and relations (mm, deg). X robot right, Y forward with Y = 0 at the wheel axle, Z up, floor Z = 0.

PHOTO values come from the AWS 71 photo: camera and corner points solved together in one least squares (robot mirrored about X = 0),
corners within 3 px of 1875, scaled to 97 mm overall width. In plan the body is a narrow lip as wide as the panel, then flares to
twice that width at the wheels. Each side has an upright plate, a front facet and a roof facet; the shell carries them all down to the belly.
The flipper is one bent panel, top and slope, that hinges at the rear of the top. The works come from robot/cad/servo_lifter.py.
"""
import math

from robot.cad.servo_lifter import Core

# ------------------------------------------------------------------------------------------------ masters
LIP_Y, LIP_Z = 71.0, 0.4          # lip ahead of the axle
HALF_W, MID_HW = 48.5, 24.1       # PHOTO: half widths of body and middle section
TOP_Z, WAIST_Z = 58.8, 29.6       # PHOTO: flat top; edge between side plate and roof facet
TOP_Y = LIP_Y - 57.0              # PHOTO: front edge of the top
SIDE_Y = LIP_Y - 42.8             # PHOTO: front corner of the side plate on the floor
FOOT_Y, REAR_Y = LIP_Y - 86.6, LIP_Y - 98.5      # PHOTO: rear corners of the side plate, on the floor and at the waist
SHELL_T = 1.3
RAIL_W = 2.3                      # PHOTO: rails beside the panel
PANEL_T, PANEL_GAP = 2.4, 0.6     # panel; its running gap to the rails
PANEL_HW = MID_HW - RAIL_W - PANEL_GAP

A = math.atan2(TOP_Z - LIP_Z, LIP_Y - TOP_Y)
TAN, SIN, COS = math.tan(A), math.sin(A), math.cos(A)


def on_slope(s, v=0.0):
    """(y, z) at s down the slope from the top's edge and v out of the panel's face."""
    return TOP_Y + s * COS + v * SIN, TOP_Z - s * SIN + v * COS


def slope_y(z, v=0.0):
    return TOP_Y + (TOP_Z - z + v / COS) / TAN


# ------------------------------------------------------------------------------------------------ hinge
KNUCKLE_R = 3.4                   # the panel's rear end is its knuckle, flush with top and rear
HINGE = REAR_Y + KNUCKLE_R, TOP_Z - KNUCKLE_R
PIN_D, PLAY, PRESS = 3.0, 0.1, 0.03
SEAT_L = 9.0                      # the dowel reaches this far into the knuckle

# ------------------------------------------------------------------------------------------------ works
LID_Z = 19.0
CORE = Core(half_w=HALF_W - SHELL_T + 1.5, rear_y=FOOT_Y + 0.85, lid_z=LID_Z, servo=(5.0, 34.2, 10.0), battery=(-17.2, 24.0), esc=(-12.0, 4.6, LID_Z + 1.3), hinge=HINGE,
            shaft_front=True, horn_r=18.0, horn_rest=180.0, lift=24.0, wheel_d=24.0, wheel_w=7.0, esc_across=True, from_below=True,
            screws=((35.0, 17.6), (-35.0, 17.6), (31.0, -11.3), (-31.0, -11.3)))
LID_TOP = LID_Z + CORE.lid_t
FIT, RUN, WALL, BLEND = CORE.fit, CORE.run, CORE.wall, CORE.blend
UNDER_GAP = 0.5
UNDER_V = -PANEL_T - UNDER_GAP    # what lies under the panel ends here
LEVER_X = (CORE.horn_x[1] + 0.5, CORE.horn_x[1] + 3.0)
LEVER_ROOT = 6.0

# ------------------------------------------------------------------------------------------------ tub and lid: upright walls inside the shell
CLEAR = 1.5                       # from tub and lid to the shell's front facets
JOG_Y = 44.5                      # from here forward they stay between the shell's rails
NOSE = 1.0                        # the lip's blunt edge
TOE_Z = CORE.deck + 1.6           # flat top of the front wall
TOE_Y = slope_y(TOE_Z, UNDER_V)
TUB_HW, TOE_HW = CORE.well_x1, PANEL_HW
LID_FRONT = slope_y(LID_TOP, UNDER_V) - 0.6
SLOT_X = (CORE.horn_x[0] - 1.0, LEVER_X[1] + 1.0)
SLOT_Y = -2.5, CORE.servo[1] - CORE.horn_r - 1.3      # the lever's part of the slot, from where the horn joins it; no wire fits beside the lever
WIRE_WAYS = (-4.0, 4.0, -12.5, -7.0), (7.0, 13.5, -5.0, 3.0), (-80.0, -27.0, 24.5, 32.0)      # through the lid: motor and servo leads, pack leads out of the left edge

# ------------------------------------------------------------------------------------------------ shell
SKIRT_Z = 1.2                     # lower edge of the shell
REAR_FOOT = 4.0                   # and of its rear wall, clear of the tub
RIM = 4.2                         # depth of the solid rails under the panel's face
CHEEK_Z, CHEEK_Y = TOP_Z - 11.0, HINGE[0] + 6.0        # the corners round the hinge pins are solid down and forward to here
LEDGE_Z = LID_TOP + 5.0           # top of the ledges that hold the inserts
LOADED = 9.0                      # tub corners this near to a screw are rounded at every height
LEDGE = 3.9                       # half width of a ledge round its screw
BLUNT = 1.2                       # height of the rails' front end
SCREW_L = 22.0
SWITCH = (-9.0, 37.0)             # x, z on the rear wall
SW_WINDOW, SW_POST, SW_HOLE, TAP_R = (11.3, 6.5), 2.3, 7.5, 0.8
SW_POST_L = 6.2
PORTS = ((LIP_Y - 16.0, 6.6), 2.2), ((LIP_Y - 86.0, 52.3), 2.0)       # PHOTO: round holes in front and roof facet: (y, z), radius

MINT, SHADE = "#2fe0b8", "#17a085"
