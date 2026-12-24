"""Named master dimensions (mm). Frame: +x robot right, +y front (forks), +z up, z = 0 floor.

`photo` = solved from the three AWS photos (one perspective camera per photo, one shared robot; see tools/photo_cal.py).
Everything else is an engineering choice or derived from the masters.
Swap a part by its catalogue id, move the body by BODY_*: the tub, the lid and the spec follow (robot/cad/chassis).
"""
from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# ---- bought parts, by catalogue id
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_180"
ESC_ID = "bbb_malenki_nano"
SWITCH = "switch_bbb_ant_rvrn2"

GAP = 0.25  # printed pocket clearance per side
SLIP = 0.1  # sliding fit per side
WALL = 1.6  # printed wall
FLOOR_T = 1.4
EPS = 1.0  # cutter overshoot
LAP = 0.01  # the hole tool overlaps its steps by this much

# ---- body (photo): black box, thin lid on top
BODY_HX = 33.0
LID_HX = BODY_HX - 1.0
BODY_Y0 = -38.8
BODY_Y1 = 30.0
BODY_Z0 = 3.5
LID_TOP = 24.7
LID_T = 1.6
BODY_Z1 = LID_TOP - LID_T
FLOOR_Z = BODY_Z0 + FLOOR_T
LID_Y1 = BODY_Y1 - GAP
CORNER_R = 1.0
SOFT_R = 1.0  # inside corner radius of the tub walls

# ---- wheels (photo): rear pair larger than the front pair, every wheel on its own motor
REAR_R, FRONT_R = 17.5, 13.0
REAR_Y, FRONT_Y = -22.7, 15.0
WHEEL_OUT = BODY_HX + 9.3  # outer face |x|; wheel outlines in all three photos put it 2 to 3 mm inside the first solve
WHEEL_W = 6.5
WHEEL_IN = WHEEL_OUT - WHEEL_W
ARMS = 6  # black star arms in the red tyre
ARM_REACH = 0.76  # arm end centre + end radius, as a fraction of the wheel radius
ARM_END_W = 0.36  # arm end width / wheel radius
ARM_ROOT_W = 0.1
HUB_FRAC = 0.37  # solid centre / wheel radius; keeps the red between the arms over 1.2 mm thick
BOSS_R = 3.3  # hub boss reaching inboard along the motor shaft
BORE_ALLOW = 0.05  # radial: an FDM bore closes up 0.1-0.3 mm, so this prints as a press fit
PRESS = 0.1  # declared squeeze after that shrink

# ---- gearmotors, one per wheel, standing against the inside of the side wall
MOT = Gearmotor.of(MOTOR)
IN_X = BODY_HX - WALL  # inner face of the side wall
MOT_X = MotorSeat.x_at_wall(MOT, BODY_HX, WALL, SLIP)

# ---- receiver/ESC between the front saddles, battery right behind it
BAT = Pack.of(BATTERY).size
ESC = Pack.of(ESC_ID).size
RAIL_T, RAIL_H = 1.2, 5.0
ESC_Y = FRONT_Y - 0.9  # clear of the plough screw boss, so it lifts straight out
ESC_Z = FRONT_R - MOT.height / 2 - ESC[2] - 0.2  # carried on two low bars so the front motors trap it from above
ESC_BAR_X, ESC_BAR_T = 9.0, 2.0
ESC_SLIP = SLIP / 2
BAT_Y = ESC_Y - ESC[1] / 2 - BAT[1] / 2 - 2 * RAIL_T - 3 * SLIP  # right behind the receiver's end stops

# ---- saddles and lid clamps
RIB_T = 2.0
CRADLE_X0 = ESC[0] / 2 + SLIP * 2  # inboard face of the inner saddle: it also ends the receiver's bay
CRADLE_RIBS = ((CRADLE_X0, CRADLE_X0 + RIB_T), (IN_X - 3.0, IN_X))
CRADLE_CHEEK = 1.3
STOP_T, STOP_HY = 1.7, 1.2  # lid finger behind the motor tail (between the terminals)

