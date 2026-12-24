"""Limpet XXT masters and relations.

Frame: X forward (flipper end), Y left, Z up, arena floor at Z = 0, origin on the robot's centre line, mid wheelbase.

Only the MASTERS block holds typed numbers. Every one of them is tagged:
  RULE   - from the AWS antweight rules (known)
  CAT    - read from the repo catalogue (robot/catalog.py), never retyped
  STD    - fastener / material standard via robot/cad/fastener_catalog.py or robot/cad/bay.py
  PHOTO  - proportion SEEN-IN-PHOTO, converted to mm by a GUESS scale (see REFERENCE.md)
  GUESS  - not visible in any source; an engineering guess
Everything below the MASTERS block is a relation.
"""
import math

from robot import catalog, shapes
from robot.cad import bay as bay_lib
from robot.cad import fastener_catalog as fc
from robot.cad.chassis import Gearmotor, Pack

# =================================================================================================== MASTERS
RULE_ERA = "aws_2025"         # RULE: "aws_2025" = 150 mm floor square, no overhang at any height, no height limit
                              #       (repo draft PR #77); "aws_v4_3" = old 4 in (101.6 mm) start cube, any orientation
FOOTPRINT_SQUARE = 150.0      # RULE aws_2025
START_CUBE = 101.6            # RULE aws_v4_3 (the era most Limpet XXT versions were built in; this copy fits both)
MASS_LIMIT_G = 150.0          # RULE antweight, both eras

OVERALL_L = 99.0              # PHOTO/GUESS: flipper tip (rest) to rear of side plate; rest pose under START_CUBE too
OVERALL_W = 96.0              # PHOTO/GUESS: outside face to outside face of the two side plates
FLIPPER_SHARE = 0.305         # PHOTO: flipper plan run / OVERALL_L (aws71, aws74, aws76 three-quarter views)

DRIVE_MOTOR_ID = "n10_300rpm_6v"     # GUESS (CAT entry): four small micro-metal gearmotors, one per wheel
SERVO_ID = "servo_cs07"              # GUESS (CAT entry): SG90-class flipper servo
BATTERY_ID = "lipo_2s_180"           # GUESS (CAT entry): 2S pack, sits in the centre channel (V3.1 photo)
ESC_ID = "malenki_nano"              # GUESS (CAT entry): Rx + dual brushed ESC, the usual UK ant board
SWITCH_ID = "switch_bbb_ant_rvrn2"   # GUESS (CAT entry): screw-on ant switch, removable link per rules

WHEEL_D = 24.0                # PHOTO/GUESS: tyre OD; tyre stands proud of tub top and bottom (invertible)
WHEEL_W = 8.0                 # PHOTO/GUESS: tyre width
WHEEL_PROUD = 1.5             # GUESS: tyre proud of tub top / bottom face (the robot runs either way up)

SHEET_T = 2.0                 # PHOTO/GUESS: clear polycarbonate side plates and flipper (decal on the back face)
LID_T = 1.5                   # PHOTO/GUESS: clear polycarbonate lid plates
WALL = bay_lib.DEFAULT_WALL   # STD: printed tub wall (4 perimeters)
CLEAR = bay_lib.PRINTED_FIT_CLEARANCE   # STD: printed fit clearance per side
RUN_CLEAR = bay_lib.RUNNING_CLEARANCE   # STD: wheel to anything that does not turn with it

PLATE_CHAMFER_FRAC = 0.5      # PHOTO: side-plate corner chamfer as a share of the wheel radius (hexagonal outline)
FLIP_CHAMFER_FRAC = 0.12      # PHOTO: flipper front-corner chamfer as a share of the flipper width
FLIP_SIDE_GAP = 1.0           # GUESS: flipper edge to side plate (it swings between the plates)
FLIP_OPEN_DEG = 42.0          # GUESS: usable flipper travel; the tail would graze the servo tray beyond ~45 deg
FLIP_TIP_LIFT = 2.6           # GUESS: flipper tip height above the floor at rest (stays above the wheel contacts)

SCREW_D = 2.0                 # STD: M2 throughout (photos show small button / torx heads)

# ================================================================================================= RELATIONS
def catalog_low(part_id):
    """Underside of a catalogue part below its own origin."""
    return shapes.to_solid(catalog.find(part_id).shape).bounding_box().min.Z


