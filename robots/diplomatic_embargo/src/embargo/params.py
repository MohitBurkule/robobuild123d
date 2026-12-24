"""Master dimensions (mm). World frame: +x robot right, +y forward, +z up, z = 0 on the wheel axis.

Marked [photo]: measured on the AWS 76 photo through a fitted pinhole camera (azimuth 145, elevation 50; the fit
closes to a few pixels), scaled so that the robot fits the 101.6 mm cube it was built for. Everything else follows from
bought parts, wall thicknesses and clearances. Swap MOTOR, BATTERY or ESC by catalogue id: tub, lid and spec follow
(robot/cad/chassis).
"""
from robot.cad.chassis import Gearmotor, Pack

# ---- wheels and running clearances
WHEEL_R = 14.5             # [photo]
WHEEL_W = 6.4              # [photo] narrow wheels in 8.6 mm wells
WHEEL_YF, WHEEL_YR = 17.2, -16.0   # [photo] front and rear axles
HUB_R = 10.0
ROUND = 1.7                # inside corners of the printed tub
RUN = 1.1                  # wheel to wall, sideways
TOP = 12.0                 # [photo] deck; the wheels stand proud of it, so it also drives inverted
BOTTOM = -TOP
FLOOR = -WHEEL_R           # the arena floor

# ---- walls
WALL = 2.2
SKIN = 2.0                 # belly and lid
RIB = 1.4
SNUG = 0.15                # printed pocket clearance per side
LID_GAP = 0.2
LEDGE = 1.1                # lid seat width

# ---- drive motor, its narrow side along y; distances from the catalog origin
MOTOR = "bbb_n10_1000rpm"
MOT = Gearmotor.of(MOTOR, roll=90, upright=True)
MOTOR_FACE = MOT.face
MOTOR_TAIL = -MOT.back
MOTOR_HALF_Y = MOT.width / 2
MOTOR_HALF_Z = MOT.height / 2
SHAFT_D = 2 * MOT.shaft_r
SHAFT_FLAT = MOT.shaft_r - MOT.flat
BOSS_D = 2 * MOT.collar_r     # round boss on the gearbox face

# ---- plan (x), from the outside in
HALF_W = 48.2              # [photo]
WELL_OUT = HALF_W - WALL
WHEEL_X = WELL_OUT - RUN - WHEEL_W / 2
WELL_IN = WHEEL_X - WHEEL_W / 2 - RUN
BAY_X = WELL_IN - WALL     # inside face of the wall that carries the gearbox
MOTOR_X = BAY_X - 0.1 - MOTOR_FACE

# ---- plan (y)
MOTOR_GAP = 0.1            # bay wall to gearbox
BAY_YF = WHEEL_YF + MOTOR_HALF_Y + MOTOR_GAP
BAY_YR = WHEEL_YR - MOTOR_HALF_Y - MOTOR_GAP
FRAME_YF = 24.8            # [photo] root of the front notches and of the fork slots
FRAME_YR = BAY_YR - 2.0
POD_YF = 34.2              # [photo]
POD_X0 = 35.8              # [photo] inner corner of the pod nose
POD_WALL_F = 1.5
WELL_YF = POD_YF - POD_WALL_F
PARTITION = 1.6            # [photo] web between the two wheels of a side
PARTITION_Y = (WHEEL_YF + WHEEL_YR) / 2
NOTCH_R = 3.5              # [photo] rounded notch roots
EDGE_R = 1.0
# side view of the tub: bevelled chin, tail rounded round the rear wheels [photo]
SIDE_PROFILE = [(36, TOP), (36, -2.5), (26.5, BOTTOM), (-19.5, BOTTOM), (-24.3, -9.2), (-27, -3.5), (-27, 3), (-25.4, 8.2),
                (-22.9, TOP)]

# ---- fork cradles
FORK_X = 24.5              # [photo] pitch
FORK_XS = (-FORK_X, 0.0, FORK_X)
CRADLE_W = 13.6            # [photo]
CRADLE_YF = 35.0           # [photo]
SLOT_W = 5.4               # [photo]
CRADLE_BEVEL = 4.3         # [photo] top front bevel
HINGE_Y, HINGE_Z = 31.5, 6.0       # [photo] +-0.7; just ahead of the front wheel so the pin slides past it
PIN_D = 2.0                # [photo] one short steel pin per cradle, its ends flush in the cheeks
PIN_BORE = PIN_D - 0.05    # pressed in the cheeks
PIN_FREE = PIN_D + 0.3     # forks and the entry holes in the right pod
PIN_RECESS = 0.3           # pin ends below the cheek faces
PIN_X = CRADLE_W / 2 - PIN_RECESS
FORK_UP, FORK_DOWN = 40.0, -5.0    # degrees; the shoulder on the cheeks stops it going down

