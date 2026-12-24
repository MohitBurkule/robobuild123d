"""Smashie: named dimensions and the relations between them (mm). Frame: +x robot right, +y forward, z = 0 floor.

Outline numbers come from a camera fit of the three AWS photos (tools/photo_fit.py): the plate corners, the screws,
the feet, the disc and the bearing block were triangulated between photos and scaled so the tub is as tall as the
electronics need. Everything else is a clearance, a wall or a bought part's size.
Swap a part by its catalogue id, move the body by HALF_W or FRONT_Y: the tub and the spec follow (robot/cad/chassis).
"""
from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# --- bought parts, by catalogue id
MOTOR = "n10_2200rpm_6v"
BATTERY = "lipo_2s_180"
RX = "bbb_malenki_nano"

# --- printing and fits
WALL = 1.2            # outer wall of the tub (three 0.4 mm lines)
RIB = 1.0             # inner ribs
POST = 2.0            # small stops that stand on the floor
FLOOR_T = 1.0
PLATE_T = 1.0
SNUG = 0.2            # printed pocket clearance per side
RUN = 1.1             # running clearance round the rotor
BLEND = 1.2           # inside corner radius at loaded corners
FLOOR_R = 1.1         # between floor and walls
PLAN_R = 1.5          # the same in plan, larger so that floor and wall blends can meet

# --- outline, from the photos
HALF_W = 44.0         # front bay half width
HALF_WR = 33.7        # rear bay half width (the wheels sit in the notches outside it)
FRONT_Y = 5.0         # front face
CORNER_R = 3.5        # rounded plate / tub corners
REAR_CORNER_R = 2.4   # tighter at the back: the gearmotor corners sit right behind it
CLEAR_Z = 2.5         # tub underside above the floor
WHEEL_R = 10.0
WHEEL_Y = -32.0

# --- bought parts
MOT = Gearmotor.of(MOTOR)          # lying flat
MOTOR_H, MOTOR_W = MOT.height, MOT.width
BAT_YAW = 180
SHAFT_ROOM = 0.7                  # round the shaft where it leaves the side wall
BAT_L, BAT_W, BAT_H = Pack.of(BATTERY).size
RX_L, RX_W, RX_H = Pack.of(RX).size
ESC_L, ESC_W, ESC_T = 22.0, 11.0, 4.0
SW_L, SW_W, SW_H = 11.8, 3.8, 4.0
WM_HALF = 6.25                    # BE1104 outrunner: base face to bell face is 12.5
WM_BELL_R = 7.0
WM_BASE_R = 6.0
WM_SHAFT_R = 0.75
WM_BASE_PCD = 9.0

# --- heights
FLOOR_TOP = CLEAR_Z + FLOOR_T
AXLE_Z = WHEEL_R
PAD_TOP = AXLE_Z - MOTOR_H / 2                 # ribs under the motors and the battery
TUB_TOP = AXLE_Z + MOTOR_H / 2 + SNUG / 2
PLATE_TOP = TUB_TOP + PLATE_T

# --- weapon: disc in the centre slot
DISC_T = 2.0
TIP_R = 20.0                                   # shaft to tooth tip; photos: 20 to 22
ROOT_R = 14.5                                  # round body; photos: 13.5 to 15 (three-photo camera fit, aws73, aws74, aws76)
TOOTH_FRONT, TOOTH_DEG, TOOTH_BACK = -34, -54, -68    # one tooth: front root, tip and back root in degrees above forward, aws74
TOOTH_TIP_W = 3.0
AXIS_Y = -3.0
AXIS_Z = PLATE_TOP + 11.0                      # photos: 10 to 12.7 above the lid
AXIS = (0, AXIS_Y, AXIS_Z)
SLOT_XR = 3.0                                  # slot edges, from the photos
SLOT_XL = -4.2
SLOT_Y = -21.2                                 # rear end of the slot in the lid
PILOT_R = 5.5
PILOT_FLAT = 4.8                               # half width across the drive flats
PILOT_SHY = 0.1                                # the pilot stops short of the disc face, so the collar really clamps it
HUB_R = 6.4
HUB_PCD = 7.0
HUB_FLANGE_T = 2.0
COLLAR_T = 2.0
BELL_X = -DISC_T / 2 - HUB_FLANGE_T
WM_X = BELL_X - WM_HALF
WM_BASE_X = WM_X - WM_HALF