# --- catalogue sizes (never retyped), each as the part lies in the robot
MOTOR = Gearmotor.of(DRIVE_MOTOR_ID, upright=True)          # on its narrow side, shaft across the robot
BATTERY, ESC, SWITCH = (Pack.of(i, 90) for i in (BATTERY_ID, ESC_ID, SWITCH_ID))    # long side along the robot
BAT_W, BAT_L, BAT_H = BATTERY.size
ESC_W, ESC_L, ESC_H = ESC.size
SW_W, SW_L, SW_H = SWITCH.size
SERVO_L, SERVO_W, SERVO_H = Pack.of(SERVO_ID).size          # with its mount tabs; it lies on its side, SERVO_H across the robot
SERVO_FACE_Y = SERVO_H / 2                                  # output side of the lying servo
MOTOR_FIT = 0.05              # GUESS: play of the motor in its hole through the side wall, per side

SCREW_CLEAR_D = fc.clearance(SCREW_D)
INSERT_OD = fc.insert(SCREW_D)[0]

# --- heights: the tub sits inside the tyre envelope, proud of neither face -> runs inverted
AXLE_Z = WHEEL_D / 2
TUB_Z0 = WHEEL_PROUD
TUB_H = WHEEL_D - 2 * WHEEL_PROUD - LID_T                  # lid top flush with TUB_Z0 + (WHEEL_D - 2 * WHEEL_PROUD)
FLOOR_Z = TUB_Z0 + WALL
TUB_Z1 = TUB_Z0 + TUB_H
LID_Z1 = TUB_Z1 + LID_T

# --- widths: side plate | wheel well | tub | wheel well | side plate
SIDE_Y = OVERALL_W / 2 - SHEET_T / 2                       # side plate mid-plane
WHEEL_Y = OVERALL_W / 2 - SHEET_T - RUN_CLEAR - WHEEL_W / 2
TUB_W = 2 * (WHEEL_Y - WHEEL_W / 2 - RUN_CLEAR)
SPACER_L = SIDE_Y - SHEET_T / 2 - TUB_W / 2                # standoff boss from tub wall to side plate

# --- lengths: flipper run is a photo share of the overall length; the rest is body
FLIP_RUN = OVERALL_L * FLIPPER_SHARE
BODY_L = OVERALL_L - FLIP_RUN                              # side plate length
BODY_X0 = -OVERALL_L / 2                                   # rear face
BODY_X1 = BODY_X0 + BODY_L                                 # front face: the tub's front wall carries the hinge, flush with the plates
TUB_XC = (BODY_X0 + BODY_X1) / 2
AXLE_DX = BODY_L / 2 - WHEEL_D / 2 - RUN_CLEAR - WALL     # wheel just inside the end bulkhead
AXLES_X = (TUB_XC + AXLE_DX, TUB_XC - AXLE_DX)            # front, rear

# --- side plate hexagon: chamfers relate to the wheel radius
PLATE_H = WHEEL_D - 2 * WHEEL_PROUD                        # plate edges sit inside the tyre: tyres touch first
PLATE_CHAMFER = WHEEL_D / 2 * PLATE_CHAMFER_FRAC
PLATE_Z0 = TUB_Z0

# --- flipper hinge: outboard of the front wall face so the M2 pin clears the wall top with no groove
HINGE_PIN_D = SCREW_D                                      # M2 screw as hinge pin
HINGE_BOSS_D = HINGE_PIN_D + 2 * WALL
HINGE_X = BODY_X1 + HINGE_PIN_D / 2 + 1.5                    # outboard of the wall face so the pin clears it and the block seat clears the servo tray
HINGE_Z = LID_Z1 - SHEET_T / 2
LID_X1 = HINGE_X - HINGE_BOSS_D / 2 - 0.3                  # lids stop clear of the hinge knuckles
FLIP_DROP = HINGE_Z - FLIP_TIP_LIFT
FLIP_LEN = math.hypot(FLIP_RUN, FLIP_DROP)
FLIP_REST_DEG = math.degrees(math.atan2(FLIP_DROP, FLIP_RUN))   # below horizontal, derived (photo shows ~35-45)
REST_L = (HINGE_X + FLIP_RUN) - BODY_X0                           # start-pose length, flipper tip (rest) to rear face
FLIP_W = 2 * (SIDE_Y - SHEET_T / 2 - FLIP_SIDE_GAP)
FLIP_CHAMFER = FLIP_W * FLIP_CHAMFER_FRAC
HINGE_KNUCKLES = 3                                          # PHOTO: tub/flipper/tub hinge read as alternate knuckles
BLOCK_KNUCKLE_W = 22.0                                      # GUESS: centre knuckle; leaves a 4 mm gap to the tub knuckles
TUB_KNUCKLE_W = FLIP_W / HINGE_KNUCKLES                     # outer knuckles, one per flipper edge
TUB_KNUCKLE_Y = BLOCK_KNUCKLE_W / 2 + 4.0 + TUB_KNUCKLE_W / 2   # centre of each outer knuckle (inner face 4 mm from the block)

