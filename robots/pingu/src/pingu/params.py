"""Pingu master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, z = 0 on the axles.

Solved from the AWS 72 photo (30 marked points and tyre outlines, left/right symmetric, camera free; most points within 4 px in
1000). Scale: 88 mm over the side plates, which gives the lid's M2 button heads their real size.
"""
from robot.cad.clamshell import Box, Motor

RUN = 1.3                          # running clearance beside a tyre
WHEEL_R, WHEEL_W = 15.5, 9.0
FLOOR = -WHEEL_R
TREAD = (32, 0.6)
HUB_R, RIM_R, HOLLOW = 5.2, 12.0, 5.0      # the outer face is hollow between hub and rim

# ---- tub between the wheels
WALL = 2.0
SIDE_X = 28.1
FRONT_Y, REAR_Y = 21.2, -42.8
Z0, Z1 = FLOOR + 1.7, FLOOR + 27.0
BAY_R = 1.5
AXLES = (2.4, -33.6)
MOTORS = [Motor("f", AXLES[0], SIDE_X - WALL), Motor("r", AXLES[1], SIDE_X - WALL)]
BATTERY = Box("lipo_2s_180", 0.0, -15.6)
ESC = Box("malenki_nano", 0.0, 14.5, pad=(10.0, 4.6), standing=True)
SWITCH = Box("switch_slide_12x4", 20.0, -11.4, turned=True)
LID_SCREWS = [(23.2, 16.2), (-23.2, 16.2), (23.2, -22.0), (-23.2, -15.6)]
WHEEL_X = SIDE_X + RUN + WHEEL_W / 2

# ---- side plates: full length, outside the wheels, their front ends bevelled inwards
PLATE_X, PLATE_T = 44.0, 3.2
PLATE_IN = PLATE_X - PLATE_T
PLATE_Z0 = FLOOR + 0.5
PLATE_TOP = FLOOR + 25.4
TIP_Y, TIP_X, TIP_H = 54.4, 42.2, 1.2
PLATE_SIDE = [(TIP_Y, PLATE_Z0), (TIP_Y, PLATE_Z0 + TIP_H), (17.0, PLATE_TOP), (-25.0, PLATE_TOP), (-43.7, FLOOR + 10.6), (-55.1, PLATE_Z0)]   # (y, z)
BEVEL = ((14.8, PLATE_TOP), (36.6, PLATE_Z0))                 # (y, z) of the line where the bevel leaves the outer face

# ---- struts from tub to side plates between the wheels
STRUT_Y = sum(AXLES) / 2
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
