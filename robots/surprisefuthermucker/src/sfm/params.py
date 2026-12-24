"""SurpriseFutherMucker masters (mm). Shape numbers were measured on the AWS 63 photo with a camera solved from about 45
landmarks (tools/camera_solve.py) and scaled by the weapon motor's 9 mm M2 bolt circle.
Frame: +x robot right (motor side, nearest the camera), +y forward (weapon), +z up, z = 0 at the drive axles,
y = 0 midway between the axles."""
import math

# ---- wheels
WHEEL_YF, WHEEL_YR = 25.5, -24.55   # axles; the rear one sits 0.8 mm forward of the photo's so its motor clears the rear wall
TYRE_R = 12.6
HUB_R = 11.4              # the orange discs either side of the tyre
HUB_CORE_R = 9.6          # tyre seat between the two discs
WHEEL_X0, WHEEL_X1 = 42.5, 47.7
FLANGE_T = 0.9
RIBS = 38
RIB_H = 0.9
SPOKE_HOLES = 3
SPOKE_HOLE_R = 6.6        # radius the three hub holes sit on
SPOKE_HOLE_L, SPOKE_HOLE_W = 7.6, 4.0
SPOKE_HOLE_PHASE = 100.0
BOSS_R = 3.2
BOSS_GAP = 0.8            # hub boss to the pod wall
SHAFT_R = 1.5
SHAFT_FLAT = 1.0          # D flat above the shaft centre
PRESS = 0.02
RUN = 0.4

# ---- drive motors: N10, lying flat, one per wheel
MOTOR_HALF_L = 10.55
MOTOR_HALF_W = 6.0
MOTOR_HALF_H = 5.0
MOTOR_FACE_X = 36.95
MOTOR_X = MOTOR_FACE_X - MOTOR_HALF_L

# ---- chassis: two pods joined by the spine behind the notch
Z_BOT = -6.1
Z_TOP = 7.1
FLOOR_T = 0.95
Z_FLOOR = Z_BOT + FLOOR_T
WALL = 1.2
MOTOR_END = 0.15           # room at either end of a motor
MOTOR_REAR = 0.45          # behind the rear motors, where the pod wall is close
MOTOR_FRONT = 0.55         # and ahead of the front one, where the rim is thin
MOTOR_SIDE = 0.66         # room beside a gearbox: its square corner clears the 1 mm round
EASY_DEG = 30             # a wall may bend this much without counting as a notch
LID_BEVEL = 0.55           # lower edge of the lids, clears the round in its seat
LID_POCKET_RAMP = 1.5     # the thinned area slopes out over this length
SLIP = 0.15               # drawn gap round a part that sits in a pocket
POD_X1 = 38.1             # pod wall beside the wheels
BULGE_X = 40.9            # pod wall between the wheels
BULGE_Y0, BULGE_Y1 = 12.2, 19.0    # the bulge is full width inside Y0, gone outside Y1 (tyre at 12.9)
BULGE_RIM = 0.5            # flat strip round the lid before the top of the bulge slopes down at 45 degrees
POD_X0 = 14.3             # inner edge of the lid = outer face of the weapon arms
FRONT_Y, FRONT_Y_IN = 36.0, 34.0   # the pod fronts toe back towards the middle
FRONT_EDGE = 1.1
FRONT_RIM = 1.1           # flat rim between that edge and the lid
REAR_EDGE = ((38.1, -33.0), (15.0, -31.9), (12.2, -28.5))    # (x, y) down to the spine
SPINE_REAR_Y = -21.3
SPINE_REAR_X = 5.0        # half width of the straight part of the spine's rear edge
SPINE_FRONT_Y = -5.0      # back of the weapon notch
FILLET = 1.0
COVE = 1.05               # inside corners, a touch over the 1 mm a loaded print needs

# ---- weapon arms (right: motor mount, left: rod support), printed flat and screwed on from below
ARM_X0, ARM_X1 = 8.4, POD_X0
ARM_TOP = ((-6.75, 9.17), (11.6, 19.1), (27.0, 28.0), (43.6, 29.6), (45.0, 15.2), (33.7, 5.0))   # (y, z) side outline
FOOT_FLARE = ((5.2, -3.8), (8.4, 2.0))      # the strip widens into the spine: (x, y)
FOOT_X1 = 13.8            # outer edge of the strip the arm stands on
ARM_FOOT_Z = -4.0         # arms stand on this strip of the chassis floor
ARM_SCREW_X = (ARM_X0 + ARM_X1) / 2
ARM_SCREW_Y = (5.0, 16.0, 29.5)
FIT = 0.1                 # drawn gap between arm and chassis
LANE_X = 11.3             # wire lane sunk in the arm's outer face
LANE_Z = (1.7, 5.9)
LANE_Y1 = 26.6            # lane end at the front motor's leads
LANE_LOW_Z = -1.2         # deeper where a lead starts low:
LANE_LOW_Y = {"battery": (-1.6, 2.3), "motor": (21.5, LANE_Y1)}
LANE_R_Y0 = 11.5          # the right lane only links the phase leads and the front motor to the bay
ARM_EDGE = 1.0
NOSE_ROUND = 3.0