# --- inside the tub: four motor pockets at the axles, centre channel = servo (front) + battery (rear)
MOTOR_ROOT_Y = TUB_W / 2                                  # gearbox face flush with the outer wall face (pocket runs through)
MOTOR_INNER_Y = MOTOR_ROOT_Y - MOTOR.length                      # inboard end of the motor body
CHANNEL_HALF_W = MOTOR_INNER_Y - WALL                       # centre channel between the two motors of an axle
SERVO_X = BODY_X1 - WALL - CLEAR - SERVO_L / 2             # servo on its side against the front wall, output axis along Y
BAT_X = BODY_X0 + WALL + CLEAR + BAT_L / 2                  # battery against the rear wall (long black block, V3.1)
ESC_X = -16.0                                               # ESC in the left side zone, between the motor pockets
SW_X = -16.0                                                # switch in the right side zone (clear of the motor pockets)
SIDE_ZONE_Y = (CHANNEL_HALF_W + TUB_W / 2 - WALL / 2) / 2

# --- servo tray: a ring of wall round the servo, open at the top, with a window for the horn in its left wall
SERVO_CAV_FIT = 0.2                                         # servo cavity clearance per side (catalog tabs stand proud)
SERVO_LIFT = 0.05                                           # play under the servo
TRAY_LIP = 1.0                                              # tray wall above the servo (tail clears it over the whole flip range)
TRAY_TOP_Z = FLOOR_Z + SERVO_LIFT + SERVO_W + TRAY_LIP
TRAY_WALL = CHANNEL_HALF_W - CLEAR - SERVO_FACE_Y - SERVO_CAV_FIT   # what the channel between the motors leaves
HORN_SLOT_X0, HORN_SLOT_X1 = 2.0, 16.0                     # horn swing window in the tray's left wall
HORN_SLOT_Z0 = 5.0                                          # clears the horn hub bottom
LEAD_SLOT_HALF_Y = 4.0                                      # servo lead slot in the tray's rear wall
LEAD_SLOT_Z0, LEAD_SLOT_Z1 = 7.5, 11.0

# --- inside corners of the tub
ROOM_R = 1.2                                                # upright ones
FIL = 1.0                                                   # all others that carry load

# --- switch: stands on two walls, its knob through the lid
SW_PROUD = 0.5                                              # knob above the lid
SW_Z0 = LID_Z1 + SW_PROUD - SW_H                            # top of the walls
SW_WALL = 1.5 * WALL                                        # each of them
SW_Z = SW_Z0 - catalog_low(SWITCH_ID)                       # its own origin

# --- wheel bore
BORE_FLAT_Z = 1.0                                           # CAT: N10 D-flat chord height (shaft box z <= +1.0)
BORE_FLAT_W = 3.6                                           # wheel D-bore flat width
BORE_R = MOTOR.shaft_r + CLEAR / 3                 # wheel bore radius (slides on the shaft)

# --- hinge gusset: carries each outer knuckle, which hardly meets the wall, down onto it at 45 degrees
GUSSET_Z = HINGE_Z - HINGE_BOSS_D / 2

# --- hinge relief: the front wall's top corner is notched away over the whole hinge-block swing envelope
# (the tail's lower edge sweeps down to z ~19 mm over the wall band at full lift; the notch bottom clears the
# servo tray top by a full printable wall)
RELIEF_X0 = BODY_X1 - WALL - 0.7                            # notch starts inboard of the wall inner face
RELIEF_HALF_Y = (BLOCK_KNUCKLE_W - 2 * CLEAR) / 2 + 2.3      # clears the block knuckle (±10.7) with margin
RELIEF_Z0 = TRAY_TOP_Z + 0.95                                # notch bottom: >= 0.9 mm of wall above the tray top

