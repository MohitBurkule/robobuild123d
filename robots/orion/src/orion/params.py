"""Orion dimensions. MASTERS come from the photos, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0, front edge at Y = 0. Millimetres, degrees. The right half is built and mirrored.
Photo corners come from the camera solve over the AWS photos (fit/solved.json) in units of half width at the floor corner W = 50.
Photos carry no scale: one unit is taken as 1 mm, which makes the wheels 23 mm and lets stock gearmotors sit between them.
"""
from robot import catalog
from robot.cad import fastener_catalog as fc

# ===================================================================================== PHOTO MASTERS (solved corners)
RAIL_OUT, RAIL_IN = 23.0, 19.4                          # side strips along the flipper
P_W = (50.0, -47.0, 0.0)                                # side panel: rear corner on the floor
CREASE_Y, TOP_Z = -73.0, 40.7                           # ramp turns level here
REAR = -107.0
ARM_S, ARM_T, ARM_R = (-78.6, 18.0), (-108.0, 17.6), (-87.0, 0.3)   # outer wheel arm, side view (y, z): bend, rear top, rear bottom
ARM_OUT, ARM_IN = 49.4, 46.4
WELL_R = (ARM_IN - RAIL_OUT) / 2
WELL_C = (RAIL_OUT + WELL_R, -76.2)                             # round bite out of the side panel, seen from above
POD_B = (32.7, REAR, 30.2)                              # a point on the rear edge of the pod's sloped face
POD_A = (25.2, REAR, TOP_Z)
WHEEL_Y, WHEEL_D, WHEEL_X1 = -85.7, 23.0, 39.3
POD_X = 37.0                                            # outer face of the pod
POD_LOW = WHEEL_D + 1.0                                 # photo shows the front tip 2 mm lower; kept clear of the wheel
POD_FRONT = ((28.0, -66.8), (31.0, -71.6), (34.0, -73.4), (POD_X, -73.4))       # front edge of the pod from above
FL_HALF = 18.1
LUG_X0, LUG_X1, LUG_R = 19.4, 25.4, 3.4                 # round lugs that hold the hinge pin
DISC_Y, DISC_R = -60.2, FL_HALF                         # round end of the upper flipper leaf
LEAF_T = 1.5                                            # upper leaf stands this proud of the ramp
CONE_A, CONE_B = (37.8, -80.0, 26.0), (39.2, -105.5, 25.0)     # thruster axis: small front end, wide rear end
CONE_RA, CONE_RB, CONE_RINGS, RING_W, RING_H = 3.4, 6.2, 4, 1.6, 1.2
VENT_N, VENT_P0, VENT_STEP, VENT_L, VENT_W = 3, (27.0, -83.6), 2.0, 10.0, 2.2     # first slot (x, y), step in x, size

# ============================================================================================================ PARTS
MOTOR_ID, SERVO_ID = "bbb_n10_1000rpm", "servo_cs07"
BATTERY_ID, ESC_ID, SWITCH_ID = "lipo_2s_180", "bbb_malenki_nano", "switch_slide_12x4"
MOTOR = catalog.find(MOTOR_ID)
SHAFT_ROOT, SHAFT_L, SHAFT_D = MOTOR.shaft["at"][0], MOTOR.shaft["len"], MOTOR.shaft["dia"]
MOTOR_W, MOTOR_H, MOTOR_FACE, MOTOR_BACK, MOTOR_TAIL = 12.0, 10.0, 11.25, 11.25, 12.75     # CAT: along the shaft from the origin
SERVO_L, SERVO_W, SERVO_H = 23.0, 12.0, 22.7
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2
EAR_PITCH, EAR_L, EAR_X0, EAR_X1 = 13.75, 32.0, 5.65, 8.15
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
ESC_L, ESC_W, ESC_H = 32.0, 19.0, 2.5
SW_L, SW_W, SW_LIFT = 11.8, 3.8, 0.4                    # lifted so the slider ends flush with the belly

M2, CLEAR_D, TAP_D = 2.0, 2.4, 1.7
CSK_D, CSK_H = fc.head(M2, "csk")
BTN_D, BTN_H = fc.head(M2, "button")
CSK_SEAT_D = 4.4                                        # STD: ISO 10642 theoretical M2 head
INSERT_D, INSERT_L = 3.2, 3.0                           # CAT heatset_m2
BORE_D, BOSS_R = INSERT_D - 0.2, INSERT_D

# =========================================================================================================== DESIGN
SKIN = 1.6              # printed outer walls
GAP = 0.3               # printed slip gap
RUN = 1.0               # running clearance
BELLY_Z = 1.6           # ground clearance
FLOOR_T = 1.8
LIP_GROUND = 0.3        # lower edges just off the floor
FL_T = 2.6              # flipper plate
LEVEL_T = 3.0           # its level rear part; thin enough for the link eye to turn under it
FLIP_MAX = 60.0
WHEEL_W = 8.0
FIL = 1.1
EDGE_BLUNT = 1.1        # side panels end in a small upright face at the floor instead of a knife edge
FUSE = 0.5
CROSS = 1.0             # cutters run this far past a face
TALL = 70.0

