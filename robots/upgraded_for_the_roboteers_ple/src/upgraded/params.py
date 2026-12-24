"""Upgraded for the Roboteers Pleasure, masters and relations (mm, deg). X robot right, Y forward with Y = 0 at the wheel axle, Z up, floor Z = 0.

PHOTO values come from one camera solve over AWS 66 and AWS 67 (16 matched points, 3 px mean error), scaled to 102 mm width.
The plough is cut by three planes: the front facet and two corner facets. The gear's centre plane is GEAR_X.
"""
import math

from robot.cad.servo_lifter import Core

# ------------------------------------------------------------------------------------------------ body
HALF_W, REAR_Y = 51.0, -12.5
LIP_Y, LIP_Z = 69.0, 0.4
FRONT_HW, CORNER_Y = 21.5, 55.9   # PHOTO: half width of the front facet; where the corner facets meet the sides
FRONT_TAN, CORNER_TAN = 0.77, 1.1 # PHOTO: slopes of the facets
BLUNT = 1.0                       # height of the lip's front edge
LIP_L = 7.0                       # the lip reaches down to the floor this far back
LID_Z = 17.3
TOWER = 6.5, 31.7                 # PHOTO: half width of the gear tower's flat top, its height
VALLEY = 22.5, 20.1               # PHOTO: bottom of the V notches (x, z)
PEAK_Z = 22.2                     # PHOTO: crest at the sides
CREST = 2.2                       # width of the crown's edge beside the tower
FLARE = 55.5, 10.5, 52.5, 24.0    # PHOTO: the sides swell ahead of the wheels: to x at height z, x at the bottom, length
FLARE_ROOT = 1.0                  # the swelling starts this deep in the side, which leans inwards by 1.8 degrees

# ------------------------------------------------------------------------------------------------ geared arm
GEAR_X, GEAR_W, SIDE_GAP = -2.5, 6.0, 0.6
AXLE_Y, AXLE_Z, AXLE_D = 29.1, 28.4, 3.0     # PHOTO: the nut on the tower
MODULE, TEETH_GEAR, TEETH_PINION = 1.5, 21, 9
PRESSURE, SHIFT, ADDENDUM, BACKLASH = 25.0, 0.2, 0.75, 0.25   # the small pinion's teeth are shifted out, the gear's in
CENTRES = MODULE * (TEETH_GEAR + TEETH_PINION) / 2
PINION_Y = 16.7
PINION_Z = AXLE_Z - math.sqrt(CENTRES ** 2 - (AXLE_Y - PINION_Y) ** 2)
GEAR_R = MODULE * (TEETH_GEAR / 2 + ADDENDUM - SHIFT)
PINION_R = MODULE * (TEETH_PINION / 2 + ADDENDUM + SHIFT)
RATIO = TEETH_GEAR / TEETH_PINION
REST, SWING = 172.0, 84.0         # PHOTO: the arm's root lies back over the lid at rest (0 = front, over the top); travel
ELBOW, BEND, BAR_L = 31.0, 130.0, 33.0        # PHOTO: axle to elbow; direction and length of the bar from there
ARM_W = 5.0, 3.2                  # half widths at root and head
HEAD = 14.0, 3.5                  # PHOTO: T head: half length, half thickness
PLAY, PRESS = 0.1, 0.03

# ------------------------------------------------------------------------------------------------ works
WHEEL_D = 24.0
SERVO_X = GEAR_X - GEAR_W / 2 - 0.25 - 22.7 / 2       # CAT servo_cs07: 22.7 deep
CORE = Core(half_w=HALF_W - 0.4, rear_y=REAR_Y, lid_z=LID_Z, servo=(SERVO_X, PINION_Y, PINION_Z), battery=(18.0, 17.35), battery_across=True, esc=(18.2, 36.25), esc_across=True,
            hinge=(AXLE_Y, AXLE_Z),
            wheel_d=WHEEL_D, wheel_w=8.0, esc_id="malenki_nano", screws=((8.5, -8.6), (-8.5, -8.6), (36.0, 37.5), (-36.0, 37.5)))
LID_TOP = LID_Z + CORE.lid_t
FIT, RUN, WALL, BLEND = CORE.fit, CORE.run, CORE.wall, CORE.blend
NOSE_Y = CORE.esc[1] + CORE.esc_size[0] / 2 + CORE.snug      # the plough is solid from the board's front stop
NOSE_SIDE = 34.0                  # and from here on beside the works
SLOT_X = GEAR_X - GEAR_W / 2 - RUN, GEAR_X + GEAR_W / 2 + RUN
SLOT_Y, SLOT_Z = PINION_Y - PINION_R - RUN, AXLE_Z - GEAR_R - RUN
PACK_X = CORE.battery[0] - CORE.battery_size[1] / 2 - CORE.snug       # left inner stop of the pack; the slot's right wall is flush with it
STOP_Y = 3.0                      # the motors' stops reach the rear wall from here
BOARD_STOP = 1.6                  # the board's stops over its foam, as the core draws them
SLOT_BACK = 0.7, 1.05             # wall behind the slot: gap to the pinion, thickness; both small, as the lid's two posts stand behind it
LEDGE = 0.01                      # finds the edges at the height of the servo's forks
SWITCH = (-38.5, 18.5)            # its outer post clears the side wall, which leans in towards the front, its inner one the servo
SW_WINDOW, SW_POST, SW_HOLE, TAP_R, SW_POST_L = (11.3, 6.5), 2.1, 7.5, 0.8, 6.2

# ------------------------------------------------------------------------------------------------ hood
BASE_T = 1.2                      # plate that lies on the lid
BASE_BACK = 14.0                  # plate behind the plough skin
CREST_SIDE = 1.1                  # the crown's edge is narrower at the sides, clear of the screw heads
FOOT_R, UPRIGHT_R = 1.3, 1.45     # foot of the crown; upright inside corners are rounder, so that the two fillets meet cleanly
EDGE_T = 1.0                      # the front edge is cut upright below this height: no knife edge on the lid
CHEEK_T = TOWER[0] - GEAR_W / 2 - SIDE_GAP    # bearing cheeks: flush with the sides of the tower
CHEEK_BACK, CHEEK_Z = 20.0, 23.0  # their rear face and its height; from there the top slants up to the tower
TOWER_BACK = 1.0                  # the flat top of the tower reaches this far behind the crown
BOSS_R = 2.5                      # ring round the axle that swells out of the facet
SHOULDER_Z = 27.1                 # the crown meets the tower here, so that the axle's bore comes out of the tower's sides behind it
BRIDGE = -0.8                     # rear end of the hood, behind the gear
BRIDGE_HW = 9.5                   # half width of the plate round the gear
STEP = 0.05                       # walk along the crown's edge
LINK = (6.5, 2.4)                 # screws that hold the bridge on two posts of the lid: to both sides of the gear, clear of the arm at rest; y
LONG = 6.0                        # screws through hood and lid
STRIP = 2.5, 15.0, 2.0, 0.25      # PHOTO: clear strips on the facets: up the slope from, to, side margin, thickness

BLACK, DARK, WHITE, CLEAR = "#17191b", "#24272a", "#f1f1ec", "#aab4c4"
