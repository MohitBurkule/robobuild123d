"""Every dimension of Vector, in mm. Sizes come from a camera solve on the one photo (reference/cameras.json, MEASURED.md),
scaled on the M2 lid screw heads. x across from the middle, y forward from the wheel axle, z up from the floor."""

from __future__ import annotations

from robot.cad.chassis import Gearmotor, Pack
from robot.catalog import find

# ---- masters: change one line here and the tub, the lid and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180_turnabot"
RECEIVER = "bbb_malenki_nano"
WEAPON_ESC = "bbb_ant_esc"
WEAPON_MOTOR = "brotherhobby_tc1404_3800kv"
SWITCH = "switch_bbb_ant_rvrn2"
W_OUT = 31.6                     # half width of the white tub; skins, wheels, uprights, drum and belt move with it
Y_REAR = -7.0                    # rear face of the tub
Y_FRONT = 61.4                   # front face of its walls
ZT = 26.6                        # top of tub rim and lid
WALL = 1.6
FLOOR_T = 1.0
LID_T = 1.3

# ---- fits and roundings
CLEAR = 0.25                     # printed running or drop-in fit, per side
PRESS = 0.03                     # undersize of a bore pressed on a shaft
SNUG = 0.15                      # printed locating fit, per side
FIL = 1.1                        # inside corners in plan
ROUND = 1.05                     # every other inside corner of a print
LID_FIL = 0.35                    # outside corners of the lid
EAT = 0.5                        # how far one block runs into the next
FAR = 60.0                       # longer than any part, for cutters

WHEEL_R = 15.6
ZA = 0.8                         # underside of the skins and forks
TONGUE_T = 2.4                   # skin tongue under the tub
ZB = ZA + TONGUE_T               # underside of the tub
ZF = ZB + FLOOR_T                # tub floor, top
ZL = ZT - LID_T                  # underside of the lid
W_IN = W_OUT - WALL
SKIN_T = 1.4
SKIN_X = W_OUT + SKIN_T          # half width over the amber skins
FLOOR_Y1 = Y_FRONT + 4.6          # front end of the floor

# weapon
AY, AZ = 90.0, 29.8              # weapon axle
UP_T = 3.6                       # upright thickness
UP_IN = W_OUT - UP_T
UP_Y0 = 39.2                     # the uprights are separate plates from here forward, printed flat
PHI = 40.5                       # tooth angle in the photo
TOOTH, TOOTH_T, TOOTH_GAP = 13.5, 2.0, 1.5
TOOTH_FACE_R = 25.8              # outer face from the axis
SEAT_R = TOOTH_FACE_R - TOOTH_T
TEETH = 3                        # in each of the two rows
LOBE_W, LEDGE_W, LEDGE_DROP, LOBE_FIL = 14.4, 2.0, 1.5, 4.0
HUB_R = 11.2
BELT_X = W_OUT - 9.2
JOINT_X = BELT_X - 5.0           # drum to pulley face
TOOTH_X1 = JOINT_X - 0.6         # right edge of the first tooth
SHAFT_R, AXLE_CORE = 2.5, W_OUT - 5.15   # fixed axle, half length of its solid middle, which runs through both bearings
BEAR = dict(code="MF85ZZ", ri=2.5, ro=4.0, w=2.5, flange_r=4.6, flange_t=0.6)
SHIM_T, SHIM_R = 0.5, 3.0
ROT_END = UP_IN - SHIM_T - BEAR["flange_t"]      # end faces of drum and pulley

# belt drive
BELT_CS, BELT_ID = 2.0, 45.0     # stock O-ring
R_BIG, R_SMALL = 15.0, 6.5       # pulley radii = belt centre line
MY, MZ = 50.0, 17.0              # weapon motor axis
BAY_X0, BAY_WALL = W_OUT - 31.0, 2.2      # motor mount wall: right face, thickness
WM = find(WEAPON_MOTOR).props
MOTOR_BASE, MOTOR_FACE = WM["body_x"]      # catalogue frame
MOTOR_X = BAY_X0 - MOTOR_BASE
BELL_X = MOTOR_X + MOTOR_FACE
BASE_PCD, BELL_PCD = WM["mount_holes"][0][0], WM["top_holes"][0][0]
BASE_BORE, BELL_BORE = 2.2, 2.0
BASE_ANG = tuple(45 + 90 * k for k in range(4))
SPUL_X1 = BELT_X + 3.2
SPUL_WEB, SPUL_BORE = 4.0, 4.7      # the web is as thick as the motor's shaft stub, so the screw heads sit past it
BPUL_WEB, BPUL_RIM_IN, BPUL_BOSS = 2.5, 12.7, 5.6
JOIN_R, JOIN_ANG = 8.8, (80.0, 200.0, 320.0)     # drum to pulley screws, world angles at rest
SPIG_R, SPIG_L, SPIG_RUN = 5.4, 1.5, 1.6         # cone that centres the pulley in the drum
PIN_R, PIN_AT = 1.5, (-9.9, -8.4)               # lock pin, (y, z) from the axle: left upright into the rear lobe
PIN_IN, PIN_TIP = 11.1 - W_OUT, 1.9      # end of its hole, and the cone it ends in
CORE_R, CORE_X, CORE_RUN = 9.5, (13.6 - W_OUT, W_OUT - 25.6), 6.1             # hollow core of the drum

