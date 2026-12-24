"""Master dimensions of ONE Goobers robot (the entry is two identical robots sharing 150 g), mm and degrees.

Numbers marked [photo] come from a joint camera solve over the four robot views in reference/ (tools/photo_solve.py, see
MEASURED.md), scaled so the wheels are 30 mm. Frame: +x robot right, +y forward, z = 0 floor, y = 0 wheel axle.
"""

from robot.cad.chassis import Gearmotor, MotorSeat, Pack, Plan

# --- bought parts, by catalogue id; swap one here and the tub, the lid and the spec follow (robot/cad/chassis) ----------
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
ESC = "bbb_malenki_nano"

# --- tub plan, half outline from the lip to the rear corner ----------------------------------------------------------
LIP_X = 28.5  # [photo]
LIP_Y = 63.2  # [photo 63.7] blunted 0.5 mm so the edge prints
BEND_X, BEND_Y = 41.6, 13.0  # [photo] side stops flaring here
OUTER_X, OUTER_Y = 42.3, -5.1  # [photo] widest point, start of the rear corner cut
REAR_X, REAR_Y = 34.2, -14.0  # [photo] end of the rear corner cut
REAR_BOW = 3.2  # [photo] the rear edge curves back this much in the middle

# --- tub heights ------------------------------------------------------------------------------------------------------
LIP_GAP = 0.15  # floor to the lip, the robot's front skid
LIP_EDGE = 1.1  # top of the blunt lip edge
RIM_Z = 18.7  # [photo] top of the tub wall from the bend back
CLEAR = 1.4  # [photo] floor to tub
TOE = 13.0  # length over which the underside drops to the lip
FLOOR_T = 1.2
WALL_T = 2.4  # wide enough that the lid stands on it
BAND_T = 1.8  # plate behind the front band
FILLET = 1.2
CORNER = 1.35  # upright inside corners; larger than the floor fillet they meet

# --- lid --------------------------------------------------------------------------------------------------------------
FRONT_X, FRONT_Y, FRONT_Z = 31.0, 45.5, 8.6  # [photo] front corner of the ribbed panel (top face)
LID_BEND_X = 40.5  # [photo]
LID_IN = 0.3  # lid edge inside the tub edge behind the bend
DECK_Z = 23.4  # [photo]
LID_T = 1.6
SKIRT_T = 1.6
SEAT = 0.05  # lid to tub
RIB_N, RIB_DEEP, RIB_R = 16, 0.3, 1.4  # [photo] washboard on the slope

# --- pads on the slope [photo] ------------------------------------------------------------------------------------------
PAD_X, PAD_W, PAD_T = 20.8, 13.3, 4.2
PAD_FRONT, PAD_TOP = 16.0, 28.0
PAD_R = 2.2

# --- name label on the deck [photo], the "ROBOT" one of the pair -------------------------------------------------------------
LABEL_X, LABEL_Y, LABEL_W, LABEL_H, LABEL_R = 1.7, -4.2, 29.0, 13.6, 3.0
LABEL_T, INK_T = 0.15, 0.05
TEXT, TEXT_H = "ROBOT", 7.0

# --- switch [photo] -------------------------------------------------------------------------------------------------------
SWITCH_X, SWITCH_Y = 24.4, -10.9
SWITCH = (11.8, 3.8, 4.0)
SWITCH_SLOT = 14.0  # [photo] glue blob to glue blob
SWITCH_PROUD = 0.0  # body flush with the deck, only the lever stands up

# --- wheels and drive -----------------------------------------------------------------------------------------------------
WHEEL_R = 15.0  # sets the scale of every [photo] number
WHEEL_W = 8.6  # [photo]
WHEEL_X = 48.7  # [photo] wheel centre plane
HUB_R = 12.6  # [photo]
MOTOR_ROOM = 0.36  # gearbox face to the tub wall
RUN_GAP = 1.0
RELIEF_R = 1.05  # round relief where a square bought part needs a square pocket corner
FIT = 0.2  # printed pocket clearance per side

# --- screws ---------------------------------------------------------------------------------------------------------------
SCREW_X, SCREW_Y = 34.6, -8.5  # [photo 35.9, -7.2] moved 1.8 mm so the post clears the gearbox
TOE_SCREW_X, TOE_SCREW_Y = 24.0, 28.0  # hidden front pair, driven from underneath; the lid is high enough here to round the boss into it
BOSS_R = 3.3

# --- electronics, along the middle ------------------------------------------------------------------------------------------
BAT_Y = 9.6
ESC_Y = 30.4

# --- relations --------------------------------------------------------------------------------------------------------------
AXLE_Z = WHEEL_R
FLOOR_Z = CLEAR + FLOOR_T
TUB_PLAN = Plan(((REAR_X, REAR_Y, 0), (OUTER_X, OUTER_Y, 0), (BEND_X, BEND_Y, 0), (LIP_X, LIP_Y, 0)), REAR_BOW)
LID_PLAN = Plan(((REAR_X - LID_IN, REAR_Y + LID_IN, 0), (OUTER_X - LID_IN, OUTER_Y, 0), (LID_BEND_X, BEND_Y, 0), (FRONT_X, FRONT_Y, 0)),
                REAR_BOW)
MOT = Gearmotor.of(MOTOR, standing=True, roll=90)
MOTOR_X = round(MotorSeat.x_at_wall(MOT, TUB_PLAN.half_width(MOT.width / 2), WALL_T, MOTOR_ROOM), 1)
BATTERY_BOX = Pack.of(BATTERY).at(0, BAT_Y, FLOOR_Z)
ESC_BOX = Pack.of(ESC).at(0, ESC_Y, FLOOR_Z)
TUB_SLOPE = (RIM_Z - LIP_EDGE) / (LIP_Y - BEND_Y)
LID_SLOPE = (DECK_Z - FRONT_Z) / (FRONT_Y - BEND_Y)


def tub_z(y):
    """Top of the tub rim and front band at `y`."""
    return min(RIM_Z, LIP_EDGE + (LIP_Y - y) * TUB_SLOPE)


def lid_z(y):
    """Top of the lid at `y`."""
    return min(DECK_Z, FRONT_Z + (FRONT_Y - y) * LID_SLOPE)


def corner_posts(room=200.0):
    """Rectangles (x0, x1, y0, y1) round the rear screws, right and left, that run on past the corners behind them."""
    side, front = SCREW_X - BOSS_R, SCREW_Y + BOSS_R
    return (side, room, -room, front), (-room, -side, -room, front)
