"""Rammstein: named dimensions in mm. x robot's right, y forward (steel-grey ramp end), z up, z = 0 on the wheel axles.

Scale comes from the switch: its two M2 ears are 15 mm apart and show in AWS 71; all other lengths are photo ratios
(camera fit over AWS 71, right way up, and AWS 72, upside down). See README.md.
"""
import math

from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# ================================================================================================= BOUGHT PARTS
# by catalogue id; swap one here and the core, the plates and the spec follow (robot/cad/chassis)
MOTOR = "n10_2200rpm_6v"
BATTERY = "lipo_2s_180"
ESC = "malenki_nano"
SWITCH = "switch_bbb_ant_rvrn2"
MOT = Gearmotor.of(MOTOR, roll=90)
BATTERY_PACK, ESC_PACK = Pack.of(BATTERY), Pack.of(ESC, 180)

# ================================================================================================= MASTERS (photo fit)
HALF_W = 47.5                 # outside of the printed sides
FRONT_AXLE = 23.0
REAR_AXLE = -24.5
WHEEL_R = 13.5
WHEEL_W = 9.0
WHEEL_LANE = 15.5             # outside of the robot to the core's side wall
BAND = 10.0                   # half length of the plates' full-width band
POD_Z = 11.5                  # half height of bumper and pods
PLATE_T = 1.0
RAMP_BACK = 12.6              # ramp's upper edge: ahead of the front axle
RAMP_TOP_Z = 12.0             # and above the axles
RAMP_REACH = 28.2             # ramp's upper edge to its tip, along y
TAIL = 21.2                   # rear axle to the bumper's rear edge at its bottom face
NOTCH_DEEP = 9.1
LOBE_IN, NOTCH_IN = 18.2, 8.5   # half widths of the rear notch: mouth, floor
LEAN = 1.0                    # rear face runs back 1 mm per mm of height (45 degrees)

# ---- chosen thicknesses and fits
PAD_T = 1.2                   # TPU pad between motor and either plate
WALL = 2.0
RIB = 1.6
POD_WALL = 3.0
BUMPER_WALL = 2.6
FIT = 0.15                    # sliding fit per side
WHEEL_GAP = 1.1               # running clearance round a wheel
MOTOR_FIT = 0.33              # per side: lets the square gearbox pass the CORNER_R corners of its pocket
GAP = 0.3                     # between neighbouring prints
SNUG = 0.25                   # play per side round the battery and the ESC
SHEET_T, SHEET_R = 0.8, 2.0   # titanium ramp, inside bend radius
LIP_GAP = 0.4
PLAN_R = 1.35                 # inside corners of the core's plan, larger than CORNER_R so the floor fillet runs round them
CORNER_R = 1.08               # smallest inside corner in a load path

# ================================================================================================= RELATIONS
TONGUE = HALF_W - WHEEL_LANE            # half width of core and plates between the wheels
MOTOR_YS = {"f": FRONT_AXLE, "r": REAR_AXLE}
CORE_Z = MOT.height / 2 + PAD_T         # half height of the core between the plates
FLOOR_T = PAD_T                         # the motors' undersides are level with the core's floor
CORE_FLOOR = -CORE_Z + FLOOR_T
PLATE_TOP = CORE_Z + PLATE_T
RAMP_TOP_Y = FRONT_AXLE + RAMP_BACK
RAMP_TIP_Y = RAMP_TOP_Y + RAMP_REACH
REAR_Y = REAR_AXLE - TAIL               # bumper outline at its bottom face
NOTCH_Y = REAR_Y + NOTCH_DEEP
FLOOR_Z = -WHEEL_R

# ---- wheels
TREAD_N, TREAD_DEPTH, TREAD_GAP = 40, 0.6, 0.8
RIM, HUB_R, WEB = 3.4, 4.4, 3.0         # wheel section
BORE_FIT = 0.05
WHEEL_X = TONGUE + (HALF_W - POD_WALL - TONGUE) / 2

# ---- motors: square pockets right through the core, a rib on either side and two hooks behind the can
MOTOR_X = MotorSeat.x_at_wall(MOT, TONGUE, WALL, MOTOR_FIT)
SHAFT_ROOM = 0.8                        # round the shaft where it crosses the side wall
BAY_BACK = MOTOR_X + MOT.back - MOTOR_FIT       # rear end of the pocket
RIB_IN = MOT.width / 2 + MOTOR_FIT
RIB_OUT = RIB_IN + RIB
HOOK, HOOK_REACH = 2.0, 3.2             # hook behind each motor can: thickness, width past the rib

# ---- bolts
M2_CLEAR = 1.2
BOSS_R = 3.0
INSERT_R, INSERT_L = 1.5, 3.0
BOLT_X = TONGUE - 12.5
BOLT_DY = MOT.width / 2 + BOSS_R
MOTOR_BOLTS = [(s * BOLT_X, y + e * BOLT_DY) for y in MOTOR_YS.values() for e in (1, -1) for s in (1, -1)]
BAND_BOLT_X, BAND_BOLT_Y = HALF_W - 3.1, 5.2
BAND_BOLTS = [(s * BAND_BOLT_X, e * BAND_BOLT_Y) for e in (1, -1) for s in (1, -1)]
FRONT_Y = FRONT_AXLE + BOLT_DY + BOSS_R

