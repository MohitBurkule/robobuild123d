"""Named master dimensions (mm). Frame: +x robot right, +y front (plate), +z up, z = 0 floor, y = 0 between the axles.

`photo` = solved from the AWS 67 photo (tools/photo_cal.py, pose/photo_cal.json; scale from the 32 x 7 mm wheels).
Everything else is an engineering choice or derived from the masters.
Swap a bought part by its catalogue id: tray, lid, hubs and the spec follow (robot/cad/chassis).
"""

from math import cos, radians, sin

from robot.cad.chassis import Gearmotor, Pack

# ---- bought parts, by catalogue id
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
ESC_ID = "bbb_malenki_nano"
SWITCH = "switch_bbb_ant_rvrn2"
MOT, PACK, BOARD = Gearmotor.of(MOTOR), Pack.of(BATTERY), Pack.of(ESC_ID)

GAP = 0.25  # printed pocket clearance per side
SLIP = 0.1  # sliding fit per side
EPS = 1.0  # cutter overshoot
LAP = 0.01  # the hole tool overlaps its steps by this much

# ---- wheels (photo): four 32 x 7 mm wheels, black five-spoke hub, ribbed tyre, hub boss outboard
WHEEL_R, WHEEL_W = 16.0, 7.0
AXLE_Y = 32.8  # axles at +- this
WHEEL_OUT = 46.8
WHEEL_IN = WHEEL_OUT - WHEEL_W
HUB_BOSS = 1.5
TYRE_T = 2.6
RIM_T = 1.8
SPOKES = 5
SPOKE_W, SPOKE_T, SPOKE_R = 2.6, 3.0, 0.8
BOSS_R = 3.4
RIBS, RIB_DEPTH, RIB_CUT_W = 48, 0.5, 1.1  # tyre tread
SHAFT_D, SHAFT_FLAT = 2 * MOT.shaft_r, MOT.flat  # D-shaft: dia, flat distance from the axis
BORE_ALLOW = 0.05
PRESS = 0.1

# ---- carbon shell (photo)
SHELL_T = 1.5
TOP = 32.7
DECK_HX = 37.7  # between the wheel notches
FLAP_HX = 50.7
FLAP_Y0, FLAP_Y1 = -4.2, 19.8
FLAP_Z = 7.8
FLAP_R = 8.0
REAR_Y = -36.9
REAR_R = 7.2  # the rear edge curls down
REAR_TURN = 74.0
BAND_HX, BAND_Y = 47.4, 58.3  # full width again in front of the front wheels
FRONT_R = 28.0
CUT_R = 1.5  # inside corners of the notches

# ---- front slope (photo): everything on it is placed by s (up the slope from the lip) and n (off the slope)
SLOPE = 34.95
LIP_Y = 95.7
LIP_Z = 0.3  # running clearance of the edge
LIP_T = 0.5  # clear polycarbonate, the green floor shows through it in the photo
PLATE_T = 0.8  # titanium with a purple tint
PLATE_HX = 50.0
PLATE_S = (7.6, 39.5)
LIP_S1 = 38.5
SHELL_S0 = 24.0  # the shell ends here, under the plate
SHELL_END_GAP = 1.4  # room for the rounded shoulder in front of the shell
PLATE_SCREWS = ((41.0, 32.2), (-35.0, 36.0))  # (x, s): not mirrored on the real plate either


def slope(s, n=0.0):
    """(y, z) of the point s mm up the slope from the lip edge and n mm off its lower face."""
    a = radians(SLOPE)
    return (LIP_Y - s * cos(a) + n * sin(a), LIP_Z + s * sin(a) + n * cos(a))


SLOPE_N = (0.0, sin(radians(SLOPE)), cos(radians(SLOPE)))  # outward normal

# ---- sticker (photo): blue field with a gear, red line, green field
STICKER_HX, STICKER_Y = 22.5, (-12.0, 24.5)
STICKER_T = 0.2
STICKER_CUT_R = 0.2
STICKER_RED = (9.0, 11.0)  # y of the red line
GEAR_AT, GEAR_R, GEAR_HOLE, GEAR_TEETH = (0.5, 0.5), 7.4, 3.8, 12

