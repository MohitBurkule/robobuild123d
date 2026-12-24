"""Baphomet masters (mm). Shape numbers come from a 3-photo camera solve (aws74, aws76, aws77; see REFERENCE.md), scaled by
the BE1806 weapon motor (its 23 mm bell and 12 mm bolt circle both show in the photos) and then drawn 5 % smaller, which is what brings
the robot to 150 g. Frame: +x robot right (weapon motor
side), +y forward (drum), +z up, z = 0 on the floor."""
import math

GAP = 0.05                 # drawn gap between parts that rest on each other
FIT = 0.15                 # sliding fit between made parts
CORNER_R = 1.1             # every inside corner of a print is rounded to this
CORNER_TURN = 44.0         # degrees; flatter creases stay
CORNER_RETRY = 0.6
EPS = 0.01
FAR = 200.0                # cutter length past any part

# ---- tub: box under the carbon plate
TUB_X = 33.8               # outer face of the side walls and of the arms
TUB_WALL = 1.1
TUB_REAR = -41.2
TUB_FRONT = 36.6
TUB_SIDE_Y1 = 28.7         # side walls stop here, the arms carry on in the same plane
FLOOR_Z = 3.8
FLOOR_T = 1.0
TUB_TOP = 28.6
RAIL_T = 1.1               # front rail: flat top edge, then 45 deg back to the front wall
RAIL_Y0 = 30.6
IN_X = TUB_X - TUB_WALL
IN_Z = FLOOR_Z + FLOOR_T

# ---- carbon plate
PLATE_X = 34.2
PLATE_Y = (-41.2, 28.7)
PLATE_T = 1.0
PLATE_Z = TUB_TOP + GAP
PLATE_TOP = PLATE_Z + PLATE_T
PLATE_SCREWS = ((25.6, 19.9), (25.6, -16.1))
NUT_H = 1.6
POST_R = 3.1
POST_GRIP = 5.4            # solid top of a post; below it the post is a tube for the screw head and the key
POST_BORE_R = 2.15
SWITCH_AT = (9.5, -13.8)
SWITCH_SIZE = (11.8, 3.8, 4.0)
SWITCH_LEVER = 1.0         # lever stands this far above the body
SWITCH_HOLE = (9.0, 8.0)

# ---- wheels: printed hub with a windowed web, ribbed soft tyre
WHEEL_R = 20.0
WHEEL_Y = 1.6
WHEEL_X0, WHEEL_X1 = 37.4, 49.6
TYRE_T = 1.7
RIB_N, RIB_H = 40, 0.9
HUB_RIM_T = 1.0
HUB_WEB_X0, HUB_WEB_T = 39.3, 1.4
HUB_BOSS_R = 3.0
HUB_BOSS_X = (35.4, 42.2)
HUB_WINDOWS = 5
HUB_WINDOW_R = (5.6, 14.6)
HUB_WINDOW_DEG = 54.0
SHAFT_R, SHAFT_FLAT = 1.5, 1.0
MOTOR_FACE = 11.25         # catalogue N10: gearbox face, tail and shaft end from its origin
MOTOR_SIZE = (12.0, 10.0)
MOTOR_SCREW_Y = 4.5
MOTOR_X = IN_X - GAP - MOTOR_FACE
MOTOR_BUSH_R = 2.4

# ---- guard: C-shaped skirt round the tub, leaning out towards the floor
GUARD_T = 1.1
GUARD_Z = (2.4, 28.3)
GUARD_FRONT_Y = 56.5
GUARD_LIP_X = 35.4         # inner end of the front lips
GUARD_TOP = ((43.7, GUARD_FRONT_Y), (54.6, 34.5), (54.4, -34.2), (44.2, -44.1))        # right half, front to rear (x, y)
GUARD_BOT = ((45.6, GUARD_FRONT_Y), (61.8, 36.1), (61.8, -36.1), (47.5, -46.6))
GUARD_GAP = 0.1            # to the lugs it is screwed on

# ---- outriggers that carry the guard: a web from the tub wall and two screw lugs each
BAR_T = 1.4
BAR_FRONT_Y = 28.7         # front face of the front web
BAR_REAR_Y = -23.3         # rear face of the rear web
LUG_X0 = 50.0
LUG_L = 5.6                # lug size along y
LUG_Z = (7.0, 22.0)        # screw heights
LUG_H = 5.6