# horns
CSK_DEEPER = 0.2                # the M3 head is 1.7 mm high, a little more than the plain cone
HORN_T = 2.0
WASHER_T, WASHER_R = 1.0, 3.2     # under the axle screws, the ring in the photo
HORN = ((77.6, 57.2), (81.9, 51.7), (97.4, 37.0), (98.0, 32.5), (96.0, 25.4), (93.4, 22.4), (83.4, 20.8), (82.0, 22.8), (83.0, 28.5),
        (84.6, 34.0), (75.1, 55.0))
HORN_SLOT = ((82.4, 46.6), (87.1, 36.6), (91.6, 38.1))
HORN_SCREWS = ((94.2, 34.6), (86.0, 24.9))
HORN_TIP_R, HORN_R, SLOT_R = 1.6, 1.0, 0.8

# upright (y, z) and skin outlines
UP_BOTTOM, UP_NOSE = (84.6, ZB), (93.4, ZB + 8.8)
UPRIGHT = ((UP_Y0, ZB), UP_BOTTOM, UP_NOSE, (102.8, 43.2), (Y_FRONT + 0.4, ZT), (UP_Y0, ZT))
UP_R_TOP, UP_R_NOSE = 5.0, 2.0
SKIN_Y0, SKIN_TOP = 16.4, 25.4
SKIN_KNEE, SKIN_NOSE, TIP_Y, TIP_T = 63.4, (93.2, 10.9), 107.0, 0.9
TONGUE_END = 3.0
TONGUE_IN, FORK_IN = W_OUT - 4.9, UP_IN - 0.05  # inner face of the tongue under the tub, and of the fork beside the drum
GUARD_X, GUARD_R, GUARD_FRONT = W_OUT + 6.3, WHEEL_R + 1.5, 36.0
GUARD_Y0, GUARD_Y1 = 10.5, 20.4          # lowest rear end, end of the full width
GUARD_LIP, GUARD_T = (15.2, 23.5), 1.4  # square lip over the wheel (y, z from); wall of the hollow
GUARD_HOLLOW = 28.8                     # the hollow ends short of the lid post's hole
FORK_Y0, KNEE_R = SKIN_Y0 + 2, 6.0

# drive: the gearmotor stands on its narrow side, so the tub stays short behind the axle
MOT = Gearmotor.of(MOTOR, upright=True, roll=90)
DRIVE_GAP = 0.35                 # clears the rounded corners of the tub
DRIVE_X = W_IN - DRIVE_GAP - MOT.face
SLIP = 0.075                     # over the gearmotor, under the lid's rib
LID_RIB_L = 14.0                 # length of that rib
PEDESTALS, STOP_DROP = (7.5, 15.0), 4.0          # along the gearmotor from its inner end; end stop below the shaft
CRADLE_T, CRADLE_Y0 = 1.4, 1.2   # ribs round the gearmotor; the end stop starts clear of the switch
GRIP_UP = 2.0                    # cheeks above the shaft
WHEEL_X, WHEEL_W = W_OUT + 4.4, 6.8
RIM_R, RIM_IN, BAR_W, BOSS_R = 12.4, 10.9, 5.4, 3.4
BAR_IN, PEG_IN = 2.4, 0.3        # bar set back from the inner face, pegs from the rim's edge
PEG_R, PEG_L, PEG_ANG = 1.5, 3.4, (141.0, 231.0, 321.0)
RIBS, RIB_CUT = 40, (0.9, 1.0)

