"""Slice and Dice, the box with the vertical bar (AWS72 build): named dimensions and the relations between them (mm).

Frame: +x robot right, +y forward, z = 0 floor, origin under the middle of the box. The robot looks at the camera, so its
right side is on the left of the photo.

The numbers marked "photo" come from one pinhole camera fitted to the AWS72 photo (REFERENCE.md); everything else is a wall,
a fit or a bought part.
"""
import math

# --- printing and fits
WALL = 0.9
RIB = 0.9
POST = 2.0
FLOOR_T = 0.9
SNUG = 0.2            # pocket clearance per side
RUN = 1.0             # running clearance round the rotor
BLEND = 1.1           # inside corner radius

# --- the box (photo)
HALF_W, HALF_D = 46.2, 22.5
CLEAR, TOP = 1.8, 21.1           # underside and rim above the floor
CORNER_R = 2.9
LIP_LEAN = 35.0                  # the rim's underside, off the vertical
LIP_W, LIP_H = 1.7, 1.6          # the rim is thicker than the wall and stands round the sunk lid
LIP_CORNER_R = 4.5               # corner between the slot's wall and the front wall, under the rim
DIP_SLOPE = 38.0                 # ramp in the wall behind the bar, off the horizontal
LID_T = 0.9
FLOOR_TOP = CLEAR + FLOOR_T
LID_Z = TOP - LID_T
IN_X, IN_Y = HALF_W - WALL, HALF_D - WALL

# --- the weapon slot (photo)
SLOT_R, SLOT_L = 3.8, -12.2      # right side wall of the slot, end of the left half's front wall
SLOT_REAR = -12.5
FLOOR_CUT_Y = 1.2                # the floor is open from here to the front, under the bar
LID_EDGE_L, LID_STEP_Y = -23.5, -1.9      # the left half's lid stops short of the motor mount
LID_SCREWS = ((41.7, 17.9), (41.7, -5.8))          # mirrored
BOSS_R = 2.3
LID_POST_R = 2.0                     # free posts: they clear the rim, so the lid has a flat seat

# --- drive: N10 gearmotors on edge, shafts out through the end walls
MOTOR = "n10_2200rpm_6v"
WHEEL_Y, WHEEL_R = -16.2, 12.4                     # photo
WHEEL_X, WHEEL_W = 48.4, 5.9                       # photo: inner face and width
MOTOR_H, MOTOR_W = 12.0, 10.0
MOTOR_FACE_X, MOTOR_TIP_X = 10.55, 19.55           # catalogue frame, from its centre
MOTOR_X = IN_X - 4 * SNUG - MOTOR_FACE_X         # clear of the rounded corner
SHAFT_R, SHAFT_FLAT = 1.5, 1.0
SHAFT_HOLE_R = 2.2
STAR_N, STAR_R, STAR_W, STAR_HUB_R = 6, 8.6, 2.6, 4.0      # photo: the black star in the yellow wheel

# --- electronics, all in the right half
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
ESC_L, ESC_W, ESC_T = 22.0, 11.0, 4.0
RX_L, RX_W, RX_H = 32.0, 19.0, 2.5
MOTOR_FRONT_Y = WHEEL_Y + MOTOR_W / 2 + SNUG
ESC_Y = MOTOR_FRONT_Y + RIB + SNUG + ESC_T / 2                  # stands on edge between the motor and the battery
BAT_Y = ESC_Y + ESC_T / 2 + SNUG + RIB + SNUG + BAT_W / 2
BAT_Z = FLOOR_TOP + BLEND + SNUG                                # room for the rounded feet of the ribs
ESC_LEADS = 5.0                                                 # room for the leads between the slot's wall and the ESC
ESC_X = SLOT_R + WALL + ESC_LEADS + ESC_L / 2
ESC_STOP = 1.4                                                  # height of the stop under those leads
BAT_X = SLOT_R + WALL + BLEND + RIB + 2 * SNUG + BAT_L / 2
RX_X, RX_Y = BAT_X, BAT_Y
FOAM_L, FOAM_W = 10.0, 8.0

# --- slide switch behind the slot in the left end wall (photo)
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0
SW_Y, SW_Z = 13.8, 9.6                         # its end stays clear of the rounded corner of the box
SW_TAB_L, SW_TAB_W = 1.2, 2.0                                  # tab at each end of the opening that stops the body

