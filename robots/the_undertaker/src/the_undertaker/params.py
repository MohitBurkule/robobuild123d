"""The Undertaker: named sizes in mm.

AWS 66 and AWS 67 were solved together as two pinhole cameras (left/right symmetry, shared 3D points, 1 to 5 px error).
Scale: 101.6 mm over the side guards, the 4 inch cube the robot was built for. Frame: +y front, z up, floor at z = 0;
+x is the side with "The" (left in the photos, which look at the front).
"""
from math import acos, atan2, cos, hypot, sin, sqrt

from robot.cad.chassis import Gearmotor, Pack


def mm(v):
    """A sum of sizes without the crumbs of binary arithmetic."""
    return round(v, 4)


# --- bought parts, by catalogue id: swap one here and the shell, the base plate and the spec follow (robot/cad/chassis)
DRIVE_MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180_turnabot"
RECEIVER = "malenki_nano"
WEAPON_ESC = "bbb_ant_esc"
POWER_SWITCH = "switch_slide_12x4"
GEARMOTOR, PACK, RX_PACK, ESC_PACK, SWITCH_PACK = Gearmotor.of(DRIVE_MOTOR), *map(Pack.of, (BATTERY, RECEIVER)), Pack.of(WEAPON_ESC, 180), Pack.of(POWER_SWITCH)

# --- body masters: the sides, the wheels and the rear are placed from these
FLANK_X = 46.8                  # outer flank, where the guards bolt on
REAR_Y = -59.2                  # rear wall of the motor bar
DECK_Z = 28.8                   # flat rear deck

# --- heights
SLOPE_Y, SLOPE = -21.0, 0.186   # the deck falls forward from here (10.5 degrees, the layer steps in photo 67)
CEILING_Y = -22.9               # the ceiling starts to fall here, on a straight stretch of the flank walls
CEILING_STEP = 0.4              # and steps down by this first, so the two rounded halves meet cleanly
PAD_Z, PAD_T = 24.6, 2.0        # sunk round motor pad
BASE_T = 1.2
BASE_Z = 8.6                    # underside of the base plate
FLOOR = mm(BASE_Z + BASE_T)     # inside floor
DECK_T = 1.3
WALL = 1.4
IN_R, ROOT_R = 1.3, 1.05        # inside corners in plan and along floors
FILLET_CHANGE = 0.05            # a fillet that changes the volume more than this went wrong

# --- drive motors: broad side down in snug pockets of the motor bar
WHEEL_R = 15.0
GM_GAP, GM_TOP_GAP = 0.3, 0.3
BAR_WALL = 1.3                  # motor bar in front of and behind the gearmotors
AXLE_Y = mm(REAR_Y + BAR_WALL + GM_GAP + GEARMOTOR.width / 2)
BAR_Y1 = mm(AXLE_Y + GEARMOTOR.width / 2 + GM_GAP + BAR_WALL)       # front of the bar, rear wall of the battery room

# --- plan, right half (x, y)
NOTCH_Y = mm(AXLE_Y + WHEEL_R + 4.6)                    # front of the wheel notch
STEP_X, STEP_Y = mm(FLANK_X - 10.8), mm(BAR_Y1 - WALL)  # raised deck beside the wheel, and its rear edge
BAR_X = mm(FLANK_X - 9.4)       # low motor bar
BLOCK_X = 19.8                  # battery-lid block
FACET = (FLANK_X, -16.4)        # flank to front facet
KINK_R = 9.0
AXIS_Y = -5.0                   # weapon axis
NOSE_TIP = 9.4
NOSE_R = 21.0                   # nose arc: tip, guard middle and guard end in photo 67 lie on one circle
NOSE_X = 18.6                   # the facet runs at the point of the arc with this x; a round of KINK_R blends the two


def nose_corners():
    """((x, y), (x, y)): the two corners of the right front half whose fillets KINK_R and NOSE_R give that nose exactly. They lie
    on the common tangent of both rounds."""
    mid, k = NOSE_TIP - NOSE_R, KINK_R
    ax, ay = NOSE_X, mid + sqrt(NOSE_R ** 2 - NOSE_X ** 2)
    n = hypot(FACET[0] - ax, FACET[1] - ay)
    ux, uy = (FACET[0] - ax) / n, (FACET[1] - ay) / n
    a = atan2(ux, -uy) - acos((k - ax * uy + (ay - mid) * ux) / (NOSE_R + k))       # where the rounds touch, seen from the nose centre
    px, py, tx, ty = NOSE_R * cos(a), mid + NOSE_R * sin(a), -sin(a), cos(a)
    w = ((py - ay) * tx - (px - ax) * ty) / (uy * tx - ux * ty)
    return (ax + w * ux, ay + w * uy), (px + (NOSE_TIP - py) / ty * tx, NOSE_TIP)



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
HOLE = ((10.0, 20.1), (-6.0, 21.5), (-30.0, 22.9), (-60.0, 24.2), (-90.0, 27.2), (-125.0, 28.8), (-165.0, 29.2), (-200.0, 29.2), (-240.0, 29.3),
        (-280.0, 29.4), (-310.0, 29.8), (-326.0, 29.0))
# param: end
SPOKES = ((25.5, 7.0), (162.5, 4.8), (270.04, 4.385))      # angle, width; the third is hidden under the body and balances the tooth side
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

