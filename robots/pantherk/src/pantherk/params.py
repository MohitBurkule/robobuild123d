"""Pantherk II master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, z = 0 on the wheel axles.

Built to the AWS 67 photo (blue robot, one side blade on the robot's right); the clear tape lips that run ahead of the
prongs are from AWS 68. No photo has a scale: width comes from the 4 inch cube the robot was built for, the rest are
ratios read from the photos.
"""
from robot.cad.chassis import Gearmotor, Pack

# ---- bought parts -------------------------------------------------------------------------------------------
MOTOR_ID = "n10_2200rpm_6v"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "malenki_nano"
SWITCH_ID = "switch_slide_12x4"
INSERT_ID = "heatset_m2"
LENGTHWISE = 90                    # degrees: long side along Y
MOTOR = Gearmotor.of(MOTOR_ID, lying=False)      # sizes of all of these are measured from the catalogue solids
BATTERY, ESC, SWITCH = (Pack.of(i, LENGTHWISE) for i in (BATTERY_ID, ESC_ID, SWITCH_ID))
SW_W, SW_L, SW_H = SWITCH.size
INSERT_R, INSERT_L = 1.6, 3.0

# ---- fits ---------------------------------------------------------------------------------------------------
FIT = 0.1                          # snug pocket, per side
CLEAR = 0.2                        # sliding fit, per side
RUN = 1.2                          # running clearance beside a tyre
PRESS = 0.1                        # heat-set bore undersize, per side
BORE_R = INSERT_R - PRESS
BOSS_R = 2 * INSERT_R
HEAD_R, HEAD_H, HEAD_CLEAR = 1.75, 1.3, 0.25   # M2 ISO 7380 button head
SCREW_R = 1.2                      # M2 clearance hole

# ---- wheels -------------------------------------------------------------------------------------------------
WHEEL_R = 14.0
WHEEL_W = 8.2
WHEELBASE = 43.0
AXLE_Y = WHEELBASE / 2
BORE_HALF = 3.0
SHAFT_GAP = -0.1                   # TPU bore is undersize and grips the shaft
TREAD_N, TREAD_D = 36, 0.9
HUB_R, RIM_R = 4.4, 10.6           # the three kidney openings lie between hub and rim
SPOKES, SPOKE_W = 3, 3.0
WINDOW_DEPTH = 4.0
BORE_FLAT = 0.95                   # D flat of the bore; the shaft flat sits at 1.0
FLOOR_Z = -WHEEL_R

# ---- tub ----------------------------------------------------------------------------------------------------
TUB_HX = 34.5
TUB_HY = 34.6
WALL = 2.0
FLOOR_T = 1.6
TUB_Z0, TUB_Z1 = -11.0, 10.5
IN_X, IN_Y = TUB_HX - WALL, TUB_HY - WALL
IN_Z = TUB_Z0 + FLOOR_T
WHEEL_X = TUB_HX + RUN + WHEEL_W / 2
WHEEL_OUT_X = WHEEL_X + WHEEL_W / 2
MOTOR_X = IN_X - MOTOR.face        # gearbox face against the inside of the side wall
RIB = 1.4                          # motor cradle walls and rear stop
RIB_TOP = 2.0                      # they end this far above the shaft
STOP_LOW = 1.5                     # the rear stop ends this far below the shaft: the motor's leads pass over it
SADDLE = 3 * RIB
MOTOR_IN_X = MOTOR_X + MOTOR.tail
SADDLES = tuple((x, x + SADDLE) for x in (MOTOR_IN_X, IN_X - 2 * SADDLE))

