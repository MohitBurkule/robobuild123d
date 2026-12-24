"""Speed Demon: named dimensions in mm. X robot's right, Y forward, Z up, floor at Z = 0.

PHOTO numbers come from the three-photo camera solve in reference/cameras.json. Its free scale is set by the old AWS
rule (4 inch cube): the side guards are 100 mm apart over their outer faces.
"""
import math

from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, MotorFace, Pack

# ================================================================================================= PHOTO
GUARD_YZ = ((-29.5, 1.1), (43.2, 1.1), (43.4, 12.1), (26.7, 21.7), (-30.6, 21.7), (-34.2, 19.0), (-34.2, 8.2))
BODY_X = 34.0                                   # printed box between the wheels
BODY_Y0 = -30.4                                 # and its rear face
GUARD_X = BODY_X + 16.0                         # outer face of the clear side guards
BODY_TOP = 25.0                                 # top of the clear cover
FACE_TOP = (29.0, 28.0)                         # (y, z) of the face plate's upper and lower edge
FACE_TOE = (53.6, 2.0)
FACE_X = ((0.0, 42.3), (0.45, 48.3), (0.77, 48.3), (1.0, 37.8))     # half width at a fraction of the way down
FACE_SCREW_X, FACE_SCREW_S = 15.2, 0.62         # three screws in the row of teeth
WHEEL_Y = {"f": 18.6, "b": -21.5}
WHEEL_D, WHEEL_X0, WHEEL_W = 26.0, BODY_X + 1.8, 9.6
RINGS = 3                                       # O-rings on every wheel
MID_Y, MID_W, MID_TOP = -1.4, 12.0, 18.3        # white block between the wheels
MID_SCREW = (-1.9, 9.8)                         # (y, z) of the guard screws
NOSE_SCREW = (37.8, 5.6)
NOSE_TOP = 11.0                                 # white corner block ahead of the front wheel
COVER_SCREW_X = BODY_X - 3.8
COVER_SCREWS = tuple((COVER_SCREW_X, y) for y in (20.4, 8.2, -19.0))
WINDOW_X, WINDOW_Y = 9.0, 4.0                   # opening over the red power link, open towards the face plate

# ================================================================================================= CHOSEN
# bought parts, by catalogue id; swap one here and the box, the cradle and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
RECEIVER = "malenki_nano"
POWER_LINK = "link_jst_rcy"
BELLY = 1.5
FLOOR_T = 1.6
WALL = 1.6
FACE_T, GUARD_T, COVER_T = 2.0, 1.5, 1.0
FILM_T = 0.5                                    # printed film in front of the face plate and on the cover, under the screw heads
FIT = 0.1
FIL = 1.1                                       # inside corners of the prints
FUSE = 0.4
TALL = 60.0

# ================================================================================================= RELATIONS
FLOOR_Z = BELLY + FLOOR_T
TOP_Z = BODY_TOP - COVER_T                      # top of the printed box
IN_X = BODY_X - WALL
AXLE_Z = WHEEL_D / 2
WHEEL_X = WHEEL_X0 + WHEEL_W / 2
GUARD_IN = GUARD_X - GUARD_T
BLOCK_X = GUARD_IN - FIT                        # outer face of the blocks that carry the guards

# ---- face plate: s runs down the slope from its upper edge, n points into the robot
_dy, _dz = FACE_TOE[0] - FACE_TOP[0], FACE_TOE[1] - FACE_TOP[1]
FACE_L = math.hypot(_dy, _dz)
S_DIR = (_dy / FACE_L, _dz / FACE_L)
N_DIR = (S_DIR[1], -S_DIR[0])
FACE_DEG = math.degrees(math.atan2(-_dz, _dy))


def face(s, n=0.0):
    """(y, z) of a point s down the face plate and n behind its front."""
    return (FACE_TOP[0] + s * S_DIR[0] + n * N_DIR[0], FACE_TOP[1] + s * S_DIR[1] + n * N_DIR[1])


def back_y(z, n=FACE_T):
    """y of the plane n behind the front of the face plate, at height z."""
    y0, z0 = face(0, n)
    return y0 + (z - z0) * S_DIR[0] / S_DIR[1]


