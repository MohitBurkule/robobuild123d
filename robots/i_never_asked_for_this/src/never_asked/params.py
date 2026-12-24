"""Master dimensions (mm) of I Never Asked For This. World frame: +x robot right, +y forward, +z up, z = 0 on the wheel axles,
y = 0 on the top edge of the wedge plate.

[photo]: from a camera solve on 26 landmarks of the AWS 71 photo (azimuth 125, elevation 33), wheels and plate foot on the floor, scaled
to the 101.6 mm cube of its day. The rest follows from bought parts, walls and clearances.
"""
from robot.cad.chassis import Pack
from robot.cad.four_wheel import Drive, Gearmotor, SlideSwitch, WedgePlate

# ---- bought parts by catalogue id: swap one here and the tub, its lid and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"

# ---- outside
WHEEL_R = 12.0             # [photo]
WHEEL_W = 8.0              # [photo]
AXLE_FRONT = -13.6         # [photo]
AXLE_REAR = -45.2          # [photo]
AXLES = (AXLE_FRONT, AXLE_REAR)
BODY_X = 38.6              # [photo] half width of the box between the wheels
DECK = 8.9                 # [photo] top of the lid; the wheels stand proud, it also drives inverted
BOTTOM = -9.0
GUARD_X = 50.6             # [photo] outer face of the side guards

# ---- walls
WALL = 1.6
SKIN = 1.4                 # belly
LID_T = 1.5
RIB = 1.4
SNUG = 0.15
GAP = 0.2
BITE = 0.6
CORNER = 1.6
FLOOR_Z = BOTTOM + SKIN
LID_Z = DECK - LID_T

# ---- drive
MOT = Gearmotor.of(MOTOR)       # stands on its narrow side
SWITCH = SlideSwitch()
BAY_X = BODY_X - WALL
WHEEL_X = 43.9
DRIVE = Drive(bay_x=BAY_X, wall=WALL, axles=AXLES, floor_z=FLOOR_Z, lid_z=LID_Z, wheel_x=WHEEL_X, wheel_r=WHEEL_R, wheel_w=WHEEL_W, hub_r=9.4,
              motor=MOT, rib=RIB, snug=SNUG, gap=GAP, treads=32, tread_h=0.8)
REAR_IN = AXLES[1] - MOT.half_y - SNUG
REAR = REAR_IN - WALL

# ---- folded aluminium wedge
PLATE_T = 1.5
WEDGE = WedgePlate(top=(0.0, DECK), foot=(20.4, -11.0), half=39.0, t=PLATE_T, bend_r=1.5, angle=60.0, wing=((8.5, 9.5), (8.5, 18.0)))    # [photo]
NOSE_WALL = 2.4
TOE = 1.2                  # blunt front end of the printed nose
ROOM_TOE = 3.0             # the same of the radio pocket inside it
LIP = 1.2                  # upright edge of that pocket under the lid
FLOOR_R = 1.1              # round foot of the bay walls
CORNER_REAR = 0.5          # the motors stand right in the rear corners of the bay
NOSE_IN_Y = AXLES[0] + MOT.half_y + SNUG       # full bay up to here, radio pocket under the slope ahead of it

# ---- battery and radio in a row between the motor tails, switch beside the battery
BAT_YAW, ESC_YAW = -90, 90
BAT_PACK, ESC_PACK = Pack.of(BATTERY, BAT_YAW), Pack.of(ESC, ESC_YAW)
ESC_SIZE = ESC_PACK.size
LIFT = 0.1                 # air under both
BAT_REAR = 1.15            # battery to the rear wall
BAT_Y, ESC_Y = REAR_IN + BAT_REAR + BAT_PACK.size[1] / 2, -4.4
BAT_BOX, ESC_BOX = BAT_PACK.at(0, BAT_Y, FLOOR_Z + LIFT), ESC_PACK.at(0, ESC_Y, FLOOR_Z + LIFT)
BAT_Z, ESC_Z = BAT_BOX.center[2], ESC_BOX.center[2]
FENCE_H = 3.0
FENCE_LAP = 8.0            # the battery's fence stands round its corners
FENCE_SHARE = 0.95         # the radio's along its sides, without one at the rear where the leads leave
PRESS_L = (16.0, 6.0)      # hold-down ribs of the lid, battery and radio
ESC_OUT = [[0, -3.4, 0], [0, 0, 3.4], [0, -9, 0], [0, 0, 1]]      # radio out by hand from under the slope: back, over the battery fence, up
ESC_STOP_X = 2.5           # half width of the lid tongue behind the radio
SW_X, SW_Y = 24.0, -26.2
SW_PAD_H = 3.2             # ears stand this far above the belly
SW_Z = FLOOR_Z + SW_PAD_H + SWITCH.face          # upside down: the lever points through the belly

# ---- side guards: overlay strips on the lid, a bridge over the gap between the wheels, the guard hanging from it [photo]
STRIP_T = 1.8
STRIP_TOP = DECK + STRIP_T
GUARD_T = 2.0
GUARD_Y, GUARD_Z, GUARD_R = (-4.0, -56.0), (-9.2, 9.4), 7.0
BRIDGE_Y = (-23.2, -35.6)  # clear of the tyres
LOBE_R = 4.6
LOBES = ((17.3, -4.8), (17.3, -36.4))      # the photo has them 6 mm further back, where these motors lie
ARM_FRONT = ((38.0, -23.2), (33.0, -20.0), (26.0, -17.5), (21.9, -4.8))      # edge of the front strip from the bridge to its lobe
ARM_REAR = ((38.0, -35.6), (34.5, -39.0), (32.0, -42.5), (28.0, -44.5), (17.3, -41.0))
NECK_IN = ((17.3, -32.0), (25.0, -31.0), (24.0, -24.0), (12.7, -4.8))

# ---- screws [photo]
POST_R = 3.0
POST_FIL, POST_REACH = 1.1, 4.3
LID_SCREW = "M2x8"
SW_SCREW = "M2x4"
PLATE_X, PLATE_S = 23.5, (6.2, 16.0)
PLATE_SCREW = "M2x8"

PRINT = "abs"
SHELL, DARK, METAL, BLACK, HUB = "#232726", "#151817", "#c3c7ca", "#5b6663", "#15211b"
