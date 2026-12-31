"""Grandmaster Smash: named sizes (mm) and the relations between them. Frame: see make_spec.py.

Swap a bought part by its catalogue id: the tub, the lid and the spec follow (robot/cad/chassis).
"""

from robot.cad.chassis import Gearmotor, MotorSeat, Pack
from robot.cad.rounding import UPRIGHT_R

EPS = 0.5                                   # how far a cutter runs past the face it opens

# ---------------------------------------------------------------- bought parts, by catalogue id
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_350"
RECEIVER = "malenki_nano"
WEAPON_ESC = "bbb_ant_esc"
MOT = Gearmotor.of(MOTOR, roll=90, upright=True)       # on its narrow side: the body is thin, but there is no depth to spare

# ---------------------------------------------------------------- masters
SCALE = 1.16                                # model / 100 mm wide robot of the photo solve
HALF_W = 50.0 * SCALE                       # 58
BODY_H = 14.2
SKIN = 1.0                                  # floor and lid
WALL = 1.6
ZT = BODY_H / 2
ZB = -BODY_H / 2
LID_Z = ZT - SKIN                           # underside of the lid = top of the tub walls
FLOOR_IN = ZB + SKIN
Y_REAR = -27.9
Y_FRONT = 18.2
REAR_CUT = (7.5, 3.6)                       # x and y of the slanted rear outer corners (aws72)

WHEEL_R = 18.4
WHEEL_W = 9.0
WHEEL_Y = -4.0
TYRE_T = 2.5
END_BAR = 3.0                               # outer bar of each end frame
RUN = 1.0                                   # running clearance
WHEEL_X = HALF_W - END_BAR - RUN - WHEEL_W / 2
SIDE_X = WHEEL_X - WHEEL_W / 2 - RUN        # outer face of the tub's side wall
SIDE_T = 2.4
FACE_X = SIDE_X - SIDE_T                    # gearbox face
FLOOR_Z = -WHEEL_R

DRUM_Y = 23.6
DRUM_Z = 5.4
DRUM_R = 15.8
DRUM_X0 = 9.0                               # green drum: inner end, open face
DRUM_X1 = 27.1
NECK_R = 15.5
RING_X0 = 1.0
RING_T = 3.0
RING_X1 = RING_X0 + RING_T
RING_R = 17.1
RING_BORE = 10.3
TOOTH = 0.9
RING_SCREW_R = (RING_R + RING_BORE) / 2     # equal webs inside and outside the screw holes
RING_HOLE = 1.1
MOTOR_X = 7.4                               # GR1507 origin; body -10.4 .. +6.7, shaft tip +18.7
BELL_TOP = MOTOR_X + 6.7
BASE_BACK = MOTOR_X - 10.4
BELL_R = 9.8
SHAFT_TIP = MOTOR_X + 18.7
BELL_SCREW_R = 4.5                          # GR1507 bell taps; all four clear the upright
BELL_PHASE = 45.0
PLATE_T = 3.0
PLATE_X1 = BASE_BACK
PLATE_X0 = BASE_BACK - PLATE_T
FRONT_DRUM = 3.2                            # front face of the tub behind the rotor
FRONT_BAY = 11.0                            # front face of the left bay, beside the motor plate

UP_T = 3.0
FORK_T = 1.5
LUG_IN = 35.5                               # inner face of the front lugs; fork, then upright, stack inboard of it
FORK_X0 = LUG_IN - FORK_T
UP_X0 = LUG_IN - FORK_T - UP_T
UP_Y = 14.2
UP_W = 7.4
UP_TOP = 23.6
UP_BOT = FLOOR_Z + 0.6
BOLT_Z = 3.2
BOLT_PAST = 3.6                             # the M3 pilot runs this far past the tub's side
BOLT_HOLE = 1.6                             # close-fit M3
M3_PILOT = 1.3                              # M3 bolts cut their thread in the printed lug, 7.5 mm deep
CORNER_R = 1.25                             # every loaded inside corner of the print
FOOT_R = CORNER_R / UPRIGHT_R               # round the foot of the plate lug: equal radii would meet in a bad patch
EAR_X1 = 47.0                           # the lid runs this far out over the rear bar
RELIEF_R = 1.2                              # round relief so the fork seats square against lug and rib
RIB_T = 2.6                                 # rib on the lug behind fork and upright, takes frontal hits
FORK_LEN = 42.5                             # lower edge: length and root height; arm width (aws72)
FORK_W = 2.6
FORK_Z = -6.6
FORK_TIP_Z = FLOOR_Z + 0.8                  # lowest corner of the tip, and its blunt end face
FORK_TIP_H = 0.8
BARB_H = 4.5                                # second point: height over the lower edge, distances behind the tip (aws72)
BARB_BACK = 12.9
NOTCH_BACK = 13.4
NOTCH_R = 0.8                               # rounded root of the notch behind the barb

