"""Time for Crab!: named sizes (mm) and the relations between them. Frame: +x robot right, +y forward, z = 0 floor.

Outline numbers come from one camera solve over the three AWS photos (tools/photo_solve.py, 30 landmarks, 0.5 mm error):
lid corners, screws, hatch, tube, claw edges. The scale comes from the 5.7 mm M3 button heads and the 4 inch box
the robot had to fit at AWS 67. Everything else is a clearance, a wall or a bought part's size.
Swap a part by its catalogue id, move the tub's rear by REAR_Y: the tub and the spec follow (robot/cad/chassis).
"""
import math

from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# --- bought parts, by catalogue id
MOTOR = "bbb_n10_1000rpm"
CLAW_MOTOR = "bbb_n10_600rpm"
BATTERY = "lipo_2s_180"
RX = "bbb_malenki_nano"

# --- printing and fits
WALL = 1.4
RIB = 1.0
FLOOR_T = 1.2
SNUG = 0.2             # printed pocket clearance per side
FREE = 0.4             # gap between parts that slide on each other
BLEND = 1.2            # inside corner radius
FLOOR_R = 1.0
SHAFT_FIT = 0.1        # radial play of a shaft in a printed bore

# --- body outline, from the photos
HALF_W = 41.0
REAR_Y = -26.5
FRONT_Y = 18.7
FRONT_R, REAR_R = 8.5, 1.5
BELLY_Z = 6.0
SEAM_Z = 22.4          # lid rim on the tub walls
LID_TOP = 29.0
LID_T = 2.6
NOTCH_HALF, NOTCH_Z = 28.5, 24.7     # the lid front is cut higher over the gearbox

# --- drive: two N10 gearmotors lying along x
MOT = Gearmotor.of(MOTOR)
SHAFT_R, SHAFT_FLAT = 1.5, 1.0
WHEEL_R = AXLE_Z = 16.0
WHEEL_Y = -18.9                      # photos: -20.7 +- 2; the gearbox has to clear the rear wall
WHEEL_X0, WHEEL_W = 44.3, 5.7
TYRE_T = 2.2
MOTOR_X = MotorSeat.x_at_wall(MOT, HALF_W, WALL, SNUG / 2)
SHAFT_ROOM = 0.3                     # round the bushing where the shaft leaves the side wall
BUSH_R, MOTOR_SCREW = 2.0, 4.5       # bushing on the gearbox face, its two M1.6 threads
TOUCH = 0.1                          # ribs that hold a motor
CHEEK = 1.2                          # sides of the ribs that hold a motor, the pack and the board
CRADLE_T = 1.6
CRADLE_RIBS = tuple((MOTOR_X + x, MOTOR_X + x + CRADLE_T) for x in (-4.0, 6.4))      # floor ribs under a motor
MOTOR_RIBS = (29.6, 35.8)            # x of the lid ribs on top of the motor

# --- jaw: each arm turns on a steel M3 screw in a printed post at the lid's front corner
PIVOT = (37.0, 5.5)
POST_R, ARM_BOSS_R = 3.1, 6.6
LUG_TOP = 11.6
ARM_BOTTOM, ARM_TOP = LUG_TOP + SNUG, SEAM_Z - SNUG
TUBE_Y, TUBE_Z, TUBE_R = 33.8, 16.5, 3.5
CLAMP_HOLE_R = 1.7
CLAMP = (39.7, TUBE_Y)               # M3 button screw: arm top into the tube end
ARM_IN, ARM_OUT = 32.4, 46.0         # arm faces where the tube passes
ARM_FRONT_IN, ARM_FRONT_OUT = 33.8, 47.8
ARM_FRONT_Y = 55.0
ARM_ELBOW, ARM_WRIST = (ARM_IN - 1.2, PIVOT[1] + 7), (ARM_FRONT_IN, ARM_FRONT_Y - 6)    # bends of the inner face
ARM_CORNER_R = 5.0
TUBE_SWING = 0.8                     # room beside the tube when the arm opens
OPEN_DEG = 6.0                       # the photos show 0 to 9 degrees of opening between the arms

# --- claw, seen from the front (x, z) and from above (x, y)
CLAW_INNER = ((17.0, 36.0), (18.4, 31.0), (20.4, 24.5), (21.4, 18.5), (20.8, 11.0), (19.2, 5.5), (17.0, 1.9))
CLAW_TOP = ((28.5, 33.0), (36.5, 28.0), (42.0, 23.0))
CLAW_BOTTOM = ((25.0, 1.4), (31.5, 2.6), (38.5, 7.5), (43.5, 10.5))
CLAW_FRONT = ((15.0, 61.0), (26.0, 60.0), (37.0, 58.0), (44.0, 56.0))
CLAW_BACK = ((15.0, 53.5), (25.0, 51.5), (34.5, 45.0))

# --- leadscrew and its gears
MODULE, TEETH_PINION, TEETH_GEAR = 1.25, 8, 11   # coarse enough for a 0.4 mm nozzle
ADDENDUM = 0.9                       # x module: tips cut back so they stay two nozzle lines wide
GEAR_DIST = MODULE * (TEETH_PINION + TEETH_GEAR) / 2
CLAW_MOTOR_Z = TUBE_Z
CLAW_MOTOR_Y = TUBE_Y - GEAR_DIST
GEAR_X0, GEAR_X1 = -3.7, 1.3
PINION_X0 = GEAR_X0 + FREE           # only the big gear runs against the cover
PINION_R = MODULE * (TEETH_PINION / 2 + ADDENDUM)
GEAR_R = MODULE * (TEETH_GEAR / 2 + ADDENDUM)
SCREW_R = 2.5                        # M5, left hand thread on one side, right hand on the other
SCREW_HALF = 20.0
TUBE_BORE_END = 31.5                 # solid beyond, for the clamp screw thread
TUBE_IN_R, TUBE_IN_L = 7.4, 7.0      # inner tube ends with the jaw closed, right and left
TUBE_OUT = 42.6