# ---- weapon axis and rotor
AXIS_Y, AXIS_Z = 55.0, 27.9
ARM_T = 3.2
ARM_IN = TUB_X - ARM_T
MOTOR_PAD_T, MOTOR_PAD_R = 1.8, 9.8
WMOTOR_HALF = 9.25         # catalogue BE1806: base to bell top is twice this
WMOTOR_X = ARM_IN - MOTOR_PAD_T - GAP - WMOTOR_HALF
WMOTOR_BC = ((12.0, 0.0), (16.0, 90.0))                 # base bolt circles and their phase in the motor's frame
WMOTOR_TURN = 45.0         # base turned so its screws sit as in aws77 and the leads leave down and back
WMOTOR_LEAD = 12.5
BELL_R = 11.5
BELL_BC = 9.0
RING_T = 2.0
DRUM_R, DRUM_WALL = 12.8, 1.0
DRUM_WEB = 1.1
DRUM_TUBE_R = 2.2
DRUM_RIB = 0.95
CUP_FLOOR = 1.2
CUP_X1 = -28.8
FLANGE_R, FLANGE_T = 6.8, 1.5
TIE = "M2x35"
RING_R_X = (WMOTOR_X - WMOTOR_HALF - GAP - RING_T, WMOTOR_X - WMOTOR_HALF - GAP)
FLANGE_X0 = WMOTOR_X - WMOTOR_HALF - 33.1               # head seat; leaves 1.9 mm of thread in the bell
CUP_X0 = FLANGE_X0 + FLANGE_T + GAP + CUP_FLOOR
RING_L_X = (CUP_X0 + GAP, CUP_X0 + GAP + RING_T)
DRUM_X = (RING_L_X[1] + GAP, RING_R_X[0] - GAP)
AXLE_R = 2.0
AXLE_SHOULDER_R = 2.6
BEARING = dict(od=8.0, bore=4.0, w=3.0, flange_r=4.6, flange_t=0.6)      # MF84
BEARING_X = (-TUB_X, -TUB_X + BEARING["w"])
AXLE_END = -TUB_X - 0.8

# ring outline: one tooth, and opposite it a hump that balances it (r at angle from the tooth tip, tooth runs towards +)
TOOTH_R = 22.4
RING_BASE_R = 14.2
RING_POSE = -42.0          # tooth angle at rest, as in aws74
RING_OUTLINE = ((0, TOOTH_R), (3, 20.4), (8, 17.4), (15, 15.4), (24, 14.4), (36, RING_BASE_R), (60, RING_BASE_R), (88, RING_BASE_R),
                (106, 14.7), (116, 16.1), (124, 18.1), (130, 19.6), (140, 20.4), (155, 19.6), (172, 19.4), (190, 17.7), (206, 17.0), (222, 15.8),
                (238, 14.7), (252, RING_BASE_R), (266, RING_BASE_R), (282, 14.3), (300, 15.6), (318, 18.0), (334, 20.7), (350, 22.2))
RING_WINDOWS = 4
RING_WINDOW_R = (7.9, 11.9)
RING_WINDOW_DEG = 66.0
RING_WINDOW_FILLET = 0.9

# ---- arms: flat-printed side plates (y, z), a tongue inside the tub wall behind them
ARM_Y0 = TUB_SIDE_Y1 + GAP
ARM_OUTLINE = ((ARM_Y0, FLOOR_Z), (ARM_Y0, TUB_TOP), (36.1, 32.6), (44.7, 39.0), (50.8, 46.6), (54.4, 51.6), (58.9, 51.6), (61.8, 47.5),
               (63.7, 40.9), (66.5, 34.2), (67.5, 28.5), (66.0, 21.9), (62.2, 14.7), (57.5, 8.6), (54.6, FLOOR_Z))
TONGUE_Y0 = 11.0
TONGUE_X = (28.6, IN_X - GAP)
TONGUE_Z = (IN_Z + CORNER_R + 0.2, 27.3)
TONGUE_SCREWS = ((14.7, 10.5), (14.7, 22.8))            # (y, z)
ARM_WALL_SCREWS = ((33.6, 8.6), (33.6, 25.0))           # into inserts in the ends of the front wall
WALL_BOSS = 5.8
WALL_BOSS_L = 5.2
ARM_LUG_X = 40.8           # lug the guard's front lip is screwed to
ARM_LUG_Y0 = 49.5
ARM_LUG_Z = (3.8, 11.4)
LIP_SCREW = (37.4, 7.6)    # (x, z)

# ---- spikes: 1.5 mm titanium, on the inner faces of the arms
SPIKE_T = 1.5
SPIKE = ((37.1, 4.3), (37.1, 11.4), (58.0, 11.9), (87.0, 1.0), (87.4, 0.3), (86.4, 0.1), (55.1, 2.1), (39.9, 4.3))
SPIKE_SCREWS = ((40.4, 7.9), (46.1, 7.9))

# ---- electronics
BAT = dict(size=(36.3, 19.8, 9.9), at=(0.0, 18.4))
RX = dict(size=(32.0, 19.0, 2.5), at=(-13.9, -28.6))
WESC = dict(size=(22.0, 11.0, 4.0), at=(17.4, -31.5))
PAD = CORNER_R + 0.1       # foam / hook-and-loop pad under each board and the battery
RIB = 2.6
RIB_T = 1.2
LEAD_WINDOW = ((20.5, 27.8), (13.0, 20.0))              # (x, z) hole in the front wall for the weapon motor leads


def rad(d):
    return math.radians(d)


def guard_x(z, y=0.0):
    """Outer face of the guard's side at height z."""
    f = (z - GUARD_Z[0]) / (GUARD_Z[1] - GUARD_Z[0])
    return GUARD_BOT[1][0] + f * (GUARD_TOP[1][0] - GUARD_BOT[1][0])


def guard_normal():
    """Unit outward (x, z) of the guard's right side."""
    dx, dz = GUARD_BOT[1][0] - GUARD_TOP[1][0], GUARD_Z[1] - GUARD_Z[0]
    h = math.hypot(dx, dz)
    return dz / h, dx / h
