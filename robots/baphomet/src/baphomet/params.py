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
TUB_WALL = 1.0
TUB_REAR = -41.2
TUB_FRONT = 31.3           # front wall, clear of the turning teeth
TUB_SIDE_Y1 = 28.7         # side walls stop here, the arms carry on in the same plane
FLOOR_Z = 3.8
FLOOR_T = 0.9
TUB_TOP = 28.6
RAIL_T = 1.1               # front rail: flat top edge, then 45 deg back to the front wall
RAIL_Y0 = 29.1
BOSS_FRONT = 36.6          # a pillar at each end of the wall takes the arm screws; it stands out in front, outside the rings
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
POST_R = 4.2
POST_GRIP = 3.9            # solid top of a post; below it the post is a tube for the screw head and the key
POST_BORE_R = 3.25
SWITCH_AT = (9.5, -13.8)
SWITCH_SIZE = (11.8, 3.8, 4.0)
SWITCH_LEVER = 1.0         # lever stands this far above the body
SWITCH_HOLE = (12.6, 4.8)
SWITCH_FIT = 0.5
SWITCH_BED = 0.3           # glue bead under the switch
SWITCH_STAND = (3.6, 1.2)  # length along the switch, cheek thickness

# ---- vinyl on the plate, placed with the four plate nuts in aws74 as ruler
VINYL_T = 0.1
SIGIL_AT, SIGIL_R = (-2.4, 8.0), 15.6
SIGIL_RIM = 0.7
STAR_R, STAR_LINE = 11.0, 0.7
STAR_POINTS = 5
STAR_CORNER_R = 0.15
LABEL_AT, LABEL_SIZE = (10.0, -21.6), (18.0, 7.0)

# ---- wheels: printed hub with a windowed web, ribbed soft tyre
WHEEL_R = 20.0
WHEEL_Y = 1.6
WHEEL_X0, WHEEL_X1 = 37.4, 49.6
TYRE_T = 1.2
RIB_N, RIB_H = 40, 0.9
RIB_FLAT = (0.3, 0.6)      # part of the pitch where a rib is at full height
HUB_RIM_T = 1.0
HUB_WEB_X0, HUB_WEB_T = 39.3, 1.4
HUB_BOSS_R = 3.0
HUB_BOSS_X = (35.4, 42.2)
HUB_WINDOWS = 5
HUB_WINDOW_R = (5.0, 15.2)
HUB_WINDOW_DEG = 54.0
HUB_WINDOW_FILLET = 1.3
SHAFT_R, SHAFT_FLAT = 1.5, 1.0
MOTOR_FACE = 11.25         # catalogue N10: gearbox face, tail and shaft end from its origin
MOTOR_SIZE = (12.0, 10.0)
MOTOR_SCREW_Y = 4.5
MOTOR_X = IN_X - GAP - MOTOR_FACE
MOTOR_BUSH_R = 2.2
MOTOR_PLINTH_T, MOTOR_PLINTH_R = 0.6, (8.1, 7.2)       # flat cone on the wall's outside: meat under the countersunk heads

# ---- guard: C-shaped skirt round the tub, leaning out towards the floor
GUARD_T = 0.95
GUARD_Z = (2.4, 28.3)
GUARD_FRONT_Y = 56.5
GUARD_STEPS = 6            # the front panels are twisted; this many flat strips keep both faces parallel
GUARD_LIP_X = 35.4         # inner end of the front lips
GUARD_TOP = ((43.7, GUARD_FRONT_Y), (54.5, 34.5), (54.5, -34.2), (44.2, -44.1))        # right half, front to rear (x, y)
GUARD_BOT = ((45.6, GUARD_FRONT_Y), (61.8, 36.1), (61.8, -36.1), (47.5, -46.6))
GUARD_GAP = 0.05           # to the lugs it is screwed on

# ---- outriggers that carry the guard: a web from the tub wall and two screw lugs each
BAR_T = 1.1
BAR_WINDOW = ((37.4, 46.5), (8.5, 23.5))                # (x, z) weight-saving hole in each web
BAR_FRONT_Y = 28.7         # front face of the front web
BAR_REAR_Y = -23.3         # rear face of the rear web
LUG_X0 = 49.0
LUG_L = 5.6                # lug size along y
LUG_Z = (7.0, 22.0)        # screw heights
LUG_H = 5.6