# ---- weapon
AXIS_Y, AXIS_Z = 31.6, 16.3
MOTOR_BC = 9.0
BELL_BC = 5.0
BELL_R = 7.1
BELL_GAP = 1.0
SEAT_T = 3.2              # arm left behind the motor
MOTOR_BASE_X = ARM_X1 - SEAT_T
MOTOR_BODY_L = 10.0
LEAD_DEG = 45.0           # the leads leave down and back, between two mount screws as on the real motor
LEAD_ROT = 90.0 + LEAD_DEG
LEAD_X = 11.0
LEAD_SPREAD = 2.4         # half width of the slot where the three leads leave the motor
DISC_X1 = MOTOR_BASE_X - MOTOR_BODY_L     # disc sits on the bell's top face
PLATE_T = 1.2
PLATES = 4
DISC_T = PLATE_T * PLATES
DISC_BORE_R = 0.8
# half of the disc outline in the disc's own (y, z) at rest, traced from the photo; the other half is this turned 180 deg
DISC_HALF = ((-20.9, 8.2), (-18.0, 12.2), (7.5, 20.2), (14.4, 16.2), (18.8, 9.5), (19.4, 1.5), (18.9, -4.6))
DISC_BAND = 5.4
DISC_WEB = 6.2
DISC_WEB_DEG = -8.0
DISC_HUB_R = 6.4
DISC_WINDOW_SKIP = (0, 5)  # outline corners the windows do not follow
DISC_ROUND = 1.2          # inside corners of the windows
DISC_NOSE = 2.5           # outside corners that are not teeth
DISC_TOOTH_ROUND = 0.4
BELL_SINK = 0.5           # bell screw heads sunk in the outer plate
ROD_R = 0.75
BEARING_OD, BEARING_W = 4.0, 2.0          # 681X in the left arm
BEARING_X = -9.2          # its inner face, sunk in the arm
BEARING_RELIEF_R, BEARING_RELIEF = 3.0, 0.5    # room round the turning collar; the bearing stands this proud in it
BEARING_LIP_R = 1.75       # hole behind the bearing
COLLAR_R = 1.0            # steel tube on the rod between the disc and the bearing
COLLAR_GAP = 0.1
HEAD_CLEAR = 1.0          # collar to the bell screw heads
ROD_X0 = BEARING_X - 0.85 * BEARING_W
ROD_X1 = MOTOR_BASE_X - 1.1

# ---- lids
LID_T = 1.95
LID_BOT = Z_TOP - LID_T
LID_GAP = 0.15
EAR_TOP_Y = -10.2         # the lid's inner edge meets the arm root here
LID_POCKET_X, LID_POCKET_Y = (12.5, 34.0), (-19.4, 20.2)
LID_POCKET = 0.95         # the lid is thinned from below over the bay
EAR_X = 9.9               # the lid's inner rear ear reaches over the spine for its screw
EAR_Y1 = -13.6
LID_SCREWS = ((12.6, -21.7), (36.1, -15.3), (36.1, 16.2))     # 0.9 mm inboard of the photo's outer pair for edge distance
BORE_MIN = 4.8
BORE_PAST = 0.9          # insert bores run on past the screw tip
EAR_TRIM = 1.4            # the seat of the ear runs out square to the rear edge
BLOCK_X, BLOCK_Y = 33.7, 12.9   # square lid screw blocks against the pod wall: inner face, and |y| where they begin

# ---- spine details
HOLE_PITCH, HOLE_Y, HOLE_R, HOLE_DEPTH = 6.6, -16.0, 2.5, 2.6

# ---- bays (right pod: receiver and switch; left pod: battery; spine: weapon ESC)
SPINE_WALL_Y = -6.0       # back of the wall behind the weapon notch
SPINE_ROOF = 2.6
BAY_GAP = 0.15            # pack and receiver to the strip's edge line, so the lid covers them fully
BAT_SIZE = (36.0, 17.0, 11.0)
BAT_AT = (-(ARM_X1 + BAY_GAP + BAT_SIZE[1] / 2), 0.47)
RX_SIZE = (32.0, 19.0, 2.5)
RX_AT = (ARM_X1 + BAY_GAP + RX_SIZE[1] / 2, 3.46)
RX_LIFT = 0.12             # double-sided tape under the receiver
WESC_SIZE = (22.0, 11.0, 4.0)
WESC_AT = (ARM_X1 + 0.3 + WESC_SIZE[1] / 2, 4.5)      # lies along y on top of the receiver
SWITCH_AT = (22.2, -15.3)
SWITCH_EAR_T = 0.5
SWITCH_SEAT_Z = LID_BOT - 0.05 - SWITCH_EAR_T       # the ears lie on two posts and the screwed lid holds them down
SWITCH_HOLE = 7.5
SWITCH_BODY = (10.6, 5.8)
SWITCH_SLIP = 0.15
SWITCH_RAMP = 0.7         # the ear slots slope out to the lid's seat over this length
SWITCH_EARS = (20.0, 5.8)
SWITCH_WINDOW = (18.6, 28.8, -17.7, -12.9)     # the hole in the right lid
POST_X = 2.5              # switch posts: half width round the insert
POWER_LOW = 0.1           # pack above the floor
POST_FRONT = -BLOCK_Y       # flat on the posts where the receiver passes
RIB_T = 0.9
BAT_STOP, BAT_STOP_L = 8.0, 6.0      # two stops beside the battery: distance from its middle, length
HEEL_Y, HEEL_Z = (28.3, 31.8), 2.2      # rib under each lid that stops the front motor from sliding back, beside its leads
EAR_ROUND = 2.0
HUB_POCKET = (4.6, 8.4, 2.6)     # hollow in the back of the hub: radii and depth
LEAD_TUNNEL = ((11.3, -23.6), -2.0)      # way for the rear motor's lead under the inner lid screw: (x, y) of its corner, roof z
LEAD_RISE = (13.0, -25.75, 1.6)         # and up behind the motor: inner x, rear y, top z
RIB_H_LOW = 5.0
LEAD_R = 1.7              # hole for the three phase leads
FAR = 80.0


def rad(d):
    return math.radians(d)
FRONT_WALL_Y = WHEEL_YF + MOTOR_HALF_W + MOTOR_FRONT      # back of the pods' front walls