# ---- core
CORE_Y0, CORE_Y1 = REAR_AXLE - RIB_OUT, FRONT_AXLE + RIB_OUT     # box round the motors: its end walls are the outermost ribs
CORE_TAIL_Y = REAR_Y + 4.3              # side walls stop here, so the leaning bumper lifts straight off
LUG_IN, LUG_Y = HALF_W - 7.7, 8.2       # lugs of bumper and pods under the wide band: inner face, half length
WING_X = LUG_IN - GAP                   # core between the lugs

# ---- battery and ESC, side by side between the motor pairs, held up against the top plate
HEADROOM = 0.2
WIRE_WAY = 3.5                          # half width of the wire tunnel under the ESC and the battery
STOP = 1.5                              # half width of the end stops, between the wires
STOP_OVER = 1.0                         # stops reach this far past the middle of the ESC
BAY_Y = (FRONT_AXLE + REAR_AXLE) / 2
BATTERY_BOX = BATTERY_PACK.at(-TONGUE + WALL + SNUG + BATTERY_PACK.size[0] / 2, BAY_Y, CORE_Z - HEADROOM - BATTERY_PACK.size[2])
ESC_BOX = ESC_PACK.at(BATTERY_BOX.hi[0] + 2 * SNUG + RIB + ESC_PACK.size[0] / 2, BAY_Y, CORE_Z - HEADROOM - ESC_PACK.size[2])

# ---- switch, between the front motors, its ears under the top plate
SWITCH_EARS = 15.0
SWITCH_FLANGE_T, SWITCH_FLANGE_TOP = 0.5, 2.25
SWITCH_BODY_L = 10.6
LEVER = (3.0, 2.9)
LEVER_TRAVEL, LEVER_Y = 3.0, 1.75
SWITCH_Y = FRONT_AXLE
SWITCH_BOLTS = [(0, SWITCH_Y + e * SWITCH_EARS / 2) for e in (1, -1)]
SWITCH_Z = CORE_Z - SWITCH_FLANGE_TOP
SWITCH_INSERT_Z = CORE_Z - 5.0          # top of the inserts under the switch ears, a fillet below its body

# ---- plates
PLATE_CORNER_R = 0.8
NOTCH_CLEAR = (2.4, 1.8)                # plate notch wider than the bumper's: mouth, floor

# ---- bumper and pods
LUG_R = 1.4                             # inside corners round the lugs
LUG_BEVEL = 2.4                         # 45 degree underside, so the lug prints without support
LUG_STEP = BAND + CORNER_R + 0.15       # guards rise to full height here, clear of the plates
EDGE_LAND = 1.0                         # blunt end on the bumper's 45 degree edges
BUMPER_EDGE_R = 2.5
POD_CHAMFER, POD_TOE = 3.0, 2.0
TAB_X, TAB_Z = TONGUE - 5.6, -2.3       # screw that ties each pod to the core's front wall, hidden behind the ramp
TAB_T = 2.4
TAB_BOTTOM, TAB_TOP = TAB_Z - BOSS_R, TAB_Z + BOSS_R
TAB_Y = FRONT_AXLE + WHEEL_R + WHEEL_GAP

# ---- ramp
RAMP_FIT = 0.08                         # folded flanges sit on the pods; the screws pull them home
RAMP_TIP_Z = FLOOR_Z + LIP_GAP + 0.75 * SHEET_T   # the sheet's back corner is its lowest point
RAMP_DROP = RAMP_TOP_Z - RAMP_TIP_Z
RAMP_RUN = RAMP_TIP_Y - RAMP_TOP_Y
RAMP_LEN = math.hypot(RAMP_DROP, RAMP_RUN)
RAMP_DEG = math.degrees(math.atan2(RAMP_DROP, RAMP_RUN))
FLANGE = 8.8                            # flange height, from the ramp's outer face
FLANGE_END = 0.72                       # flanges stop here, as a fraction of the ramp, so they stay off the floor
RAMP_BOLTS_S = (0.15, 0.60)             # along the ramp, as a fraction from its top edge
RAMP_BOLT_IN = 5.7                      # behind the ramp's outer face
RELIEF, LIP_R = 1.2, 3.0                # bend relief slot, corner radius of the lip


def ramp_point(s, inward):
    """(y, z) at fraction `s` down the ramp, `inward` mm behind its outer face."""
    a = math.radians(RAMP_DEG)
    return (RAMP_TOP_Y + s * RAMP_RUN - inward * math.sin(a), RAMP_TOP_Z - s * RAMP_DROP - inward * math.cos(a))


RAMP_BOLTS = [ramp_point(s, RAMP_BOLT_IN) for s in RAMP_BOLTS_S]

# ---- stickers
STICKER_T = 0.2
LOGO, LOGO_AT = (26.0, 25.0), (0.0, -15.0)
TITLE, TITLE_AT = (44.0, 5.0), (0.0, 7.4)
TITLE_TEXT = "RAMMSTEIN"
TITLE_GRID = (2.9, 2.8, 4.5, 0.75)      # letter width, height, pitch, stroke
