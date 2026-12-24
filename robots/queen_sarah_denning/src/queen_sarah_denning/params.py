"""Queen Sarah Denning: named dimensions in mm.

Design frame: x = robot right, y = forward from the rear wall, z = up from the floor. The photo sizes come from a bundle
solve of three photos (tools/solve_photos.py): 100 mm wide at the rear, straight for 30 mm, tapering to 77 mm at the
scoop, 45 mm tall. Swap a bought part by its catalogue id: the tub and the spec follow (robot/cad/chassis).
"""
import math

from robot.cad.chassis import Gearmotor, Pack, Servo

# ================================================================================================= PHOTO
LENGTH = 110.0
HEIGHT = 45.0
HW_REAR = 50.0                     # half width over the clear side plates, at the rear
HW_FRONT = 38.5                    # and at the scoop
KNEE_Y = 30.0                      # edge between deck and slope
FOOT_Y = 85.0                      # edge between slope and scoop
FOOT_Z = 18.0
FLIP_HW = 17.5                     # flipper half width
FLIP_PROUD = 2.0                   # its height above the pods
SEAM_Y = (KNEE_Y, 56.0, 73.0)      # panel lines on the flipper strip

# ================================================================================================= CHOSEN
# bought parts, by catalogue id
MOTOR = "bbb_hpn20_1000rpm"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"
SERVO = "servo_cs07"
SWITCH = "switch_slide_12x4"
# tub and lids
WALL = 1.6
FLOOR_Z = 2.5                      # underside
LID_T = 2.0
PC_T = 1.0                         # polycarbonate: side plates, scoop, hold-down bars
GAP = 1.0                          # running clearance beside the flipper
FIT = 0.15                         # printed pocket clearance per side
SLIP = 0.1                         # and in height
FUSE = 0.5                         # a block is sunk this far into the wall that carries it
FILLET_R = 1.07                    # inside corners; the uprights a little rounder, the last ones a little sharper
FILLET_STEP = 0.06
FILLET_REACH = 0.6                 # an edge that a neighbour's fillet moved less than this is still the same one
CHIN_Z = 0.4
TOE = 1.0                          # height of the blunt nose edge of the tub
# wheels
WHEEL_R = 12.0
WHEEL_W = 6.5
WHEEL_OUT = 4.0                    # inner face of the tyre, in from the side plate
# flipper
HINGE_Y = 12.0
HINGE_Z = 34.6
FLIP_FRONT_Z = 23.5
FLIP_LIP = 8.0
FLIP_T = 1.6
FLIP_FLANGE = 9.0
FLIP_RANGE = 50.0
# eyes: inlay depth, how far the inlay runs into the pod so that both print as one, least width of a colour
EYE_T = 1.0
EYE_BOND = 0.45
EYE_MIN = 1.0

# ================================================================================================= RELATIONS
MOT = Gearmotor.of(MOTOR)
BAT = Pack.of(BATTERY, 90)
RX = Pack.of(ESC, 90)
SW = Pack.of(SWITCH)
LIFT = Servo.of(SERVO, (-90, 0, 90))            # on its side, output to the middle
FAR = 200.0                        # past everything
OPEN = 1.0                         # a cutter passes the face that it opens
SHIFT = (0.0, -LENGTH / 2, -WHEEL_R)            # design frame to spec frame

TUB_R = HW_REAR - PC_T
TUB_F = HW_FRONT - PC_T
DECK_Z = HEIGHT - LID_T
FLOOR_TOP = FLOOR_Z + WALL
IN_X = FLIP_HW + GAP               # bulkhead inner face
BULK_X = IN_X + WALL               # bulkhead outer face
TAPER = math.atan2(TUB_R - TUB_F, FOOT_Y - KNEE_Y)
SLOPE = math.atan2(HEIGHT - FOOT_Z, FOOT_Y - KNEE_Y)
RAMP = math.atan2(FOOT_Z - PC_T, LENGTH - FOOT_Y)


def half_width(y, base=TUB_R):
    return base - max(0.0, min(y, FOOT_Y) - KNEE_Y) * math.tan(TAPER)


def top_z(y, drop=0.0):
    """Pod surface height at y, `drop` mm under it (measured square to the surface)."""
    if y <= KNEE_Y:
        return HEIGHT - drop
    return HEIGHT - (y - KNEE_Y) * math.tan(SLOPE) - drop / math.cos(SLOPE)


def ramp_z(y, drop=0.0):
    return FOOT_Z - (y - FOOT_Y) * math.tan(RAMP) - drop / math.cos(RAMP)


def chin_y(z):
    """Where the underside of the scoop is z above the floor."""
    return FOOT_Y + (ramp_z(FOOT_Y, PC_T) - z) / math.tan(RAMP)