# --- flipper drive: the hinge block's tail lever runs back along the centre channel; the servo horn's drive pin
# bears on the tail's end face. The pin sits radially beyond the tail end, in the tail's angular shadow, so the
# swept tail band never reaches it.
SERVO_OUT_DX = (SERVO_L - SERVO_W) / 2                    # GUESS relation: output one half-width in from the front end
SERVO_OUT_X = SERVO_X + SERVO_OUT_DX
SERVO_OUT_Z = FLOOR_Z + SERVO_W / 2 + SERVO_LIFT   # lying on its side: catalogue y (width) is now Z
HORN_HALF_Y = 0.7                                           # horn plate half-thickness in Y
HORN_Y = SERVO_FACE_Y + 0.2 + HORN_HALF_Y                   # horn mid-plane, outboard of the servo face, in the channel
TAIL_L = 14.0                                               # tail length; at full lift its bottom edge clears the servo top
TAIL_W = HINGE_BOSS_D                                       # tail as wide as the hinge boss
TAIL_H = HINGE_BOSS_D
PIN_LEVER = TAIL_L + HINGE_PIN_D / 2 + 0.3                  # pin axis radius from the hinge (beyond the tail end face)
HORN_ARM_W = 4.0                                            # horn arm width (z in the horn frame)
HORN_TAB = (6.0, 4.5)                                       # tab plate (x, z) centred on the pin
HORN_PIN_BORE_R = 1.05                                      # drive pin through-bore in the tab
HORN_MAX_DEG = 20.0                                         # servo travel; negative = lift (pin swings AWAY from the tail)
HORN_MIN_DEG = -HORN_MAX_DEG


def _rot_y(deg, x, z):
    """Rotate the XZ point (x, z) about +Y by deg (build123d Rot(0, deg, 0) convention)."""
    a = math.radians(deg)
    return (x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a))


def hinge_point(x, z, flip_deg=0.0):
    """World XZ of a hinge-frame point (x, 0, z) at flipper angle `flip_deg` (0 = rest)."""
    rx, rz = _rot_y(FLIP_REST_DEG - flip_deg, x, z)
    return (HINGE_X + rx, HINGE_Z + rz)


# drive pin world position at rest: on the tail centre line, PIN_LEVER from the hinge
PIN_X, PIN_Z = hinge_point(-PIN_LEVER, 0.0)
# horn reach / rest angle from the servo output to the pin (XZ plane)
HORN_R = math.hypot(PIN_X - SERVO_OUT_X, PIN_Z - SERVO_OUT_Z)
HORN_THETA0 = math.degrees(math.atan2(-(PIN_Z - SERVO_OUT_Z), PIN_X - SERVO_OUT_X))

# --- side-plate fixing: two standoff columns in the clear span between the tyres, two screws per column
WHEEL_GAP_X = (AXLES_X[0] - AXLES_X[1]) - WHEEL_D - 2 * RUN_CLEAR   # clear span between front and rear tyres
STANDOFF_D = min(WHEEL_GAP_X / 2 - RUN_CLEAR, INSERT_OD + 2 * WALL)
STANDOFF_XS = (TUB_XC - WHEEL_GAP_X / 4, TUB_XC + WHEEL_GAP_X / 4)  # two columns inside the clear span
PLATE_SCREWS_Z = (AXLE_Z - PLATE_H / 4, AXLE_Z + PLATE_H / 4)

# --- lid fixing: screw blocks under the tub's rim with M2 heat-sets, grown into the walls beside them
LID_PAD_R = INSERT_OD / 2 + WALL + CLEAR                    # half width round the screw
LID_SCREW_INSET = 4.0                                       # screw to the outside of the tub, at the sides and at the rear
LID_SCREW_FRONT = 5.4                                       # and at the front, where the lid ends short of the knuckles
LID_PAD_Y = TUB_W / 2 - LID_SCREW_INSET                     # clear of the ESC / switch
LID_PAD_H = 8.0                                             # its lower edge stays >= 3 mm below the M2x6 bolt tip
LID_BORE = LID_PAD_H - 2.2                                  # blind, leaves this floor
LID_SCREWS_X = (BODY_X0 + LID_SCREW_INSET, BODY_X1 - LID_SCREW_FRONT)             # behind the rear motors, and ahead of the front ones
LID_SLOT_R = 0.5                                            # inside corners of the lid's cut-outs (>= laser kerf)
LID_DECK_SLOT_Y0 = 11.3                                     # left deck edge on the horn side (horn sweep face y 11.55, 0.25 gap)
LID_DECK_X1 = 7.0                                           # deck ends clear of the tail-lever sweep (x 7.57 at the lid plane)
LID_DECK_NOTCH_X0 = 1.8                                     # horn corridor start: horn crosses the lid plane from x 2.31 at max lift

