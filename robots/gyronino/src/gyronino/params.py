"""Named sizes (mm) of GYROniNO and the relations between them. X right, Y forward, Z up, floor z = 0, box rear y = 0.

[photo] = solved from the three AWS photos (camera + landmark fit, robot/pose notes in DESCRIPTION.md); scale from the
ring diameter. [part] = given by a bought part. Everything else follows from those by the relations below.
"""
from robot.cad import gears
from robot.cad.bay import Box3
from robot.cad.chassis import Pack

# ---------------------------------------------------------------- electronics (catalogue ids)
BATTERY = "lipo_2s_350"
ESC = "bbb_brushless_esc_20a"
RX = "malenki_nano"

# ---------------------------------------------------------------- shaft line and weapons
SHAFT_Y, SHAFT_Z = 70.4, 47.6        # [photo] cross shaft centre
RING_R, RING_IN = 26.0, 20.6         # [photo] ring weapon rim
RING_LUG = 2.0                       # [photo] tooth lugs stand this far out of the rim
RING_PHASE = 20.0                    # [photo] spoke angle from vertical
SHEET = 3.0                          # steel sheet of both weapons
CLAW_R, CLAW_IN = 38.0, 34.0         # [photo] bar, hooked end: outer and inner radius of the crescent
CLAW_SPAN = (-48.0, 16.0)            # [photo] from its cutting tip to its heel, deg
CLAW_TURN = 0.0                      # [photo] hook against the fishtail, off the straight line
EYE_AT, EYE_R, EYE_RIM = (4.5, 24.5), 7.9, 3.2     # [photo] the eye that carries the crescent
TAIL_R, TAIL_FLARE = 44.8, 31.8      # [photo] fishtail: end radius, where the flare starts
TAIL_W, TAIL_END_W = 9.0, 19.0       # [photo] arm and end widths
BAR_HUB_R, BALANCE_STEPS = 14.0, 12  # hub disc, hidden behind the gear; its offset balances the bar
BAR_PHASE = 67.0                     # [photo] fishtail forward and down
BAR_PHASE_72 = 155.0                 # [photo] AWS 72: bar fitted the other way round, fishtail up
RUB = 1.0                            # running gap of a weapon to anything that stands still
MODULE, Z_GEAR, Z_PINION = 1.4, 24, 14  # [photo] about 22-24 teeth on a 36 mm bevel gear
FACE, WEB = 5.0, 2.0                 # tooth length along the cone, solid web behind the teeth

SHAFT_D = 5.0                        # [part] MR85ZZ bore
BRG_OD, BRG_W = 8.0, 2.5             # [part] MR85ZZ
BRG = "MR85ZZ 5x8x2.5"
MOTOR_SHAFT_D = 2.0                  # [part] bbb_be1806

GEAR_R, PINION_R = MODULE * Z_GEAR / 2, MODULE * Z_PINION / 2
GEAR_HEEL = gears.pitch_height(MODULE, Z_GEAR, Z_PINION)              # tooth root plane at the heel, from the crossing point
GEAR_BACK = GEAR_HEEL + WEB          # back face of a big gear, from the same point
_TOE = 1 - FACE / (GEAR_R**2 + PINION_R**2) ** 0.5
GEAR_FRONT = GEAR_HEEL * _TOE        # its inner (toe) face

RING_X = 0.0                         # mid plane of the ring
MOTOR_X = RING_X - SHEET / 2 - GEAR_BACK           # ring is bolted to the back of gear 1; the pinion axis follows
HUB_L = 7.9                          # [photo] boss that sets the bar outboard of gear 2
BAR_X = MOTOR_X - GEAR_BACK - HUB_L - SHEET / 2
HUB_R = 11.6                         # screw circle + edge
HUB_BOLT_R, HUB_BOLTS = 8.2, 4       # M2 through the sheet into the gear
ARM_R_X = RING_X + SHEET / 2 + RUB + 0.5           # inner faces of the two arms
ARM_L_X = BAR_X - SHEET / 2 - RUB - 0.5
BOSS_HALF = GEAR_FRONT - gears.ROOT_LAP - RUB - 0.1                       # housing boss between the gears