# --- weapon motor bracket (blue, left of the slot)
SLAB_T = 1.2
PILLAR_X, PILLAR_Y, PILLAR_R = -17.6, 2.9, 2.6    # its screw head sits 10 mm above the lid in all three photos
BR_X0 = PILLAR_X - PILLAR_R                       # the motor wall is as thick as the pillar, its screws are sunk
MOTOR_GRIP = 3.0
HEAD_ROOM = 3.6
BR_X1 = SLOT_XL - 0.3
BR_FRONT_Y0 = AXIS_Y + WM_BELL_R + RUN
BR_FRONT_Y1 = BR_FRONT_Y0 + 1.6
BR_REAR_Y = AXIS_Y - WM_BELL_R - RUN
BR_REAR_T = 1.4
BR_RING_R = 7.6
PILLAR_H = 10.0                                   # the front wall is as tall as the pillar
LOCK_PIN_R, LOCK_BOSS_R = 1.25, 2.2               # pit pin along the rear wall into a disc slot
LOCK_Y, LOCK_Z = BR_REAR_Y - LOCK_BOSS_R, AXIS_Z - 4.0
LUG_X, LUG_Y, LUG_T = BR_X1 - PILLAR_R, -17.7, 2.0   # rear screw, hidden behind the disc and the motor in every photo
LEAD_X, LEAD_HOLE_R = WM_BASE_X + 2.5, 2.3       # the three phase leads drop through foot and lid

# --- bearing block (white, right of the slot)
BB_X0 = DISC_T / 2 + COLLAR_T + 1.2
BB_T = 3.0
BB_X1 = BB_X0 + BB_T
BB_R = 7.4
BB_FOOT_T = 2.0
BRG_OD_R, BRG_T = 2.0, 2.0                     # 681X: 1.5 x 4 x 2
CARRIER_R = 5.5
CARRIER_PROUD = 2.2
LIP_T = 1.0
RELIEF_R, RELIEF_T = 1.75, 1.2                   # room for the shaft end behind the bearing
SHAFT_PAST = 0.1

# --- drive
MOTOR_X = MotorSeat.x_at_wall(MOT, HALF_WR, WALL, SNUG)
MOTOR_Y0 = WHEEL_Y - MOTOR_W / 2 - SNUG        # rear and front of the motor pocket
MOTOR_BACK = 0.5                               # room behind the motors for the rounded rear corners
REAR_Y = MOTOR_Y0 - MOTOR_BACK - WALL
STEP_Y = WHEEL_Y + WHEEL_R + 1.1               # front bay's rear wall, clear of the tyre
WHEEL_X0 = HALF_WR + 1.2
WHEEL_W = 8.0
WHEEL_X1 = WHEEL_X0 + WHEEL_W
TYRE_T = 1.8
SHAFT_END_X = MOTOR_X + MOT.tip

# --- bays
BAT_GAP = 1.0                                  # LiPo swell and dent room
BAT_X = HALF_W - WALL - BAT_GAP - BAT_L / 2
BAT_Y = STEP_Y + WALL + BAT_GAP - SNUG + BAT_W / 2
BAT_Z0 = min(PAD_TOP, TUB_TOP - SNUG / 2 - BAT_H)      # as high as the motors, a thicker pack lower
RX_Z = FLOOR_TOP + BLEND                       # on two pads, clear of the rounded floor corners
RX_X, RX_Y = 17.6 - HALF_W, STEP_Y + WALL + SNUG + RX_W / 2
ESC_X, ESC_Y = RX_X - 3.1, -9.5                     # flat under the lid, above the receiver board
FOAM = (18.0, 10.0)                            # pressed between the receiver board and the ESC
SW_X, SW_Y = -18.6, -21.6
SW_TAB_W, SW_TAB_L = 2.0, 1.2                  # end tabs that keep the switch from coming up through its window
SW_FRAME_H = 3.0

MOTOR_RIB = 2.0                                # cross ribs under the motors and the battery, their cheeks
CHEEK = 1.2
MOTOR_RIBS = tuple((x - MOTOR_RIB / 2, x + MOTOR_RIB / 2) for x in (MOTOR_X - MOTOR_W / 4, MOTOR_X + MOTOR_W / 4))
BAT_RIBS = tuple((x, x + MOTOR_RIB) for x in (BAT_X - BAT_L / 4, BAT_X + BAT_L / 5))

# --- plate screws, triangulated from the photos (x, y); moved 1 to 3 mm to clear the packs
BOSS_R = 2.4
CORNER_SCREW = (HALF_W - 4.0, 1.9)
STEP_SCREW = (HALF_WR - 3.1, -22.6)
REAR_SCREW = (0.0, -33.8)
DECK_SCREW = (11.0, -23.4)
BLOCK_SCREWS = ((10.8, -1.0), (10.8, -15.4))

# --- skids and the U guard
FOOT_X, FOOT_W, FOOT_TIP_Y = HALF_W - 7.6, 5.5, 17.0
GUARD_XR, GUARD_XL = 5.8, -7.0
GUARD_TIP_Y, GUARD_IN_Y = 19.0, 12.6
GUARD_Z = 0.8
TOE_T = 1.2           # blunt end of the skids and the guard
SKID_Z = 0.3

COL_TUB, COL_PLATE, COL_TYRE, COL_BLOCK = "#2b2a8c", "#f58a3c", "#8f93b8", "#dfe6e4"
COL_BLACK, COL_DISC = "#1f1f22", "#8d8a85"
