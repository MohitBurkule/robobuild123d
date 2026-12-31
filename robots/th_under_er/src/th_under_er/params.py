"""Th'UNDER'er: named sizes in mm, measured from the AWS 71 / 72 photos.

Both photos were solved together as pinhole cameras (left/right symmetry + a shared 3D point set, about 3 px error);
the scale comes from the weapon motor's 16 x 12 mm M2 bolt cross. Frame: x right, z up, wheel centres at z = 0, the
weapon axis at x = y = 0. +y is the pointed end with the stud; the blade side is -y (the project's camera picks).
"""
from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# --- bought parts by catalogue id: swap one here and the tub, the deck and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
WEAPON_MOTOR = "bbb_be1806_2300kv"
BATTERY = "c_typical_2s_300mah_lipo_lihv_betafpv_tbs_"
RECEIVER = "malenki_nano"
WEAPON_ESC = "bbb_ant_esc"
SWITCH = "switch_slide_12x4"
MOT = Gearmotor.of(MOTOR)
BATTERY_PACK, RECEIVER_PACK = Pack.of(BATTERY, 180), Pack.of(RECEIVER)
WESC_PACK, SWITCH_PACK = Pack.of(WEAPON_ESC, 180), Pack.of(SWITCH, 90)

# --- wheels and floor
WHEEL_R = 17.6
TYRE_W = 7.0
WHEEL_IN = 47.5                 # inner face of the tyre, |x|
WHEEL_OUT = WHEEL_IN + TYRE_W
RIM_R = 14.0                    # tyre seat
RIM_T = 1.5
LIP_R, LIP_W = RIM_R + 0.8, 0.9
WEB_T = 1.6
HUB_R = 3.6
HUB_IN = 46.7                   # hub boss starts just outside the tub wall
SPOKES, SPOKE_HOLE_R, SPOKE_PCD_R = 5, 3.3, 8.2
RIBS, RIB_R = 26, 0.8
SHAFT_R, SHAFT_FLAT = MOT.shaft_r, MOT.flat
BORE_FIT = 0.03
FLOOR_Z = -WHEEL_R

# --- body heights
WALL = 1.6
CAV_BOT, CAV_TOP = -5.1, 5.4
FLOOR_T = 1.2
BODY_BOT = CAV_BOT - FLOOR_T
DECK_T = 1.4
DECK_TOP = CAV_TOP + DECK_T

# --- plan outline, right half, from the photos (x, y); mirrored for the left
NOSE_Y = -8.7                   # straight blade-side edge
JOG_X = (32.0, 37.5)            # the edge steps out to the pod mounts
END_X, END_Y = 46.0, 15.5       # pod-mount block: |x| and |y| ends
SHOULDER_X = 36.8
FLANK = ((SHOULDER_X, END_Y), (SHOULDER_X, 32.8), (26.5, 45.2), (19.8, 54.0), (18.2, 61.6), (13.2, 64.2), (5.6, 62.8),
         (4.6, 67.4))
OUTLINE_FILLET = 1.2
RELIEF = (0.15, 0.65)           # how far a pocket's corner relief cuts into the x and y walls
INNER_R = 1.2                   # inside corners of printed parts: no sharp notches
ROOT_R = 1.08                   # floor and rib roots; less than INNER_R, or the fillet collapses in a rounded corner

# --- weapon motor bay
BELL_R, BELL_GAP = 11.5, 1.2
BAY_R = BELL_R + BELL_GAP
BULGE_R = 15.7
RING_R = BAY_R + WALL
SKIRT_R, SKIRT_BOT = 16.6, BODY_BOT - 2.4     # ring under the bulge that shields the bell
MOTOR_HALF = 9.25               # BE1806 body half length (base face to bell face)
MOTOR_Z = DECK_TOP - MOTOR_HALF
BELL_FACE = DECK_TOP - 2 * MOTOR_HALF
LEAD_ANGLE, LEAD_W, LEAD_Z = 66.0, 7.0, 4.4   # phase leads leave the bay here, above the bell and under the photo's deck slot
LEAD_R, LEAD_UP, LEAD_EXIT = 12.4, 7.7, 80.0     # where the leads leave the stator base: radius, and height above the motor's middle

# --- motor cap
CAP_T = 2.7
CAP_R = 13.7
LUG_PCR, LUG_R = 15.1, 3.4
LUG_ANGLES = (90.0, 201.0, 339.0)
STATOR_X, STATOR_Y = 8.0, 6.0   # BE1806 base cross: M2 on 16 and 12 mm

# --- drive motors
GM_GAP, GM_FLOOR_GAP = 0.47, 0.4 # with corners rounded to GM_POCKET_R the square gearbox just clears
GM_POCKET_R = 1.05
GM_END_WALL = 1.2
GM_X = MotorSeat.x_at_wall(MOT, END_X, GM_END_WALL, GM_GAP)
GM_TAB_GAP = 0.2                # beside the solder tabs
GM_SLOT_GAP = 0.3               # round the shaft's collar
GM_STOP = GM_X + MOT.tail - GM_GAP      # the can's back rests here
GM_STOP_T, GM_SLOT_W, GM_SLOT_Z = 1.6, 8.4, -1.0   # stop wall behind the can; the slot in it clears the solder tabs

