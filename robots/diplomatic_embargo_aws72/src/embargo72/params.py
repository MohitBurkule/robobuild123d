"""Master dimensions (mm) of the AWS 72 build. World frame: +x robot right, +y forward, +z up, z = 0 on the wheel axis,
y = 0 on the top edge of the red plate.

Marked [photo]: measured on the AWS 72 photo through a fitted pinhole camera (azimuth 66, elevation 30), scaled so that
the robot fits the 101.6 mm cube it was built for. The rest follows from bought parts, walls and clearances.
"""
import math

from robot.cad.chassis import Gearmotor, Pack

# ---- wheels and running clearances
WHEEL_R = 13.75
WHEEL_W = 6.0              # [photo]
WHEEL_YF, WHEEL_YR = -12.0, -58.0  # [photo]
HUB_R = 9.6
ROUND = 1.7                # inside corners of the printed tub
RUN = 1.0
TOP = 12.0                 # [photo] deck, the wheels stand 1.5 to 2 mm proud
BOTTOM = -TOP
FLOOR = -WHEEL_R

# ---- walls
WALL = 2.2
SKIN = 2.0
RIB = 1.4
SNUG = 0.15
LID_GAP = 0.2
LEDGE = 1.1

# ---- drive motor, its narrow side along y; distances from the catalog origin
MOTOR = "bbb_n10_1000rpm"
MOT = Gearmotor.of(MOTOR, roll=90, upright=True)
MOTOR_FACE = MOT.face
MOTOR_TAIL = -MOT.back
MOTOR_HALF_Y = MOT.width / 2
MOTOR_HALF_Z = MOT.height / 2
SHAFT_D = 2 * MOT.shaft_r
SHAFT_FLAT = MOT.shaft_r - MOT.flat
BOSS_D = 2 * MOT.collar_r

# ---- plan (x), from the outside in
HALF_W = 43.5              # [photo]
WELL_OUT = HALF_W - WALL
WHEEL_X = WELL_OUT - RUN - WHEEL_W / 2
WELL_IN = WHEEL_X - WHEEL_W / 2 - RUN
BAY_X = WELL_IN - WALL
MOTOR_X = BAY_X - 0.1 - MOTOR_FACE

# ---- plan (y)
MOTOR_GAP = 0.1
BAY_YF = WHEEL_YF + MOTOR_HALF_Y + MOTOR_GAP
BAY_YR = WHEEL_YR - MOTOR_HALF_Y - MOTOR_GAP
FRAME_YR = BAY_YR - 2.0
TAIL_Y = -74.5             # [photo]
PARTITION_Y = (WHEEL_YF + WHEEL_YR) / 2
PARTITION = 16.2           # [photo] solid web between the wheel wells, carries the lid screw
MOTOR_WALLS = [(BAY_YF, BAY_YF + RIB), (WHEEL_YF - MOTOR_HALF_Y - MOTOR_GAP - RIB, WHEEL_YF - MOTOR_HALF_Y - MOTOR_GAP),
               (WHEEL_YR + MOTOR_HALF_Y + MOTOR_GAP, WHEEL_YR + MOTOR_HALF_Y + MOTOR_GAP + RIB)]
EDGE_R = 1.0

# ---- sloped front: y runs NOSE while z drops from TOP to BOTTOM [photo]
NOSE = 14.4
SLOPE = math.hypot(NOSE, TOP - BOTTOM)
DOWN = (NOSE / SLOPE, (BOTTOM - TOP) / SLOPE)      # unit vector down the slope (y, z)
OUT = (-DOWN[1], DOWN[0])                           # outward normal (y, z)
TILT = -math.degrees(math.atan2(OUT[0], OUT[1]))    # spec rotation of the plate about x
NOSE_SKIN = 2.2
WELL_YF = 2.8              # front of the wheel well, straight above the axle so the wheel lifts out; round the wheel below it
WELL_BEND = 2.5            # the well front follows the wheel from this depth
WELL_STEEP = 7.0           # below this depth the well front drops straight, so its lower edge stays thick
WELL_LIP = 1.2             # the nose ends under the plate where it gets thinner than this
# side view: sloped nose, round tail [photo]
BLUNT = 1.0                # upright end of the nose, behind the plate
SIDE_PROFILE = [(0.0, TOP), (NOSE * (1 - BLUNT / (TOP - BOTTOM)), BOTTOM + BLUNT), (NOSE * (1 - BLUNT / (TOP - BOTTOM)), BOTTOM), (-65.0, BOTTOM), (-70.0, -9.8), (-73.4, -6.0), (TAIL_Y, -1.5), (-73.6, 3.5), (-70.0, 8.5),
                (-63.5, TOP)]

# ---- red plate, drawn flat: x, s = distance down the slope, thickness outward
PLATE_T = 2.0
PLATE_L = 28.6             # [photo] ends about 1 mm above the floor
LIP_S = 22.0               # [photo] thicker lip below this line
LIP_T = 0.6
SLOT_S = 16.8              # [photo] top of the blade slots
PLATE_SCREWS = [(29.2, 8.1), (-29.2, 8.1), (36.7, 16.9), (-36.7, 16.9), (0.0, 5.1), (0.0, 10.2)]    # [photo]
PLATE_SCREW = "M2x8"
PLATE_DRILL = 11.0         # pilots run out behind the nose blocks and into the wells
TEXT = [("DIPLOMATIC", 47.4, 2.4, 7.9), ("EMBARGO", 39.0, 10.7, 16.4)]     # [photo] word, width, s of its top and foot
FONT = "FreeSans"
BRIDGE = 0.9               # [photo] stencil gaps
INK = 0.6                  # depth of the letters
INK_WEB = 0.4              # sheet under the letters that joins them, inside the plate
INK_BITE = 0.25            # how far the web runs into the plate, so both print as one
HEAD_CLEAR = 2.4           # letters stop short of the screw heads

