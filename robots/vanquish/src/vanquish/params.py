"""Vanquish master dimensions, mm. Read off the AWS 76 photo with a solved camera (azimuth 133, elevation 22 deg, 310 mm away);
the scale is the 23 mm motor bell, and the 8 mm M5 nut agrees with it. `U` coordinates run outboard from the centre plane."""
import math

from robot.catalog import find

MOTOR_ID, BATTERY_ID, ESC_ID, RX_ID = "bbb_n10_1000rpm", "lipo_2s_350", "bbb_ant_esc", "malenki_nano"
WMOTOR_ID, SWITCH_ID = "bbb_be1806_2300kv", "switch_bbb_ant_rvrn2"

# ------------------------------------------------------------------------------------------------ walls and fits
WALL = 1.4
FLOOR_T = 1.3
LID_T = 1.25
WEB_T = 3.0                       # upright above the deck
FIT = 0.15
GAP = 0.35
SLIP = 0.75                       # side gap to the other half, which lies close on this one: its sharp corner clears the fillet
RIM = 0.3                            # the low flange flares out by this much at the belly
RAMP = 37.0                       # side slope of a rest pad, degrees
PAD_A, PAD_B, PAD_T = 8.0, 1.5, 0.9      # rest pads: long side, short side, height of the one that ends the ESC
ESC_FOAM, RX_FOAM = 0.65, 0.35       # pad under each board: lifts its square edge out of the rounded floor corner
PACK_SLIP = 0.6                   # same for the pack, which lies close on the floor
END_PLAY = 0.15                   # a board may slide this much; the stops at its ends then get a full fillet at the foot
ROUNDED = 0.15                    # extra wall where both faces carry a rounded corner
RUN = 1.0
EPS = 0.5
BLEND = 1.0                       # inside corners
NOTCH_R, GROOVE_R, NOTCH_TURN = 1.07, 1.16, 40.0  # inside corners in a load path that turn more than this many degrees get this radius
RELIEF = 0.3 * GROOVE_R            # depth a relief groove goes into its walls: just enough to swallow the sharp corner
NUDGE = {"r": 1.0, "l": 1.0}    # groove radius factor per half, picked so the kernel gives a closed mesh without hair-short edges
BALL_MORE = 0.05                  # balls at the ends of a groove are this much bigger than the groove
BITE_OK = 1e-3                    # overlap, mm3, that still counts as clear
BITE = 0.97                       # a groove is centred at most this many radii from the corner it swallows
POLE_R = 0.06                     # flats that stand in for the poles of a ball
WALL_RUN = 3.0                    # a groove follows a wall this far past the end of its corner
LOAD_REACH = 3.3                  # a corner this close to a screw or a mating part is in the load path

# ------------------------------------------------------------------------------------------------ weapon stack along X
AXIS_Y, AXIS_Z = 14.6, 41.0
BELL_R = 11.5
BODY_HALF = 9.25                  # CAT: motor face to face / 2
BASE_T = 3.5                      # CAT: stator base
BLADE_T = 3.0                     # stock sheet; the photo gives 3 to 4
BLADE_X0 = -BODY_HALF + 2.0       # bell stands 2 mm proud of the blade
BLADE_X1 = BLADE_X0 + BLADE_T
BASE_PCD = (12.0, 16.0)           # CAT: the motor base has a pair of M2 holes on each
CORE_R = 1.0                      # CAT: motor's own 2 mm shaft
SHAFT_R = 2.5                     # M5
SHOULDER_R, SHOULDER_T = 3.2, 2.0
BEARING_R, BEARING_W = 5.0, 4.0   # MR105
SHAFT_OUT = 23.2                  # threaded end
NUT_AF, NUT_H = 8.0, 5.0          # DIN 985 M5

