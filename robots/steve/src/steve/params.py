"""Parametric dimensions for Steve (Stewie) — UK 150g rear-hinged flipper.

Frame convention (robot/GUIDE.md):
  +X : Left
  +Y : Forward
  +Z : Up (floor at Z = 0)
"""
import math

# ---- Overall envelope & stance ---------------------------------------------------------------
GROUND_CLEARANCE = 2.0       # mm under chassis floor
WHEEL_D = 28.0               # mm tyre OD
WHEEL_W = 8.0                # mm tyre width
AXLE_Z = WHEEL_D / 2.0       # 14.0 mm -> tyres sit on Z = 0
WHEEL_Y = -20.0              # mm rear axle Y
WHEEL_X = 43.5               # mm wheel centre |X|

# ---- Chassis (tub) ---------------------------------------------------------------------------
TUB_W = 76.0                 # mm main body width (X in [-38, +38])
TUB_REAR_Y = -42.0           # mm rear face
TUB_DECK_END_Y = 22.0        # mm where flat top deck transitions to front wedge
TUB_FRONT_Y = 34.0           # mm front nose of chassis side pods
TUB_TOP_Z = 30.0             # mm top of chassis walls (below 1.5 mm lids -> 31.5 mm total)
TUB_FRONT_Z = 18.0           # mm height of front nose of side pods
WALL_T = 2.5                 # mm side/rear wall thickness
FLOOR_T = 2.0                # mm bottom floor thickness

# Central flipper slot in chassis
SLOT_W = 15.0                # mm central channel width (X in [-7.5, +7.5])
SLOT_REAR_Y = -36.6          # mm rear of central slot

# Wheel well & outboard wheel guard
WELL_Y_MIN = WHEEL_Y - WHEEL_D / 2.0 - 2.5   # -36.5
WELL_Y_MAX = WHEEL_Y + WHEEL_D / 2.0 + 2.5   # -3.5
GUARD_X = WHEEL_X + WHEEL_W / 2.0 + 2.0      # 49.5 mm inner face of wheel guard
GUARD_T = 1.5                                # mm wheel guard plate thickness
GUARD_H = 26.0                               # mm wheel guard height
GUARD_L = 32.0                               # mm wheel guard length

# ---- Top lids (split left & right) -----------------------------------------------------------
LID_T = 1.5                  # mm polycarbonate/printed top lid thickness
LID_Z = TUB_TOP_Z            # 30.0 mm bottom of lids

# ---- Rear-hinged central flipper arm ---------------------------------------------------------
HINGE_Y = -32.0              # mm rear hinge axis Y
HINGE_Z = 25.0               # mm rear hinge axis Z
HINGE_PIN_D = 2.0            # mm steel hinge pin diameter
ARM_W = 10.0                 # mm flipper arm width (2.5 mm per side in the 15 mm slot: servo horn runs beside it)
ARM_FRONT_Y = 34.0           # mm front tip of printed flipper arm
ARM_FRONT_Z = 20.0           # mm height of printed arm at front
FLIP_OPEN_DEG = 38.0         # deg upward travel

# ---- Curved front metal flipper scoop --------------------------------------------------------
SCOOP_T = 1.5                # mm brushed aluminium/titanium sheet scoop
SCOOP_TOP_W = 48.0           # mm width at top edge (Y = 22)
SCOOP_BOT_W = 78.0           # mm width at front leading edge (Y = 54)
SCOOP_TOP_Y = 22.5           # mm top edge world Y
SCOOP_TOP_Z = 25.5          # mm top edge world Z (just above front of black arm)
SCOOP_TIP_Y = 54.0           # mm front leading edge world Y
SCOOP_TIP_Z = 0.5            # mm front leading edge world Z clearance above floor

# ---- Fasteners -------------------------------------------------------------------------------
M2_CLEAR_D = 2.2
M2_HEAD_D = 3.8
M2_HEAD_H = 1.6
M2_INSERT_D = 3.2
M2_INSERT_L = 3.5

# ---- Electronics & drive ---------------------------------------------------------------------
FLOOR_TOP = GROUND_CLEARANCE + FLOOR_T          # 4.0 mm top of the floor
BAY_IN_X = SLOT_W / 2.0 + WALL_T                # 10.0 inner (slot side) face of each bay
BAY_OUT_X = TUB_W / 2.0 - WALL_T                # 35.5 outer wall inner face
BAY_REAR_Y = TUB_REAR_Y + WALL_T                # -39.5
BAY_FRONT_Y = TUB_DECK_END_Y - 3.0              # 19.0
# N10 gearmotor (catalog n10_300rpm_6v): body 21.1 long, gearbox 9.1 at the shaft end, 9 mm D-shaft.
MOTOR_BODY_L = 21.1
MOTOR_X = BAY_OUT_X - 0.25 - MOTOR_BODY_L / 2.0   # 24.7: gearbox face 0.25 mm off the side wall
# Lid screw pillars (heat-set M2 inserts) in the bay corners
PILLAR_R = 3.0
PILLAR_X = BAY_OUT_X - PILLAR_R + 0.5           # 33.0 (0.5 mm into the side wall)
PILLAR_YS = (BAY_REAR_Y + PILLAR_R - 0.5, BAY_FRONT_Y - 0.5)   # -37.0, 18.5
INSERT_L = 4.0
# Flipper servo (CS07 / SG90 class) lies in the right bay, output shaft through the slot wall
SERVO_X = -(BAY_IN_X + 0.3 + 22.7 / 2.0)        # -21.65
SERVO_Y = 1.5
SERVO_Z = FLOOR_TOP + 0.5 + 6.0                 # 10.5
SERVO_SHAFT_DY = 5.5                            # SG90 output spline sits 5.5 mm off the body centre
HORN_X = -(SLOT_W / 2.0 - 1.25)                 # -6.25: 1.5 mm horn between arm and slot wall
HORN_Y = SERVO_Y + SERVO_SHAFT_DY
HORN_Z = SERVO_Z
# Battery + Malenki Nano stack in the left bay
BATT_X = BAY_IN_X + 0.5 + 9.0                   # 19.5
BATT_Y = 2.5
BATT_Z = FLOOR_TOP + 0.3 + 5.0
ESC_Z = BATT_Z + 5.0 + 0.3 + 2.5
# Power switch upside down on the left-bay floor, lever through a floor slot
SWITCH_X = 22.75
SWITCH_Y = -30.0
SWITCH_Z = FLOOR_TOP + 2.25
# Scoop bolts: 4 x M2 through the scoop into the arm nose (world X, Y)
SCOOP_BOLTS = [(-3.0, 25.5), (3.0, 25.5)]