# ---- steel blades on one pin inside the nose
FORK_X = 28.2              # [photo]
FORK_XS = (-FORK_X, 0.0, FORK_X)
BLADE_T = 3.0              # [photo]
BLADE_SLOT = 3.6
PLATE_SLOT = 4.6           # [photo]
BLOCK_W = 9.0              # solid block of the nose round each blade
BLOCK_DEEP = 10.0          # its depth from the sloped face
HINGE_Y, HINGE_Z = 7.4, -6.0
PIN_D = 2.0
PIN_BORE = PIN_D - 0.05
PIN_FREE = PIN_D + 0.3
PIN_X = 33.0
PIN_ENTRY = 1.0            # the press bore starts this far inside the pin end
HEEL = 3.1                 # square heel: its corner meets the roof of the slot and stops the blade going down
SLOT_BEVEL = 1.06          # inside corners of the slots
SLOT_ROOF, SLOT_BACK = 4.1, 5.0    # slot limits from the pin, up and back; its roof is bevelled, the heel meets it 0.7 lower
FORK_UP, FORK_DOWN = 15.0, -3.0
TIP_LIFT = 0.3
TIP_Z = FLOOR + TIP_LIFT
TIP_Y = 24.1               # [photo] solved with the corners of plate and slots: 23.8 to 24.7
BLADE_PROFILE = [(HINGE_Y - HEEL, HINGE_Z + HEEL), (HINGE_Y + 1.0, HINGE_Z + HEEL), (TIP_Y, TIP_Z + 0.5), (TIP_Y - 0.3, TIP_Z),
                 (HINGE_Y + 5.5, HINGE_Z - 4.4), (HINGE_Y - HEEL, HINGE_Z - HEEL)]

# ---- lid with an ear on each side
LID_X = BAY_X + LEDGE
LID_YF, LID_YR = BAY_YF + LEDGE, BAY_YR - LEDGE
LID_Z = TOP - SKIN
TAB_W = 8.0
TONGUE_CLEAR = 0.6
AXLE_SLOT = BOSS_D + 0.5
LID_SCREW = "M2x6"
EAR_X = 36.6               # [photo] 33 to 38
EAR_R = 4.0
EAR_ROUND = (1.2, 1.5)     # bottom edge of the ear: seat in the tub, lid

# ---- battery and radio stack
BATTERY = "lipo_2s_180_turnabot"
PACK = Pack.of(BATTERY)
BAT = PACK.size
ESC = "malenki_nano"
RADIO = Pack.of(ESC)
ESC_SIZE = RADIO.size
MID_Y = PARTITION_Y
ESC_Z = LID_Z - SNUG - ESC_SIZE[2] / 2
RAIL_GAP = 0.05
BAT_Z = ESC_Z - ESC_SIZE[2] / 2 - SNUG - BAT[2] / 2
RAIL_TOP = BAT_Z - BAT[2] / 2 - RAIL_GAP
BAT_WALL_TOP = 0.0
BAT_WALL_Y = BAT[1] / 2 + SNUG
BAT_WALL_X = BAT[0] / 2 + SNUG
RAIL_X = 12.0
PORT_GAP = 10.0

# ---- lid screw posts: heat-set inserts in the web between the wheels
INSERT = "heatset_m2"
INSERT_L = 3.0
POST_R = 3.3
POSTS = [(-EAR_X, MID_Y), (EAR_X, MID_Y)]
WEB_ROOF = 3.0             # the web is hollow from below up to here
WEB_WALL = 1.6

# ---- switch: flange on two pads of the belly, screwed from inside; the lever ends just inside a finger recess
SWITCH = "switch_bbb_ant_rvrn2"
SW_FACE = 2.25             # flange face above the catalog origin
SW_FLANGE = 0.5
SW_HOLE = 7.5              # ear holes from the centre
SW_X = 25.4
SW_PAD = (5.8, 5.0, 1.7)   # one pad per ear: x, y, height over the belly skin
SW_PAD_FLARE = 48          # degrees from vertical, so the pad has no sharp root
SW_Z = BOTTOM + SKIN + SW_PAD[2] + SW_FACE
SW_SLOT = (7.4, 4.6)       # lever 2.9 x 3.0 plus 3 mm of throw
SW_RECESS = (2.0, 0.3, 0.9)    # finger recess round the slot: margins in x and y, depth; flared like the pads
SW_SCREW = "M2x4"

# ---- motor cradles
MOTOR_RIB_X = (-1.0, 6.5)
STOP_H = 5.0

# ---- materials and colours
PRINT = "petg"
GREEN, DECK, RED, INKED = "#0f3d25", "#13241c", "#e0252c", "#141414"
TYRE, HUB, STEEL = "#3a3c3f", "#1b1c1e", "#d5d9dc"
