"""The Undertaker: named sizes in mm.

AWS 66 and AWS 67 were solved together as two pinhole cameras (left/right symmetry, shared 3D points, 1 to 5 px error).
Scale: 101.6 mm over the side guards, the 4 inch cube the robot was built for. Frame: +y front, z up, floor at z = 0;
+x is the side with "The" (left in the photos, which look at the front).
"""
# --- heights
DECK_Z = 28.8                   # flat rear deck
SLOPE_Y, SLOPE = -21.0, 0.186   # the deck falls forward from here (10.5 degrees, the layer steps in photo 67)
CEILING_Y = -22.9               # the ceiling starts to fall here, on a straight stretch of the flank walls
CEILING_STEP = 0.4              # and steps down by this first, so the two rounded halves meet cleanly
PAD_Z, PAD_T = 24.6, 2.0        # sunk round motor pad
BASE_T = 1.2
BASE_Z = 8.6                    # underside of the base plate
FLOOR = BASE_Z + BASE_T         # inside floor
DECK_T = 1.3
WALL = 1.4
IN_R, ROOT_R = 1.3, 1.05        # inside corners in plan and along floors
FILLET_CHANGE = 0.05            # a fillet that changes the volume more than this went wrong

# --- plan, right half (x, y)
FLANK_X = 46.8                  # outer flank, where the guards bolt on
NOTCH_Y = -32.0                 # front of the wheel notch
STEP_X, STEP_Y = 36.0, -45.4    # raised deck beside the wheel, and its rear edge
BAR_X, REAR_Y = 37.4, -59.2     # low motor bar
BLOCK_X = 19.8                  # battery-lid block
FACET = (FLANK_X, -16.4)        # flank to front facet
KINK_R = 9.0
AXIS_Y = -5.0                   # weapon axis
NOSE_TIP = 9.4
NOSE_R = 21.0                   # nose arc: tip, guard middle and guard end in photo 67 lie on one circle
NOSE_X = 18.6                   # arc ends here and the concave run to the facet starts

# --- weapon motor bay (BE1806, base up)
BELL_R, BELL_GAP = 11.5, 1.2
BAY_R = BELL_R + BELL_GAP
BAY_WALL = 1.3
MOTOR_HALF = 9.25
MOTOR_BASE = PAD_Z - PAD_T
MOTOR_Z = MOTOR_BASE - MOTOR_HALF
BELL_FACE = MOTOR_BASE - 2 * MOTOR_HALF
MOTOR_TURN = -41.0              # turn of the 16 x 12 screw cross, from the photos
STATOR_X, STATOR_Y = 8.0, 6.0
PAD_HOLE_R = 3.8                # the opening round the motor's bearing
PAD_R = 12.0
LEAD_R, LEAD_UP, LEAD_W, LEAD_H = 12.4, 7.7, 7.0, 6.0
LEAD_DEG = 318.0                # the phase leads leave the bay to the rear on the ESC side

# --- ring blade, own frame: z = 0 at mid thickness, origin on the axis; angles from +x
BLADE_T = 2.0
SHIM_T, SHIM_R = 0.3, 9.0       # brass shim: keeps the blade screws out of the windings
BLADE_Z = BELL_FACE - SHIM_T - BLADE_T / 2
# param: traced outline (photo 67 rays on the blade plane): (angle, radius) of the outer edge, a snail from the gullet round to the tooth
RIM = ((-18.0, 30.7), (-45.0, 32.8), (-80.0, 34.3), (-120.0, 35.1), (-165.0, 35.4), (-200.0, 35.5), (-240.0, 35.6), (-280.0, 35.9),
       (-315.0, 36.5), (-330.0, 37.5))
TOOTH = ((-341.0, 39.4), (-342.4, 38.2))
GULLET = ((26.6, 11.2), (25.3, 8.0), (26.4, 4.0), (28.2, -1.0))
HOLE = ((10.0, 19.6), (-6.0, 21.0), (-30.0, 22.4), (-60.0, 24.2), (-90.0, 27.0), (-125.0, 28.6), (-165.0, 29.0), (-200.0, 29.0), (-240.0, 29.1),
        (-280.0, 29.2), (-310.0, 29.6), (-326.0, 28.8))
# param: end
SPOKES = ((25.5, 7.0), (162.5, 4.8), (270.04, 4.594))      # angle, width; the third is hidden under the body and balances the tooth side
SPOKE_R = 1.8                   # inside corners of the cut-outs
HUB_R = 9.0
BLADE_PCR, BLADE_SINK = 4.5, 0.1
SHAFT_CLEAR_R, SHAFT_D, SHAFT_STUB = 1.25, 2.0, 2.5
SHAFT_TOP = PAD_Z - 1.2

# --- nose guard strip
GUARD_T, GUARD_Z0, GUARD_H = 1.0, 8.6, 13.0
GUARD_X = 18.9                  # half width of the strip
GUARD_SCREW = (17.1, 18.6)      # x, height
GUARD_CUT = 1.5                 # screw holes run this deep so they clear the curved inner face
GUARD_PILOT = 1.5               # and their pilots break into the motor bay instead of leaving a skin