# ------------------------------------------------------------------------------------------------ uprights
X0_R = BODY_HALF                  # inner face of the right half: the motor base sits on it
X0_L = BODY_HALF + RUN + 0.1            # inner face of the left half
HEAD_R = 9.0
HEAD_Z0 = 28.0                    # the right upright is as thick as its head from here up
HEAD_R_T = 5.2                    # right head: motor mount plate
BEAR_IN = BODY_HALF + SHOULDER_T      # inner end of the bearing
BEAR_OUT = BEAR_IN + BEARING_W
HEAD_L_OUT = BEAR_OUT + 0.6       # the left lid slides up past the head
LIP_R = 4.25
NUT_ROOM_R = 6.8
NUT_ROOM_IN = 1.0                 # the counterbore reaches back over the bearing so the nut corners run free
BELLY_Z = 2.1
UP_TOE = (7.0, BELLY_Z)
UP_KNEE = (10.0, 16.1)
UP_NECK, UP_THROAT = (15.5, 29.4), (18.6, 33.3)     # the front edge turns into the round head in two easy steps
UP_HEEL = (-18.5, 17.2)
UP_BACK = (-15.5, 27.0)
EAR = (-12.9, 32.0)               # lock pin ear
EAR_R, EAR_R_L, PIN_R = 3.0, 2.5, 1.1

# ------------------------------------------------------------------------------------------------ pods
DECK_Z = BELLY_Z + FLOOR_T
LID_Z0 = 16.1                     # the lids sit flush on the fixed roof
TOP_Z = LID_Z0 + LID_T
FRONT_Y = 4.0
REAR_Y = -30.75
FORK_FACE = 50.3                  # wall the fork is screwed to
WHEEL_FACE = 45.6                 # wall beside the wheel
CORNER = (46.3, 0.5)              # front corner bevel: starts at x, ends at y
FIN_Y0, FIN_Y1, FIN_X = -9.0, -10.8, 55.0     # the fork root seats flat against the fin
GUSSET_X = 33.0
STRIP_X = 13.2                    # outer face of the upright web
RAIL_T = WALL                     # flush with the front wall under it
RAIL_MID = (21.0, 21.5)           # sag point of the swept front rail (outboard x, z)

# ------------------------------------------------------------------------------------------------ drive
WHEEL_R, WHEEL_W = 10.5, 9.4
AXLE_Y, AXLE_Z = -22.8, WHEEL_R
WHEEL_X0 = WHEEL_FACE + RUN
WHEEL_X = WHEEL_X0 + WHEEL_W / 2
HUB_R, BOWL_R, HUB_WEB = 8.0, 6.6, 5.0
BOSS_R = 3.4
MOTOR_L, MOTOR_HW, MOTOR_HH = 24.0, 6.0, 5.0     # CAT
MSHAFT = find(MOTOR_ID).shaft
DSHAFT_R, FLAT_Z = MSHAFT["dia"] / 2, 1.0
MOTOR_X = WHEEL_FACE - WALL - FIT - MSHAFT["at"][0]
MOTOR_BACK = MOTOR_X - 11.25       # CAT: end of the can, the two tabs stand out above the end stop
SLOT_HW = 2.2

