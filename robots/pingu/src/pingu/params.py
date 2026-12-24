"""Pingu master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, z = 0 on the axles.

Solved from the AWS 72 photo (30 marked points and tyre outlines, left/right symmetric, camera free; most points within 4 px in
1000). Scale: 88 mm over the side plates, which gives the lid's M2 button heads their real size.
"""
from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# ---- bought parts, by catalogue id; swap one here and the tub, its lid and the spec follow (robot/cad/chassis)
MOTOR_ID = "bbb_n10_600rpm"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "malenki_nano"
SWITCH_ID = "switch_slide_12x4"

# ---- wheels
RUN = 1.3                          # running clearance beside a tyre
WHEEL_R, WHEEL_W = 15.5, 9.0
FLOOR = -WHEEL_R
TREAD = (32, 0.6)
HUB_R, RIM_R, HOLLOW = 5.2, 12.0, 5.0      # the outer face is hollow between hub and rim

# ---- tub between the wheels, its lid sunk between the walls
WALL, FLOOR_T, LID_T = 2.0, 1.6, 2.0
SIDE_X = 28.1
FRONT_Y, REAR_Y = 21.2, -42.8
Z0, Z1 = FLOOR + 1.7, FLOOR + 27.0
BAY_R, ROUND = 1.5, 1.1            # upright corners of the bay; inside corners in the load paths
FIT, SLIDE = 0.1, 0.2              # per side: snug pocket, sliding fit
AXLES = (2.4, -33.6)
IN_X, IN_Z, LID_Z = SIDE_X - WALL, Z0 + FLOOR_T, Z1 - LID_T
WHEEL_X = SIDE_X + RUN + WHEEL_W / 2

# ---- what holds the bought parts
RIB = 1.4
MOTOR = Gearmotor.of(MOTOR_ID)
MOTOR_X = MotorSeat.x_at_wall(MOTOR, SIDE_X, WALL, 0.0)       # the gearbox bears on the side wall
MOTOR_GRIP = MOTOR.height / 2 + 2.0                           # cheeks end this far over the motor's underside
SADDLE = 2.5 * RIB
SLOT_GAP, TONGUE_GAP = 0.2, 0.9    # round the shaft's collar: slot in the wall, and tongue of the lid over it
FENCE_UP = 3.0
BATTERY = Pack.of(BATTERY_ID)
BATTERY_Y = sum(AXLES) / 2         # midway between the axles
ESC = Pack.of(ESC_ID)              # stands on its long edge behind the front wall
ESC_Y = 14.5
SWITCH = Pack.of(SWITCH_ID, 90)    # right under the lid's slot
SWITCH_AT = (20.0, -11.4)
SWITCH_SLOT = ((-1.2, 2.2), (-3.0, 6.2))   # (x, y) limits of that slot, from the switch's middle
PRESS_T, PRESS_L = 1.8, {"battery": 16.0, "esc": 4.6}      # lid ribs: over motors, pack and board; over pack and board
SCREW_X = 23.2
LID_SCREWS = [(SCREW_X, 16.2), (-SCREW_X, 16.2), (SCREW_X, -22.0), (-SCREW_X, BATTERY_Y)]
POST_R = 3.2                       # half width of the square post round an insert

# ---- side plates: full length, outside the wheels, their front ends bevelled inwards
PLATE_X, PLATE_T = 44.0, 3.2
PLATE_IN = PLATE_X - PLATE_T
PLATE_Z0 = FLOOR + 0.5
PLATE_TOP = FLOOR + 25.4
TIP_Y, TIP_X, TIP_H = 54.4, 42.2, 1.2
PLATE_SIDE = [(TIP_Y, PLATE_Z0), (TIP_Y, PLATE_Z0 + TIP_H), (17.0, PLATE_TOP), (-25.0, PLATE_TOP), (-43.7, FLOOR + 10.6), (-55.1, PLATE_Z0)]   # (y, z)
BEVEL = ((14.8, PLATE_TOP), (36.6, PLATE_Z0))                 # (y, z) of the line where the bevel leaves the outer face

# ---- struts from tub to side plates between the wheels
STRUT_Y = BATTERY_Y
STRUT_W, STRUT_H = 4.0, 3.6
FOOT_W, FOOT_H = 12.0, 2.4

# ---- front wall, leaning back, with the hinge knuckles at its foot
FRONT_T = 2.2
WALL_TOP = (FRONT_Y, Z1)                                      # (y, z), front face
WALL_FOOT = (29.5, FLOOR + 10.0)
PIN_D = 2.0
PIN_PRESS, PIN_PLAY = 0.05, 0.15                              # per side, in the knuckles and in the forks
KNUCKLE_R = 3.5
HINGE = (33.4, Z0 + KNUCKLE_R)                                # (y, z)

# ---- eight forks, the third from each side long
FORKS = 8
LONG = (2, 5)
FORK_W, SIDE_PLAY = 7.4, 0.3
PITCH = 9.6
KNUCKLE_W = PITCH - FORK_W - 2 * SIDE_PLAY
BARREL_R = 3.2
FORK_Z0 = FLOOR + 0.3
LIP = 1.2
SHORT_TIP, LONG_TIP = 51.8, 71.6
SHORT_TOP = [(46.5, FLOOR + 5.2)]                             # (y, z) of the top edge between barrel and tip
LONG_TOP = [(51.0, FLOOR + 7.6), (53.5, FLOOR + 5.4), (66.5, FLOOR + 3.6)]
RECESS = (3.4, 9.0, 0.8, 41.0)                                # width, length, depth and middle of a short fork's pocket
SWING = 25.0