# ---- lid ----------------------------------------------------------------------------------------------------
LID_T = 2.0
LID_Z0 = TUB_Z1 - LID_T
LID_HX, LID_HY = IN_X - CLEAR, IN_Y - CLEAR
TAB_X, TAB_W = 21.1, 7.6          # the two black tabs that run forward over the front block
TAB_OVER = 4.6
PIC_HX, PIC_Y0, PIC_Y1, PIC_T = 24.2, -24.6, 21.0, 0.9   # edges 3 mm clear of the screw heads
PAD_WALL, PAD_L = 1.2, 14.0        # hold-down ribs under the lid, two on the battery and two on the ESC
MOTOR_PAD_HW = 1.0                 # half width of the rib on a motor
SHAFT_PLAY = 0.5                   # round the shaft in its U-slot in the side wall
TONGUE_PLAY = 1.2                  # over the shaft, under the lid tongue that closes the slot
ROUND = 1.1                        # inside corners in the load paths
LID_CORNER_R = 2.0
SEAT_R = 1.5                       # upright inside corners of the tub
LID_SEAT_R = LID_CORNER_R + CLEAR  # and of the seat that the lid sinks into
END_STEP = 0.08                    # end radius of a rounded pocket is a touch smaller, so corners stay clean faces
LAYER = 0.25
LID_EDGE_R = ROUND + 0.3           # underside edge, clears the rounded corner of the boss seats

# ---- lid screws: four corners, rear middle, one per side --------------------------------------------------------
LID_BX = IN_X - BOSS_R
LID_BY = IN_Y - INSERT_R - 1.2
SIDE_SCREW_Y = 6.5
LID_SCREWS = [(-LID_BX, -LID_BY), (LID_BX, -LID_BY), (-LID_BX, LID_BY), (LID_BX, LID_BY), (0.0, -LID_BY),
              (LID_BX, SIDE_SCREW_Y), (-LID_BX, SIDE_SCREW_Y)]

# ---- side pods and side guard -----------------------------------------------------------------------------------------
POD_HY = AXLE_Y - WHEEL_R - RUN
POD_Z1 = 7.0
GUARD_T = 2.5
GUARD_X0 = WHEEL_OUT_X + 1.6
POD_R_X = GUARD_X0
POD_L_X = WHEEL_OUT_X
GUARD_SCREWS = [(0.0, -6.6), (0.0, 2.6), (49.2, -7.6)]     # (y, z): two in the side pod, one in the prong lug
LUG = (-11.4, -3.8)                # z range of the lug that carries the guard at the front
LUG_Y1 = 53.0
GUARD_YZ = [(-32.0, -10.0), (-29.0, -12.8), (50.0, -12.8), (53.0, -9.0), (48.0, 1.0), (32.0, 8.5), (-32.0, 8.5)]

# ---- front block and prongs ----------------------------------------------------------------------------------------
BLOCK_T = 4.0
FRONT_Y0 = TUB_HY
FRONT_Y1 = FRONT_Y0 + BLOCK_T
PRONG_OUT, PRONG_W = 41.6, 22.4
PRONG_IN = PRONG_OUT - PRONG_W
PRONG_Y = 60.0
FRONT_Z0 = FLOOR_Z + 0.8
TIP_T = 1.7                        # blunt enough that 300 N on one prong stays under the PETG yield
FRONT_SIDE_Y = FRONT_Y0 + 1.3      # the outer corner flares at 45 deg from here, clear of the front tyre
RAMP = [(40.6, TUB_Z1), (45.5, 3.0), (52.0, -5.0), (PRONG_Y, FRONT_Z0 + TIP_T)]
BEVEL = 5.0                        # bevel along the outer top edge of each prong
SHELL = 2.0
CAV_Z1 = LID_Z0 - 2 * SHELL + 1.4
LOAD_REACH = 4.5                   # inside corners this close to a screw are rounded
NOSE_IN, NOSE_BACK = 4.0, 5.0       # plan chamfer at the outer corner of each tip
NAME_RAMP = [(FRONT_Y0 + 6.0, TUB_Z1), (53.0, -3.0), (54.0, FRONT_Z0 + TIP_T)]      # AWS 66 build: full-width name-plate wedge
FRONT_SCREW_X = (-13.0, 0.0, 13.0)
FRONT_SCREW_Z = 0.0

