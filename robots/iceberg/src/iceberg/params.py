"""Master dimensions in mm. +x robot right, +y forward, z up from the floor. "Right" side parts are drawn, left ones mirrored.

Sizes marked (photo) come from the camera solve in reference/cameras.json, the rest follow from bought parts and clearances."""

from math import cos, pi, sin

from robot.cad.chassis import Gearmotor, MotorSeat, Pack

# --- bought parts by catalogue id: swap one here and the frame and the spec follow (robot/cad/chassis)
MOTOR = "bbb_n10_1000rpm"
BATTERY = "lipo_2s_350"
RECEIVER = "malenki_nano"
WEAPON_ESC = "bbb_ant_esc"
SWITCH = "switch_slide_12x4"
MOT = Gearmotor.of(MOTOR)
BATT, RX, ESC, SWITCH_BODY = Pack.of(BATTERY, 180), Pack.of(RECEIVER), Pack.of(WEAPON_ESC, 90), Pack.of(SWITCH)

EASE, FIT, PLAY = 0.1, 0.2, 0.3          # snug print fit, sliding fit, loose fit
WALL, RIB = 1.6, 1.4
CORNER_R = 1.05                          # inside corners of every print
CORNER_GAP = 0.35                        # play beside a square-edged part, so it clears the rounded corner of its pocket

# --- wheels and drive
AXLE_Z, WHEEL_R = 10.3, 10.3             # (photo) 20.6 mm wheels; puts the gearboxes right under the deck
FRONT_Y = 21.5                           # (photo)
REAR_Y = -28.5                           # (photo)
WHEEL_X0, WHEEL_X1 = 38.5, 45.0          # (photo)
HUB_X0 = 35.5                            # inner end of the hub sleeve
STAR_R, LOBE_R, CORE_R = 7.6, 2.3, 6.2
TYRE_EDGE = 0.5
TREADS, TREAD_R, TREAD_DEPTH = 30, 0.6, 0.25
PULLEY_R, FLANGE_R, GROOVE_X, BELT_CS, GROOVE_GAP = 4.2, 5.4, 36.9, 1.0, 0.1
BELT_ID = 38
SHAFT_BORE_R = 1.5                       # gearmotor shaft, printed undersize and pressed on
AXLE_BORE_R, AXLE_HEAD_R = 1.65, 3.15
AXLE_HEAD_X = 43.2                       # idler screw head, sunk in the hub (photo)
AXLE_LEN = 16.0

# --- body: printed frame between two carbon plates
PLATE_T = 1.0
FLOOR_Z0, DECK_Z = 2.15, 16.5            # outside faces of the plates (photo: deck about 15); screw heads clear the arena by 1 mm
FRAME_Z0, FRAME_Z1 = FLOOR_Z0 + PLATE_T, DECK_Z - PLATE_T
SIDE_X = 34.6                            # outside of the frame wall
MOTOR_HW, MOTOR_HH = MOT.width / 2, MOT.height / 2
REAR_Y0 = REAR_Y - MOTOR_HW - CORNER_GAP - WALL
CENTRE_Y1 = 0.35                         # frame front between the pods, clear of the disc
CORNER_Y1 = 7.0                          # frame front beside the disc
STEP_X = 10.6                            # outside of the wall beside the disc slot
PLATE_Y1, PLATE_POD_Y1 = 8.9, 11.6       # plate front edge outboard and over the pod feet (photo)
PLATE_POD_X = 25.4
SLOT_X = 14.95                           # half width of the disc slot in the plates
WING_X = 46.6                            # plate wing between the wheels (photo)
WING_Y = (-16.6, PLATE_Y1)
PLATE_R = 1.1

# --- gearmotors
MOTOR_X = MotorSeat.x_at_wall(MOT, SIDE_X, WALL, CORNER_GAP)
MOTOR_UNDER = PLAY                       # gearbox to the pads under it, clear of the round corner beside them
TAG_Y = 4.2                              # the solder tags on the motor's tail end inside this

POST_R, SIDE_POST_R = 2.1, 1.7           # printed posts the plate screws bite into