# ---- lid screws (photo: one small black screw near each corner)
LID_INSET = 4.6
COL_R = 3.0  # half a screw column
LID_SCREWS = [(sx * (BODY_HX - LID_INSET), y) for sx in (-1, 1) for y in (BODY_Y0 + LID_INSET, BODY_Y1 - LID_INSET)]

# ---- switch (photo): slide switch on a raised pad on the lid just behind the plough, steel ear plate, two screws
SW_XY = (0.0, 8.5)
PAD = (22.0, 8.0, 3.5)
SW_EAR_X = 7.5
SW_BODY = (10.6, 5.8)
SW_FLANGE_Z = 1.75  # flange underside above the switch origin
SW_FLANGE_T = 0.5
SW_Z = LID_TOP + PAD[2] - SW_FLANGE_Z
SW_BOSS_R = 3.1
SW_GAP = (0.1, 0.4)  # x is tight: the ear screws sit right beside the switch body
SW_CORNER_R = 0.7
SW_SCREW_L = 10.0

# ---- plough (photo): D-arch front view, scooped face, flared fork lip, chamfered flanks
PL_Y0 = BODY_Y1
PL_Z0 = 1.0
PL_FRONT_HX = 34.5  # half width of the front face
PL_HX = 40.5  # half width at the back
PL_FLANK_DY = 12.0  # the flank runs back this far
PL_ARCH_Z = 9.0  # arch springs from here
PL_TOP = 40.5
# param: organic scooped face traced from the photos, (y, z) from the lip up to the rim
FACE = [(45.6, 6.0), (41.4, 15.0), (38.7, 24.0), (36.4, 32.0), (34.4, PL_TOP + 0.5)]
LIP_Y = 54.0
LIP_T = 1.0  # blunt front edge
# param: end
PL_T = 2.0  # shell
PL_ROOF_Z = 33.0  # the hollow closes with a sloped roof starting here at the back
PL_ROOF_SLOPE = 1.25  # steeper than 45 deg, so it prints unsupported
PL_RIB_T = 1.6  # web carrying the fork pin; a second skin outside it closes the pin's end

# ---- forks (photo): four on-edge laser-cut steel plates with a barbed tip
FORK_N = 4
FORK_PITCH = 20.4
FORK_T = 3.0
FORK_X = [(i - (FORK_N - 1) / 2) * FORK_PITCH for i in range(FORK_N)]
TIP_Y = 78.1
BARB_Y, BARB_Z = 63.6, 6.6
FORK_Z0 = 0.3  # running clearance of the blade over the floor
BAR_Z0, BAR_Z1 = 1.7, 4.7
BLADE_REAR_Y = 57.0
TAIL_Y0 = PL_Y0 + SLIP
TAIL_Y1 = 40.0
TAIL_Z0, TAIL_Z1 = 1.5, 10.7
NOTCH_R = 0.6
TIP_H = 0.5
SLOT_TOP = 7.4  # through the face
POCKET_TOP = 11.0  # behind the face, round the tall fork tail
ROD_D = 3.0
ROD_Y, ROD_Z = 35.2, (TAIL_Z0 + TAIL_Z1) / 2
ROD_HX = FORK_T / 2 + SLIP + PL_RIB_T  # each fork has its own pin, ends buried in the two webs

# ---- plough screws (photo AWS 69: two deep counterbored holes in the middle of the face, one above the other)
PL_SCREW_Z = (12.0, 20.0)
PL_SCREW = "M2x12"
PL_SCREW_GRIP = 7.0  # printed thickness left under the head
PL_BOSS_HX = 3.6
INSERT_L = 3.0
TUB_BOSS_Y0 = BODY_Y1 - 6.2
# two more screws come up through tongues on the tub floor, so nothing shows from the front (photos AWS 71, 72)
TONGUE_X = FORK_PITCH
TONGUE_HX, TONGUE_L, TONGUE_T = 4.0, 8.0, 3.2
TONGUE_Y = PL_Y0 + 4.2
TONGUE_CBORE = 1.3

COL_BLACK, COL_LID, COL_RED, COL_TYRE, COL_STEEL = "#1c1e20", "#26292b", "#d8322f", "#c8452f", "#b9bec2"