BAT, RX, ESC = (Pack.of(i).size for i in (BATTERY, RECEIVER, WEAPON_ESC))
SEAT_PLAY = 0.1                             # under and beside what lies on the floor or against a wall
BAT_AT = (5.4, Y_REAR + WALL + SEAT_PLAY + BAT[1] / 2, FLOOR_IN + SEAT_PLAY + BAT[2] / 2)      # against the rear wall
RX_AT = (-26.3, -17.2, FLOOR_IN + SEAT_PLAY + RX[2] / 2)
ESC_AT = (RX_AT[0] - 0.4, Y_REAR + 8.6, LID_Z - SEAT_PLAY - ESC[2] / 2)   # in a printed cradle under the lid, above the receiver
ESC_FIT = 0.15                              # play and wall of the snap-in holders under the lid
ESC_WALL = 1.2
ESC_CLIP = 5.0                              # half length of their springy walls
SWITCH_CLIP = 2.0
LIP_T = 0.8                                 # lips that snap under ESC and switch
LIP_HALF = 3.0
LIP_BITE = 0.5
RAIL_T = 1.2                                # low walls round the pack, short ones at its ends
RAIL_UP = 5.1
RAIL_SHARE = (0.25, 0.5)
PRESS_T = 2.0                               # lid ribs on the pack
PRESS_L = 12.0
PRESS_GAP = 0.05
SWITCH = (11.8, 3.8, 4.0)
SWITCH_AT = (1.0, -3.3, ZT - 0.3 - SWITCH[2] / 2)   # in the deck window behind the drum (aws72)
FIT = 0.25
POST_R = 2.7
REAR_POSTS = [(-41.0, -23.2), (41.0, -23.2)]
FRONT_POSTS = [(-40.2, 7.4), (40.2, 7.4)]
EAR_Y1 = Y_FRONT                            # the lid ears cover the lugs
LID_GAP = SEAT_PLAY                         # the key in the shaft slot ends flush with the deck
MOTOR_X0 = MotorSeat.x_at_wall(MOT, SIDE_X, SIDE_T, 0.0)     # drive motor's origin, its gearbox flat on the side wall
CHEEK_X = (FACE_X - 2.3, FACE_X - 1.1)      # cheeks beside the gearbox
CHEEK_T = 1.4
CHEEK_TOP = 2.0
SHAFT_ROOM = 0.15                           # round the gearbox boss in the side wall
KEY_ROOM = 0.3                              # between the boss and the lid's key that closes its slot
STOP_T = 1.6                                # lid tongue behind the can, over the upper solder tab
STOP_HALF = 3.0
STOP_Z = 4.0
M2_PILOT = 0.8                              # M2 thread-forming into a print, 5 mm deep
INSERT_R = 1.6                              # catalogue heatset_m2, and how much tighter its bore is
INSERT_L = 3.0
INSERT_BITE = 0.05
LID_HOLE = 1.2                              # M2 clearance
PLATE_BOLTS = [(5.0, -2.6), (5.0, 3.0)]     # clear of the ring, so the plate comes off with the drum on
PLATE_Y0 = 0.8                              # root of the plate, let into a slot in the tub front
PLATE_TOP = 6.0
PLATE_SLOT = 0.15
ROOT_C = 1.2                                # corner taken off the root, keeps the floor slot short
ROOT_LIFT = 0.3                             # the root ends this far above the underside
SLOT_R = 1.05                               # relief in the inner corners of the plate's slot
LEAD_Z = 2.2                                # height of the lead hole in the bay front
LEAD_Y = 19.4                               # hole that takes the three phase leads through the plate
LEAD_R = 1.9
LUG_T = 4.2                                 # depth of the plate lug behind the plate
BAY_X = -21.0                               # left face of the bay
LEAD_X = (BAY_X + WALL + PLATE_X0 - LUG_T) / 2

GREEN = "#2fd13a"
YELLOW = "#c5e02a"
BLACK = "#26282b"
CLEAR = "#cfe6e2"
GOLD = "#c9a23a"
STEEL = "#a9afb5"