# ---- weapon axis and rotor
AXIS_Y, AXIS_Z = 55.0, 27.9
ARM_T = 3.0
ARM_IN = TUB_X - ARM_T
MOTOR_PAD_T, MOTOR_PAD_R = 1.8, 10.3
WMOTOR_HALF = 9.25         # catalogue BE1806: base to bell top is twice this
WMOTOR_X = ARM_IN - MOTOR_PAD_T - GAP - WMOTOR_HALF
WMOTOR_BC = ((12.0, 0.0), (16.0, 90.0))                 # base bolt circles and their phase in the motor's frame
WMOTOR_TURN = 45.0         # base turned so its screws sit as in aws77 and the leads leave down and back
WMOTOR_LEAD = 12.5
BELL_R = 11.5
BELL_BC = 9.0
BELL_HOLES = (45, 135, 225, 315)
RING_T = 2.0
DRUM_R, DRUM_WALL = 12.8, 1.0
DRUM_WEB = 1.1
DRUM_TUBE_R = 2.2
DRUM_CORE_R = 3.6          # joins the four tubes
DRUM_RIB = 0.95
CUP_FLOOR = 1.2
CUP_X1 = -27.0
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
BEARING_BOSS = (8.2, 2.6)   # radius, length: boss on the inside of the left arm, closes the open end of the cup
BEARING_X = (-TUB_X, -TUB_X + BEARING["w"] - BEARING["flange_t"])      # the flange is part of the 3 mm
AXLE_END = -TUB_X - 0.4
AXLE_CORE_R = 1.5          # through the rings and the drum
MOTOR_SHAFT_R = 1.0        # in the motor it is the motor's own 2 mm shaft
MOTOR_SHAFT_X1 = WMOTOR_X + WMOTOR_HALF - 1.0

# ring outline (r at angle from the tooth tip, tooth runs towards +), traced on the ring faces in aws74, aws76 and aws77 with the solved
# cameras: a hook with a steep front, a waist level with the drum, and opposite the tooth a lower lobe with a steep front of its own
TOOTH_R = 22.4
RING_BASE_R = 13.0
RING_POSE = -42.0          # tooth angle at rest, as in aws74
LOBE_AT, LOBE_R = 131, 17.8                             # front corner of the lobe
RING_FRONT = ((0, TOOTH_R), (1, 20.0), (3, 17.2), (7, 14.9), (14, 13.7), (25, 13.1), (45, RING_BASE_R), (70, RING_BASE_R), (95, RING_BASE_R),
              (110, 13.3), (120, 14.0), (127, 15.4), (LOBE_AT, LOBE_R))
RING_BACK = ((LOBE_AT, LOBE_R), (140, 18.55), (155, 19.21), (170, 19.08), (190, 17.51), (206, 16.22), (222, 14.98), (238, 14.03), (252, 13.53),
             (268, 13.4), (289, 14.2), (310, 16.1), (324, 18.13), (336, 20.23), (350, 22.11), (360, TOOTH_R))
RING_WINDOW_R = (7.9, 11.4)
RING_WINDOWS = ((0, 15.6), (90, 15.6), (180, 66.0), (270, 66.0))        # (middle, width) in degrees; hidden between drum, cup and bell,
#                                                         the narrow pair leaves metal on the waist side and so balances the ring
RING_WINDOW_FILLET = 0.9

# black paint on the flat sides of the rings, as in all three photos; the rim is worn bright
PAINT_T = 0.1
PAINT_RIM = 0.6            # bare edge along the ring's outline, measured towards the axis
PAINT_R0 = DRUM_R + 2 * GAP     # starts clear of the drum and the cup, so the clamped faces stay bare

# ---- arms: flat-printed side plates (y, z), screwed on the pillars
ARM_Y0 = TUB_SIDE_Y1 + GAP
ARM_OUTLINE = ((ARM_Y0, FLOOR_Z), (ARM_Y0, TUB_TOP), (36.1, 32.6), (44.7, 39.0), (50.8, 46.6), (54.4, 51.6), (57.2, 51.6), (59.6, 47.5),
               (61.9, 40.9), (64.8, 34.2), (66.0, 28.5), (65.2, 21.9), (62.2, 14.7), (57.5, 8.6), (54.6, FLOOR_Z))
ARM_WALL_SCREWS = ((33.6, 8.6), (33.6, 25.0))           # into inserts in the ends of the front wall
WALL_BOSS_L = 4.2          # the insert's bore runs right through, so no blind corner is left
ARM_LUG_X = 40.8           # lug the guard's front lip is screwed to
ARM_LUG_Y0 = 50.2
ARM_LUG_Z = (15.0, 20.2)
LIP_SCREW = (37.4, 17.6)    # (x, z)

# ---- spikes: 1.5 mm titanium, on the inner faces of the arms
SPIKE_T = 1.5
SPIKE = ((39.4, 4.0), (39.4, 9.6), (52.4, 13.8), (57.6, 13.8), (60.0, 11.1), (87.0, 1.4), (87.4, 0.8), (86.4, 0.6), (55.1, 2.1), (42.0, 3.6))
SPIKE_SCREWS = ((42.4, 6.6), (55.3, 11.2))
SPIKE_R = 2.0

# ---- electronics
BAT = dict(size=(36.3, 19.8, 9.9), at=(0.0, 18.8))
RX = dict(size=(32.0, 19.0, 2.5), at=(-13.9, -29.9))
WESC = dict(size=(22.0, 11.0, 4.0), at=(17.4, -31.5))
PAD = CORNER_R + 0.1       # foam / hook-and-loop pad under each board and the battery
RIB = 2.6
RIB_T = 1.2
RIB_LEN = 6.0
RIB_AT = 1 / 3              # of a rib on a long side; those sit this part of the length out from the middle
LEAD_WINDOW = ((15.8, 23.4), (13.0, 20.0))              # (x, z) hole in the front wall for the weapon motor leads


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