# --- electronics: pack and receiver come in from below, ESC and switch hang under the deck
MOTOR_RIB_Y = (REAR_Y + MOTOR_HW + CORNER_GAP, REAR_Y + MOTOR_HW + CORNER_GAP + RIB)
BATT_L, BATT_W, BATT_H = BATT.size
SIDE_POST_X = 32.0                       # (photo) the corner posts end the bays
BATT_AT = (WALL + CORNER_GAP + BATT_L / 2 - SIDE_X, CENTRE_Y1 - WALL - CORNER_GAP - BATT_W / 2, FRAME_Z0 + EASE + BATT_H / 2)
BATT_X1 = BATT_AT[0] + BATT_L / 2 + CORNER_GAP      # rib at the end of the pack
RX_L, RX_W, RX_H = RX.size
RX_AT = (18.9, CENTRE_Y1 - WALL - CORNER_GAP - RX_W / 2, FRAME_Z0 + EASE + RX_H / 2)
ESC_H = ESC.size[2]
ESC_AT = (25.5, -7.7, FRAME_Z1 - EASE - ESC_H / 2)
SWITCH_L, SWITCH_W, SWITCH_H = SWITCH_BODY.size
SWITCH_AT = (0.0, -28.0, FRAME_Z1 - EASE - SWITCH_H / 2)
SWITCH_SLOT = (-4.9, 6.6, 4.8)           # deck window over the lever: x ends and width; the deck laps over the switch's left end
TAB_L = 3.0                              # tabs that hold the pack down
STOP_W = 3.0
TAIL_STOP = MOTOR_X + MOT.tail - CORNER_GAP
BEAM = (-18.0, 12.5, 10.3)               # x ends and underside of the cross beam behind the pack; every wire passes below it
END_T, BED_W = 1.2, 4.6                  # switch trough: end walls, and the bed between the solder pins
LEAD_HOLE_AT, LEAD_HOLE_R = (17.0, 3.6), 2.6   # phase leads leave through the deck behind the right upright

# --- plate screws: M2x6 from both sides into the same post
REAR_POST = (0.0, -32.6)                 # (photo)
SIDE_POST = (SIDE_POST_X, MOTOR_RIB_Y[0] + SIDE_POST_R)   # (photo)
WING_POSTS = ((44.2, -13.4), (44.2, 5.4))  # (photo)
POD_POSTS = ((17.2, 9.3), (23.2, 9.3))

# --- side guards
GUARD_X0, GUARD_X1 = 47.7, 50.7          # (photo)
GUARD_LINE = ((-32.6, 5.4), (-32.6, 11.6), (-29.4, 15.4), (-24.6, 16.6), (-18.8, FRAME_Z1), (21.6, FRAME_Z1), (33.4, 6.4), (31.0, 1.6),
              (-27.0, 1.6))              # (photo) y, z
GUARD_R = 1.4
WINDOW = (-6.1, 9.2, 7.8, 4.4)           # (photo) centre y, z, size
GUARD_POST_R = 2.3

# --- weapon axis (photo) and stack along it
WPN = (0.0, 24.5, 29.3)
GAP_X = 10.65                            # inside faces of the uprights
UP_T = 3.2
MOTOR_BASE = 10.4                        # GR1507 origin to its mounting face
WM_X = GAP_X - MOTOR_BASE
BELL_CAP_X = WM_X - 6.7                  # end of the bell
BELL_R = 9.8
BASE_PCR, CAP_PCR, CAP_PHASE = 6.0, 4.5, -54.889
CUP_CAP, CUP_R0, CUP_R1 = 2.0, 10.0, 11.3
CUP_X0 = BELL_CAP_X - CUP_CAP
CUP_FLANGE = 1.8
DISC_X0, DISC_T = 0.0, 2.0
DISC_BORE = 10.2
RING_T = 1.0
EAR_PCR, EAR_R, EARS, EAR_PHASE = 15.8, 3.0, 3, 100.0   # (photo) three screws, angle from the tooth
SHAFT_R, SHAFT_TIP_X = 2.5, WM_X - 18.7     # the GR1507's own shaft, M5 x 0.8 over its last 8 mm (drawing)
THREAD_L, THREAD_P, THREAD_ROOT_R, THREAD_FLANK = 8.0, 0.8, 2.1, 0.2
SHAFT_CLEAR = 1.1
TOOTH_ANGLE = 193.0                      # (photo aws76) tooth at the back; there the lock bar drops into the claw's waist
# claw outline: angle from the tooth tip, radius (photo)
CLAW = ((0, 26.4), (9, 23.2), (22, 20.2), (40, 18.8), (70, 18.6), (100, 18.9), (130, 20.0), (160, 21.0), (185, 21.2), (210, 20.8), (235, 19.4),
        (262, 18.1), (290, 17.6), (315, 17.8), (333, 19.6), (346, 23.4), (353.5, 26.0))