# ------------------------------------------------------------------------------------------------ rear beam: battery box, lap joint of the halves
BAT_L, BAT_W, BAT_H = 36.0, 17.0, 11.0
BAT_HX = BAT_L / 2 + FIT                          # end stops
BAT_Y1 = -16.05                                   # front face of the pack, 3 mm behind the blade circle
BAT_Y, BAT_Z = BAT_Y1 - BAT_W / 2, DECK_Z + FIT + BAT_H / 2
LANE_T = 3.8                                      # wire lane behind the pack
BOX_Y1 = BAT_Y1 + PACK_SLIP + WALL + ROUNDED
BOX_Y0 = BAT_Y1 - BAT_W - FIT - LANE_T - WALL
ROOF_Z0 = BAT_Z + BAT_H / 2 + FIT
ROOF_Z1 = LID_Z0
WEB_ROOM = 2.1                                   # free roof behind the left upright, a corner radius deep
WEB_BACK = BAT_Y1 + PACK_SLIP                           # the left upright ends here, so the pack lifts out past it
LAP_Z = 9.05                                      # left half below, right half above
LAP_GAP = 0.1
LANE_RIB_X, LANE_RIB_T, LANE_RIB_H = 12.0, 3.0, 2.4
LANE_X1 = 23.0                                    # the lane runs past the pack so wires can turn into the pods
LEAD_HW, LEAD_Z = 5.0, 6.5                        # notch in that end stop for the leads of the right motor
WIRE_Z = 13.0                                     # wires cross over the end stop between pack and motor
STRIP_R = 1.2                                     # the fixed roof runs into the front rail with this radius
FLAP_Y = 0.0                                      # the two screw flanges reach forward to here
FLAP_X0, FLAP_X1 = STRIP_X + SLIP, 19.85
SEAM = FLAP_X1 - BAT_HX                           # rear wall of each layer reaches this far past the pack into the other half
ROOF_X1 = {"r": FLAP_X1 + 1.0, "l": 20.35}                               # outboard edge of the fixed roof: motors, ESC and receiver lift out past it
FLAP_T = 2.6                                     # lower flange, countersunk heads flush with the belly
CSK_R, CSK_K = 2.2, 1.2                           # ISO 10642 M2
FLAP_SCREWS = [(FLAP_X1 - 3.35, y) for y in (-9.6, -2.9)]
SWEEP_R = 38.2                                    # blade circle plus running clearance

# ------------------------------------------------------------------------------------------------ right pod: weapon ESC, switch
ESC_L, ESC_W, ESC_H = 22.0, 11.0, 4.0
SW_X, SW_Y = 33.85, -11.0                          # lies along X behind the ESC
SW_FLANGE_Z, SW_FLANGE_T, SW_LEVER, SW_PINS = 1.75, 0.5, 5.45, 5.75      # CAT, switch frame
SW_L, SW_W, SW_BODY_L, SW_HOLE = 20.0, 5.8, 10.6, 7.5
MOTOR_RIB_Z = LAP_Z + LAP_GAP / 2                 # ribs beside the motor and the roof of the switch pocket end flush with the lap
SW_SEAT = MOTOR_RIB_Z - 2 * WALL                  # leaves the switch lever inside the belly
SW_Z = SW_SEAT + SW_FLANGE_Z
SW_X0 = SW_X - SW_L / 2 - GAP - WALL
SW_FRONT = SW_Y + SW_W / 2 + GAP + WALL           # front face of the switch pocket: the ESC stands against it
POST_X1 = ROOF_X1["r"]                           # skirt between the flange slot and the ESC bay
SW_END = 0.7                                      # room past the ends of the switch flange, keeps the corner grooves off its screws
SW_DIP_Z = SW_SEAT - NOTCH_R - RUN / 3             # the walls beside the switch lever dip a corner radius below the switch seat
ESC_X, ESC_Y, ESC_Z = POST_X1 + END_PLAY + ESC_L / 2, SW_FRONT + PACK_SLIP + ESC_H / 2, DECK_Z + ESC_FOAM + ESC_W / 2
PAD_X0 = END_PLAY + (PAD_T - ESC_FOAM) / math.tan(math.radians(RAMP)) + PAD_T / 2     # its ramp meets the lower edge of the ESC
PAD_X = 2.7                                       # motor pads, clear of the switch screws
ESC_RIB_Z = 9.0
LID_X0 = 19.0                                     # inboard edge of the lids, over the fixed roof
ESC_RIB_DX, RX_RIB_DX, RX_RIB_DY = 4.0, 5.75, 2.7  # ribs under the lids
STOP_RISE = 1.6                                   # low end stops, under the wire ends

# ------------------------------------------------------------------------------------------------ left pod: receiver
RX_L, RX_W, RX_H = 23.0, 16.0, 5.0
RX_Y, RX_Z = -6.1, DECK_Z + RX_FOAM + RX_H / 2

