"""Slice and Dice, the triangular horizontal spinner: named dimensions and the relations between them (mm).

Frame: +x robot right, +y forward, z = 0 floor. Two builds of the same robot are kept, `aws72` (black, short nose, blue
motor cap) and `aws64` (light blue, long nose, bare motor); `dims(build)` returns one of them.

The outline numbers come from one pinhole camera fit per photo (REFERENCE.md): plate corners, screws, eyes, wheels
and the four motor screws, scaled by the motor's 9 mm screw circle. Everything else is a wall, a fit or a bought part.
"""
import math
from types import SimpleNamespace

# --- printing and fits
WALL = 0.9
RIB = 0.9
POST = 2.0
FLOOR_T = 0.9
SNUG = 0.2            # pocket clearance per side
RUN = 1.0             # running clearance round the rotor
BLEND = 1.1           # inside corner radius

# --- plate outline and heights, both photos
HALF_W = 41.0         # the plate's sides are parallel beside the wheels
REAR_Y = -31.0
SHOULDER_Y = -5.0     # from here the sides run in to the nose
PLATE_TOP = 21.5
PLATE_T = 1.15         # over the tub
ARM_T = 2.0           # the two arms and the motor plate in front of it
CLEAR = 1.1           # underside above the floor
TUB_TOP = PLATE_TOP - PLATE_T
FLOOR_TOP = CLEAR + FLOOR_T
ARM_Z = PLATE_TOP - ARM_T
FRONT_LEAN = 0.13     # the tub's front wall leans forward towards the floor
LEAN = 0.49           # its sides lean out from the floor edge until they meet the plate's edge
STRUT_W, STRUT_T = 4.0, 2.3
SKID_Z = 0.3                                   # the tongue under the weapon is the front skid

# --- plate screws (x, y); mirrored left and right
REAR_SCREW = (38.2, -28.1)
FRONT_SCREW = (4.2, 12.0)
BOSS_R = 2.4

# --- drive: N10 gearmotors lying flat, shafts out through the sides
WHEEL_Y = -16.5
MOTOR_H, MOTOR_W = 10.0, 12.0
MOTOR_FACE_X, MOTOR_TIP_X = 10.55, 19.55       # catalogue frame, from its centre
MOTOR_X = HALF_W - WALL - SNUG - MOTOR_FACE_X
SHAFT_R, SHAFT_FLAT = 1.5, 1.0
SHAFT_HOLE_R = 2.2
SHAFT_END_X = MOTOR_X + MOTOR_TIP_X

# --- battery between the motors, boards in front of it
BAT_L, BAT_W, BAT_H = 28.0, 18.0, 10.0
BAT_Y = REAR_Y + WALL + SNUG + BAT_W / 2
BAT_Z = FLOOR_TOP + BLEND + 0.3               # room for the rounded feet of the ribs
RX_L, RX_W, RX_H = 32.0, 19.0, 2.5
ESC_L, ESC_W, ESC_T = 22.0, 11.0, 4.0
RX_X, RX_Y = -6.0, -0.4
RX_Z = BAT_Z
FOAM_L, FOAM_W = 7.0, 7.0

# --- slide switch under its slot in the plate
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0
SW_TAB_W, SW_TAB_L = 2.0, 1.2
SW_FRAME_H = 3.0

# --- weapon: outrunner hung under the nose, bar below its bell
WM_ID = "brotherhobby_tc1404_3800kv"
WM_HALF = 6.0                                  # base face to bell face is 12
WM_BASE_T = 2.0
WM_R = 9.1
WM_SHAFT_R = 0.75
WM_PCD, BELL_PCD = 9.0, 5.0
WM_Z = ARM_Z - WM_HALF
BELL_Z = WM_Z - WM_HALF
BAR_T = 3.0
BAR_Z = BELL_Z - BAR_T
PILOT_R, PILOT_FLAT = 4.5, 3.8                 # hub through the bar, half width across its two drive flats
PILOT_SHY = 0.1                                # the pilot stops short, so the hub's flange really clamps the bar
HUB_R, HUB_T = 5.6, 1.1
TONGUE_HOLE_R = HUB_R + 1.0                    # the hub's two screws are reached through it from below
HUB_Z = BAR_Z - HUB_T
BAR_R = 22.4
BOSS_BAR_R = 7.5
BAR_HOLE_R, BAR_HOLE_U = 1.65, 14.5            # the round hole seen near each tip

COL = {"aws72": dict(body="#232527", hub="#1f3f9e", tyre="#26282a", cap="#2a35c8", bar="#8e8784"),
       "aws64": dict(body="#6cc4dc", hub="#1a1b1c", tyre="#2c2c2d", cap="#6cc4dc", bar="#8a7a5e")}

BUILDS = {
    "aws72": dict(axis_y=40.0, side_screw=(37.8, -5.8), side_slope=-0.62, floor_x=38.5, floor_y=-0.8, floor_slope=-0.87, front_y=14.0,
                  window=((16.4, 14.6), (9.4, 28.3)), tongue_r=8.6, tongue_y=49.0, cap=True, wheel_r=12.0, wheel_w=3.0, wheel_x=45.7,
                  tip_half=7.8, waist=4.4, bar_deg=98.0, bar_holes=True, switch=(24.2, 2.85, -39.3),
                  eyes=((8.7, -1.5), (-11.4, -0.6)), eye_r=6.0, pupils=((8.0, 1.0), (-11.6, 1.6)), pupil_r=3.9),
    "aws64": dict(axis_y=50.2, side_screw=(36.8, -5.3), side_slope=-0.522, floor_x=37.0, floor_y=0.4, floor_slope=-0.58, front_y=16.6,
                  window=((17.0, 17.2), (5.0, 39.5)), tongue_r=8.0, tongue_y=53.6, cap=False, wheel_r=13.0, wheel_w=9.0, wheel_x=43.4,
                  tip_half=9.0, waist=4.3, bar_deg=139.0, bar_holes=False, switch=(26.3, 5.9, -50.0),
                  eyes=((13.8, 4.2), (-15.2, 4.7)), eye_r=6.2, pupils=((12.6, 6.6), (-13.7, 6.8)), pupil_r=3.9),
}


def dims(build):
    d = SimpleNamespace(name=build, **BUILDS[build])
    d.axis = (0.0, d.axis_y)
    d.axle_z = d.wheel_r
    d.pad_top = d.axle_z - MOTOR_H / 2
    d.col = COL[build]
    d.side_x = lambda y: HALF_W + d.side_slope * (y - SHOULDER_Y)        # plate edge in front of the shoulder
    d.floor_line = lambda y: d.floor_x + d.floor_slope * (y - d.floor_y)  # edge of the underside
    d.nose_y = d.axis_y - 2.4 if d.cap else d.axis_y + 9.6
    return d


def ring(d, pcd, n, phase=0.0):
    r = pcd / 2
    return [(r * math.cos(a), d.axis_y + r * math.sin(a)) for a in (math.radians(phase + 360 * i / n) for i in range(n))]