# ---------------------------------------------------------------- body
WALL = 1.8
X_R, X_L = 30.0, -51.7               # [photo] pods
DEPTH = 38.9                         # [photo] fore-aft size of the box
Z0, Z1 = 3.5, 38.4                   # [photo] box bottom and top
CHAMFER_Y, CHAMFER_Z = 12.6, 15.5    # [photo] rear top corner cut: from (0, CHAMFER_Z) to (CHAMFER_Y, Z1)
END_T, REAR_T = 2.4, 2.0             # orange end plate and rear plate
SLOT_X = (BAR_X - SHEET / 2 - RUB - 0.6, BAR_X + SHEET / 2 + RUB + 0.6)
SLOT_Y = SHAFT_Y - TAIL_R - RUB - 0.6              # the bar sweeps through a slot in the front of the box
ARM_T = 6.0                          # right arm thickness along the shaft
ARM_L_T = 5.0                        # left arm plate, flush with the side of the box
ARM_TIP_R, CAP_R = 5.6, 6.0                      # [photo]
SCREW_FLOOR = 2.1                    # arm material between the M3 shaft screw head and the shaft end
SHAFT_TIP, SHAFT_TIP_DEG = 0.8, 43.0  # cone on both shaft ends, seated in a matching cone: self-centring, no sharp corner in the arm
SHAFT_X = (X_L + SCREW_FLOOR, ARM_R_X + ARM_T - SCREW_FLOOR)
FLANGE_T, FLANGE_X1 = 3.4, 21.0      # right arm root flange on the front of the box

# ---------------------------------------------------------------- floor, motor, housing
FLOOR_Z, FLOOR_T = 4.5, 2.0          # floor plate under motor and housing; the right foot runs below it
FLOOR_X = (MOTOR_X - 14.0, MOTOR_X + 14.0)         # as wide as the housing base
HOUSE_FRONT = 15.2                   # front of the housing foot and of the floor plate under it, from the shaft
FLOOR_GAP = 1.4                      # air round the floor plate in that step: room for the rounded corners of the step
FLOOR_Y = (SLOT_Y + FLOOR_GAP, SHAFT_Y + HOUSE_FRONT)     # its rear end laps under the box, in a step of the box floor
SKID_X, SKID = (-46.0, 17.0), 6.0    # two pads under the rear of the box
MOTOR_L, MOTOR_BASE = 18.5, 9.25     # [part] bbb_be1806: base face to bell cap, base to its own origin
MOTOR_BASE_R, BELL_R = 9.5, 11.5     # [part]
MOTOR_BOLTS = ((6.0, 0.0), (8.0, 90.0))            # [part] M2 base taps: radius, angle (two each, 180 deg apart)
MOTOR_Z = FLOOR_Z + FLOOR_T + MOTOR_BASE
BELL_TOP = MOTOR_Z - MOTOR_BASE + MOTOR_L
LEG_Y = (BELL_R + RUB + 0.3, 28.0)   # housing legs, measured from the shaft, either side of the bell
HOUSE_W = 10.0                       # housing width along the shaft (between the two gears)
HOUSE_TOP = 22.1                     # [photo] orange top above the shaft
HOUSE_NOSE = (18.5, HOUSE_FRONT)      # [photo] front edge of the housing: at the shaft line, and at the floor in front of the motor
HOUSE_LOBE = 14.9                    # [photo] half width of that top
LOBE_ROUND = HOUSE_LOBE / 3

# ---------------------------------------------------------------- feet and horns
FOOT_R_TIP = (-17.5, 106.5)          # [photo]
FOOT_L_TIP = (-49.0, 87.5)           # [photo]
FOOT_W, FOOT_TIP_W, FOOT_H = 6.4, 3.4, 5.0         # [photo]
FOOT_R_ROOT = 18.8                   # [photo] wide block the right foot starts from; all four motor screws clamp it
FOOT_R_W = 9.0                       # [photo] blade of the right foot where it leaves that block
FOOT_R_Y = (SHAFT_Y - 10.9, FLOOR_Y[1] + FLOOR_GAP)            # block under the floor plate, then the taper to the tip
FOOT_R_T = 3.0                       # sole thickness under the plate
FOOT_L_H = 7.5                       # room for the inserts in its root
FOOT_L_Y = (DEPTH + 1.0, DEPTH + 19.0)
HORN_X = (-14.2, -25.8)              # [photo]
HORN_Z = 55.0                        # [photo]
HORN_W, HORN_Y = 3.2, (18.5, 31.8)

INSERT_L, INSERT_BOSS_R = 4.0, 3.6   # [part] M2 x 4 heat-set insert and the boss it needs

