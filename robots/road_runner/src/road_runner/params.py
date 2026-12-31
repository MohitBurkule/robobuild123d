"""Master dimensions (mm) of Road Runner. World frame: +x robot right, +y forward, +z up, z = 0 on the wheel axles,
y = 0 on the front face of the blue tub.

[photo]: from a camera solve on 45 landmarks of the AWS 67 photo together with the AWS 63 one, scaled to the 101.6 mm cube of
its day. The rest follows from bought parts, walls and clearances.
"""
from robot.cad.chassis import Pack
from robot.cad.four_wheel import Drive, Gearmotor, SlideSwitch

# ---- bought parts by catalogue id: swap one here and the tub, its lid and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"

# ---- outside
WHEEL_R = 14.0             # [photo]
WHEEL_W = 8.0              # [photo]
AXLES = (-19.0, -80.4)     # [photo]
TOP = 13.0                 # [photo] rim of the blue tub, 1 mm under the wheel tops: it also drives inverted
BOTTOM = -11.0
REAR = -97.5               # [photo]
RIM_X = 47.3               # [photo] half width at the rim
WAIST_X, WAIST_Z = 50.3, 3.0    # [photo] the sides lean out down to here, then in again
FOOT_X = 47.8              # [photo] at the bottom of the front plate

# ---- walls
WALL = 1.8                 # outer wall
INNER = 1.6                # wall between bay and wheel well
SKIN = 1.4                 # belly
LID_T = 1.8
RIB = 1.4
SNUG = 0.15
LID_GAP = 0.2
LEDGE = 1.2                # the lid rests this far on the walls
BITE = 0.6                 # ribs sink this far into the skin they stand on
CORNER = 1.6               # upright inside corners

# ---- lid: a cross between the four wheels [photo]
LID_X = 34.3               # half width between the wheels
TAB_X = 44.7               # half width of the tabs that reach the outer walls
TAB_Y = (-35.4, -65.1)
LID_Y = (-3.4, -95.0)
WELL_Y = ((-2.2, TAB_Y[0]), (TAB_Y[1], REAR + WALL))    # front and rear wheel wells
FLOOR_Z = BOTTOM + SKIN
LID_Z = TOP - LID_T
ROUND_HOLE = (-8.2, -24.0, 2.3)      # [photo] x, y, radius: the charging lead comes out here
SWITCH_HOLE = (-19.7, -45.8, 10.0)   # [photo] x, y, side

# ---- drive
MOT = Gearmotor.of(MOTOR)       # stands on its narrow side
SWITCH = SlideSwitch()
BAY_X = LID_X + LID_GAP - INNER
DRIVE = Drive(bay_x=BAY_X, wall=INNER, axles=AXLES, floor_z=FLOOR_Z, lid_z=LID_Z, wheel_x=40.1, wheel_r=WHEEL_R, wheel_w=WHEEL_W, hub_r=11.0,
              motor=MOT, rib=RIB, snug=SNUG, gap=LID_GAP, treads=36, tread_h=0.8)
BAY_Y = (-2.6, REAR + WALL)
LEDGE_H = 1.6              # ledges under the lid's edge where the bay is longer than the lid

# ---- battery and radio side by side on the belly, switch under its hole in the lid
BAT_AT, ESC_AT = (12.0, -60.5), (12.0, -36.6)
LIFT = 0.1                 # air under both
BAT_BOX, ESC_BOX = Pack.of(BATTERY).at(*BAT_AT, FLOOR_Z + LIFT), Pack.of(ESC).at(*ESC_AT, FLOOR_Z + LIFT)
BAT_Z, ESC_Z = BAT_BOX.center[2], ESC_BOX.center[2]
FENCE_H = 4.0
LEAD_GAP = 10.0            # the battery's fence is open this wide in the middle of its long sides for the leads
PRESS = 2 / 3              # hold-down ribs of the lid, share of the part's length
SW_X, SW_Y = SWITCH_HOLE[:2]
SW_FRAME_H, SW_FRAME = 5.2, (6.4, 12.6)     # frame round the hole under the lid, half sizes; the switch ears are screwed to it
SW_SEAT = LID_Z - SW_FRAME_H
SW_Z = SW_SEAT - SWITCH.face

SHIELD_Z, CHIMNEY_Z = -2.0, 6.6     # a rib beside the switch hole and a tube round the small one: no straight view to radio and wires

# ---- screws [photo]: nine round the lid's edge, one row of four in the front plate
POST_R = 3.0
POST_GAP = 2.2             # a post nearer than this to a wall runs into it
POST_FIL, POST_REACH = 1.1, 8.0      # inside corners this near to a screw are rounded
LID_SCREWS = [(12.9, -8.0), (0.0, -8.0), (-12.9, -8.0), (6.4, -90.6), (-6.4, -90.6)] + [(s * 40.6, y) for s in (1, -1) for y in (-41.0, -58.0)]
LID_SCREW = "M2x6"
SW_SCREW = "M2x6"          # cuts its own thread in the frame
PLATE_SCREWS = [28.0, 10.7, -10.7, -28.0]
PLATE_SCREW_Z = 2.4
PLATE_SCREW = "M2x8"
PLATE_BOSS = 6.6           # depth of the screw bosses behind the front face

# ---- front plate, a hexagon [photo]
PLATE_T = 3.0
PLATE_TOP = TOP + 0.5      # just under the wheel tops, so it drives inverted
PLATE_LOW = -WHEEL_R + 0.6
FLAP = (46.0, -4.0, 0.5, 0.6)       # taped scraper flap: half width, height of its top edge, groove width and depth
HORN_X, HORN_Z = 40.0, TOP - 2.2    # [photo]
HORN_R, HORN_TIP_R, HORN_L, HORN_DROP = 2.2, 0.7, 7.0, 22.0       # root and tip radius, length, degrees below level

PRINT = "abs"
BLUE, PURPLE, BLACK, HUB = "#1673b8", "#7a2fb0", "#26282b", "#1a1b1d"
