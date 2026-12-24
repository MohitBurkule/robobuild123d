"""Mini E master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, z = 0 on the axles.

Solved from the AWS 72 and AWS 76 photos together (17 marked corners each, left/right symmetric, both cameras free; rms about
2 px in 1000). The photos give no scale: the box is taken as 98 mm wide, right for the 4 inch cube it was built for.
"""
from robot.cad.clamshell import Box, Motor

RUN = 1.3                          # running clearance round a tyre
WHEEL_R, WHEEL_W = 13.0, 10.0      # the tyre stands a few mm proud of the lid
AXLE_Y = -3.0

# ---- box
HALF_W = 49.0
FRONT_Y = 33.9
SIDE_REAR_Y, REAR_Y = -26.7, -35.0            # the rear edge is bowed: side corners and the middle
Z0, Z1 = 2.0 - WHEEL_R, 22.5 - WHEEL_R        # belly 2 mm off the floor
CORNER_REAR = 6.0                             # the bowed rear turns round into the sides
EDGE_X, EDGE_Z = 4.4, 3.8                     # bevel along both sides of the top, also on the bumper's corners
WALL = 2.0
OUT_WALL = 2.6                                # wall outside each wheel
WHEEL_X = HALF_W - OUT_WALL - RUN - WHEEL_W / 2
WELL_X0 = WHEEL_X - WHEEL_W / 2 - RUN
WELL_X1 = HALF_W - OUT_WALL
WELL_HY = WHEEL_R + RUN
BAY_X = HALF_W - EDGE_X - WALL                # the lid ends inside the bevel
CORNER_R = 1.5

MOTORS = [Motor("m", AXLE_Y, WELL_X0 - WALL)]
BATTERY = Box("lipo_2s_180", -13.0, 14.2)
ESC = Box("malenki_nano", 16.4, 14.2)
SWITCH = Box("switch_slide_12x4", 0.0, -21.0)
REAR_TURN = 10.9                              # the rear screw columns stand square to the bowed wall behind them
LID_SCREWS = [(31.8, 20.9), (-31.8, 20.9), (28.4, -27.4, REAR_TURN), (-28.4, -27.4, -REAR_TURN)]

# ---- front plate: one bent aluminium sheet, screwed to the box front
PLATE_T, BEND_R = 1.5, 1.6
FACE_Y = FRONT_Y + PLATE_T
BEND_Z = 12.9 - WHEEL_R                       # bumper above, skirt below
TIP = (50.0, 1.4 - WHEEL_R)                   # (y, z) of the skirt's upper edge; the lower one clears the floor by 0.3
TIP_X = 47.5                                  # half width of that edge, where the folded-back corners start
EAR = (58.0, 37.6, 1.8 - WHEEL_R)             # outer point of a folded-back corner
SCREW_X, SCREW_Z = 24.2, 18.5 - WHEEL_R
KEEP_T = 1.2                                  # thinnest wall left under the bevel outside a wheel window
SCREW_LEN, SCREW_DEPTH = 10, 10.4               # slotted M3, and how far the printed columns behind reach back
RELIEF = 1.2                                  # the bend stops this far short of the sides, clear of the corner folds
BEND_RUN = 3.0                                # the corners start this far down the skirt
SHEET_ROOM = 2 * HALF_W                       # bigger than the folded sheet: where its skins are cut out
SAME_LINE = 0.1                               # sine of the angle under which an edge counts as a fold line

# ---- the name on the bumper, between the screws
NAME, NAME_H = "M I N I  E", 6.8                  # font size: capitals about 5 mm high
NAME_Z = SCREW_Z
FILM_T = 0.1
WHEEL_COLOR = "#4b494d"                        # worn grey rubber; no light comes through it in the photos
PEN_R = 0.15                                  # corners of the letters
