"""Ripper Remix dimensions. MASTERS come from the photos, the catalogue or the rules; RELATIONS follow from them.

Frame: +X robot right, +Y forward, +Z up, floor at Z = 0. Millimetres, degrees. The right half is built and mirrored.
Photo corners come from the camera solve over the three AWS photos (fit/solved.json), in units of scoop half width = 50.
The photos carry no scale; SCALE is the smallest that lets stock gearmotors sit inside the pods.
"""
from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, MotorSeat, Pack, Servo

SCALE = 1.08


def u(*v):
    """Photo units to millimetres."""
    out = tuple(SCALE * q for q in v)
    return out if len(out) > 1 else out[0]


# ===================================================================================== PHOTO MASTERS (solved corners)
# scoop: T top edge, U outer upper, V outer floor, C lip crease, B front floor edge
SC_T, SC_U, SC_V = u(31.7, -34.0, 23.9), u(50.0, -34.0, 9.3), u(50.0, -11.2, 0.0)
SC_C, SC_B = u(42.1, -13.4, 5.6), u(43.6, 0.0, 1.1)          # front edge left blunt enough to print
# pods: 6 ramp / vent / front corner, 8 crease of the side, E front corner behind the scoop, G and 12 on the floor
PD_6, PD_8, PD_E = u(40.4, -62.7, 27.7), u(44.4, -70.1, 15.8), u(30.6, -39.9, 16.8)
PD_G, PD_12 = u(39.5, -47.5, 0.0), u(48.9, -69.5, 0.0)
PD_TOP, PD_TOP_X, PD_TOP_Y = u(33.3, 33.0, -74.3)       # flat top: height, outer edge, front crease
PD_SIDE = u(44.3)                                       # upright upper side
PD_REAR = u(-96.4)
PD_TAIL = u(6.1), u(-82.8)                              # rear underside sweeps up: height at the rear face, start on the floor
FL_TOP, FL_CREASE, FL_SLOPE = *u(37.5, -69.6), 0.5      # flipper: flat top, crease, slope of the lower panel
FL_HALF = u(18.7)
RAIL_OUT = u(25.1)
PIN_Y, PIN_Z, PIN_END = u(-105.7, 34.6, 27.3)
GRIP_W = u(12.8)                                        # slot in front of the hinge bar
VENT_Y, VENT_PITCH, VENT_N, VENT_L, VENT_W = u(-76.5), u(4.6), 3, u(8.0), u(1.5)

# ============================================================================================================ PARTS
# catalogue ids: swap one here and the pockets, the floor plate and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
SERVO = "servo_cs07"
BATTERY = "lipo_2s_180"
ESC_BOARD = "bbb_malenki_nano"
POWER_SWITCH = "switch_slide_12x4"
MOT = Gearmotor.of(MOTOR)
ARM = Servo.of(SERVO, (180, -90, 0))                    # upright, its ears above each other, output to the right
BATT, ESC, SWITCH = Pack.of(BATTERY, 180), Pack.of(ESC_BOARD), Pack.of(POWER_SWITCH)
SERVO_H, SERVO_W, SERVO_L = ARM.body.size
SERVO_OUT = SERVO_L / 2 - SERVO_W / 2
EAR_X0, EAR_X1 = ARM.ears[0].lo[0], ARM.ears[0].hi[0]
EAR_L = ARM.ears[1].hi[2] - ARM.ears[0].lo[2]
EAR_PITCH = 13.75                                       # CAT: servo's middle to its ear screws
SW_LIFT = 0.4                                           # lifted so the slider ends flush with the belly

M2, CLEAR_D, TAP_D = 2.0, 2.4, 1.7
CSK_D, CSK_H = fc.head(M2, "csk")
BTN_D, BTN_H = fc.head(M2, "button")
CSK_SEAT_D = 4.4                                        # STD: ISO 10642 theoretical M2 head
INSERT_D, INSERT_L = 3.2, 3.0                           # CAT heatset_m2
BORE_D, BOSS_R = INSERT_D - 0.2, INSERT_D