# ---- shell
WELL_INSET = 5.4                   # inside wall face of the wheel wells, in from the side plate
WELL_X = HW_REAR - WELL_INSET
MOTOR_FACE_X = WELL_X - WALL       # the gearbox is bolted to the inside of that wall
WHEEL_Y = WALL + 1.3 + MOT.width / 2
WELL_Y = WHEEL_Y + WHEEL_R + 1.5
WELL_Z = 2 * WHEEL_R + 2.0
NOSE_BLUNT = 2.6                   # least height of the hollow nose
NOSE_LAP = 1.0                     # the nose's hollow reaches back into the bay
ROOM_UP = 5.0                      # the rooms run on above the lid seat
CHIN_Y = FOOT_Y + 12.0             # the chin under the scoop: its neck
CHIN_RISE = 1.0

# ---- motors: they come in through a hatch in the belly and are bolted to the wheel bay wall from outside
MOTOR_X = MOTOR_FACE_X - MOT.face
MOTOR_TOP = WHEEL_R + MOT.height / 2
MOTOR_SCREWS = tuple(sorted(y for y, _ in MOT.mounts))
MOTOR_GAP = 0.4                    # round the shaft's collar
SLOT_HALF = MOT.collar_r + MOTOR_GAP
HATCH_X = MOTOR_X + MOT.back - 1.0  # inner end of the belly hatch, clear of the motor terminals
STOP_Y = 2 * WHEEL_Y - WALL        # wall in front of the motors, as far off as the rear wall: room for the corner fillets
STOP_Y1 = STOP_Y + WALL
STOP_TOP = MOTOR_TOP + 2.0
SHIELD_TOP = 13.0                  # the same wall across the middle, shields the battery

# ---- servo, over the right motor, and the hinge
SERVO_X = IN_X + 0.4 + LIFT.body.size[0] / 2
SERVO_OUT = 5.9                    # catalogue: output axis from the body's middle
SERVO_Y = HINGE_Y + SERVO_OUT
SERVO_AT = (SERVO_X, SERVO_Y, HINGE_Z)
SEAT_X = SERVO_X + LIFT.body.hi[0] - 0.6        # outer end of the walls that carry the servo
SEAT_Z = HINGE_Z + LIFT.body.lo[2] - SLIP
SEAT_UP = 11.0                     # those walls above the servo's underside
SEAT_T = 2.0
REAR_POST_X = SERVO_X - 3.25       # outer face of the post behind the servo, which stands over the motor
REAR_POST_Y = 0.5
BRIDGE_L = 3.0                     # bridge on that post's foot that the motor rests against
BRIDGE_Y = 1.0
BRIDGE_LAP = 0.4
LEAD_X = (29.0, 36.0)              # window for the servo lead
LEAD_UP = 7.0
PRESS_T = 1.4                      # ribs under the lid that hold the servo down
PRESS_L = 18.6
PIN_R = 1.5                        # 3 mm hinge pin
PIN_PRESS = 0.05
PIN_L = 8.5
PIN_SEAT = 6.0                     # its bore in the bulkhead
PIN_BOSS = 2.4                     # boss on the left bulkhead
PIN_BOSS_R = 4.0
PIN_BOSS_LEAN = 3.0

# ---- electronics on the floor of the middle bay and the left one
SEAT = 0.1                         # play under battery and bar
BAT_REAR = 1.2                     # battery to the wall behind it
BATTERY_Y = STOP_Y1 + BAT_REAR + BAT.size[1] / 2
BAT_BOX = BAT.at(0, BATTERY_Y, FLOOR_TOP + SEAT)
BAT_TOP = BAT_BOX.hi[2] + SEAT
BAR_W = 7.0                        # hold-down bars over battery and receiver
BAR_LEAD = 8.0                     # bar ahead of the battery's middle: clear of the battery lead
BAR_Y = BATTERY_Y + BAR_LEAD
BAR_END = 3.2                      # bar beyond its screws
ESC_BAR_END = 3.0
BAR_BOSS = 6.5                     # screw boss beside the battery, along and across
BAT_BOSS_X = BAT.size[0] / 2 + 3.4
TRAY_T = 1.2
TRAY_UP = 5.0                      # tray walls above the floor
BAT_CLIP_X = 5.0                   # two clips ahead of the battery, its lead leaves between them
BAT_CLIP_HALF = 2.0
BAT_STOP_HALF = 6.0
ESC_REST = 0.05
ESC_BOSS_R = 2.9
ESC_X = -(BULK_X + 2.9 + RX.size[0] / 2)
ESC_BOSS_Y = RX.size[1] / 2 + 4.2
ESC_Y = STOP_Y1 + 2.3 + ESC_BOSS_R + ESC_BOSS_Y
ESC_BOX = RX.at(ESC_X, ESC_Y, FLOOR_TOP + ESC_REST)
ESC_TOP = ESC_BOX.hi[2] + SEAT
ESC_WALL_UP = 4.0
SWITCH_Y = BAT_BOX.hi[1] + 13.0
SWITCH_REST = 0.02
SW_BOX = SW.at(0, SWITCH_Y, FLOOR_TOP + SWITCH_REST)
SW_FIT = 0.1
SW_WALL = 1.4
SW_UP = 3.0
KNOB_X = 3.5                       # slot in the floor for the switch's knob
KNOB_Y = 1.4
VENT_Y = (42.0, 54.0, 66.0)        # wire and weight windows in the bulkheads, 9 mm bridges
VENT_HALF = 4.5
VENT_TOP = 13.0
WIRE_Y = (STOP_Y1, STOP_Y1 + 6.7)  # one more behind the battery's boss, for the motor and servo leads
FLIP_ROOM_Z = 26.0                 # the flipper's room is open from here up

