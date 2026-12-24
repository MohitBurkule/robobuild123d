"""Master dimensions (mm) of P.S.T.F.U. World frame: +x robot right, +y forward, +z up, z = 0 on the wheel axles, y = 0 on the
top edge of the wedge plate.

[photo]: from a camera solve on 25 landmarks of the AWS 69 photo (azimuth 124, elevation 36), scaled to the 101.6 mm cube of its day.
The rest follows from bought parts, walls and clearances.
"""
from robot.cad.chassis import Pack
from robot.cad.four_wheel import Drive, Gearmotor, SlideSwitch, WedgePlate

# ---- bought parts by catalogue id: swap one here and the tub, its cover and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"

# ---- outside
WHEEL_R = 10.8             # [photo]
WHEEL_W = 8.5              # [photo]
AXLES = (-8.0, -50.0)      # [photo]
BODY_X = 32.6              # [photo] half width of the box between the wheels
BOTTOM = -8.2
RAIL_X = (45.5, 50.5)      # [photo] yellow side rails
RAIL_Y = (-4.0, -53.0)     # [photo]
RAIL_SKIRT = (3.0, -5.0)   # wall under the rail: thickness, lower edge

# ---- walls, upwards: belly, tub, black cover, white deck sheet
WALL = 1.6
SKIN = 1.4
COVER_T = 1.4
DECK_T = 1.0
RIB = 1.4
SNUG = 0.15
GAP = 0.2
BITE = 0.6
CORNER = 1.6
CORNER_REAR = 0.5          # the motors stand right in the rear corners of the bay
FLOOR_Z = BOTTOM + SKIN
LID_Z = 6.4
COVER_TOP = LID_Z + COVER_T
DECK = COVER_TOP + DECK_T  # [photo] 2 mm under the wheel tops: it also drives inverted

# ---- drive
MOT = Gearmotor.of(MOTOR)       # stands on its narrow side
SWITCH = SlideSwitch()
BAY_X = BODY_X - WALL
WHEEL_X = 37.8
DRIVE = Drive(bay_x=BAY_X, wall=WALL, axles=AXLES, floor_z=FLOOR_Z, lid_z=LID_Z, wheel_x=WHEEL_X, wheel_r=WHEEL_R, wheel_w=WHEEL_W, hub_r=8.2,
              motor=MOT, rib=RIB, snug=SNUG, gap=GAP)
REAR_IN = AXLES[1] - MOT.half_y - SNUG
REAR = REAR_IN - WALL
BRIDGE_Y = (-19.8, -38.2)  # web between the wheels that carries the rail
BRIDGE_Z = -5.0

# ---- folded aluminium wedge
PLATE_T = 1.2
WEDGE = WedgePlate(top=(0.0, DECK), foot=(17.8, -9.6), half=46.0, t=PLATE_T, bend_r=1.2, angle=60.0, wing=((6.5, 6.0), (6.5, 18.0)))     # [photo]
TOE = 1.2                  # blunt front end of the printed nose
FLOOR_R = 1.05              # round foot of the walls
NOSE_IN_Y = AXLES[0] + MOT.half_y + SNUG

# ---- between the motor rows: switch ahead of the battery, radio beside them
LIFT = 0.1                 # play under what lies on the belly
BAT_PACK, ESC_PACK = Pack.of(BATTERY, 180), Pack.of(ESC, 90)
BAT_AT, ESC_AT = (-10.0, -32.6), (15.0, -29.0)
BAT_BOX, ESC_BOX = BAT_PACK.at(*BAT_AT, FLOOR_Z + LIFT), ESC_PACK.at(*ESC_AT, FLOOR_Z + LIFT)
BAT_LEADS, ESC_LEADS = 10.0, ESC_PACK.size[0]      # opening of the rear fence wall for the leads
SW_X, SW_Y = -8.0, -18.75
SW_PAD_H = 3.2
ESC_STOP_X = 2.5           # half width of the cover's tongue behind the radio, whose fence is open there for the leads
FENCE_H = SW_PAD_H         # flush with the switch pads that lean on the battery fence
SW_Z = FLOOR_Z + SW_PAD_H + SWITCH.face          # upside down: the lever points through the belly

# ---- screws [photo]
POST_R = 3.0
POST_FIL, POST_REACH = 1.1, 4.6
DECK_SCREW = "M2x6"
SIDE_SCREWS = ((27.5, -17.6), (28.0, -40.4), (40.6, -24.4))     # the photo has the first one 6 mm further forward, where the motor lies
REAR_SCREW = (0.0, -45.4)
SW_SCREW = "M2x4"
PLATE_SCREWS = ((22.0, 7.6), (0.0, 13.6), (-22.0, 7.6))          # x, distance down the slope
PLATE_SCREW = "M2x8"

# ---- white deck sheet: openings where the photo shows the inside, here the black cover [photo]
TAB_X = 45.0
OPEN_LEFT = ((-4.5, -42.0), (-4.5, -36.5), (-9.0, -35.0), (-10.5, -24.0), (-13.5, -14.0), (-17.8, -11.0), (-18.5, -42.0))
OPEN_RIGHT = ((9.5, -41.5), (9.5, -35.5), (13.5, -35.5), (13.5, -41.5))

# ---- white tape over the seams, each piece cut along the edge of
# the next one above it. Outlines read off the photo, laid flat on the deck by its seven screws [photo]
TAPE_T = 0.1               # white vinyl tape
TAPE_R = 0.6               # corners of the cut pieces
HEAD_ROOM = 0.5            # and this far from the head of a screw
TONGUE = ((10.0, -36.0), (-4.0, -36.0), (-4.0, -42.5), (4.8, -47.5))       # two corners, side, tip of the round tongue round the rear screw
TAPES = {                  # from the lowest to the uppermost
    "rear": ((25.0, -56.0), (25.0, -42.0), (-25.0, -42.0), (-25.0, -56.0)),
    "centre": ((13.5, -35.0), (16.0, -26.5), (20.8, -20.5), (20.8, -17.0), (-11.6, -17.0), (-10.0, -24.0), (-8.6, -35.0)),
    "ridge": ((21.0, -20.0), (21.6, -13.5), (26.0, -10.5), (26.0, -7.0), (-14.5, -7.0), (-14.5, -12.0), (-12.8, -13.6), (-11.0, -19.0)),
    "front": ((25.0, -9.5), (31.0, -7.0), (31.0, -1.0), (-31.0, -1.0), (-31.0, -5.5), (-17.6, -10.0)),
}
TAPE_UNDER = {"rear": ("tongue",), "centre": ("ridge",), "ridge": ("front",)}      # piece: those that lie over it
TAPE_COLOR = {"rear": "#e4e5da", "tongue": "#efeee4", "centre": "#f1eddf", "ridge": "#e9e6da", "front": "#f0ebdc"}

PRINT = "abs"
YELLOW, WHITE, METAL, BLACK, HUB, COVER = "#e3b81f", "#ecebe2", "#b9b6bb", "#232628", "#15171a", "#1b1d20"
