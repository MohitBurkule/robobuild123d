"""Stagnant master dimensions (mm). Frame: +X robot right, +Y forward, +Z up, z = 0 on the axles.

Solved from the AWS 62 and AWS 67 photos together (plate corners, screws, slots, tyres; left/right symmetric, both cameras free).
Scale: the front plate is taken as 98 mm wide, right for the 4 inch cube of those years. Lengths along the robot are the least
certain (both cameras look along it), about 5 mm.
"""
from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# ---- bought parts by catalogue id: swap one here and the tub, its lid and the spec follow (robot/cad/chassis)
MOTOR_ID = "bbb_n10_600rpm"
BATTERY_ID = "lipo_2s_180"
ESC_ID = "malenki_nano"
SWITCH_ID = "switch_slide_12x4"

RUN = 1.2                          # running clearance beside a tyre
WHEEL_R = 10.7
FLOOR = -WHEEL_R
TREAD = (24, 0.6)

# ---- body between the wheels
WALL = 2.0
SIDE_X = 38.0
FRONT_Y = 32.3
REAR_Y = -38.0
Z0, Z1 = FLOOR + 2.0, FLOOR + 19.3     # underside of the tub, and its rim flush with the sunk lid
FLOOR_T = 1.6
LID_T = 2.0
BAY_R = 1.5
ROUND = 1.1                        # inside corners in the load paths
POST_R = 3.2                       # half width of a screw post
IN_Z, LID_Z = Z0 + FLOOR_T, Z1 - LID_T
ARM_Y, ARM_Z = -11.0, FLOOR + 10.2     # arms between the wheels that hold the side guards
AXLES = {"f": 5.0, "r": -27.0}
LID_SCREWS = [(0.0, -33.0), (23.5, ARM_Y), (-23.5, ARM_Y)]

# ---- steel front: one sheet, bent back round both corners into side guards outside the wheels
PLATE_T, BEND_R = 0.8, 3.0
PLATE_X = 49.0                     # outside of the side guards
GUARD_Y = -15.0                    # their rear end
PLATE_Z0 = FLOOR + 0.4
PLATE_TOP = FLOOR + 27.0           # top edge between the slots ...
GUARD_TOP = FLOOR + 21.5           # ... and along the guards
TOP_X = 37.0                       # the top edge starts to fall here
FRONT_SCREW_LEN, FRONT_THREAD = 10, 10.3     # slotted M3 and the depth of its thread in the print

# ---- what holds the bought parts
FIT, SLIDE = 0.1, 0.2              # snug and sliding gap, per side
RIB, RAIL = 1.4, 1.2               # cradles; rails and lid ribs
MOTOR = Gearmotor.of(MOTOR_ID)
MOTOR_X = MotorSeat.x_at_wall(MOTOR, SIDE_X, WALL, 0.0)          # gearbox face on the wall
MOTOR_GRIP = 2.0                   # cheeks and rear stop end this far above the axle
SADDLES = tuple((x, x + 2 * RIB) for x in (MOTOR_X + MOTOR.tail + RIB, MOTOR_X + MOTOR.face - 3 * RIB))
CLAMP_HALF, TAB_OVER = 1.6, 0.9    # lid rib on a motor; the tab in the shaft slot ends this far over the shaft's collar
BATTERY, ESC, SWITCH = Pack.of(BATTERY_ID, 90), Pack.of(ESC_ID), Pack.of(SWITCH_ID)
BATTERY_BOX = BATTERY.at(0.0, 13.2, IN_Z)
ESC_BOX = ESC.at(0.0, -11.5, IN_Z)
SWITCH_BOX = SWITCH.at(0.0, -24.0, LID_Z - FIT - SWITCH.size[2])          # right under the lid
RAIL_H, RAIL_LAP = 3.0, 5.0        # rails round the corners of pack and board, their leads leave between them
PRESS_L, PRESS_SLIP = 10.0, 0.15
SWITCH_OPEN = (-3.0, 6.2), (-2.2, 1.2)          # lid opening over its lever, from its middle

WHEEL_X0 = SIDE_X + RUN
WHEEL_W = PLATE_X - PLATE_T - RUN - WHEEL_X0
WHEEL_X = WHEEL_X0 + WHEEL_W / 2

# ---- arms: one long screw runs through guard and arm into the tub
ARM_X = PLATE_X - PLATE_T          # their outer end
ARM_HALF = 3.4
ARM_R = 1.5                        # its long edges
ARM_PAD_X, ARM_PAD = 30.0, 4.6     # the tub's wall is solid behind it, from here out and this far up and down the robot
ARM_IN, ARM_FIT = 1.8, 0.1         # its root sits in a pocket in the tub's side, this deep
ARM_ROOT = SIDE_X - ARM_IN
ARM_SCREW, ARM_BORE = 16, 5.0

# ---- horns: a sheet blade standing in a slotted block on each front corner, two bolts across
HORN_X, HORN_T, HORN_FIT = 25.4, 2.0, 0.15
BLOCK_HALF = 4.4
BLOCK_Y0 = 13.2
BLOCK_TOP = FLOOR + 29.3
SLOT_Z = FLOOR + 21.0
FRONT_X = HORN_X + BLOCK_HALF - POST_R                # as far out as the block behind it carries the thread
FRONT_SCREWS = [(-FRONT_X, FLOOR + 13.5), (FRONT_X, FLOOR + 13.5)]
BOLT_Z = FLOOR + 25.9
BOLT_YS = (16.2, 26.2)
BOLT_LEN = 12
NUT_T = 1.6
NOTCH_W = 4.0                      # slot in the plate's top edge that the blade passes through
# (y, z): a beak. Its top edge rises a little from the block to a tip far ahead of the plate, a hollow front edge runs back to a narrow foot
# in the plate's slot. Measured in the plane of the blade through both cameras (tip 19 to 27 mm over the axles, 45 to 54 mm forward).
HORN_FOOT = (33.8, SLOT_Z)
HORN_BACK = [(BLOCK_Y0 - 2, SLOT_Z), (BLOCK_Y0 - 2, FLOOR + 30.0)]
HORN_TIP = [(48.0, FLOOR + 34.5), (48.0, FLOOR + 32.8)]
HORN_HOLLOW = [(41.0, FLOOR + 29.5), (35.6, FLOOR + 26.0), (33.8, FLOOR + 23.6)]
HORN_R = 0.7

# ---- the room inside the walls, seen from above: a horn block fills each front corner, a solid pad stands behind each arm
BLOCK_SPAN = (HORN_X - BLOCK_HALF, HORN_X + BLOCK_HALF, BLOCK_Y0, FRONT_Y)
PAD_SPAN = (ARM_PAD_X, SIDE_X, ARM_Y - ARM_PAD, ARM_Y + ARM_PAD)
ROOM_X, ROOM_Y0, ROOM_Y1 = SIDE_X - WALL, REAR_Y + WALL, FRONT_Y - WALL
ROOM = tuple((x, y, BAY_R) for x, y in (
    (ROOM_X, ROOM_Y0), (ROOM_X, PAD_SPAN[2]), (ARM_PAD_X, PAD_SPAN[2]), (ARM_PAD_X, PAD_SPAN[3]), (ROOM_X, PAD_SPAN[3]), (ROOM_X, ROOM_Y1),
    (BLOCK_SPAN[1], ROOM_Y1), (BLOCK_SPAN[1], BLOCK_Y0), (BLOCK_SPAN[0], BLOCK_Y0), (BLOCK_SPAN[0], ROOM_Y1)))