# ======================================================================================================== RELATIONS
SLOPE = TOP_Z / -CREASE_Y                               # ramp, height per length
COS = (1 + SLOPE ** 2) ** -0.5
FLOOR_Z = BELLY_Z + FLOOR_T
AXLE_Z = WHEEL_D / 2
WHEEL_X0 = WHEEL_X1 - WHEEL_W
CRADLE_T = 1.6
MOTOR_X = WHEEL_X0 - RUN - CRADLE_T - 0.15 - MOTOR_FACE
BAY = RAIL_OUT - SKIN                                   # inside of the walls under the rails
RAIL_STEP = 2.4
TIP_Y = -2.4            # rail tips end in a 1 mm face
RIM, TOUCH = 0.6, 0.01
EASE, BLEND, FOLD_REACH = 1.2, 0.87, 7.0
RAIL_DEEP = 3.6                                         # rails are full width this far below the ramp
PIN_Y, PIN_Z, PIN_END = REAR + 2.8, TOP_Z - 1.0, LUG_X1
HINGE_D, HINGE_R = 3.0, 3.1
FLIP_FRONT = -1.2
LIP_T = 1.0             # front edge of the flipper
FLOOR_INSET = 5.2       # floor plate's side edges are upright
CONE_CUT_Y = -99.7      # thrusters are cut level over the wheel up to the last ring

# --- flipper drive: servo lies above the motors, its frame stands between them; horn, link and flipper form a parallelogram
FRAME_X, FRAME_T, FRAME_GAP, FRAME_FIL = -0.6, 7.0, 0.35, 1.05
SERVO_X = FRAME_X + FRAME_T / 2 - EAR_X0 + 0.05
SERVO_Y, SERVO_Z = -88.6, 27.0
OUT_Y = SERVO_Y - SERVO_OUT
CRANK = (15.5, -5.8)                                    # (y, z) from the servo output to the crank pin = hinge to lug pin
HORN_T, LINK_T, LUG_T = 2.6, 2.6, 2.2
HORN_X = SERVO_X + SERVO_H / 2 + 0.3
LINK_X = HORN_X + HORN_T + 0.4
LUG_GAP = 0.4
CRANK_D, LUG_D, EYE_R = 2.0, 2.0, 2.9
HORN_HUB, HORN_TIP, LINK_R, LINK_LIP, LINK_NECK, LINK_END = 3.6, 2.6, 2.6, 1.5, 0.1, 0.3

FENCE_T, FENCE_GAP = 1.2, 0.25
BAT_Y = -51.7
ESC_Y = BAT_Y + BAT_W / 2 + FENCE_T + 2 * FENCE_GAP + ESC_W / 2      # one wall between pack and board
SW_X, SW_Y = 30.0, -46.0
STRAP_Z, STRAP_T, STRAP_Y1 = FLOOR_Z + BAT_H + 0.2, 2.4, -47.0

# --- screws, right half (x, y); all come up from below through the floor plate
FRONT_BOSS = (26.0, -33.0)
MID_BOSS = (27.5, -56.5)
REAR_BOSS = (BAY - BOSS_R + 0.8, REAR + SKIN + BOSS_R)
BOSSES = (FRONT_BOSS, MID_BOSS, REAR_BOSS)
REAR_BLOCK_H = 7.0
BORE_ROOM = 1.5                                         # bore beyond the insert
CSK_OVER = 0.4
FLOOR_FRONT = -17.0
FLOOR_SIDE_REAR = WELL_C[1] + WELL_R + SKIN + GAP + FIL

# ---------------------------------------------------------------------------------------------- printed details
FRAME_REAR, FRAME_FRONT = 0.0, 0.0
TAP_DEEP = 14.0
POCKET_GAP = 0.25               # gearbox to cradle wall
CRADLE_RISE, TAIL_DROP = 1.5, 1.5        # walls above, tail stop below the shaft
CRADLE_BLOCK = 9.0              # CAT: length of the gearbox
SADDLE = (3.0, 2.0, 0.0)        # window in the cradle bed: from the tail, from the face, from the side walls
NECK = 2.35                     # CAT 4 mm boss on the gearbox face plus clearance
HOLD_CLEAR = 0.1                # shell wall over the gearbox
BAT_FENCE = (4.0, 16.0)
ESC_FENCE, SW_FENCE = (2.0, 26.0), (3.0, 0.0)           # height, wire gap in the long walls
SW_SLOT, SW_RELIEF = (8.0, 2.8), (2.4, 0.4)
POCKET_KEEP, ESC_KEEP = 0.6, 3.2                        # no fillet this close to a bought part
PIN_PRESS, PIN_RUN = 0.05, 0.1                          # radius smaller / larger than the pin
TEXT_H, TEXT_W, TEXT_DEPTH, TEXT_STROKE = 5.4, 23.0, 1.0, 0.8
TEXT_GAP = 1.0
MOON_R, MOON_CUT, MOON_SHIFT = 9.0, 8.4, (-1.6, 0.0)
SPOKE_HOLES, SPOKE_PCR, SPOKE_R, SHAFT_FLAT = 6, 7.0, 2.2, 0.5


def ramp_z(y, down=0.0):
    """Height of the rails' top line at y, `down` below it (vertical)."""
    return min(TOP_Z, -y * SLOPE) - down