# --- weapon: outrunner on an upright plate, bar on its bell (photo: axis, bar radius, bell, hole circle)
WM_ID = "dys_be1104_4000kv"
WM_HALF = 6.25
WM_R, WM_BASE_T = 7.0, 3.5
WM_SHAFT_R = 0.75
WM_PCD, BELL_PCD = 9.0, 5.0
AXIS_Y, AXIS_Z = 14.0, 26.8
BAR_T = 3.0
BAR_X = -BAR_T                                 # the face on the bell; the outside is at x = 0
WM_X = BAR_X - WM_HALF
BASE_X = WM_X - WM_HALF
BAR_R, BAR_TIP_HALF, BAR_WAIST = 22.4, 8.2, 4.4
BAR_DEG = 135.8                                # angle of the bar in the photo
BAR_BOSS_R = 7.5
BAR_HOLES = ((14.8, 1.65), (9.2, 1.5))          # (distance from the axis, radius) of the two holes in each arm
PILOT_R, PILOT_FLAT, PILOT_SHY = 4.5, 3.8, 0.1
HUB_R, HUB_T = 5.2, 1.0
HUB_X = HUB_T
MOUNT_T, MOUNT_R = 2.5, 9.4
MOUNT_X = BASE_X - MOUNT_T
WM_BOLTS = 2                                   # photo: two washered screws, the other two holes are empty
SPARE_HOLE_R = 1.2
MOUNT_DEG = 120.0                              # photo: the bolt circle is turned
MOUNT_FRONT_Y = HALF_D - LIP_W - SNUG             # goes in past the rim
FOOT_L, FOOT_T = 8.0, 2.0
FOOT_Z, FOOT_Y0 = 7.8, -2.4
FOOT_Y1 = 15.2                                 # ends before the fork's screw boss
FOOT_SCREWS = ((MOUNT_X - 5.2, 0.2), (MOUNT_X - 5.2, 12.4))
GUSSET_T = 1.2
PHASES_VIA = ((-21.5, -15.0, 13.5), (-21.5, -9.0, 13.5))

# --- the two forks and their steel tips (photo)
FORK_X = {"r": 26.75, "l": -31.85}
FORK_W, FORK_TOP, FORK_BOT = 10.5, 13.6, 1.1
FORK_TIP_Y, FORK_TIP_TOP, FORK_TIP_BOT = 45.0, 3.9, 2.5
FLANGE_W, FLANGE_T, FLANGE_Z = 10.6, 2.2, (FORK_BOT, 13.0)
FORK_SCREW_U, FORK_SCREW_Z = 8.4, 7.2           # towards the middle of the robot from the fork's centre
TINE_T, TINE_U = 3.0, -1.85
TINE_SLOT_Y = 35.0                             # from here the slot is open on top
TINE = ((27.2, 0.6), (27.2, 7.0), (33.6, 7.0), (36.5, 4.2), (47.3, 2.6), (52.2, 1.0), (54.6, 0.7), (54.6, 0.3), (43.0, 0.3), (41.0, 0.6))
TINE_POCKET_TOP = 7.7
TINE_PIN = (30.4, 3.8)

# --- eyes in the lid (photo): centre, white radius, pupil centre and radius
EYE_R, PUPIL_R = 6.1, 3.9
EYES = {"r": (15.0, -10.4), "l": (-18.0, -10.2)}
PUPILS = {"r": (12.2, -8.0), "l": (-15.2, -8.0)}
INK_W, INK_LAP, HORN_R = 1.1, 0.1, 0.5         # black ring round the white, overlap that fuses two colours, blunt horn tips

COL = dict(body="#232527", lid="#26352f", tyre="#d9d43c", star="#1d2620", bar="#8e8784", tine="#b9b5b8", hub="#b9bdc0")


def ring(pcd, n, phase=0.0):
    """(y, z) of n points on a circle round the weapon axis."""
    r = pcd / 2
    return [(AXIS_Y + r * math.cos(a), AXIS_Z + r * math.sin(a)) for a in (math.radians(phase + 360 * i / n) for i in range(n))]
