"""Mini E master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, z = 0 on the axles.

Solved from the AWS 72 and AWS 76 photos together (17 marked corners each, left/right symmetric, both cameras free; rms about
2 px in 1000). The photos give no scale: the box is taken as 98 mm wide, right for the 4 inch cube it was built for.
"""
from robot.cad.chassis import Gearmotor, Pack, Plan
from robot.cad.clamshell import Motor

# ---- bought parts by catalogue id: swap one and the tub, the lid and the spec follow
MOTOR = "bbb_n10_600rpm"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"
SWITCH = "switch_slide_12x4"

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
FLOOR_T = 1.6
LID_T = 2.0
OUT_WALL = 2.6                                # wall outside each wheel
CORNER_R = 1.5                                # upright corners of the room, the lid and the wheel wells
FIT = 0.1                                     # printed pocket to a bought part, per side
LID_PLAY = 2 * FIT                            # lid to the walls it sinks between
SEAT_R = 1.4                                  # between the lid's seat and the walls; 1.25 to 1.35 break the kernel's cut

# ---- places: the electronics from above, the lid screws right-hand and mirrored
BATTERY_AT = (-13.0, 14.2)
ESC_AT = (16.4, 14.2)
SWITCH_AT = (0.0, -21.0)
SCREWS_AT = ((31.8, 20.9), (28.4, -27.4))
SWITCH_SLOT = (-3.0, 6.2, -2.2, 1.2)          # opening in the lid over the slider, from the middle of the switch
SWITCH_PLAY = FIT                             # switch to the lid

# ---- fittings
SADDLE = 2.0                                  # ribs under a motor
RIB = 1.4                                     # cradle walls, switch posts
CRADLE_UP = 2.0                               # the motor cradle ends this far above the axle
SHAFT_PLAY = 2 * FIT                          # slot in the wall round the gearbox's bushing
FENCE_T, FENCE_UP, FENCE_LAP = 1.2, 3.5, 6.5  # low walls round the corners of pack and board
PRESS_T, PRESS_L = 1.6, 11.0                  # lid ribs on pack and board
CLAMP_HALF = 1.0                              # half width of the lid rib along each motor
TONGUE_T = FENCE_T                            # root of the lid's tongues in the shaft slots

# ---- relations
WHEEL_X = HALF_W - OUT_WALL - RUN - WHEEL_W / 2
WELL_X0 = WHEEL_X - WHEEL_W / 2 - RUN
WELL_X1 = HALF_W - OUT_WALL
WELL_HY = WHEEL_R + RUN
FLOOR_Z, LID_Z = Z0 + FLOOR_T, Z1 - LID_T     # top of the floor, underside of the lid
MOT = Gearmotor.of(MOTOR)
DRIVE = Motor("m", AXLE_Y, WELL_X0 - WALL, MOTOR)
BATTERY_BOX = Pack.of(BATTERY).at(*BATTERY_AT, FLOOR_Z)
ESC_BOX = Pack.of(ESC).at(*ESC_AT, FLOOR_Z)
SWITCH_BOX = Pack.of(SWITCH).at(*SWITCH_AT, LID_Z - SWITCH_PLAY - Pack.of(SWITCH).size[2])
LID_SCREWS = tuple((s * x, y) for x, y in SCREWS_AT for s in (1, -1))
BOW = SIDE_REAR_Y - REAR_Y
BOW_R = (HALF_W ** 2 + BOW ** 2) / (2 * BOW)


def room_plan(inset):
    """Outline of what the lid closes, `inset` inside the outer walls: it ends at the bevel and steps in round the wheel wells."""
    x, well = HALF_W - EDGE_X - inset, WELL_X0 - inset
    y0, y1 = AXLE_Y - WELL_HY - inset, AXLE_Y + WELL_HY + inset
    out, notch = CORNER_R + WALL - inset, CORNER_R
    rear = REAR_Y + BOW_R - ((BOW_R - inset) ** 2 - x ** 2) ** 0.5
    return Plan(((x, rear, out), (x, y0, out), (well, y0, notch), (well, y1, notch), (x, y1, out), (x, FRONT_Y - inset, out)),
                bow=rear - REAR_Y - inset)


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
BORE_WALL = FENCE_T                           # plastic left behind the pilot hole of a front screw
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
