"""Flippant masters and relations (mm, deg). X robot right, Y forward with Y = 0 at the wheel axle, Z up, floor Z = 0.

PHOTO values are read from AWS 69 at 100 mm overall width, through a camera solved on 21 landmarks (corners of body, panel, tape,
lip and the screws of both sides, about 4 px off on 1600). The works (drive, servo, bays, horn) come from robot/cad/servo_lifter.py.
"""
import math

from robot.cad.chassis import Gearmotor, Pack, Plan, Servo
from robot.cad.servo_lifter import FAR, TOUCH, Core

# ------------------------------------------------------------------------------------------------ masters
HALF_W, REAR_Y = 50.0, -17.0
LID_Z = 23.5
PANEL_Y, PANEL_DEG, PANEL_T = 24.8, 30.5, 2.0      # PHOTO: top edge of the front panel, its slope; thickness
PANEL_L = 37.0                    # PHOTO: length down the slope
LIP_Y, LIP_Z = 63.5, 0.9           # PHOTO: tip of the printed lip; its underside carries the clear skirt
LIP_T = 1.2                       # its blunt end
LIP_FLAT = 6.0                    # flat underside behind the tip
SKIRT = (47.5, 70.2, 0.5)         # PHOTO: clear strip under the lip: half width, front edge; thickness
HINGE = (22.3, 29.0)              # PHOTO: steel rod behind the bar, over the lid's front edge
WALL_UP = 0.6                     # side walls stand proud of lid and panel
RAIL_W, RAIL_Y = 9.95, 29.0        # solid rail under the panel's sides: width with the wall, rear end
PANEL_SCREWS = (11.5, 18.0, 24.5)      # PHOTO: down the slope
SCREW_X = 44.2

# ------------------------------------------------------------------------------------------------ hoops
BAR_HW = 44.0                     # PHOTO: the bar spans nearly the whole width
BAR_Y, BAR_Z = (25.2, 30.6), 31.0      # PHOTO: rear and front face of the bar; its top
BAR_GAP = 1.0                     # over lid and panel
LUG_R = 3.2                       # lugs round the rod, one under each hoop
HOOP_T, HOOP_W = 3.2, 6.0         # PHOTO: thickness, width
TIP_Y, TIP_GAP = 36.6, 1.7        # PHOTO: the hoops come down on the panel here; gap to it, clear of a screw head
HOOPS = ((41.5, 7.5, 16.5), (4.0, -17.5, 13.5), (-32.0, -46.0, 12.5))     # PHOTO: x of root and tip, rise of the arc; the arcs lean to the left
LUG_W = 8.0
FOOT = (2.4, 1.0), (3.6, 0.4), (5.0, 0.0)      # root of a hoop: distance from the rod, extra on every side
SPIKE_ON = 1                      # PHOTO: the middle hoop carries a spike that curls up and back
SPIKE = ((10.0, 39.0), (5.5, 50.0), (0.5, 58.5))      # PHOTO: its middle line in the hoop's plane: from the rod, height

# ------------------------------------------------------------------------------------------------ works
CORE = Core(half_w=HALF_W, rear_y=REAR_Y, lid_z=LID_Z, servo=(-6.9, 23.5, 9.2), battery=(21.3, 22.3), esc=(-30.2, 33.3), hinge=HINGE,
            shaft_front=True, horn_r=13.0, horn_rest=138.0, lift=70.0, wheel_d=28.0, tread=(3.0, 20, 1.4),
            screws=((34.2, 13.9), (-34.2, 13.9), (12.0, -13.0), (-12.0, -13.0)))
LID_TOP = LID_Z + CORE.lid_t
FIT, RUN, WALL, BLEND = CORE.fit, CORE.run, CORE.wall, CORE.blend
MOTOR, SERVO = Gearmotor.of(CORE.motor_id, lying=False), Servo.of(CORE.servo_id, CORE.servo_rot)      # bought parts: the tub follows them
BATTERY, BOARD = Pack.of(CORE.battery_id, 90), Pack.of(CORE.esc_id, 90)
SWITCH = (21.4, 9.5)              # PHOTO: long side across the robot

VIA = {                           # runs of the wires clear of horn and lever: behind the servo, under the lid
    "w_bat_sw": [(31.0, 19.0, 16.5), (24.0, 12.5, 17.0)],
    "w_sw_esc": [(13.0, 6.5, 20.5), (0.0, 4.0, 20.0), (-19.0, 9.5, 20.0), (-23.0, 13.0, 12.0)],
    "w_m_r": [(-35.0, 46.0, 8.6), (-29.0, 30.0, 12.0), (-25.0, 14.0, 18.0), (-10.0, 5.0, 18.0), (6.0, 3.0, 17.0)],
}

# ------------------------------------------------------------------------------------------------ panel and lip
A = math.radians(PANEL_DEG)
TAN, SIN, COS = math.tan(A), math.sin(A), math.cos(A)