# =========================================================================================================== DESIGN
SKIN = 1.4              # printed outer walls
GAP = 0.3               # printed slip gap
RUN = 1.0               # running clearance
SCOOP_BACK = 0.2        # the scoop's rear wall leans on the front of the shell, the floor's neck alone would bend
BELLY_Z = 1.6           # ground clearance
FLOOR_T = 1.8
LIP_GROUND = 0.3        # scoop edge just off the floor
FL_T = 2.6              # flipper plate
FL_GAP = 1.2            # PHOTO: dark gap beside the flipper
FLIP_MAX = 65.0
WHEEL_D, WHEEL_W = 23.0, 7.5
FIL = 1.1
FUSE = 0.5
TALL = 60.0

# ======================================================================================================== RELATIONS
FLOOR_Z = BELLY_Z + FLOOR_T
BAY = FL_HALF + FL_GAP                                  # inside of the rails
CORE_REAR = PIN_Y - 3.4                                 # centre of the body reaches back under the hinge bar
CORE_FRONT = SC_T[1] - SCOOP_BACK
AXLE_Z = WHEEL_D / 2
WHEEL_Y = u(-81.8)
WHEEL_X1 = PD_SIDE - SKIN - RUN
WHEEL_X0 = WHEEL_X1 - WHEEL_W
CRADLE_T = 1.6
SAG = 0.05              # extra play in front of the gearbox: the end wall prints a little thick
PIN_RUN = 0.1           # radius of a bore larger than its pin; also play at the ends of a motor
MOTOR_X = MotorSeat.x_at_wall(MOT, WHEEL_X0 - RUN, CRADLE_T, PIN_RUN + SAG)
MOTOR_WALL = MOTOR_X + MOT.face + PIN_RUN + CRADLE_T        # outside of the wall in front of the gearbox

# --- flipper drive: servo upright under the hinge; horn, link and flipper form a parallelogram
SERVO_X = -7.5
SERVO_Y = PIN_Y + 10.8                                  # upper ear passes in front of the hinge bar
SERVO_Z = FLOOR_Z + EAR_L / 2 + FIL + GAP                # body centre: lower ear over the rounded foot of its frame
OUT_Z = SERVO_Z + SERVO_OUT
CRANK = (12.0, -3.0)                                    # (y, z) from the servo output to the crank pin = hinge to lug pin
HORN_T, LINK_T, LUG_T = 3.0, 3.0, 2.6
HORN_X = SERVO_X + SERVO_H / 2 + 0.3
LINK_X = HORN_X + HORN_T + 0.4
CRANK_D, LUG_D = 2.0, 2.0
EYE_R = 2.9
HINGE_D, HINGE_R = 3.0, 3.3

BAT_Y = CORE_FRONT - SKIN - GAP - BATT.size[1] / 2             # front wall of the shell is its front stop
FENCE_T, FENCE_GAP = 1.2, 0.25
ESC_Y = BAT_Y - BATT.size[1] / 2 - FENCE_T - 2 * FENCE_GAP - ESC.size[1] / 2      # one wall between pack and board
SW_X, SW_Y = 31.5, -59.5
STRAP_Z = FLOOR_Z + BATT.size[2] + 0.2                         # cross bar over the battery
STRAP_T, STRAP_W = 2.4, 7.0