# ---- screws
LID_SCREW = "M2x8"
SHEET_SCREW = "M2x6"
MOTOR_SCREW = "M1.6x4"
REAR_SCREW = (TUB_R - 8.0, 4.0)    # the right pod's screws, x and y
MID_SCREW = (TUB_R - 4.4, 21.5)
SLOPE_SCREW_Y = 67.8
SLOPE_SCREW = (half_width(SLOPE_SCREW_Y) - 9.0, SLOPE_SCREW_Y)
SCOOP_SCREW = (TUB_F - 7.7, FOOT_Y + 10.0)
SIDE_SCREW_Y = (13.0, 40.0, 56.0, 76.0, 92.0)
SIDE_SCREW_Z = 5.8                 # beside the scoop
SIDE_DROP_DECK = 9.0               # below the deck's edge, and below the slope's
SIDE_DROP_SLOPE = 8.5
CSK_CLEAR = 0.1
BLOCK_DEEP = 8.0                   # lid screw blocks under the lid
REAR_BLOCK = (3.0, 0.0, 2.2)       # from the screw: inwards; its rear end (y), ahead of the screw
MID_BLOCK = (2.6, 2.8)             # from the screw: inwards; to the rear and the front
SLOPE_BLOCK_X = 2.9                # from the screw inwards
SLOPE_BLOCK_L = 11.9               # and outwards, into the wall
SLOPE_BLOCK_Y = (62.0, 70.0)
SLOPE_BLOCK_UP = 5.0
SLOPE_BLOCK_DOWN = 9.0
SIDE_BOSS_R = 2.9
SIDE_BOSS_L = 7.2

# ---- flipper
HINGE_R = HEIGHT + FLIP_PROUD - HINGE_Z
FLIP_FRONT_Y = FOOT_Y - 4.0
FLIP_ARC = range(230, 89, -10)     # degrees: the round back of the strip
HUB_R = 6.0
HUB_L = 4.7
HUB_IN = 5.0                       # the driven hub starts this far in from the strip's edge
WEB_IN = 2.2
WEB_OUT = 0.3
WEB_REAR = ((-6.0, 0.0), (-6.0, 11.9))          # rear web round the hinge, from the hinge
WEB_TOP = ((KNEE_Y + 4.0, 45.0), (KNEE_Y + 4.0, 38.0))
WEB_LOW = (5.0, -3.0)
PIN_HUB_R = 4.0
PIN_HUB_L = 4.0
PIN_HOLE = 4.4
PIN_PLAY = 0.1
SEAM_HALF = 0.35
SEAM_DEEP = 0.5
HORN_HALF = 3.05                   # square drive of the servo horn
HORN_PLAY = 0.05
HORN_SEAT = 4.0
HORN_R = 3.0
HORN_LAP = 0.1

# ---- scoop and side plates
SCOOP_GAP = 0.3                    # clear of the pods and side plates
SIDE_END = 6.0                     # side plates stop short of the scoop's tip
BEND_R = 4.0                       # inside bend radius
PLATE_GAP = 0.3
ROOM_AHEAD = 30.0                  # the cutter over the slope runs on past the scoop

# ---- wheels
WHEEL_X = HW_REAR - WHEEL_OUT
RIM_R = 7.8
TYRE_PRESS = 0.1
HUB_BACK = 0.6                     # hub towards the wall
CAP_R = 3.0                        # closed cap over the shaft end
CAP_OUT = 0.7
BORE_EASE = 0.02
BORE_SPARE = 0.1
DRIVER_R = 1.35                    # driver holes for the motor screws