# ---- clear lips: the photo's packing tape, built as bolted 0.5 mm polycarbonate so a hit cannot peel it off ------------
LIP_T = 0.5
LIP_W = 18.0
LIP_OVER = 7.0
LIP_Z = FLOOR_Z + 0.25              # underside of the flat run
LIP_BEND = 1.5                     # bend radius on the outline
LIP_HOLD = 0.9                     # share of the middle ramp face the lip lies on
LIP_SCREW_DX = 6.0
LIP_SCREW_F = 0.45                 # screw position along the middle ramp face
LIP_BAR = 2 * BOSS_R - 0.6               # width of the bar under the ramp that takes the lip inserts

# ---- electronics ------------------------------------------------------------------------------------------------------
BAT_X = 16.4                       # clear of the lid boss above, so the pack lifts straight out
FENCE_T, FENCE_H = 1.2, 3.0      # low rings that stop the battery and ESC sliding
ESC_X = -17.2                      # clear of the switch tray
ESC_LAP = 3.0                      # its ring stands round the corners only: leads leave at both ends
SW_X, SW_Y = -29.4, -6.0
SW_Z = LID_Z0 - CLEAR / 2 - SW_H / 2
SLOT_X = (SW_X - 1.2, SW_X + 2.2)          # opening shows the slider and one end of the body, the rim holds the rest
SLOT_Y = (SW_Y - 3.0, SW_Y + 6.2)

# ---- AWS 66 build (white), from a camera solved on the photo (tools/photo_cal.py) -----------------------------------------
# PHOTO: lid without tabs, an open slot ahead of the picture, a clear guard on both sides, a clean name plate
W_PIC_HX, W_PIC_Y0, W_PIC_Y1 = 30.5, -29.3, 23.4
W_PIC_CLEAR = 0.9                  # picture stops this far from the screw heads and the switch slot
W_PIC_T, W_PIC_R = 1.09, 1.03      # deep enough that the foot of its recess is rounded all round, beside the screws too
W_GUARD_T = 2.0                    # clear polycarbonate sheet
W_FRONT_SCREW_X = (-8.0, 0.0, 8.0)  # between the front motors, so a straight driver reaches the heads; PHOTO: two heads at about 12 show in the slot
W_VENT_HX, W_VENT_Y = 20.5, (28.0, 30.4)
W_GUARD_YZ = [(-16.0, -12.8), (68.0, -12.8), (72.0, -9.5), (32.0, 8.5), (-16.0, 8.5)]

NAME_ROWS = (("PANTHERK", 6.7, 10.2, 6.7, 8.3), ("II", 14.9, 4.2, 2.6, 3.2))     # PHOTO: text, middle down the ramp, height, width, pitch
NAME_STROKE, NAME_II_STROKE = 1.9, 1.0
NAME_T, NAME_WEB = 1.0, 0.6        # deep enough that the skin of the plate over the spine prints: letters, and the hidden spine under their feet that joins them into one print body
NAME_SPINE, NAME_SPINE_AT = 1.4, 1.1      # narrower than the 1.6 gap between two letters
GLYPHS = {                         # strokes on a unit box, x to the reader's right, y up
    "P": [((0, 0), (0, 1)), ((0, 1), (1, .8)), ((1, .8), (0, .5))],
    "A": [((0, 0), (.5, 1)), ((.5, 1), (1, 0)), ((.2, .35), (.8, .35))],
    "N": [((0, 0), (0, 1)), ((0, 1), (1, .85)), ((1, .85), (1, 0))],
    "T": [((0, 1), (1, 1)), ((.5, 1), (.5, 0))],
    "H": [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, .5), (1, .5))],
    "E": [((1, 1), (0, .8)), ((0, .8), (.7, .5)), ((.7, .5), (0, .2)), ((0, .2), (1, 0))],
    "R": [((0, 0), (0, 1)), ((0, 1), (1, .8)), ((1, .8), (0, .5)), ((0, .5), (1, 0))],
    "K": [((0, 0), (0, 1)), ((0, .5), (1, 1)), ((0, .5), (1, 0))],
    "I": [((.5, 0), (.5, 1)), ((0, 0), (1, 0)), ((0, 1), (1, 1))],
}
