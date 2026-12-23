"""Ripper Remix dimensions. MASTERS come from the photos, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0. Millimetres, degrees. The right half is built and mirrored.
Photo corners come from the camera solve over the three AWS photos (fit/solved.json), in units of scoop half width = 50.
The photos carry no scale; SCALE is the smallest that lets stock gearmotors sit inside the pods.
"""
from robot import catalog
from robot.cad import fastener_catalog as fc

SCALE = 1.08


def u(*v):
    """Photo units to millimetres."""
    out = tuple(SCALE * q for q in v)
    return out if len(out) > 1 else out[0]


# ===================================================================================== PHOTO MASTERS (solved corners)
# scoop: T top edge, U outer upper, V outer floor, C lip crease, B front floor edge
SC_T, SC_U, SC_V = u(31.7, -34.0, 23.9), u(50.0, -34.0, 9.3), u(50.0, -11.2, 0.0)
SC_C, SC_B = u(42.1, -13.4, 5.6), u(43.6, 0.0, 0.0)
# pods: 6 ramp / vent / front corner, 8 crease of the side, E front corner behind the scoop, G and 12 on the floor
PD_6, PD_8, PD_E = u(40.4, -62.7, 27.7), u(44.4, -70.1, 15.8), u(30.6, -39.9, 16.8)
PD_G, PD_12 = u(39.5, -47.5, 0.0), u(48.9, -69.5, 0.0)
PD_TOP, PD_TOP_X, PD_TOP_Y = u(33.3, 33.0, -74.3)       # flat top: height, outer edge, front crease
PD_SIDE = u(44.3)                                       # upright upper side
PD_REAR = u(-96.4)
PD_TAIL = u(6.1), u(-82.8)                              # rear underside sweeps up: height at the rear face, start on the floor
FL_TOP, FL_CREASE, FL_SLOPE = *u(37.5, -69.6), 0.5      # flipper: flat top, crease, slope of the lower panel
FL_HALF = u(18.7)
RAIL_OUT = u(25.1)
PIN_Y, PIN_Z, PIN_END = u(-105.7, 34.6, 27.3)
GRIP_W = u(12.8)                                        # slot in front of the hinge bar
VENT_Y, VENT_PITCH, VENT_N, VENT_L, VENT_W = u(-76.5), u(4.6), 3, u(8.0), u(1.5)

# ============================================================================================================ PARTS
MOTOR_ID, SERVO_ID = "bbb_n10_1000rpm", "servo_cs07"
BATTERY_ID, ESC_ID, SWITCH_ID = "lipo_2s_180", "bbb_malenki_nano", "switch_slide_12x4"
MOTOR = catalog.find(MOTOR_ID)
SHAFT_ROOT, SHAFT_L, SHAFT_D = MOTOR.shaft["at"][0], MOTOR.shaft["len"], MOTOR.shaft["dia"]
MOTOR_W, MOTOR_H, MOTOR_FACE, MOTOR_BACK, MOTOR_TAIL = 12.0, 10.0, 11.25, 11.75, 12.75     # CAT: along the shaft from the origin
MOTOR_NOSE = 0.75                                                                       # CAT: round boss on the face
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2
EAR_PITCH, EAR_L, EAR_X0, EAR_X1 = 13.75, 32.0, 5.65, 8.15
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
ESC_L, ESC_W, ESC_H = 32.0, 19.0, 2.5
SW_L, SW_W, SW_LIFT = 11.8, 3.8, 0.4                  # lifted so the slider ends flush with the belly

M2, CLEAR_D, TAP_D = 2.0, 2.4, 1.7
CSK_D, CSK_H = fc.head(M2, "csk")
BTN_D, BTN_H = fc.head(M2, "button")
CSK_SEAT_D = 4.4                                        # STD: ISO 10642 theoretical M2 head
INSERT_D, INSERT_L = 3.2, 3.0                           # CAT heatset_m2
BORE_D, BOSS_R = INSERT_D - 0.2, INSERT_D