# --- floating gearbox (white or yellow body, black or white cover)
BOX_X1 = 6.8                         # drum round the leadscrew
SPLIT_X = -1.4
COVER_X1, COVER_X0 = -2.2, -6.4
DRUM_R = 9.5
GEAR_CLEAR = 0.35
MOTOR_FACE_X = 3.2
CLAW = Gearmotor.of(CLAW_MOTOR)
MOTOR_W, MOTOR_H = CLAW.width, CLAW.height
CLAW_MOTOR_X = MOTOR_FACE_X + CLAW.face
MOTOR_BLOCK_X1 = 13.4
BOX_SKIN = 1.0
BOX_HALF = PINION_R + GEAR_CLEAR + BOX_SKIN
BOX_Z0, BOX_Z1 = CLAW_MOTOR_Z - BOX_HALF, CLAW_MOTOR_Z + BOX_HALF
FACE_WALL = MOTOR_FACE_X - GEAR_X1 - SNUG      # the gearmotor face plate is screwed to this wall
BOX_SCREW_SINK, BOX_SCREW_R = 1.3, 2.85   # sunk M2 button head, with a rim
BOX_SCREW_Z = (BOX_Z0 + BOX_SCREW_R, BOX_Z1 - BOX_SCREW_R)
PINION_KEEP = PINION_R + GEAR_CLEAR + 2.2                 # screw hole and a wall beside the pinion's room
BOX_SCREW_Y = CLAW_MOTOR_Y - math.sqrt(PINION_KEEP ** 2 - (BOX_SCREW_Z[1] - CLAW_MOTOR_Z) ** 2)
BOX_Y0 = BOX_SCREW_Y - BOX_SCREW_R
BOX_SCREW_LOW = (26.2, 8.6)                              # third screw, under the mesh of the gears
BOX_SCREWS = ((BOX_SCREW_Y, BOX_SCREW_Z[0]), (BOX_SCREW_Y, BOX_SCREW_Z[1]), BOX_SCREW_LOW)

# --- tub
BAY_Y1 = BOX_Y0 - FREE               # outer face of the tub's front wall
BAY_HALF = 28.6                      # front bay, between the arms
STEP_Y = PIVOT[1] - ARM_BOSS_R - 2 * FREE   # the wide rear bay ends behind the arm bosses
SHELF_Y = 22.4                       # floor lip under the gearbox: it stops the box turning
FLOOR_TOP = BELLY_Z + FLOOR_T
REAR_SCREW = (33.6, -9.2)            # deep holes in the lid
REAR_SEAT, REAR_JOINT = 23.8, SEAM_Z
REAR_POST_R = 3.5
REAR_HOLE_CLEAR = 1.1                # the hole in the lid is wider than the screw head

# --- electronics
BAT = Pack.of(BATTERY).size
BAT_YAW, BOARD_YAW = 180, 90
BOARD = Pack.of(RX, BOARD_YAW).size
BOARD_Y, BOARD_Z0 = -6.4, FLOOR_TOP + 0.6
BOARD_RIB_X = 5.0                    # two ribs along the board, this far from its middle
GUIDE_HALF, GUIDE_UP = 2.0, 2.0      # guides beside the board
FOAM_T = 1.0
BAT_Z0 = BOARD_Z0 + BOARD[2] + FOAM_T
_BESIDE_MOTORS = WHEEL_Y + (MOT.width + BAT[1]) / 2 + 2 * SNUG       # a pack that reaches between the motors lies ahead of them
BAT_Y = max(-6.0, _BESIDE_MOTORS) if BAT[0] / 2 > MOTOR_X + MOT.back else -6.0
BAT_STOP_UP = 4.0                    # height of the corner stops on the battery
BAT_RIB_X = BOARD[0] / 2 + 2 * SNUG + 1.0                # ribs under the pack, beside the board
CLAW_WIRE = (24.0, 1.8)              # x and radius of the hole for the claw motor lead
SWITCH_Z = 14.0
SWITCH_FACE = 2.25                   # flange face above the catalogue origin
SWITCH_HOLE = 7.5
SWITCH_SLOT, SWITCH_SLOT_H = (-3.2, 3.6), 3.6             # the lever and its 3 mm throw
SWITCH_Y = REAR_Y + WALL + SWITCH_FACE

# --- battery hatch in the lid
HATCH = (-27.0, 27.0, -18.2, BAT_Y + BAT[1] / 2 + 1.8)
HATCH_T, HATCH_R, LEDGE = 1.6, 3.0, 1.3
HATCH_SCREW_Y, HATCH_EAR_R, HATCH_BOSS_R = HATCH[3] + 4.2, 3.2, 2.4
PRESS_X, PRESS_Y = 7.0, (BAT_Y - 7.0, BAT_Y + 7.5)     # ribs under the hatch that hold the battery down

# --- crab eyes: rings clipped on the tubes, each with a stalk
EYE_R, EYE_T, EYE_W = 4.0, 3.0, 5.0
EYES = {"r": (23.4, 18.0, 9.5), "l": (-21.6, 5.0, 13.5)}    # x, lean forward (deg), eye centre above the tube axis

COL_BODY, COL_CLAW, COL_BOX = "#d8323c", "#f08a1e", "#e9e6f2"
COL_TYRE, COL_HUB, COL_STEEL, COL_BRASS = "#26282b", "#e8e8e8", "#c9ced2", "#b98d4a"
