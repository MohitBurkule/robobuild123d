"""Master dimensions (mm) of Bzwroink. World frame: +x robot right, +y forward, +z up, z = 0 on the wheel axles.

[photo]: from one camera solve over all three photos (aws61, aws65, aws68; reference/camera_fit.json), scaled so the robot
with its clear lip out just fits the 101.6 mm cube of its day. The rest follows from bought parts, walls and clearances.
"""
import math

# ---- wheels
WHEEL_R = 13.3             # [photo]
WHEEL_W = 10.0             # [photo]
AXLE_Y = 15.75             # [photo] half wheelbase: the tyres nearly touch
TREAD = 2.0                # [photo] pale tyre ring
RIM = 1.2                  # printed hub rim round the dish
DISH = 4.9                 # [photo] depth of the hub floor: in aws68 the shaft end sits 4.8 to 5.0 mm behind the outer face on both near wheels
FLOOR = -WHEEL_R

# ---- walls and clearances
WALL = 1.8
SKIN = 1.6
BELLY_T = 2.0
RIB = 1.2
SNUG = 0.15                # pocket clearance per side
BITE = 0.4                 # overlap that merges a rib with its wall
ROUND = 1.2                # inside corners

# ---- body
BODY_X = 27.0              # [photo] half width between the wheels
TOP = 8.0                  # [photo] deck, below the wheel tops: it also drives inverted
BOTTOM = -10.6             # [photo] +-0.7
REAR_Y = -26.6             # [photo]
ROLL_R = 9.0               # [photo] soft rear top edge
BELLY_Z = BOTTOM + BELLY_T    # top of the belly plate
ROOF_Z = TOP - SKIN

# ---- ramp: T-shaped, narrow between the wheels and full width ahead of them
RAMP_Y0 = 25.5             # [photo] end of the deck
RAMP_Y1, RAMP_Z1 = 56.7, -8.7      # [photo] front edge
JOG_Y = 34.5               # [photo] step from narrow to wide
RAMP_X = 39.2              # [photo] half width of the wide part
SLOPE = (TOP - RAMP_Z1) / (RAMP_Y1 - RAMP_Y0)
RAMP_A = math.degrees(math.atan(SLOPE))
PLATE_T = 1.5              # clear sheet over the pink ramp
PLATE_Y1 = 52.0            # its lower edge, just behind the hinge
NOSE_Y0 = 48.6             # solid nose bar behind the hinge
STEP = 1 / math.cos(math.radians(RAMP_A))      # vertical height of 1 mm of sheet

# ---- hinged clear lip
HINGE_Y, HINGE_Z = 55.0, -9.4
KNUCKLE_R = 1.8
PIN_D = 1.5
PIN_BORE, PIN_FREE = PIN_D - 0.05, PIN_D + 0.3
HINGE_GAP = 0.55
NOSE_Y1 = HINGE_Y - KNUCKLE_R - HINGE_GAP
LIP_KNUCKLES = ((-26.0, -13.0), (13.0, 26.0))  # the ramp has the other three
LIP_X = 37.4               # [photo] slightly narrower than the ramp
LIP_Y = 71.4               # [photo]
LIP_T = 1.0
LIP_LIFT = 0.25            # edge above the arena floor
LIP_DOWN, LIP_UP = -60.0, 25.0     # degrees; hangs down when the robot is off the floor (aws61, aws68)
HINGE_X = LIP_KNUCKLES[1][0] - HINGE_GAP / 2    # where a lip knuckle meets one of the body
PIN_X = RAMP_X - WALL
LIP_A = math.degrees(math.atan2(HINGE_Z - (FLOOR + LIP_LIFT + LIP_T / 2), LIP_Y - HINGE_Y))