# --- screws
M2_SELFTAP_LEN = 7.0            # depth of the M2 thread holes in the tub
BOSS_R = 2.8
DECK_X, DECK_Y = 42.0, 8.2      # screws at the four deck corners
NOSE_SCREW = (19.6, -6.0)
STUD_Y, STUD_BOSS_R = 64.6, 3.8
STUD_LEN, STUD_SINK, NUT_T = 30, 2.2, 1.8     # M3 screw up through the rear skid foot; its head sits STUD_SINK inside the foot
FOOT_Z = FLOOR_Z + 0.2          # the wheels touch first
KEY_H = 0.6
TAB_T, KEY_HALF_W, KEY_Y, KEY_TAPER = 2.0, 3.0, (55.2, 59.0), 50.0   # tab with a key into the tub floor: the foot cannot lever off
FOOT_R = 4.6                    # rear skid foot (hidden under the tail in every photo, so its shape is our choice)

# --- electronics bays: centre x, y and size x, y
BAT_AT, BAT_SIZE = (0.0, 34.2), BATTERY_PACK.size
BAT_LIFT, BAT_ROOM = 0.05, 0.15              # tape under the pack; its height is this much less than the pocket's
BAT_FLOOR = CAV_TOP - BAT_SIZE[2] - BAT_ROOM     # the pack is taller than the cavity: a shallow belly pocket takes the rest
MAL_AT, WESC_AT, SWITCH_AT = (0.0, 50.6), (17.6, 20.9), (-32.9, 15.4)
BAY_GAP, RIB_T, RIB_H, RIB_LAP = 0.2, 1.2, 3.0, 4.0      # low ribs round the weapon ESC's corners; open sides for the glue pad
SWITCH_FIT, SWITCH_SINK = 0.2, 0.4            # the switch body fills its deck slot, lever just below the deck face
VENT_ANGLE = 48.0
VENT_L, VENT_W, VENT_PCR, VENT_DEPTH = 6.0, 3.0, 16.2, 0.5   # blind recess beside the cap: the phase leads under it stay covered

# --- blade
BLADE_T = 2.5
BLADE_R = 45.5
BLADE_HUB_R = 11.0
BLADE_TOP = BELL_FACE
BLADE_Z = BLADE_TOP - BLADE_T / 2
BLADE_BOLT_PCR, BLADE_BOLT_SINK = 4.5, 0.15      # countersunk M2, heads just below the blade face
SHAFT_CLEAR_R = 1.25
SHAFT_D, SHAFT_STUB, SHAFT_SINK = 2.0, 3.0, 1.2   # BE1806 shaft: how far it stands out of the bell, and its top end below the cap
BLADE_HOLE_PCR, BLADE_HOLE_R = 25.0, 2.8
BLADE_FILLETS = (6.0, 4.0, 2.5, 1.5, 0.8)
BLADE_REST = -45.0              # photo 71 pose: the hole sits over the tub floor on the far side (lock pin)
# param: organic hook outline traced from photo 72, hole on the +x axis
TOOTH = ((6.0, -6.5), (22.0, -7.0), (29.0, -7.6), (34.2, -9.6), (36.4, -13.2), (40.3, -21.1), (43.3, -14.0), (45.0, -6.6),
         (44.0, 0.6), (39.6, 7.4), (33.4, 11.8), (27.6, 11.2), (22.0, 7.6), (6.0, 6.5))
# param: end
TOOTH_TIP = 5                   # index of the one sharp corner
LOCK_R = BLADE_HOLE_R - 0.2

# --- wheel pods, right side
POD_TOP, POD_BOT = 11.4, FLOOR_Z + 0.8
POD_IN = 41.3
POD_FRONT, POD_REAR = -22.3, 21.6
POD_WALL = 1.6
PLATE_BOT = 8.6                 # underside of the front top plate
POD_REAR_BOT = -5.4             # square bottom edge of the rear wall
POD_CLEAR = 1.0
PLATE_EDGE_T = 1.2              # the top plate ends in a square edge this thick over the tyre
TYRE_CLEAR_R = WHEEL_R + POD_CLEAR
POD_CAVITY_IN, POD_CAVITY_OUT = END_X + 0.4, WHEEL_OUT + POD_CLEAR
FOOT_IN = 44.6                  # pod foot below the blade notch
NOTCH_IN = 45.4
PLATE_Y = -12.4                 # rear edge of the front top plate
TONGUE = (52.0, 55.4, -27.2)    # rub strip on the pod face: x0, x1, y; it tapers into the face at the foot
TONGUE_BEND = -8.0
CREASE = ((61.8, -14.0, -1.5), (63.4, POD_REAR, 0.0))
TOP_EDGE = (59.0, PLATE_Y, POD_TOP)
LOW_EDGE = (60.0, -15.2, POD_BOT)
CORNER = ((56.4, POD_FRONT), (58.7, -20.8), (60.0, -15.2))
SIDE = ((POD_FRONT, POD_BOT), (POD_FRONT, POD_TOP), (6.0, POD_TOP), (POD_REAR, 5.6), (POD_REAR, POD_REAR_BOT), (13.0, -10.5),
        (-2.0, POD_BOT))         # side profile (y, z)
POD_SCREW_X, POD_SCREW_Z = 44.0, 3.0
ARM_SCREW_Z = -3.4              # passes under the deck screw
ARM_Z = (-6.4, 5.6)

# --- where the bought parts lie, for the tub and the spec
BATTERY_BOX = BATTERY_PACK.at(*BAT_AT, BAT_FLOOR + BAT_LIFT)
RECEIVER_BOX = RECEIVER_PACK.at(*MAL_AT, CAV_BOT)
WESC_BOX = WESC_PACK.at(*WESC_AT, CAV_BOT)
SWITCH_BOX = SWITCH_PACK.at(*SWITCH_AT, DECK_TOP - SWITCH_SINK - SWITCH_PACK.size[2])