# --- hinge block seat: thick enough for M2x8 self-tap engagement >= 2.5 d in printed plastic
SEAT_H = 10.0
SEAT_X0 = 5.5                                                # seat's low corner clears the tub front wall at rest; the web fuses it to the knuckle
SEAT_L = 10.0                                               # seat length along the hinge frame
SEAT_TOP_FILLET_R = 1.0                                     # seat top rim / insert-bore mouth fillet (bolt load zone needs r >= 1)
SEAT_HOLE_D = INSERT_OD - CLEAR                             # insert bore through the seat (heat-set pressed in)
SEAT_W = BLOCK_KNUCKLE_W - 2 * CLEAR + 2.0                  # seat width along Y (a little wider than the knuckle)
HINGE_BOLT_Y = 7.0                                          # flipper-seat screw axis |Y| in the hinge frame
BOLT_HB_X = SEAT_X0 + SEAT_L / 2                             # flipper-seat screw axis X in the hinge frame (seat centre)
SEAT_WEB_X0 = 0.5                                           # web fusing knuckle to seat: x range, at the seat's top rim
SEAT_WEB_X1 = SEAT_X0 + 0.5                                 # web reaches this far outboard (overlaps the seat face)
SEAT_WEB_H = 1.6                                            # web height (z from -SHEET_T-SEAT_WEB_H to -SHEET_T)
SEAT_WEB_FILLET_R = 1.0                                     # web seam fillet radius (hinge load zone needs r >= 1)
SEAM_DZ = 0.9                                               # seam-edge filter: z window below the seat top rim
SEAM_DZ_TOP = 0.1                                           # seam-edge filter: z window above the seat top rim
KNUCKLE_RIM_FILLET_R = 0.6                                  # knuckle OUTER rim fillet (never the bore rim)
RIM_TOL = 0.05                                              # edge-plane match tolerance for rim filters
BORE_GUARD = 0.2                                            # rim filter keeps only edges this far outside the bore radius
KNUCKLE_BORE_R = HINGE_PIN_D / 2 + 0.3                       # block knuckle bore (running fit on the pin)
PIN_TUB_BORE_R = HINGE_PIN_D / 2 - 0.15                      # tub knuckle bore (press fit on the pin)
PLATE_HOLE_D = SCREW_CLEAR_D + 0.4                           # side-plate clearance holes
PIN_Y0 = -TAIL_W / 2 - 0.9 - HORN_Y                          # drive pin inner end, horn frame
PIN_Y1 = HORN_HALF_Y                                         # drive pin outer end, horn frame

# --- start pose: flipper at rest. A raised flipper is post-start motion, modelled as the flipper joint angle; it only
# grows the height, which neither era's plan-view check counts against (v4.3 allowed expansion after the start).
START_FLIP_DEG = 0.0                                        # 0 = rest (wedge on the floor); FLIP_OPEN_DEG = fully up


def check():
    """Rule / packaging relations to assert before trusting a build."""
    problems = []
    if RULE_ERA == "aws_2025" and max(OVERALL_L, OVERALL_W) > FOOTPRINT_SQUARE:
        problems.append("plan view leaves the 150 mm floor square (no overhang allowed at any height)")
    if RULE_ERA == "aws_v4_3" and REST_L > START_CUBE + 0.01:
        problems.append("start pose leaves the 101.6 mm cube")
    if 2 * CHANNEL_HALF_W < max(SERVO_H, BAT_W) + 2 * CLEAR:
        problems.append("centre channel narrower than servo/battery")
    if MOTOR.tip - MOTOR.face < RUN_CLEAR + WHEEL_W:
        problems.append("motor shaft too short to reach across the gap and through the wheel")
    if BAT_X + BAT_L / 2 + CLEAR > SERVO_X - SERVO_L / 2 - CLEAR:
        problems.append("battery and servo overlap in the centre channel")
    if WHEEL_GAP_X < INSERT_OD + 2 * WALL:
        problems.append("standoff column wider than the gap between the tyres")
    if SPACER_L <= 0:
        problems.append("no room for side-plate standoffs")
    if LID_X1 >= HINGE_X - HINGE_BOSS_D / 2:
        problems.append("lids reach the hinge knuckles")
    servo_top = SERVO_OUT_Z + SERVO_W / 2
    for f in (0.0, FLIP_OPEN_DEG):
        _, tip_z = hinge_point(-TAIL_L, -TAIL_H / 2, f)
        if tip_z < servo_top + RUN_CLEAR:
            problems.append(f"tail bottom edge dips to {tip_z:.2f} mm at flip {f:.0f} deg, grazing the servo top {servo_top:.2f}")
    if PIN_LEVER < TAIL_L + HINGE_PIN_D / 2 + 0.2:
        problems.append("drive pin not beyond the tail end face")
    for d in (0.0, HORN_MIN_DEG):
        px, pz = _rot_y(HORN_THETA0 + d, HORN_R, 0.0)
        wx, wz = SERVO_OUT_X + px, SERVO_OUT_Z + pz
        if math.hypot(wx - HINGE_X, wz - HINGE_Z) < TAIL_L + HINGE_PIN_D / 2 + 0.2:
            problems.append(f"drive pin sweeps into the tail band at horn angle {d:.0f} deg")
    return problems