# =========================================================================================================== DESIGN
SKIN = 1.4              # printed outer walls
GAP = 0.3               # printed slip gap
RUN = 1.0               # running clearance
BELLY_Z = 1.6           # ground clearance
FLOOR_T = 1.8
LIP_GROUND = 0.3        # scoop edge just off the floor
FL_T = 2.6              # flipper plate
FL_GAP = 1.2            # PHOTO: dark gap beside the flipper
FLIP_MAX = 65.0
WHEEL_D, WHEEL_W = 23.0, 7.5
FIL = 1.1
FUSE = 0.5
TALL = 60.0

# ======================================================================================================== RELATIONS
FLOOR_Z = BELLY_Z + FLOOR_T
BAY = FL_HALF + FL_GAP                                  # inside of the rails
CORE_REAR = PIN_Y - 3.4                                 # centre of the body reaches back under the hinge bar
CORE_FRONT = SC_T[1] - 0.4
AXLE_Z = WHEEL_D / 2
WHEEL_Y = u(-79.0)
WHEEL_X1 = PD_SIDE - SKIN - RUN
WHEEL_X0 = WHEEL_X1 - WHEEL_W
CRADLE_T = 1.6
MOTOR_X = WHEEL_X0 - RUN - CRADLE_T - 0.15 - MOTOR_FACE
RAMP_K = (PD_6[2] - PD_TOP) / (PD_6[1] - PD_TOP_Y)      # slope of the pod ramp

# --- flipper drive: servo upright under the hinge; horn, link and flipper form a parallelogram
SERVO_X = -7.5
SERVO_Y = CORE_REAR + SKIN + GAP + 2.2 + GAP + SERVO_W / 2
SERVO_Z = FLOOR_Z + (EAR_L / 2) + 0.2                   # body centre: lower ear just over the floor
OUT_Z = SERVO_Z + SERVO_OUT
CRANK = (12.0, -3.0)                                    # (y, z) from the servo output to the crank pin = hinge to lug pin
HORN_T, LINK_T, LUG_T = 3.0, 3.0, 2.6
HORN_X = SERVO_X + SERVO_H / 2 + 0.3
LINK_X = HORN_X + HORN_T + 0.4
CRANK_D, LUG_D = 2.0, 2.0
EYE_R = 2.9
HINGE_D, HINGE_R = 3.0, 3.3

BAT_Y = CORE_FRONT - SKIN - GAP - BAT_W / 2 - 1.4
ESC_Y = BAT_Y - BAT_W / 2 - 1.2 - ESC_W / 2
SW_X, SW_Y = 34.0, ESC_Y + 4.0
FENCE_T = 1.2
STRAP_Z = FLOOR_Z + BAT_H + 0.2                         # cross bar over the battery
STRAP_T, STRAP_W = 2.4, 7.0

# --- screws, right half (x, y); all come up from below through the floor plate
FRONT_BOSS = (RAIL_OUT - 1.0, CORE_FRONT - SKIN - BOSS_R + 0.6)
MID_BOSS = (RAIL_OUT - BOSS_R - 0.5, WHEEL_Y + MOTOR_W / 2 + CRADLE_T + BOSS_R + 1.4)
REAR_BOSS = (RAIL_OUT - SKIN - BOSS_R + 0.8, CORE_REAR + SKIN + BOSS_R - 0.8)
SCOOP_BOSS = ((0.0, SC_T[1] + SKIN + BOSS_R + 1.8), (24.0, SC_T[1] + SKIN + BOSS_R + 1.8))
TONGUE_X, TONGUE_Y = 29.0, SCOOP_BOSS[0][1] + BOSS_R + 0.6


def flip_z(y, down=0.0):
    """Height of the flipper's top surface at y, `down` below it (vertical)."""
    return FL_TOP - max(0.0, y - FL_CREASE) * FL_SLOPE - down