# --- screws, right half (x, y); all come up from below through the floor plate
FRONT_BOSS = (RAIL_OUT - 1.0, CORE_FRONT - SKIN - BOSS_R + 0.6)
MID_BOSS = (28.0, WHEEL_Y + WHEEL_D / 2 + RUN + 2 * BOSS_R)
REAR_BOSS = (RAIL_OUT - SKIN - BOSS_R + 0.8, CORE_REAR + SKIN + BOSS_R + 0.6)
NOSE_Y = SC_C[1] - 1.0                                  # scoop is solid ahead of this
SCOOP_BOSS_Y = -23.5
SCOOP_BOSS_X = 27.0
TONGUE_X, TONGUE_Y = SCOOP_BOSS_X + BOSS_R + 2.0, NOSE_Y - GAP       # neck through the scoop's rear wall
PAD_X = 46.5                                            # wide end that backs the nose to near its corners
PAD_Y = SC_T[1] + SKIN + GAP + FIL
SCOOP_SKIN = 1.6
PAD_BEVEL = 0.9                 # clears the rounded corner between web and nose
EDGE_BLUNT = 0.9                # top edge flattened by this, same reason as END_BLUNT
END_BLUNT = 1.1                 # angled ends stop this far inside their floor line, so they carry no knife edge

# ---------------------------------------------------------------------------------------------- printed details
SILL_RUN = 4.2                  # front sill slopes up to the floor plate instead of a sharp step
CROSS = 1.0                     # cutters run this far past a face
KNUCKLE = 0.1                   # knuckles stand proud of the flipper's hinge bar
ROOF_DROP = 3.0                 # room under the rails ends below the pod roof
REAR_BLOCK_H = 7.0
HOLD_L, HOLD_CLEAR = 14.0, 0.1  # posts of the shell on the gearboxes, wider than their cradles: hides the gap round the motor from the vents
BORE_ROOM = 1.5                 # bore beyond the insert
VENT_THROUGH = 2 * SKIN
FRAME_T, FRAME_LEGS = 7.0, (2.6, 3.2)        # servo frame: thickness, rear and front leg
FRAME_GAP = 0.35                # lets the window corners be round (FIL) round the servo's sharp ones
TAP_DEEP = 14.0                 # right through the frame
POCKET_GAP = 0.25               # gearbox to cradle wall
CRADLE_RISE, TAIL_DROP = 1.5, 1.5        # walls above, tail stop below the shaft
CRADLE_BLOCK = 9.0              # CAT: length of the gearbox
SADDLE = (7.0, 9.0)             # the motor lies on this much of its tail and of its gearbox
NECK_GAP = 0.35                 # round the boss on the gearbox face
BAT_FENCE, ESC_FENCE, SW_FENCE = 4.0, 2.0, 3.0      # heights
ESC_LAP = 3.25                  # its fence stands round the corners only and leaves the sides to the wires
SW_SLOT, SW_RELIEF = (8.0, 2.8), (2.4, 0.4)
POCKET_KEEP, ESC_KEEP = 0.6, 3.2        # no fillet this close to a bought part
CSK_OVER = 0.4
LUG_GAP = 0.4                   # link between the ears
FLIP_SHORT = 1.6                # front edge swings forward past the scoop's top edge
CREASE_SHIFT = 0.6              # inner crease of the flipper plate sits further forward
PIN_PRESS = 0.05                # radius smaller than the pin
GRIP_SLOT, GRIP_DEPTH, GRIP_BACK = 2.2, 1.2, 1.6
TEXT_Y, TEXT_DEPTH = u(-55.0), 0.8                      # PHOTO: base line of the big word
# word, start x, base line, height (PHOTO units), stroke, gap between letters (of 5 units height)
WORDS = (("RIPPER", u(-15.6), 0.0, u(5.2), 0.9, 1.7), ("REMIX", u(0.0), u(-5.0), u(3.4), 0.55, 2.2))
GLYPH_H = 5
HORN_HUB, HORN_TIP, LINK_R, LINK_LIP, LINK_NECK, LINK_END = 3.6, 2.6, 2.6, 1.5, 0.1, 0.3
SPOKE_HOLES, SPOKE_PCR, SPOKE_R, SHAFT_FLAT = 6, 7.0, 2.2, MOT.shaft_r - MOT.flat


def flip_z(y, down=0.0):
    """Height of the flipper's top surface at y, `down` below it (vertical)."""
    return FL_TOP - max(0.0, y - FL_CREASE) * FL_SLOPE - down