def on_panel(s, v=0.0):
    """(y, z) at s down the slope from the panel's top edge and v out of its top face."""
    return PANEL_Y + s * COS + v * SIN, LID_TOP - s * SIN + v * COS


def under_panel(y):
    """Height of the rails' top under the panel."""
    v = -PANEL_T - TOUCH
    return LID_TOP + v / COS - (y - PANEL_Y) * TAN


LIP_BACK = on_panel(PANEL_L + FIT)[0]
BODY_Y = LIP_BACK - 1.0            # front end of the walls, inside the lip's root
PLAN = Plan.tee(CORE.well_x1, HALF_W, REAR_Y, CORE.well_r, BODY_Y, 0, 0, 0)     # the tub without its wheel wells
PANEL_R = 2.4                     # lower corners of the panel, clear of the rounded corners beside the lip
BEVEL = 1.1                       # lower side edges of the panel clear the rounded corner of the rails
TOE_L = 5.0                       # solid behind the lip's root
LID_FRONT = PANEL_Y - 0.6
CHEEK_UP = 2.0                    # cheeks and stop of a gearmotor over its shaft axis
SADDLES = (CORE.motor_x - 5.0, CORE.well_x0 - 5.0), 1.6      # x of the stands under a gearmotor, their thickness
SLOT_GAP = 0.4                    # round the collar of its shaft
STOP_L, BAR_T = 6.0, 1.6          # stops round pack and board; bars under their foam
POST_R = 2.4                      # free corner of the front screw posts, clear of the root of the switch's post under the lid
PACK_UP, BOARD_UP = 3.0, 1.6      # stops over the underside of pack and board

# ------------------------------------------------------------------------------------------------ hinge
PIN_D = 3.0
EAR_R, EAR_T, EAR_FOOT = 3.0, 4.0, 2.0      # ear on the side wall: radius, thickness, half length of its root
EAR_DOWN = 12.0                   # its root reaches this far below the lid
EAR_ROOT = 1.6                    # lid and panel clear the rounded root of an ear
PROUD_Y = 33.0                    # the walls stand proud ahead of this
EAR_GAP = 1.2                     # between lid or panel and an ear
PLAY, PRESS = 0.1, 0.03           # dowel in its bore and in the ear, radius
LEVER_X = (CORE.horn_x[1] + 0.5, CORE.horn_x[1] + 3.0)
SLOT_X = (CORE.horn_x[0] - 1.2, LEVER_X[1] + 1.3)          # opening of lid and panel round horn and lever
SLOT_Y = (HINGE[0] - 13.2, HINGE[0] + 12.0)

# ------------------------------------------------------------------------------------------------ lid
SW_WINDOW, SW_POST, SW_HOLE, TAP_R = (11.3, 6.5), 2.3, 7.5, 0.8      # window; post round a screw; screws; their thread hole
SW_POST_L = 7.5
BOSS_WEB = 2.5
PACK_RIB_Y = 14.9                 # the rib over the pack, behind the window
WINDOWS = ((15.0, 24.5, 0.8, 4.8), (15.0, 37.0, 17.4, FAR), (-36.0, -19.0, 17.0, FAR), (-25.0, -19.0, 13.0, 17.0))     # PHOTO: ragged openings over motor, servo, pack and board
POD_GAP = 0.9                     # lid to tyre, over the wheel pod's walls

# ------------------------------------------------------------------------------------------------ stickers
STICKER_T = 0.1
STRIP = (0.0, 31.0, 87.0, 5.6)    # PHOTO: blue tape: x, middle down the slope, length, width
LABEL = (4.0, 15.2, 44.0, 10.0)   # PHOTO: white FLIPPANT label
# the clear sheet: its rectangles, the room round the switch flange, thickness
GLASS = ((12.5, 37.0, -0.6, 23.7), (-1.6, 14.0, -0.6, 8.0), (-1.6, 2.4, -0.6, 23.7), (-37.0, 0.0, 13.2, 23.7), (-37.0, -31.4, 11.0, 15.0))
GLASS_GAP, GLASS_T = 0.4, 0.5
NAME, NAME_H, PEN_R = "FLIPPANT", 7.0, 0.15      # PHOTO: its letters
SMILEY = (-13.6, 1.4, 10.8)       # PHOTO: x, y, radius
EYES, EYE = ((-2.6, 3.0), (2.6, 3.0)), (0.8, 1.4)      # PHOTO: the face, seen from the front left: middles, half axes
MOUTH_R, MOUTH_ARC, MOUTH_T = 6.0, (200.0, 140.0), 0.7
MARKS = {"name": len(NAME), "face": len(EYES) + 1}
FACE_TURN = 135.0                 # PHOTO: turn of the face on the lid

NATURAL, WHITE, GREEN = "#e4e6df", "#f3f3ef", "#58c06f"
BLUE, YELLOW, PAPER = "#0f6fd0", "#f0cf2e", "#fbf5f5"
INK, CLEAR = "#1a1a1c", "#cfe3de"
