"""Master dimensions of ONE Little Syte (the entry is two identical robots sharing 150 g), mm and degrees.

Shape numbers marked [photo] come from a 3D camera solve over the six robot views in reference/ (see MEASURED.md),
scaled so the wedge is 101 mm wide. Frame: +x robot right, +y forward, z = 0 floor, y = 0 wheel axle.
"""

from math import cos, radians, sin, tan

# --- wedge print ------------------------------------------------------------------------------------------------
WIDTH = 101.0  # [photo] wedge and guard outer width
AXLE_TO_LIP = 78.0  # [photo]
SLOPE = 17.8  # [photo] wedge plate to floor
PLATE_T = 1.8
TOE_T = 4.1  # the plate is this thick where the guards take over, to stand a hit on the lip
LIP_GAP = 0.2  # floor to the lip, the robot's front skid
LIP_EDGE = 1.15  # blunt height of the lip edge
WALL_S = 50.5  # [photo] front wall, distance up the plate from the lip
WALL_T = 1.8
EAR_H = 24.3  # [photo] ear tip above the plate, square to it (so the wall leans forward)
SCOOP_R = 6.0  # [photo] fillet between plate and wall
DECK_Z = 24.3  # [photo] flat deck behind the wall; its front edge makes the V
DECK_T = 1.4
DECK_W = 70.0  # [photo]
DECK_REAR = 13.6  # [photo] y of the deck's rear edge
TAB_L = 7.5  # two flat tabs behind the wall hook under the chassis lugs
TAB_W = 11.0
TAB_T = 1.8
SKIRT_T = 1.2  # skirt under the deck's rear edge: hides battery and ESC from the open bay
SKIRT_HALF = 24.0

# --- switch on the deck [photo] -----------------------------------------------------------------------------------
SWITCH_X, SWITCH_Y = -0.5, 7.3
BUMP_X = (-14.0, 12.0)  # deck bump that carries the switch
BUMP_REAR = -1.5

# --- wheels and drive ---------------------------------------------------------------------------------------------
WHEEL_R = 15.0  # [photo]
WHEEL_W = 8.0  # [photo]
WHEEL_X = 41.4  # [photo] wheel centre plane
TREAD_N = 36  # [photo] ribs round the tyre
TREAD_H = 0.8
HUB_R = 11.5
MOTOR_X = 23.6  # gearmotor origin; the end stop on its gearbox face sits just inside the wheel
RUN_GAP = 1.1  # anything next to a turning wheel

# --- chassis print ------------------------------------------------------------------------------------------------
CLEAR = 1.5  # floor to chassis
FLOOR_T = 1.2
GUARD_T = 2.2  # [photo]
NOSE = 16.2  # guards start this far behind the lip, under the thick toe
SEAT_L = 1.2  # the toe rests on them over this length
GUARD_Y, GUARD_Z, GUARD_R = -1.0, 13.2, 12.2  # [photo] round tail of the side guard
FLOOR_FRONT = 55.0
TOE_FRONT, TOE_IN = AXLE_TO_LIP - NOSE - 2 * SEAT_L, 38.0  # the floor's front corners run on round the wedge screw bosses
WALL = 1.4
FILLET = 1.2  # inside corners that carry load
REAR_Y = -8.0  # [photo] rear wall, outer face
REAR_Z = 22.0  # [photo]
FIT = 0.2  # printed pocket clearance per side

# --- screws -------------------------------------------------------------------------------------------------------
SCREW_X = 45.0  # [photo]
SCREW_S = 24.0  # [photo] up the plate from the lip
BOSS_R = 3.3

# --- relations ----------------------------------------------------------------------------------------------------
A = radians(SLOPE)
HALF = WIDTH / 2
GUARD_IN = HALF - GUARD_T
FLOOR_Z = CLEAR + FLOOR_T
AXLE_Z = WHEEL_R


def on_plate(s, h=0.0):
    """(y, z) of the point `s` up the wedge plate from the lip and `h` above its top face."""
    return AXLE_TO_LIP - s * cos(A) + h * sin(A), LIP_EDGE + s * sin(A) + h * cos(A)


def plate_z(y, h=0.0):
    """z at `y` of the plane parallel to the wedge plate, `h` above its top face."""
    return LIP_EDGE + (AXLE_TO_LIP - y) * tan(A) + h / cos(A)


TAB_Y1, TAB_TOP = on_plate(WALL_S + WALL_T)  # where the tabs leave the wall
TAB_Y0 = TAB_Y1 - TAB_L
TOE_S = (NOSE + SEAT_L - TOE_T * sin(A)) / cos(A)  # the thick toe ends this far up the plate, just past the guard noses