# ------------------------------------------------------------------------------------------------ fork plates
FORK_T = 3.0
FORK_X = FORK_FACE + FORK_T / 2
FORK_SCREWS = ((-4.4, 11.3), (-2.8, 6.0))
FORK_TIP_Y = 36.2
FORK_LINE = [(4.6, 17.9), (3.4, 13.6), (4.4, 9.8), (FORK_TIP_Y, 1.5), (FORK_TIP_Y, 0.4), (30.0, 0.4), (8.0, 2.8), (-1.0, 2.8),
             (-6.4, 2.8), (FIN_Y0 + 0.05, 5.0), (FIN_Y0 + 0.05, 14.6), (0.5, 14.6), (2.2, 17.9)]

# ------------------------------------------------------------------------------------------------ hinge lugs under the blade
LUG_X = (12.8, 17.9)              # centres
LUG_T, LUG_R, LUG_HOLE = 2.8, 3.6, 1.1
LUG_Y, LUG_Z = 11.0, 6.4

# ------------------------------------------------------------------------------------------------ fasteners
M2_CLEAR, M2_TAP, M25_CLEAR, M25_TAP = 2.4, 1.6, 2.9, 2.1
INSERT_R, INSERT_L = 1.45, 3.0
INSERT_WALL = 0.9                # least plastic round an insert
BOSS = 3.0
LID_FRONT = (47.97, -0.7)          # the photo has the left one nearer the middle, where its boss would trap the receiver
LID_REAR = (33.0, REAR_Y - 2.4)
LID_IN = {"r": (23.2, -10.7), "l": (ROOF_X1["l"] - INSERT_R - INSERT_WALL, 2.95)}   # the left one clears the receiver so the board lifts out
PIT_CAP = 0.45                    # domed end of a blind bore, height over radius
BOSS_L_X1 = ROOF_X1["l"]
POST_L_X1 = FLAP_SCREWS[0][0] + INSERT_R + INSERT_WALL     # as slim as the insert allows: the receiver wires come up beside it
RX_X = (BOSS_L_X1 + WHEEL_FACE - WALL) / 2                # between the boss and the wheel wall
HEAD_ROOM_R = 2.1
BASE_SINK = 2.2                   # cap heads sit flush in the motor mount
LID_SCREW_L, FORK_SCREW_L, BASE_SCREW_L, SWITCH_SCREW_L = 5.0, 6.0, 6.0, 6.0
LID_PIT = LID_SCREW_L - LID_T - INSERT_R * PIT_CAP / 2      # the screw tip ends in the domed end of its bore
PHASE_HOLE = (3.5, 11.6)          # (y, z) where the weapon leads enter the right pod
PHASE_R = 2.2

BLACK, STEEL, BRIGHT, WHITE, DARK = "#17191a", "#55595c", "#b9bec2", "#eef0ea", "#26292b"

# ------------------------------------------------------------------------------------------------ blade outline
# param: organic outline of the real blade traced through the solved camera, (y, z) from the axle; `HEEL` is hidden in the
# photo and set, with a 0.56 mm shift of the trace, so the blade balances
EDGE = [(-10.04, 34.2), (6.36, 17.6), (10.96, 12.6), (14.06, 7.0), (15.06, 2.0), (14.56, -3.5), (15.56, -8.0), (19.96, -14.2)]
BELLY = [(19.96, -14.2), (14.86, -20.0), (8.06, -23.6), (1.16, -25.0)]
HEEL = [(1.16, -25.0), (-6.49, -24.21), (-12.75, -16.33), (-12.74, -6.49), (-14.29, -0.5), (-12.94, 6.0)]
NAPE = [(-12.94, 6.0), (-12.84, 10.6), (-9.34, 15.0), (-9.04, 19.5), (-11.44, 24.6), (-15.84, 28.8)]
TIP = [(-15.84, 28.8), (-17.04, 31.0), (-16.04, 33.0), (-13.14, 34.6), (-10.04, 34.2)]
# param: end


def polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)