NOSE_Y = 49.0                                   # blunt toe of the print behind the face plate
TOE_IN = 45.0                                   # cavity ends here, the toe ahead of it is solid
LIP_Y = 24.2                                    # where the box's roof starts to drop under the cover's lip
ROOF_R = 1.2                                    # round edge of the roof inside the cover's fold
LIP_L = 4.2                                     # flat length of the lip
SHELF_Z = 20.4                                  # roof ahead of the lip, up to the face plate
CORNER_Y0 = WHEEL_Y["f"] + WHEEL_D / 2 + 1.4

# ---- motor, bolted through the box wall by its two face screws
MOT = Gearmotor.of(MOTOR)
MOTOR_X = MotorFace.x_at_wall(MOT, BODY_X, WALL, 0.05)
BORE_FIT = 0.05
BUSH_ROOM = 2 * FIT                             # round the bush where it stands in the wall
M16_CLEAR, M16_CSK_D, M16_CSK_DEPTH = 1.8, 3.3, 0.75

# ---- wheel
CORD_R = 1.6
TYRE_BASE = 0.8
HUB_R = WHEEL_D / 2 - 2 * CORD_R + 0.7
RIM_T, WEB_T, BOSS_R = 1.3, 1.8, 3.6
BORE_X = MOTOR_X + MOT.tip + 0.3                # blind end of the D bore, |x|
NUT_AF, NUT_H = 4.0, 1.5                        # hexagon on the hub's face, as in the photos

GAP = 0.15                                      # round what a print holds

# ---- M2 hardware
M2_CLEAR = 2.4
BTN_D, BTN_H = fc.head(2.0, "button")
CSK_D, CSK_H = fc.head(2.0, "csk")
CSK_SEAT_D = 4.4
INSERT_L, BORE_D, R_BOSS = 3.0, 3.0, 3.2
MOTOR_OUT = MOTOR_X + MOT.tip - (COVER_SCREW_X - R_BOSS) + GAP      # a motor slides in until its shaft can lift past the cover's bosses
MOTOR_BACK = 2.6                                # and the front ones this far back
ROOM = 1.2                                      # bore beyond the insert for the screw's tip
SCREW_L = 5

# ---- electronics, under one printed cradle that is screwed down from the belly
BAT_PACK, LINK_YAW = Pack.of(BATTERY), -90
BAT, RX, LINK = BAT_PACK.size, Pack.of(RECEIVER).size, Pack.of(POWER_LINK, LINK_YAW).size
CR_WALL = 1.2
CR_Y0 = WHEEL_Y["b"] + MOT.width / 2 + 0.4              # just ahead of the rear motors
BAY_Y = CR_Y0 + CR_WALL + GAP + BAT[1] / 2
CR_X = IN_X - FIL - 2 * FIT                     # stays clear of the rounded foot of the box walls
BAT_X = -(CR_X - GAP - BAT[0] / 2)              # its left end stops at the box wall
RX_X = (BAT_X + BAT[0] / 2 + IN_X) / 2            # midway between battery and wall: its leads leave at both ends
CR_CEIL = FLOOR_Z + BAT[2] + GAP + FIL          # headroom for the round roots of the hanging walls
CR_TOP = CR_CEIL + CR_WALL
STUB, STUB_X = 6.0, 5.2                                      # length of the hanging walls round the battery
CH_Y0 = BAY_Y + BAT[1] / 2 + GAP                # chimney of the power link starts at the battery's front wall
LINK_Y = CH_Y0 + CR_WALL + GAP + LINK[1] / 2
LINK_BOTTOM, LINK_HALF = FLOOR_Z + 1.9, 6.5     # catalogue: housing runs 6.5 below its centre
LINK_TOP = LINK_BOTTOM + 20.0
CH_TOP = 21.5
POST_X, POST_Y = 22.6, CH_Y0 + 4.2
DECK_X = POST_X + R_BOSS                        # passes the cover bosses on its way out
UNNOTCH = 1.15                                  # run per rise of a rib's side: under 45 degrees to the deck
CR_FOOT = 0.1                                   # cradle walls end this far above the floor