# ---- chassis tray and its lid
WALL = 1.4
FLOOR_Z0, FLOOR_T = 4.0, 1.3
FLOOR_Z = FLOOR_Z0 + FLOOR_T
TRAY_HX = 36.0
LID_T = 1.3
PACK_Z = FLOOR_Z + SLIP / 2  # battery and receiver, half their play above the floor
LID_Z0 = max(WHEEL_R + MOT.height / 2 + SLIP, PACK_Z + PACK.size[2] + SLIP / 2)  # the lid lies right on the motors
LID_TOP = LID_Z0 + LID_T
IN_X = TRAY_HX - WALL
CORNER_R, SOFT_R = 1.5, 1.1
EASE = (1.05, 0.6)  # inside corner radii, first one that fits

# ---- drive motors: shaft along +x, origin on the shaft axis
MOT_X = IN_X - MOT.face - SLIP
TAIL_X = MOT_X + MOT.tail
END_GAP = 0.65  # end wall to motor: the wall corner is rounded, the gearbox corner is square
IN_Y = AXLE_Y + MOT.width / 2 + END_GAP
TRAY_HY = IN_Y + WALL
SADDLES = ((TAIL_X + 4.0, TAIL_X + 6.0), (IN_X - 3.0, IN_X))
CHEEK = 1.4
STOP_T, STOP_HY = 1.8, 1.4  # lid finger behind the motor tail
POCKET_X = TAIL_X - STOP_T - 2 * SLIP  # inboard end of the motors' room

# ---- battery and receiver/ESC, side by side on the floor
RAIL_T, RAIL_H = 1.4, 4.0
BAT_Y = -11.0
ESC_Y = BAT_Y + (PACK.size[1] + BOARD.size[1]) / 2 + RAIL_T + 2 * SLIP
BAT_BOX, ESC_BOX = PACK.at(0, BAT_Y, PACK_Z), BOARD.at(0, ESC_Y, PACK_Z)
PRESS_X, PRESS_L = 7.7, 8.0  # lid ribs that hold both down: middle, length

# ---- screws
COL = 6.4  # screw column square
LID_SCREWS = [(sx * (IN_X - COL / 2 + 0.5), sy * 21.4) for sx in (-1, 1) for sy in (-1, 1)]
TOP_SCREWS = [(s * 32.0, 4.0) for s in (-1, 1)]  # photo
INSERT_L = 3.0
BORE_R, BORE_L, BORE_TIP = 1.6, 4.7, 0.3  # insert bore with a round end (flat tip: a sphere's pole meshes badly)
POST_R = 3.2  # shell posts
POST_FOOT = 4.3  # half width of the column under each post; the lid is notched to the same radius

# ---- switch: slide switch in the rear wall, between the rear wheels
SW_Z = 13.0
SW_EAR_X = 7.5
SW_BODY = (10.6, 5.8)
SW_FLANGE = 1.75  # flange underside above the switch origin
SW_FLANGE_T = 0.5
SW_Y = -TRAY_HY + SW_FLANGE  # local +z points to the rear
SW_GAP = (0.5, 0.2)
SW_BOSS_X = POCKET_X - SLIP  # the bosses stop short of the motor pockets
SW_BOSS_HZ, SW_BOSS_L = 4.4, 7.3
SW_SCREW_L = 6.0

# ---- nose: open tray under the slope, its rib tops carry shell, lip and plate
NOSE_HX = 45.5
NOSE_Y0 = 52.0  # full width starts in front of the front wheels
NOSE_TIP_S = 9.0
NOSE_SOLID_S = 15.0  # solid in front of here
NOSE_RIB_X = (0.0, 18.0)
NOSE_RIB_T = 1.5
NOSE_BOSS = (3.6, 4.0, 6.5)  # half width, reach forward and reach back (the screw leans back)
NOSE_TOP = LID_Z0

COL_CARBON, COL_TI, COL_CLEAR, COL_BLACK, COL_TRAY = "#1b2724", "#8d8296", "#7fb596", "#17191a", "#2b2f31"
COL_BLUE, COL_GREEN, COL_RED = "#4c86c4", "#1f9a45", "#c8372d"