PACK = Pack.of(BATTERY, yaw=180)
PACK_GAP, PACK_TOP = 0.36, 0.1   # beside and below the pack, under the lid ribs
PACK_REAR = 9.0                  # rear face of the pack
BATTERY_BOX = PACK.at(0.0, PACK_REAR + PACK.size[1] / 2, ZF + PACK_GAP)
STOP_H, STOP_L, STOP_X, STOP_W = 6.0, 5.0, 4.0, 4.0      # ribs round the pack: height, half length; the ones across it
STOP_FRONT = 8.0                 # half length of the front one, which also hides the weapon ESC from the switch opening
TAPE_T = 0.05                    # foam tape, pressed flat
RX = Pack.of(RECEIVER, yaw=180)
RX_BOX = RX.at(0.0, 17.6, ZL - TAPE_T - RX.size[2])      # taped under the lid, over the pack
WESC = Pack.of(WEAPON_ESC, yaw=90)
WESC_BOX = WESC.at(-9.0, 42.2, ZF + TAPE_T)              # lengthwise, battery leads to the rear

# lid
EAR_R = 2.9
LID_REAR, LID_RF, LID_LF = (W_IN - 4.5, Y_REAR - 1.9), (W_OUT + 1.2, UP_Y0 - WALL - SNUG - EAR_R), (-15.3, Y_FRONT - 5.0)
POST_H, UNDERSIDE = 11.0, 50.0   # height of the front right post on the wall; slope under all posts, degrees
NAME_AT, NAME_PITCH = (-21.2, 18.0), 6.1
INLAY_T, INLAY_KEY = 0.9, 0.5    # black print, and how much of it is melted into the amber below
LETTER_W, LETTER_H, STROKE = 4.7, 8.0, 1.7
LETTER_SLIM, LETTER_OPEN = 0.8, 1.6      # short bar of the E; mouth of the C in strokes
PACK_RIB_T, PACK_RIB_L = 1.3, 8.0          # ribs on the pack: thickness, length
PACK_RIB_END = PACK_RIB_T / 2 - 0.5        # their middle, from the pack's ends
PANEL = ((-4.4, 10.8), (27.4, 36.2))

# rear switch
SW_Z, SW_BODY, SW_PITCH = 7.35, (11.0, 6.2), 15.0          # under the gearmotors
SW_BOSS_R, SW_BOSS_L = 2.15, 5.6

SKIN_SCREWS = (24.0, 67.0, 78.0)          # y, from below through the tongue
SKIN_SCREW_X = W_OUT - 1.9
SKIN_BOSS_R, SKIN_BOSS_H = 2.8, 6.0

UP_SCREWS = ((42.2, 8.0), (42.2, 23.4), (63.2, 6.6))     # (y, z), upright plates to the tub, hidden under the skins
UP_BLOCK_L, UP_BLOCK_E, UP_LIP_W = 6.5, 2.4, 2.8            # block length, wall round a pilot, half width of the front lip
LEAD_HOLE = (0.9, 4.1, 3.2)                               # motor leads through the bay wall: y from, y to, half height
DRIVER_R = 1.4
BELT_ROOM = 1.1                                           # air round the belt where it passes the blocks
UP_WINDOW = ((60.0, 10.4), (77.0, 10.4), (77.0, 17.0), (66.0, 22.4), (60.0, 22.4))     # (y, z), lightening, hidden by the skin
WINDOW_R = BASE_PCD / 2 + 2.2                             # driver window for the motor's screws
INS_R, INS_L = 1.6, 3.0                                   # M2 heat-set insert

SCREWS = {
    "plate": dict(fastener="M2x10", head="csk", into="tapped", grip=UP_T),
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "skin": dict(fastener="M2x8", head="csk", into="tapped", grip=TONGUE_T),
    "horn": dict(fastener="M2x5", head="button", into="insert", grip=HORN_T),
    "axle": dict(fastener="M3x8", head="button", into="tapped", grip=HORN_T + WASHER_T),
    "base": dict(fastener="M2x4", head="button", into="tapped", grip=BAY_WALL),
    "bell": dict(fastener="M2x6", head="button", into="tapped", grip=SPUL_WEB),
    "join": dict(fastener="M2x8", head="button", into="tapped", grip=BPUL_WEB),
    "tooth": dict(fastener="M3x10", head="csk", into="tapped", grip=TOOTH_T),
    "switch": dict(fastener="M2x6", head="button", into="tapped", grip=0.5),
}
