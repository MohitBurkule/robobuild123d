"""Named master dimensions (mm). Frame: +x robot right, +y front (prongs), +z up, z = 0 floor.

`photo` = solved from the AWS 71 photo: one perspective camera and the robot's own sizes fitted together to 21 landmarks and
the wheel outlines, scaled by the 34 mm wheel (tools/photo_cal.py). Everything else is an engineering choice or derived.
Swap a part by its catalogue id, move the body by BODY_*: the tub, the lid and the spec follow (robot/cad/chassis).
"""
from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# ---- bought parts, by catalogue id
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180_turnabot"
ESC_ID = "bbb_malenki_nano"
LINK_ID = "jst_rcy_pair"

GAP = 0.25  # printed pocket clearance per side
SLIP = 0.1  # sliding fit per side
LAP = 0.01
EPS = 1.0  # cutter overshoot

# ---- tub and lid (photo): lid lies flush between a front and a rear rim
BODY_HX = 43.7
BODY_Y0 = -48.0
BODY_Y1 = 41.0
BODY_Z0 = 4.5
TOP = 23.7
LID_T = 1.5
LID_Y0, LID_Y1 = BODY_Y0 + 2.7, BODY_Y1 - 3.6
SEAT_Z = TOP - LID_T  # lid underside
WALL = 1.6
FLOOR_T = 1.2
FLOOR_Z = BODY_Z0 + FLOOR_T
IN_X = BODY_HX - WALL
CORNER_R = 1.0
SOFT_R = 1.0
RIM_LEDGE = 1.0  # the lid ends rest on this much rim

# ---- wheels (photo): four equal ribbed wheels, taller than the body
WHEEL_R = 17.0
WHEEL_W = 6.5
WHEEL_OUT = BODY_HX + 11.3  # outer face |x|
WHEEL_IN = WHEEL_OUT - WHEEL_W
FRONT_Y, REAR_Y = 22.4, -35.4
AXLES = {"f": FRONT_Y, "r": REAR_Y}
TEETH = 44
TOOTH_H = 0.8
TOOTH_FRAC = 0.5  # tooth width / pitch
TYRE_T = 3.1  # tooth tip to rim
RIM_R = WHEEL_R - TYRE_T
RIM_T = 1.6
FACE_IN = 0.8  # hub face sits this far inside the tyre edge
WEB_T = 1.8
BEAD = 0.5  # ridge round the rim that locks the tyre sideways
WINDOWS = 3  # lens-shaped openings in the web
WIN_R = RIM_R - RIM_T - 0.7
WIN_DEPTH = 5.2  # radial opening of a lens
HUB_R = 3.8
HUB_BOSS = 2.0  # hub reaches this far inboard of the tyre
BORE_ALLOW = 0.05  # radial: an FDM bore closes up, so this prints as a press fit
PRESS = 0.1

# ---- lid screws (photo): M3 domed heads, four near the corners and one behind the tape
SCREW = "M3x10"
LID_SX = BODY_HX - 4.8
LID_SCREWS = [(s * LID_SX, y) for y in (32.6, -23.1) for s in (-1, 1)] + [(0.0, BODY_Y0 + 10.4)]
COL_R = 3.0  # half a screw column
SPARE_HOLES = [(s * LID_SX, 9.2) for s in (-1, 1)]  # small empty holes at mid length
SPARE_D = 2.0

# ---- gearmotors, one per wheel, let into the side wall
MOT = Gearmotor.of(MOTOR)
LIP_T = 1.0  # wall left in front of the gearbox
MOT_X = MotorSeat.x_at_wall(MOT, BODY_HX, LIP_T, SLIP)
CRADLE_T = 1.6
CRADLE_X = (MOT_X + MOT.tail + 2.0, IN_X - 6.0)
CRADLE_RIBS = tuple((x, x + CRADLE_T) for x in CRADLE_X)
CRADLE_CHEEK = 1.4
STOP_T, STOP_HY = 1.6, 1.2  # lid finger behind the tail, between the solder tabs
STOP_REACH = 0.25  # it reaches this share of the motor's height below the shaft

# ---- battery, receiver/ESC and the red plug pair
LENGTHWISE = 90  # yaw of both
BAT = Pack.of(BATTERY, LENGTHWISE).size
BAT_X, BAT_Y = -20.0, -6.0
ESC = Pack.of(ESC_ID, LENGTHWISE).size
ESC_X, ESC_Y = 25.0, -4.5
LIE = SLIP / 2  # play under a pack on the floor
LINK = (4.0, 23.3, 6.6)  # stands on edge
LINK_X, LINK_Y = 6.6, -4.4
LINK_TOP = TOP - 1.6  # sunk below the lid face
WIN_X, WIN_Y = (0.9, 14.0), (-20.0, 10.0)  # photo: opening in the lid
RAIL_T, RAIL_H = 1.2, 5.0
BAT_RIB_L, ESC_RIB_L = 10.0, 5.0  # lid ribs that press the pack and the board down
CLIP_T = 1.2
CLIP_L = 7.0
CLIP_FRAC = 0.7  # the clips grip this much of the plug height
WELL_DROP = 0.8  # end blocks stop this far below the lid
LEAD_HW = 1.7  # half width of the lead tunnels

# ---- front module (photo): one side profile for beam and prongs, open in the middle
MOD_Z0 = 0.4
PEAK_Z = 25.3
PEAK_FLAT = 1.2  # blunt strip along the top edge, so it prints as a real wall
WALL_Y = 46.2  # front face of the beam
PROFILE = [(68.0, 7.0), (72.3, 6.2), (75.8, 1.8)]  # knee, end of the flat step, tip
RIDGE_OUT, RIDGE_IN = 50.6, 34.0  # prong top edges
FOOT_OUT, FOOT_IN = 55.0, 31.6  # prong sides at the bottom
FACET_H = 13.0  # height of the sloping side facets
RECESS_R = 1.5
MOD_FILL = 0.62  # printed share of the volume: 2.2 mm skins round 20 % infill at the critical prong section

# ---- module screws (photo): three M3 heads in a row
MOD_SCREW = "M3x16"
MOD_SX, MOD_SZ = 22.8, 16.5
MOD_SCREWS = [-MOD_SX, 0.0, MOD_SX]
MOD_BOSS_HX = 3.4
MOD_BOSS_L = 12.6  # tub boss length behind the joint
KEY_X, KEY_HX, KEY_Z, KEY_HZ, KEY_L = 34.0, 3.0, 11.0, 2.5, 1.4  # locating keys on the back of the module

# ---- torn clear tape (photo): a U round the rear lid screw, (x, y) on the lid
TAPE_T = 0.1
TAPE_X = (7.5, -7.5)
TAPE_Y = (-45.0, -29.0)
TAPE_W = 2.6
TAPE_R = 0.5

COL_PURPLE, COL_BLACK, COL_LID, COL_RED, COL_TYRE, COL_TAPE = "#7a3fb0", "#1d2322", "#20302f", "#d8322f", "#2b3330", "#c9d3d2"
