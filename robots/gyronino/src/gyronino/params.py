"""Named sizes (mm) of GYROniNO and the relations between them. X right, Y forward, Z up, floor z = 0, box rear y = 0.

[photo] = solved from the three AWS photos (camera + landmark fit, robot/pose notes in DESCRIPTION.md); scale from the
ring diameter. [part] = given by a bought part. Everything else follows from those by the relations below.
"""
from robot.cad import gears

# ---------------------------------------------------------------- shaft line and weapons
SHAFT_Y, SHAFT_Z = 68.0, 46.0        # [photo] cross shaft centre
RING_R, RING_IN = 26.0, 21.0         # [photo] ring weapon rim
RING_LUG = 2.0                       # [photo] tooth lugs stand this far out of the rim
RING_PHASE = 20.0                    # [photo] spoke angle from vertical
SHEET = 3.0                          # steel sheet of both weapons
CLAW_R, TAIL_R = 34.0, 43.0          # [photo] bar: claw end and fishtail end radii
BAR_PHASE = 58.0                     # [photo] fishtail forward and down
RUB = 1.0                            # running gap of a weapon to anything that stands still
MODULE, Z_GEAR, Z_PINION = 1.5, 24, 14  # [photo] about 22-24 teeth on a 36 mm bevel gear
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
HUB_L = 6.5                          # [photo] boss that sets the bar outboard of gear 2
BAR_X = MOTOR_X - GEAR_BACK - HUB_L - SHEET / 2
HUB_R = 11.6                         # screw circle + edge
HUB_BOLT_R, HUB_BOLTS = 8.6, 4       # M2 through the sheet into the gear
ARM_R_X = RING_X + SHEET / 2 + RUB + 0.5           # inner faces of the two arms
ARM_L_X = BAR_X - SHEET / 2 - RUB - 0.5
BOSS_HALF = GEAR_FRONT - RUB                       # housing boss between the gears

# ---------------------------------------------------------------- body
WALL = 1.8
X_R, X_L = 24.0, -53.0               # [photo] pods
DEPTH = 34.0                         # [photo] fore-aft size of the box
Z0, Z1 = 5.0, 37.0                   # box bottom (on the floor plate) and top
CHAMFER_Y, CHAMFER_Z = 13.0, 21.0    # [photo] rear top corner cut: from (0, CHAMFER_Z) to (CHAMFER_Y, Z1)
END_T, REAR_T = 2.4, 2.0             # orange end plate and rear plate
SLOT_X = (BAR_X - SHEET / 2 - RUB - 0.6, BAR_X + SHEET / 2 + RUB + 0.6)
SLOT_Y = SHAFT_Y - TAIL_R - RUB - 0.6              # the bar sweeps through a slot in the front of the box
ARM_T = 6.0                          # right arm thickness along the shaft
ARM_L_T = 5.0                        # left arm plate, flush with the side of the box
ARM_TIP_R = 7.0                      # [photo]
SCREW_FLOOR = 2.5                    # arm material between the M3 shaft screw head and the shaft end
M3_K = 3.0                           # [part] ISO 4762 M3 head height
SHAFT_X = (X_L + M3_K + SCREW_FLOOR, ARM_R_X + ARM_T - SCREW_FLOOR)
FLANGE_T, FLANGE_X1 = 3.4, 21.0      # right arm root flange on the front of the box

# ---------------------------------------------------------------- floor, motor, housing
FLOOR_Z, FLOOR_T = 2.0, 3.0          # floor plate; it rides on the feet tips and two rear skids
FLOOR_X = (SLOT_X[1] + 0.5, 5.0)     # beside the bar slot; under the ring the plate stays low
FLOOR_X1 = -4.2                      # the plate narrows ahead of the right foot root
FLOOR_Y1 = SHAFT_Y + 21.0
SKID_X, SKID = (-29.0, 17.0), 6.0    # two pads under the rear of the box
MOTOR_L, MOTOR_BASE = 18.5, 9.25     # [part] bbb_be1806: base face to bell cap, base to its own origin
MOTOR_BASE_R, BELL_R = 9.5, 11.5     # [part]
MOTOR_BOLTS = ((6.0, 0.0), (8.0, 90.0))            # [part] M2 base taps: radius, angle (two each, 180 deg apart)
MOTOR_Z = FLOOR_Z + FLOOR_T + MOTOR_BASE
BELL_TOP = MOTOR_Z - MOTOR_BASE + MOTOR_L
LEG_Y = (BELL_R + RUB + 0.3, 20.5)   # housing legs, measured from the shaft, either side of the bell
HOUSE_W = 10.0                       # housing width along the shaft (between the two gears)
HOUSE_TOP = 21.0                     # [photo] orange top above the shaft
HOUSE_LOBE = 12.0                    # [photo] half width of that top