# ---- forks (y, z) with the tip on the floor
KNUCKLE_R = 5.2
KNUCKLE_W = SLOT_W - 0.6
FORK_W = 7.6               # [photo]
SHOULDER_Y = CRADLE_YF + 1.0
FORK_PROFILE = [(SHOULDER_Y, 10.4), (38.4, 10.4), (39.0, 8.2), (60.4, -6.6), (60.0, -11.0), (SHOULDER_Y, -6.6)]  # [photo]
NECK_Z = (10.2, -0.5)      # neck between knuckle and shoulder
# ---- fork tips: 5 mm aluminium plate, waterjet profile standing on edge in the fork's slot
TIP_W = 5.0
TIP_LIFT = 0.3             # blade edge above the arena floor
TIP_Z = FLOOR + TIP_LIFT
TIP_PROFILE = [(43.5, -1.65), (56.5, -6.4), (68.6, TIP_Z + 0.5), (68.3, TIP_Z), (60.0, -9.9), (43.5, -6.93)]  # [photo] reach
TIP_HEEL_R = 3.0
TANG_BEVEL = (1.25, 1.06)  # bevelled edges: tang, slot of the fork
TIP_SCREW = "M2x6"
TIP_SCREW_AT = (49.0, -6.4)    # [photo]

# ---- lid
LID_X = BAY_X + LEDGE      # half width of the seat
LID_YF, LID_YR = BAY_YF + LEDGE, BAY_YR - 0.8     # the tail bevel leaves less room behind
LID_Z = TOP - SKIN
TAB_W = 8.0                # [photo] tabs of the lid over the axle slots
TONGUE_CLEAR = 0.6         # tongue end above the motor's round boss
AXLE_SLOT = BOSS_D + 0.5
LID_SCREW = "M2x6"

# ---- battery and radio stack in the middle bay
BATTERY = "lipo_2s_180_turnabot"
PACK = Pack.of(BATTERY)
BAT = PACK.size
ESC = "malenki_nano"
RADIO = Pack.of(ESC)
ESC_SIZE = RADIO.size
MID_Y = (WHEEL_YF + WHEEL_YR) / 2
ESC_Z = LID_Z - SNUG - ESC_SIZE[2] / 2
RAIL_GAP = 0.05
BAT_Z = ESC_Z - ESC_SIZE[2] / 2 - SNUG - BAT[2] / 2
RAIL_TOP = BAT_Z - BAT[2] / 2 - RAIL_GAP
BAT_WALL_TOP = 0.0
BAT_WALL_Y = BAT[1] / 2 + SNUG     # inner faces of the battery walls, from MID_Y
BAT_WALL_X = BAT[0] / 2 + SNUG
RAIL_X = 12.0
PORT_GAP = 10.0            # opening in the front battery wall for the lead

# ---- lid screw posts: heat-set inserts
INSERT = "heatset_m2"
INSERT_L = 3.0
POST_R = 3.3
POST_X = 21.9
POST_DY = 7.0              # from MID_Y (photo: about 11; the gearboxes are there in ours)
POSTS = [(sx * POST_X, MID_Y + sy * POST_DY) for sx in (-1, 1) for sy in (-1, 1)]

# ---- switch: flange on two pads of the belly, screwed from inside; the lever ends just inside a finger recess
SWITCH = "switch_bbb_ant_rvrn2"
SW_FACE = 2.25             # flange face above the catalog origin
SW_FLANGE = 0.5
SW_HOLE = 7.5              # ear holes from the centre
SW_X = 30.0
SW_PAD = (5.8, 5.0, 1.7)   # one pad per ear: x, y, height over the belly skin
SW_PAD_FLARE = 48          # degrees from vertical, so the pad has no sharp root
SW_Z = BOTTOM + SKIN + SW_PAD[2] + SW_FACE
SW_SLOT = (7.4, 4.6)       # lever 2.9 x 3.0 plus 3 mm of throw
SW_RECESS = (2.0, 0.3, 0.9)    # finger recess round the slot: margins in x and y, depth; flared like the pads
SW_SCREW = "M2x4"

# ---- motor cradles
MOTOR_RIB_X = (-1.0, 6.5)  # rib positions from the motor origin (can, gearbox)
STOP_H = 5.0

# ---- materials and colours
PRINT = "petg"
BLACK, SPARKLE = "#17181b", "#1f2124"
TYRE, HUB, ALU = "#4a4d50", "#1b1c1e", "#c3c8cc"