CLAW_BODY_R = 21.5                       # outline points below this radius are body, not tooth
BALANCE_STEPS = 6                        # corrections of the claw outline until its mass centre sits on the axis
BEARING_R, BEARING_FL_R, BEARING_T, BEARING_FL_T = 4.0, 4.6, 2.5, 0.6   # MF85ZZ, width with flange

# --- uprights (photo) y, z
KNOB, KNOB_R = (8.2, 56.0), 3.3
UPRIGHT = ((7.1, FRAME_Z0), (7.1, 16.0), (10.6, 27.0), (13.0, 36.4), (9.8, 45.4), (5.6, 53.2), (8.0, 59.4), (11.4, 56.6), (25.2, 46.6), (34.6, 40.6),
           (37.4, 35.0), (37.4, 29.6), (31.0, 15.0), (25.6, FRAME_Z0))
UPRIGHT_R = 1.6
PIN_AT, PIN_R = (13.3, 46.7), 2.0        # (photo) hole of the weapon lock bar
HUB_WINDOW_R = 3.6
ROD_R0, ROD_R1 = 1.15, 2.0

# --- pod foot, buttress and the barrel the forks fold on
FOOT_Y = (CORNER_Y1 + EASE, PLATE_POD_Y1 + 1.2)
BUTTRESS_Y = (12.7, 21.5)
BUTTRESS_Z = (28.0, 18.0)                # roof height at the upright and at the barrel; low enough for the stator screws
BUTTRESS_R = 1.5
BUTTRESS_FALL = 0.9                      # roof slope towards the front (photo)
FLANGE_X0, CLIP_X0, CLIP_X1, DOME_X1 = 20.0, 25.8, 33.0, HUB_X0 - EASE / 2
FOOT_X1 = CLIP_X0 - FIT
BARREL_R, NECK_R, DOME_EDGE = 8.4, 5.0, 1.2     # (photo)

# --- fork clip (photo) y, z
FORK_X = (CLIP_X0 + CLIP_X1) / 2
FORK_T = 2.0
CLIP = ((13.2, 1.9), (42.4, 1.9), (43.6, 3.8), (41.2, 12.4), (41.2, 15.2), (38.6, 17.0), (34.0, 18.0), (31.4, 17.6), (30.0, 18.1), (13.2, 18.1))
CLIP_R = 1.0
NECK_FLAT = 3.5                          # half width of the neck across its two flats: the clip slips on with the fork held straight up
HOOK_AXIS = (22.6, 18.0)
HOOK = ((22.6, 17.0), (24.2, 20.0), (22.8, 22.0), (20.6, 21.6), (19.0, 20.2), (18.2, 21.6), (19.8, 23.6), (22.8, 24.4), (25.8, 23.2), (27.4, 20.4), (28.0, 17.0))
FORK_BOLTS = ((36.4, 5.2), (38.2, 10.2))   # y, z
FORK = ((32.8, 2.6), (32.8, 12.2), (36.6, 13.4), (41.0, 12.4), (68.0, 3.5), (69.0, 4.6), (74.6, 2.9), (79.0, 1.2), (79.0, 0.4), (67.0, 0.4))
FORK_SLOT = ((45.4, 4.2), (45.4, 8.3), (60.0, 3.6), (59.0, 2.6))
FORK_SLOT_R, FORK_CORNER_R = 0.5, 0.6
FORK_LIFT = 35.0                         # degrees the forks can fold up

NUT_M2_T, NUT_M2_AF = 1.6, 4.0