# ---------------------------------------------------------------- feet and horns
FOOT_R_TIP = (-6.0, 101.0)           # [photo] x is weak: the three cameras all look along it
FOOT_L_TIP = (-51.0, 82.0)           # [photo]
FOOT_W, FOOT_TIP_W, FOOT_H = 7.6, 3.4, 8.0         # [photo]
FOOT_R_X = FLOOR_X[1] - FOOT_W / 2   # beside the bell, on the floor plate
FOOT_R_Y = (50.0, 74.0)              # straight root, then the taper to the tip
FOOT_L_Y = (DEPTH + 1.0, DEPTH + 19.0)
HORN_X = (-13.0, -29.0)              # [photo]
HORN_Z = 50.0                        # [photo]
HORN_W, HORN_Y = 3.6, (15.0, 25.0)

INSERT_L, INSERT_BOSS_R = 4.0, 3.6   # [part] M2 x 4 heat-set insert and the boss it needs

# ---------------------------------------------------------------- where the screws go
REAR_SCREW_X = (X_L + 8.0, X_R - 9.0)
HORN_BASE, HORN_BOLT = 2.0, 3.6
FLOOR_BOLTS = ((-28.0, 27.0), (-6.0, 6.5), (-3.0, 27.5), (17.0, 14.0))
HOUSE_BASE_X, HOUSE_BASE_H, HOUSE_BOLT = 10.0, 17.0, 6.0             # half width and height of the wide foot of the housing
FOOT_R_BOLTS = (56.0, 68.0)
ARM_BOLTS = ((13.5, 10.5), (13.5, 31.5), (18.5, 21.0))
FOOT_L_BOLTS = ((40.0, 9.0), (49.0, 9.0))
SWITCH_AT, SWITCH_BOLT = (13.0, 20.0), 7.5                           # [part] ears on 15 mm
SWITCH_FLANGE, SWITCH_FLANGE_Z = 0.5, 1.75                            # [part] flange thickness, its underside above the origin
SWITCH_BODY, SWITCH_DEPTH = (11.2, 6.4), 6.0                                            # [part] body + 0.3 all round
SWITCH_TOP = Z1 + SWITCH_FLANGE

# ---------------------------------------------------------------- small details
BACKLASH, SLIDE = 0.2, 0.05
SPOKE_W, LUG_W = 4.0, 5.0            # [photo]
SPACER_R = 3.2                       # 5 x 6.4 tube: rides the MR85 inner race, clear of its shield
PINION_HUB_R, SHAFT_FLAT = 5.0, 0.6  # flat of the motor shaft, from its axis
PINION_TOP_Z = SHAFT_Z - GEAR_R * _TOE
PINION_TOP = SHAFT_Z - GEAR_R * _TOE + MODULE                        # clear space the pinion needs under the shaft
HOUSE_WINDOW, HOUSE_SPOKE = (5.5, 14.0), 5.0
LIP, LIP_T = 6.0, 2.0                # right arm hooks over the top edge of the box: locates it, takes the up load
LEADS_X, LEADS_Z = (-22.0, -9.0), (7.0, 13.0)                        # motor leads through the front wall
MOTOR_HUB_R = 3.0                    # [part] relief for the shaft end and circlip under the motor
FLOOR_WINDOWS = (((-22.0, -8.0), (6.0, 26.0)), ((-22.0, -8.0), (38.0, 45.0)))

# ---------------------------------------------------------------- bought parts in the box (their own origins)
BATTERY_AT = (-30.5, 11.5, Z0 + WALL + 5.6)                          # [part] 36 x 17 x 11, on the box floor
ESC_AT = (-20.0, DEPTH - WALL - 2.1, 22.0)                           # [part] 23 x 12 x 4, flat on the front wall
RX_X, RX_HALF = -15.0, 1.25          # [part] Malenki 32 x 19 x 2.5, flat under the rear chamfer


def origin(part):
    """World point a part is drawn from: on the axis for what turns, the world origin for what stands still."""
    if part in ("ring", "bar", "gear_ring", "gear_bar"):
        return (0.0, SHAFT_Y, SHAFT_Z)
    return (MOTOR_X, SHAFT_Y, MOTOR_Z) if part in ("pinion", "motor_shaft") else (0.0, 0.0, 0.0)
