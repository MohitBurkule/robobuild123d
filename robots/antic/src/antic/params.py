"""Parametric dimensions for AntiC (150 g AWS antweight, CO2 pneumatic flipper).

Frame: X right, Y forward, Z up, floor at Z = 0. All mm. Proportions follow `robot fit-photo` on the reference
photo (length 125, width 81, height 38, front ramp ~56).
"""
import math

# ---- tub (printed ASA) --------------------------------------------------------------------------
GROUND_CLEARANCE = 2.0
FLOOR_T = 1.2
FLOOR_TOP = GROUND_CLEARANCE + FLOOR_T          # 3.2
WALL = 1.2
IN_X = 41.0
OUT_X = IN_X + WALL                             # 31.6
REAR_Y = -58.0
FRONT_Y = 50.0
IN_REAR_Y = REAR_Y + WALL
IN_FRONT_Y = FRONT_Y - WALL
BOX_TOP_Z = 40.0                                # rear box (tank / electronics bay) wall height

# ---- flipper plate (hinged mid-length, ram pushes it up) ----------------------------------------
HINGE_Y = 0.0
HINGE_Z = 40.0
TIP_Y = 64.5
TIP_Z = 2.2
PLATE_T = 1.5                                   # polycarbonate sheet
PLATE_HALF_W = IN_X - 1.0                       # 29: runs between the side walls with 1 mm clearance
PLATE_REAR_HALF_W = PLATE_HALF_W
KNUCKLE_R = 3.5
PLATE_ANG = math.atan2(HINGE_Z + KNUCKLE_R - TIP_Z, TIP_Y - HINGE_Y)   # ~30 deg nose-down
TIP_LEN = 14.0                                  # pink aluminium tip strip along the slope
TIP_T = 0.8
SKIRT_LEN = 14.0                                # TPU lip ahead of the tip strip
FLIP_DEG = 30.0                                 # 8 mm ram stroke on a ~14 mm lever
HINGE_PIN_D = 3.0
SIDE_GAP = 0.5                                  # tub wall top sits this far under the plate


def plate_under_z(y):
    """World Z of the plate underside (rest pose) above world Y."""
    return HINGE_Z + KNUCKLE_R - math.tan(PLATE_ANG) * (y - HINGE_Y)


# ---- drive (2 x N10 direct to 25 mm wheels, rear) -----------------------------------------------
WHEEL_D = 25.0
WHEEL_W = 8.0
AXLE_Z = WHEEL_D / 2.0
AXLE_Y = -48.0
WHEEL_X = OUT_X + 1.0 + WHEEL_W / 2.0           # 36.6
MOTOR_BODY_L = 21.1
MOTOR_X = IN_X - 0.25 - MOTOR_BODY_L / 2.0      # 19.2

# ---- gas train ----------------------------------------------------------------------------------
TANK_Y = -28.0
TANK_Z = 24.0                                   # transverse, high in the rear box (as in the photo)
TANK_X = -IN_X + 0.3 + 32.0                     # cartridge centre (64 long): base at -29.7, neck at +34.3
REG_X = TANK_X + 32.0 + 9.0                     # regulator on the neck, through the right wall (blue hex outside)
SADDLE_XS = (-26.0, 26.0)
SADDLE_L = 8.0
RAM_X = 0.0
RAM_Y = 14.0
VALVE_X = 16.0
VALVE_Y = 15.5
VALVE_Z = FLOOR_TOP + 0.3 + 5.0

# ---- electronics --------------------------------------------------------------------------------
BATT_X = -16.0
BATT_Y = 16.0
BATT_Z = FLOOR_TOP + 0.3 + 5.0
ESC_X = 0.0
ESC_Y = -27.5
ESC_Z = FLOOR_TOP + 0.3 + 2.5
RCSW_X = 23.0
RCSW_Y = -10.5
RCSW_Z = FLOOR_TOP + 0.3 + 1.5
SWITCH_X = -20.0
SWITCH_Y = -38.0
SWITCH_Z = FLOOR_TOP + 2.25