# ---- drive motor (N10, 10 mm side along y): distances from the catalog origin
MOTOR = "bbb_n10_1000rpm"
MOTOR_FACE, MOTOR_CAN, SHAFT_END = 11.25, 11.25, 20.25
MOTOR_HALF_Y, MOTOR_HALF_Z = 5.0, 6.0
SHAFT_D, SHAFT_FLAT = 3.0, 0.5
HUB_PRESS = 0.008          # hub bore under the shaft diameter: a light press fit, held by the D flat
CELL_Y = AXLE_Y - MOTOR_HALF_Y - 0.3        # faces of a motor cell; the gap leaves room for its rounded roof
CELL_Y1 = AXLE_Y + MOTOR_HALF_Y + 0.3
CELL_R = 1.05
AXLE_SLOT = 4.5
BAY_X = BODY_X - WALL
MOTOR_X = BAY_X - 0.1 - MOTOR_FACE
WHEEL_X = RAMP_X - WHEEL_W / 2
MOTOR_RIB_X = (-3.0, 3.6)  # belly pads from the motor origin (can, gearbox)

# ---- battery across the middle, radio flat in the ramp
BATTERY, BAT = "lipo_2s_180_turnabot", (36.0, 18.0, 11.0)
BAT_X = 2.0                # off centre: the switch takes the left end of the bay
BAT_Z = BELLY_Z + SNUG / 3 + BAT[2] / 2
ESC, ESC_SIZE = "malenki_nano", (23.0, 16.0, 5.0)
ESC_Y = CELL_Y1 + RIB + SNUG + ESC_SIZE[1] / 2
ESC_Z = BELLY_Z + SNUG / 3 + ESC_SIZE[2] / 2
RIB_LOW = -MOTOR_HALF_Z    # ribs of the body stop here, wires pass below
MOTOR_OPEN = 1.0           # cell walls start this far from the can's end
STOP_Y = (RIB, 3 * RIB)    # stops at the can's end, either side of its terminals
BAT_HOLD_X = BAT[0] / 4    # hold-down ribs over the pack
ESC_HOLD_L = 3 * RIB       # front fence and hold-down ribs of the radio
ESC_OPEN = ESC_SIZE[1] / 4 # side fences leave the rear corners free for wires
ESC_LAP = ESC_SIZE[2] / 4  # fences reach this far below the middle of the radio

# ---- switch at the left deck edge between the wheels [photo]
SWITCH = "switch_bbb_ant_rvrn2"
SW_X = -20.2
SW_FACE, SW_FLANGE, SW_FLANGE_L, SW_EAR = 2.25, 0.5, 20.0, 7.5
SW_PAD = 4.4               # height of the block under the deck
SW_ROOM = 5.3              # free width beside the switch, clear of its screw heads
SW_Z = ROOF_Z - SW_PAD - SW_FACE
SW_SLOT = (5.6, 9.8)       # lever plus 3 mm of throw and room for a fingertip or pen
SW_SCREW = "M2x4"

# ---- screws
INSERT, INSERT_L = "heatset_m2", 3.0
BOSS_M = 4.1               # screw axis to the faces of its block
BOSS_BACK = 5.2            # the same behind a tilted screw
POST_REAR = (21.8, REAR_Y + 3.0)
POST_FRONT = (RAMP_X - 5.6, JOG_Y + 3.6)
POST_SIDE = (BAT_X + BAT[0] / 2 + 3.0, 0.0)
POSTS = [(s * x, y) for x, y in (POST_REAR, POST_FRONT) for s in (1, -1)] + [POST_SIDE]
BELLY_SCREW = "M2x6"
PLATE_UPPER, PLATE_LOWER = (21.0, 29.8), (16.8, 42.0)
PLATE_SCREWS = [(s * x, y) for x, y in (PLATE_UPPER, PLATE_LOWER) for s in (1, -1)]
PLATE_SCREW = "M2x5"
CSK_CLEAR = 0.8            # also takes the wider 4.4 mm ISO 10642 heads

# ---- materials and colours, read off the photos
PRINT, SHEET = "petg", "pc"
PINK, PALE, CLEAR, TYRE, HUB, STEEL = "#f55f9e", "#efb9c4", "#cdd5da", "#f0b3b2", "#d3204f", "#b9bcc0"


def ramp_z(y, depth=0.0):
    """Height of the ramp plane at y, `depth` mm of sheet below its surface."""
    return TOP - (y - RAMP_Y0) * SLOPE - depth * STEP