# --- drive
WHEEL_R = 15.0
AXLE_Y = -51.6
TYRE_IN, TYRE_W = 38.9, 7.5
TYRE_OUT = TYRE_IN + TYRE_W
RIM_R, RIM_T, LIP_R, LIP_W = 12.2, 1.2, 12.9, 0.8
WEB_T, HUB_BOSS_R, HUB_IN = 1.4, 3.6, 37.9
RIBS, RIB_R = 36, 0.6
SHAFT_R, SHAFT_FLAT, BORE_FIT = 1.5, 1.0, 0.03
GM_FACE, GM_BACK = 11.25, 11.25
GM_HALF_W, GM_HALF_H, GM_GAP, GM_TOP_GAP = 6.0, 5.0, 0.3, 0.3
GM_POCKET_R = 1.02              # largest corner the square gearbox passes with those gaps
GM_END_WALL, GM_BOSS_R = 1.2, 2.4
GM_X = BAR_X - GM_END_WALL - GM_FACE - GM_GAP
GM_STOP_T, GM_SLOT_W, GM_SLOT_H = 1.5, 8.4, 2.5
MID_DOOR = 4.0                  # the bay between the motors opens this far into the battery room
SHELF_Z0 = WHEEL_R + GM_HALF_H + GM_TOP_GAP
SHELF_T = 1.3
SHELF_Z = SHELF_Z0 + SHELF_T
SHELF_HOLE = (7.9, 11.8, -55.0, -48.5)      # motor leads drop through here, beside the receiver
BAY_REAR = REAR_Y + WALL

# --- lid
LID_T, LID_H = 1.3, 2.4
LID_FRONT = -38.4
LID_REAR = REAR_Y
EAR_AT, EAR_R = (21.0, -56.3), 2.9
TAB_AT, TAB_R = (0.0, -35.4), 4.4
RIM_IN = 1.5                    # opening edge inside the lid's edge

# --- electronics
BAT_AT, BAT = (0.0, -34.7), (36.0, 18.0, 11.0)
BAT_RIB_X, BAT_RIB_W, BAT_GAP, BAT_TOP_GAP = (7.5, 12.5), 1.4, 0.2, 0.25
RX_AT, RX = (-4.4, -48.5), (23.0, 16.0, 5.0)
ESC_AT, ESC = (26.5, -19.6), (22.0, 11.0, 4.0)
SWITCH_AT, SWITCH = (-28.9, -41.0), (11.8, 3.8, 4.0)
SWITCH_GAP, SWITCH_SINK, SWITCH_CUT = 0.2, 0.3, 5.0

# --- screws
BOSS_R = 2.7
FLANK_BOSS = (43.4, -29.2)      # base screw column at the rear of each flank; its tip shows as the small deck hole in the photos
NOSE_BOSS = (15.2, -0.6)        # base screw column beside the motor bay
REAR_BOSS = (0.0, -56.6)
BASE_SCREWS = (FLANK_BOSS, NOSE_BOSS)
GUARD_BOLTS = ((-29.2, 23.6), (-18.6, 14.6))            # side guard screws (y, z)
GUARD_BOLT_L = 5.6              # thread column depth behind the flank

# --- side guards: outline in (y, z), averaged from both sides in photo 67
SIDE_T = 2.8
SIDE_IN = FLANK_X
WHEEL_GAP, WHEEL_GAP_T = 1.2, 1.0               # guard thinned beside the tyre so it runs clear
# param: traced side outline
SIDE = ((-64.6, 17.5), (-62.4, 24.4), (-57.4, 28.6), (-51.0, 29.7), (-44.0, 28.6), (-36.0, 26.6), (-19.0, 25.0), (-13.0, 22.2),
        (-4.0, 15.6), (3.6, 5.0), (4.4, 1.6), (2.8, 0.4), (0.2, 1.0), (-9.0, 9.4), (-17.0, 10.4), (-36.0, 6.0), (-52.0, 4.4), (-61.0, 9.0))
# param: end
SIDE_FILLETS = (3.0, 2.0, 1.2, 0.6)

# --- lettering
INK_T, INK_CRUMB = 0.1, 0.05    # film thickness, shortest edge to leave
INK_CUT_R = (0.12, 0.14, 0.16, 0.19, 0.11)     # inside corner radii a film cutter leaves, first that fits
FONT = "DejaVu Sans"
# part: (carrier, colour, ((text, centre, font size), ...)); read from the front, as in the photos
LETTERING = {"name": ("shell", "white", (("UNDERTAKER", (0.0, -26.9), 9.0),)),
             "name_the": ("shell", "black", (("The", (28.5, -38.4), 6.0),)),
             "motto": ("lid", "white", (("Rest in", (0.0, -52.2), 6.0), ("pieces", (0.0, -45.4), 6.0)))}