# ---------------------------------------------------------------- where the screws go
REAR_SCREW_X = (X_L + 8.0, X_R - 12.5)
HORN_BASE, HORN_BOLT = 2.0, 4.2
FLOOR_BOLTS = ((-22.5, FLOOR_Y[0] + 4.8), (-9.0, FLOOR_Y[0] + 4.8))
HOUSE_BASE_X, HOUSE_BASE_H = 13.6, 11.0             # half width and height of the wide foot of the housing; its top passes under the ring
HOUSE_BOLT, HOUSE_BOLT_Y = 9.8, (13.4, 21.0)                # beside and behind the shaft
ARM_BOLTS = tuple((x, z) for x in (12.8, 18.4) for z in (Z0 + 7.0, Z1 - 7.0))      # the ESC slides out between the rows
ARM_TOE = (10.6, 8.0)               # [photo] low front corner of the right arm: length, top above the box bottom
FOOT_L_BOLTS = tuple((DEPTH + d, Z0 + FOOT_L_H / 2) for d in (6.0, 15.0))
SWITCH_AT, SWITCH_BOLT = (12.0, 20.0), 7.5                           # [part] ears on 15 mm
SWITCH_POST_R = 2.6                  # posts the switch screws cut their thread in
SWITCH_FLANGE, SWITCH_FLANGE_Z = 0.5, 1.75                            # [part] flange thickness, its underside above the origin
SWITCH_BODY, SWITCH_DEPTH = (11.5, 7.1), 6.0                          # [part] body + room all round
SWITCH_TOP = Z1 + SWITCH_FLANGE

# ---------------------------------------------------------------- small details
CORNER_R = 1.1                       # inside corners of the prints
BACKLASH, SLIDE = 0.2, 0.05
PIN_D = 2.2                          # weapon lock pin: through the right arm into the hub of the ring
SPOKE_W, LUG_W = 4.0, 5.0            # [photo]
SPACER_R = 3.2                       # 5 x 6.4 tube: rides the MR85 inner race, clear of its shield
PINION_HUB_R, SHAFT_FLAT = 5.0, 0.6  # flat of the motor shaft, from its axis
PINION_TOP_Z = SHAFT_Z - GEAR_R * _TOE
PINION_TOP = SHAFT_Z - GEAR_R * _TOE + MODULE                        # clear space the pinion needs under the shaft
HOUSE_RIM = 3.0                      # frame left round the window
HOUSE_WINDOW, HOUSE_SPOKE = (5.5, 14.0), 5.0
LIP, LIP_T = 6.0, 2.0                # right arm hooks over the top edge of the box: locates it, takes the up load
LEADS_W, LEADS_H = 10.0, 7.0         # channel of the motor leads: under the housing foot, then through the front wall
LEADS_GAP = 0.3                      # their roof stops this far from the box
LEADS_X = (MOTOR_X - LEADS_W / 2, MOTOR_X + LEADS_W / 2)
LEADS_Z = (FLOOR_Z + FLOOR_T + WALL + 1.3 * CORNER_R, FLOOR_Z + FLOOR_T + LEADS_H + 1.0)
MOTOR_HUB_R = 3.0                    # [part] relief for the shaft end and circlip under the motor

# ---------------------------------------------------------------- bought parts in the box (world frame, sizes from the catalogue)
TAPE = 0.1                           # under battery and ESC
BATTERY_END = 1.4                    # free behind the battery, for its corners in the rounded box
_BAT, _ESC, _RX = (Pack.of(i).size for i in (BATTERY, ESC, RX))
BATTERY_AT = (round(X_L + WALL + BATTERY_END + _BAT[0] / 2, 3), WALL + 1.2 * CORNER_R + _BAT[1] / 2, Z0 + WALL + TAPE + _BAT[2] / 2)     # on the box floor
ESC_AT = (-20.0, DEPTH - WALL - TAPE - _ESC[2] / 2, (Z0 + Z1) / 2)      # on edge, flat on the front wall
RX_AT = (12.6, BATTERY_AT[1] + 0.3, Z0 + WALL + SLIDE + _RX[2] / 2)     # on the box floor beside the battery


def _box(at, size):
    return Box3(*(tuple(c + s * d / 2 for c, d in zip(at, size)) for s in (-1, 1)))


BATTERY_BOX, RX_BOX, ESC_BOX = _box(BATTERY_AT, _BAT), _box(RX_AT, _RX), _box(ESC_AT, (_ESC[0], _ESC[2], _ESC[1]))


def origin(part):
    """World point a part is drawn from: on the axis for what turns, the world origin for what stands still."""
    if part in ("ring", "bar", "gear_ring", "gear_bar"):
        return (0.0, SHAFT_Y, SHAFT_Z)
    return (MOTOR_X, SHAFT_Y, MOTOR_Z) if part in ("pinion", "motor_shaft") else (0.0, 0.0, 0.0)
