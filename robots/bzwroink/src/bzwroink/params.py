"""Master dimensions (mm) of Bzwroink. World frame: +x robot right, +y forward, +z up, z = 0 on the wheel axles.

[photo]: from one camera solve over all three photos (aws61, aws65, aws68; reference/camera_fit.json), scaled so the robot
with its clear lip out just fits the 101.6 mm cube of its day. The rest follows from bought parts, walls and clearances.
"""
import math

# ---- wheels
WHEEL_R = 13.3             # [photo]
WHEEL_W = 10.0             # [photo]
AXLE_Y = 15.6              # [photo] half wheelbase: the tyres nearly touch
TREAD = 2.0                # [photo] pale tyre ring
RIM = 1.2                  # printed hub rim, web and boss: a deep dish seen from outside
WEB = 1.8
BOSS_R = 3.2
FLOOR = -WHEEL_R

# ---- walls and clearances
WALL = 1.5
SKIN = 1.6
RIB = 1.2
SNUG = 0.15                # pocket clearance per side
BITE = 0.4                 # overlap that merges a rib with its wall
ROUND = 1.2                # inside corners

# ---- body
BODY_X = 27.0              # [photo] half width between the wheels
TOP = 8.0                  # [photo] deck, below the wheel tops: it also drives inverted
BOTTOM = -10.8             # [photo]
REAR_Y = -26.6             # [photo]
ROLL_R = 9.0               # [photo] soft rear top edge
BELLY_Z = BOTTOM + SKIN    # top of the belly plate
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
HINGE_Y, HINGE_Z = 55.0, -10.6
KNUCKLE_R = 2.0
PIN_D = 1.5
PIN_BORE, PIN_FREE = PIN_D - 0.05, PIN_D + 0.3
HINGE_GAP = 0.4
NOSE_Y1 = HINGE_Y - KNUCKLE_R - HINGE_GAP
LIP_KNUCKLES = ((-26.0, -13.0), (13.0, 26.0))  # the ramp has the other three
LIP_X = 37.4               # [photo] slightly narrower than the ramp
LIP_Y = 71.4               # [photo]
LIP_T = 1.0
LIP_LIFT = 0.25            # edge above the arena floor
LIP_DOWN, LIP_UP = -60.0, 25.0     # degrees; hangs down when the robot is off the floor (aws61, aws68)
PIN_X = RAMP_X - WALL
LIP_A = math.degrees(math.atan2(HINGE_Z - (FLOOR + LIP_LIFT + LIP_T / 2), LIP_Y - HINGE_Y))

# ---- drive motor (N10, 10 mm side along y): distances from the catalog origin
MOTOR = "bbb_n10_1000rpm"
MOTOR_FACE, MOTOR_CAN, SHAFT_END = 11.25, 11.25, 20.25
MOTOR_HALF_Y, MOTOR_HALF_Z = 5.0, 6.0
SHAFT_D, SHAFT_FLAT = 3.0, 0.5
AXLE_SLOT = 4.5
BAY_X = BODY_X - WALL
MOTOR_X = BAY_X - 0.1 - MOTOR_FACE
WHEEL_X = RAMP_X - WHEEL_W / 2
MOTOR_RIB_X = (-3.0, 6.5)  # belly pads from the motor origin (can, gearbox)

# ---- battery across the middle, radio flat in the ramp
BATTERY, BAT = "lipo_2s_180_turnabot", (36.0, 18.0, 11.0)
BAT_Z = BELLY_Z + SNUG / 3 + BAT[2] / 2
ESC, ESC_SIZE = "malenki_nano", (23.0, 16.0, 5.0)
ESC_Y = AXLE_Y + MOTOR_HALF_Y + RIB + 3 * SNUG + ESC_SIZE[1] / 2
ESC_Z = BELLY_Z + SNUG / 3 + ESC_SIZE[2] / 2
RIB_LOW = -MOTOR_HALF_Z    # ribs of the body stop here, wires pass below

# ---- switch at the left deck edge between the wheels [photo]
SWITCH = "switch_bbb_ant_rvrn2"
SW_X = -22.2
SW_FACE, SW_FLANGE, SW_EAR = 2.25, 0.5, 7.5
SW_PAD = (6.2, 20.6, 3.6)  # block under the deck: x, y, height
SW_Z = ROOF_Z - SW_PAD[2] - SW_FACE
SW_SLOT = (4.6, 7.4)       # lever plus 3 mm of throw
SW_RECESS = (0.6, 1.5, 2.2)        # finger recess: margins in x, y and depth
SW_SCREW = "M2x4"

# ---- screws
INSERT, INSERT_L = "heatset_m2", 3.0
POST_R = 3.2
POSTS = ((21.8, -23.6), (-21.8, -23.6), (22.2, 0.0), (34.0, 39.2), (-34.0, 39.2))
BELLY_SCREW = "M2x6"
PLATE_SCREWS = ((21.0, 29.8), (-21.0, 29.8), (16.0, 44.0), (-16.0, 44.0))
PLATE_SCREW = "M2x5"

# ---- materials and colours, read off the photos
PRINT, SHEET = "petg", "pc"
PINK, PALE, CLEAR, TYRE, HUB, STEEL = "#f55f9e", "#efb9c4", "#cdd5da", "#f0b3b2", "#d3204f", "#b9bcc0"


def ramp_z(y, depth=0.0):
    """Height of the ramp plane at y, `depth` mm of sheet below its surface."""
    return TOP - (y - RAMP_Y0) * SLOPE - depth * STEP