# --- wheels
TYRE_IN, TYRE_W = mm(BAR_X + 1.5), 7.5
TYRE_OUT = mm(TYRE_IN + TYRE_W)
RIM_R, RIM_T, LIP_R, LIP_W = 12.2, 1.2, 12.9, 0.8
WEB_T, HUB_BOSS_R, HUB_IN = 1.4, 3.6, mm(BAR_X + 0.5)
RIBS, RIB_R = 36, 0.6
BORE_FIT = 0.03

# --- motor bar
GM_POCKET_R = 1.02              # largest corner the square gearbox passes with those gaps
GM_END_WALL, GM_SLOT_GAP = 1.2, 0.4      # wall at the gearbox face, room round its collar
GM_X = mm(BAR_X - GM_END_WALL - GEARMOTOR.face - GM_GAP)
GM_STOP_T, GM_SLOT_W, GM_SLOT_H = 1.5, mm(2 * GEARMOTOR.tab_out + 0.9), 2.5     # wall behind the can, its slot for the solder tabs
MID_DOOR = 4.0                  # the bay between the motors opens this far into the battery room
SHELF_Z0 = WHEEL_R + GEARMOTOR.height / 2 + GM_TOP_GAP
SHELF_T = 1.3
SHELF_Z = mm(SHELF_Z0 + SHELF_T)
SHELF_HOLE = (7.9, 11.8, mm(AXLE_Y - 3.4), mm(AXLE_Y + 3.1))      # motor leads drop through here, beside the receiver
BAY_REAR = mm(REAR_Y + WALL)

# --- lid
LID_T, LID_H = 1.3, 2.4
LID_FRONT = mm(BAR_Y1 + 5.6)
LID_REAR = REAR_Y
EAR_AT, EAR_R = (21.0, mm(REAR_Y + 2.9)), 2.9
TAB_AT, TAB_R = (0.0, mm(LID_FRONT + 3.0)), 4.4
RIM_IN = 1.5                    # opening edge inside the lid's edge

# --- electronics
BAT, RX, ESC, SWITCH = (p.size for p in (PACK, RX_PACK, ESC_PACK, SWITCH_PACK))
BAT_GAP, BAT_TOP_GAP = 0.2, 0.25
BAT_REAR = 0.3                  # pack to the rear wall of its room
BAT_AT = (0.0, mm(BAR_Y1 + BAT_REAR + BAT[1] / 2))
BAT_RIB_W, BAT_RIB_L = 1.4, (10.0, 6.0)                 # ribs from the deck round the pack: one in front, one at each end
RX_AT = (-4.4, mm(AXLE_Y + 3.1))
ESC_AT = (26.5, -19.6)
SWITCH_AT = (-28.9, mm(BAR_Y1 + 3.0))
SWITCH_GAP, SWITCH_SINK, SWITCH_CUT = 0.2, 0.3, 5.0

# --- screws
BOSS_R = 2.7
FLANK_BOSS = (mm(FLANK_X - 3.4), mm(NOTCH_Y + 2.8))      # base screw column at the rear of each flank; its tip shows as the small deck hole in the photos
NOSE_BOSS = (15.2, -0.6)        # base screw column beside the motor bay
REAR_BOSS = (0.0, mm(REAR_Y + 2.6))
BASE_SCREWS = (FLANK_BOSS, NOSE_BOSS)
GUARD_BOLTS = ((FLANK_BOSS[1], 23.6), (-18.6, 14.6))            # side guard screws (y, z)
GUARD_BOLT_L = 5.6              # thread column depth behind the flank
FACET_FILL = 1.8                # the front one runs this much further forward, into the slanted wall

# --- side guards: outline in (y, z), averaged from both sides in photo 67
SIDE_T = 2.8
SIDE_IN = FLANK_X
WHEEL_GAP, WHEEL_GAP_T = 1.2, 1.0               # guard thinned beside the tyre so it runs clear
# param: traced side outline
SIDE = ((mm(REAR_Y - 5.4), 17.5), (mm(REAR_Y - 3.2), 24.4), (mm(REAR_Y + 1.8), 28.6), (mm(REAR_Y + 8.2), 29.7), (-44.0, 28.6), (-36.0, 26.6), (-19.0, 25.0), (-13.0, 22.2),
        (-4.0, 15.6), (3.6, 5.0), (4.4, 1.6), (2.8, 0.4), (0.2, 1.0), (-9.0, 9.4), (-17.0, 10.4), (-36.0, 6.0), (mm(REAR_Y + 7.2), 4.4), (mm(REAR_Y - 1.8), 9.0))
# param: end
SIDE_FILLETS = (3.0, 2.0, 1.2, 0.6)

# --- lettering
INK_T, INK_CRUMB = 0.1, 0.05    # film thickness, shortest edge to leave
INK_CUT_R = (0.12, 0.14, 0.16, 0.19, 0.11)     # inside corner radii a film cutter leaves, first that fits
FONT = "DejaVu Sans"
# part: (carrier, colour, ((text, centre, font size), ...)); read from the front, as in the photos
LETTERING = {"name": ("shell", "white", (("UNDERTAKER", (0.0, -26.9), 9.0),)),
             "name_the": ("shell", "black", (("The", (28.5, LID_FRONT), 6.0),)),
             "motto": ("lid", "white", (("Rest in", (0.0, mm(LID_FRONT - 13.8)), 6.0), ("pieces", (0.0, mm(LID_FRONT - 7.0)), 6.0)))}
