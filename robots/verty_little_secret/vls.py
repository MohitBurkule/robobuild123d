"""Verty Little Secret: masters and made parts (build123d). Units mm.

Sizes come from a camera solve over the three reference photos (AWS 72, 74, 76), scaled on the BE1806's bolt pattern.
Frame: x across (robot right = +x, the weapon motor side), y forward, z up from the pod's underside; make_spec.py moves
everything down by AXLE_Z so the wheel axles sit at z = 0. Right-hand parts are drawn, left-hand parts are mirrored.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from build123d import (
    Circle, Cone, Cylinder, GeomType, Line, Plane, PolarLocations, Polygon, Pos, Rectangle, Rot, Spline,
    ThreePointArc, Vector, Vertex, extrude, fillet, loft, make_face,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from robot.cad import fastener_catalog as FC  # noqa: E402
from robot.cad.chassis import Chassis, Cradle, Gearmotor, Lid, MotorSeat, Pack, Plan, Post, Shell, Stop  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402
from robot.cad.parts_lib import (  # noqa: E402
    both, mirrored as flip, plan_profile as pxy, polar, rod_x as cx, span as bx,
)

# ---------------------------------------------------------------- masters
CLEAR = 0.25            # printed fit, per side
SNUG = 0.15             # printed locating fit, per side
WALL = 1.5              # tub wall
FLOOR_T = 1.2
LID_T = 1.6
FIL = 1.2               # inside corners
ZT = 15.4               # top of the tub walls = underside of the lids
Y_REAR = -0.5
Y_NOSE = 57.6           # face the forks bolt to
SLOT_X = 12.7           # half width of the weapon slot
SLOT_Y1 = 54.4          # front end of the slot's recessed walls

# bought parts, measured from their catalogue solids
MOTOR, PACK, BOARD_YAW = "bbb_n10_1000rpm", "lipo_2s_180_turnabot", 90
RX_ID, WESC_ID = "bbb_malenki_nano", "bbb_ant_esc"
N10, BATTERY = Gearmotor.of(MOTOR), Pack.of(PACK).size
RX_XY, WESC_XY, RX_TAPE, WESC_TAPE = (-32.6, 36.6), (30.0, 36.0), 0.2, 0.1      # both lie on foam tape on the pod floor

# drive: gearmotor dropped in from the top with its wheel on
AXLE_Y, AXLE_Z = 11.1, 11.0       # the gearbox top sits in a pocket under the lid, MOTOR_POCKET deep
WHEEL_R, WHEEL_W = 14.6, 9.0
WHEEL_X = 56.0
WELL_X = 48.6           # tub side wall, outer face
WELL_Y = 28.2           # rear face of the corner block
MOTOR_FACE_X = 47.0
MOTOR_X = MOTOR_FACE_X - N10.face
FLOOR_Z = AXLE_Z - WHEEL_R
MOTOR_POCKET = 0.6
CRADLE_T = 1.4          # saddles, cheeks and stop of the motor
CRADLE_GAP = 0.5        # the cheeks end this far under the lid
CHEEK_FROM = 2.0        # they grip the front half of the motor: from this far ahead of its middle to the side wall
SADDLES = (3.8, 18.0)   # from the can's back to the middle of each saddle
SLIP = 0.1              # clearance under and behind a bought part

# weapon (BE1806 along x, stator on the right upright)
WPN_Y, WPN_Z = 45.0, 29.6
GAP_WPN = 1.0           # static to spinning
UP_T = 3.5              # upright thickness, right (motor)
UP_TL = 4.5             # upright thickness, left (bearing)
MOTOR_L, BASE_HUB_R = 18.5, 2.9
WM_X = SLOT_X - MOTOR_L / 2    # motor base on the upright's slot face
BELL_X = WM_X - MOTOR_L / 2    # bell top face
DISC_T = 3.0
DISC_X = BELL_X - DISC_T / 2
AXLE_FL_T, AXLE_FL_R = 1.4, 6.8
AXLE_R = 2.5
AXLE_SHOULDER_R = 2.95  # carries the bearing inner race
AXLE_NECK_R = 2.65      # undercut beside the hub screw heads
AXLE_FL_X = BELL_X - DISC_T
MOTOR_SHAFT_R, MOTOR_SHAFT_IN = 1.0, 2.0   # the BE1806 shaft end pilots the axle
BEAR = dict(code="MF85ZZ", ri=2.5, ro=4.0, w=2.5, flange_r=4.6, flange_t=0.6)   # flange on the upright's outer face
BEAR_X0 = -SLOT_X - UP_TL - BEAR["flange_t"]   # outboard face
SHIM_T, SHIM_R = 0.5, 3.0      # M5 shim: keeps the turning nut off the static flange and upright
NUT_T = 5.0             # M5 nyloc, DIN 985
AXLE_END_X = BEAR_X0 - SHIM_T - NUT_T - 0.8
BELL_PCD_R = 4.5
STATOR_HOLES = ((6.0, 0.0), (-6.0, 0.0), (0.0, 8.0), (0.0, -8.0))  # (y, z) about the axle

# lids
LID_SIDE_X, LID_LAP = WELL_X - 0.2, 0.4        # rear part's side edge; how far the waist laps onto the tub's side wall
LID_WAIST_Y, LID_EAR_X, LID_EAR_Y = (17.0, 24.0, 46.0), 48.0, (48.5, 54.0)      # waist: from, narrow from, to; ear round the front screw
LID_SCREWS = ((45.0, 50.2), (21.4, 1.9))
LID_BOSS_R, LID_BOSS_FRONT_R, LID_WASHER_R = 3.0, 2.8, 3.6
WASHER_R, WASHER_T = 3.8, 0.5         # [photo] wide black washers under the lid screws
SKIRT_SCREWS = ((29.0, 5.0), (48.5, 5.0))      # (y, z), through the upright's skirt into the tub's slot wall
SKIRT_BOSS_R, SKIRT_BOSS_L = 2.5, 6.6
SKIRT_Z0 = 1.8
RIB_Y, RIB_ANGLE, RIB_L, RIB_H, RIB_T = 47.6, -84.0, 24.5, 5.5, 2.0   # gusset, upright to the front lid screw
FOOT = 2.2                                                             # foot fillet along the upright
PORT_YZ = ((29.8, 21.4), (33.4, 24.4), (37.0, 22.6), (37.6, 19.2), (36.6, ZT - 1), (30.6, ZT - 1))   # phase leads
PORT_L, PORT_FIL = 4.5, 1.0
SWITCH_AT = (24.6, 28.0)
SWITCH_PITCH, SWITCH_BODY, SWITCH_BOSS_R, SWITCH_BOSS_H = 15.0, (6.2, 11.0), 2.2, 6.2

# outer corner block + wheel guard
GUARD_X = (69.2, 71.2)
GUARD_YZ = ((0.0, 11.0), (2.0, 4.6), (9.0, 1.4), (15.0, 0.0), (WELL_Y + 1, 0.0), (WELL_Y + 1, ZT), (0.0, ZT))   # traced
GUARD_TAIL_R = 3.5
CORNER_NOSE_X, CORNER_SIDE_Y = 52.0, 32.0       # ends of the slanted face
CORNER = ((WELL_X, WELL_Y), (GUARD_X[1], WELL_Y), (GUARD_X[1], CORNER_SIDE_Y), (CORNER_NOSE_X, Y_NOSE), (WELL_X - 3, Y_NOSE))
HOLLOW = ((WELL_X + 0.6, WELL_Y + WALL), (69.6, WELL_Y + WALL), (69.6, 31.4), (54.2, 52.0), (WELL_X + 0.6, 52.0))   # 1.6 mm walls
HOLLOW_H, HOLLOW_FIL, TENT_H = 8.0, 0.5, 4.6     # straight part of the cavity, a 45 deg tent above it
PORTHOLE_R, PORTHOLE_Z = 3.8, 7.0

# AWS 72 build: no guards, a small wedge outside each nose corner, the right one worn to a stub
WEDGE72_X, WEDGE72_Y0 = 51.0, 50.0              # nose corner, rear edge of the wedge
WEDGE72_TIP_L, WEDGE72_TIP_R = (61.0, 54.0), (56.5, 52.5)   # (x, y) of the points, at the underside

# fork
FORK_X = 29.7
FORK_T = 5.0
FORK_ROOT_R = 1.5
FORK_BOLTS = (FORK_X - 7.5, FORK_X + 7.5)
FORK_BOLT_Z = 10.4
FORK_TAB_T = 2.5
FORK_TAB_X = (14.6, 45.0)
TIP_Y = 96.5
FORK_LIP_Z = 2.4       # measured: the robot rests pitched about 4 deg nose-down, on its wheels and the fork tips, nose just clear
# prong side view (y, z)
PRONG = ((Y_NOSE - 1, ZT), (Y_NOSE + 2, ZT), (TIP_Y - 1.0, FORK_LIP_Z + 3), (TIP_Y, FORK_LIP_Z + 1.0), (TIP_Y, FORK_LIP_Z),
         (TIP_Y - 5.0, FORK_LIP_Z), (Y_NOSE - 1, 0))

PACK_STOPS_X, PACK_STOP_T, PACK_STOP_Z = (6.6, 12.6, 18.0), 1.2, 1.7    # low ribs, the leads pass over them
# battery bay: behind the sweep of the weapon's long tail, its middle part stands out behind the pods
BAY_X = 20.5                            # half width of the part that stands out
BAY_REAR = Y_REAR - 3.3                 # level with the back of the wheels
PACK_GAP = 0.15
LEAD_GAP = 3.8                          # the leads between the pods run in front of the pack
# the leads are stacked low, under the box round the hook plate; the thin signal lead runs beside the two thick ones
LEAD_Z = dict(w_sw_wesc=3.2, w_rx_wesc=4.3, w_bat_sw=5.45, w_rx_r=7.3)
LEAD_MID_Z = dict(w_rx_r=9.0)           # in the middle this one climbs over the pack's own lead exit
LEAD_DY = dict(w_sw_wesc=-0.3, w_bat_sw=-0.3, w_rx_r=-0.3, w_rx_wesc=1.0)      # off the middle of the gap
BAY_FRONT_Z = 10.4                      # the bay's front wall stays this low between the uprights
# battery cover: a shell between the uprights that follows the weapon's sweep; its lower part reaches under both lids
COVER_X, COVER_END = SLOT_X - CLEAR, BATTERY[0] / 2 - 0.1
COVER_T = 1.2
COVER_TAB_X, COVER_FIT = 13.4, 0.1
COVER_LIP_Z = 11.0
COVER_FACE_Y, COVER_FACE_Z, COVER_TOP_Y = 19.0, 12.0, 13.9      # front face: upright to COVER_FACE_Z, then back to the top edge
COVER_HOLLOW_Y1 = 13.0
COVER_RIBS, COVER_RIB_T = (-4.0, 4.0), 1.2      # x of the ribs that hold the pack down

# upright outline (y, z), traced from the photos
HORN_HEEL_Y = 7.6
HORN = dict(back=(7.7, 26.0), belly=(5.6, 32.2), tip=(2.2, 36.6), tip2=(3.3, 37.3), neck=(11.0, 32.2), saddle=(17.0, 24.2))
HORN_TANGENTS = (((0, 1), (-0.65, 0.76)), ((1, -0.18), (0.42, -0.9)))
SKIRT_BACK_Y, SKIRT_KNEE_Z = 26.4, 8.0                                 # rear edge of the skirt: foot, knee
UPRIGHT_R, UPRIGHT_ARC = 12.5, (125.0, 50.0, -20.0)
SKIRT_FRONT = ((54.1, 16.0), (52.8, SKIRT_Z0 + 5.0), (49.0, SKIRT_Z0))
# hook plate (y, z) about the axle, traced on the AWS 74 and 76 photos after flattening each onto the plate's plane through its
# solved camera: the two agree within 1 mm. Four hooked teeth on the front, 45 deg apart, and one long tail behind them.
TEETH, TOOTH_PITCH = 4, 45.0
HOOK = ((6.5, 14.4), (8.6, 16.2), (9.3, 20.0))      # first tooth: up out of the gap to the tip
HOOK_BACK = ((13.7, 14.4), (13.7, 8.7))             # its back corner, then down to the next gap
TAIL_UNDER = ((-2.4, -15.7), (-8.0, -12.9), (-11.8, -7.8), (-14.5, -2.8), (-19.0, -0.6), (-24.0, -0.4), (-28.7, 0.2))
TAIL_TOP = ((-28.8, 1.0), (-27.7, 3.2), (-24.8, 7.2), (-22.3, 9.4), (-19.4, 11.4), (-14.4, 12.5), (-7.2, 13.6), (0.0, 14.1))
TAIL_WINDOW = ((-10.0, 9.8), (-16.0, 9.6), (-20.5, 7.0), (-23.0, 3.8), (-14.9, 0.7), (-13.4, 2.4), (-12.2, 6.2))
DISC_BORE_R = 1.3
WINDOW_R0 = 8.2                                  # ring of windows round the hub: (from, to, outer radius)
PIN_WINDOW = (232.0, 300.0, 12.2)               # [photo] behind the lowest tooth, takes the locking pin
WINDOWS = ((110.0, 215.0, 11.0), PIN_WINDOW,    # [photo] the first is under the tail
            (35.5, 93.5, 11.7), (-4.1, 20.6, 13.6))      # behind the teeth, half hidden in the photos: sized for balance
WINDOW_FILLET = 1.0
PIN_R = 1.5
# the locking pin sits in the front lower corner of its window, 0.15 off the outer edge and the end: (y, z) about the axle
_PIN_RAD = PIN_WINDOW[2] - PIN_R - 0.15
PIN_AT = polar(_PIN_RAD, PIN_WINDOW[1] - math.degrees(math.asin((PIN_R + 0.15) / _PIN_RAD)))
PIN_X = (-21.0, -7.0)

# wheel
RIBS, RIB_CUT = 36, (1.0, 1.2)
SPOKES = 3
SPOKE_WINDOW_R, SPOKE_WINDOW_A, SPOKE_WINDOW_IN, SPOKE_WINDOW_FIL = 10.6, 48.0, 4.6, 1.0     # rim arc, its half angle, corner next to the hub
DISH_R, DISH_HUB_R, DISH_T = 12.4, 3.6, 6.0      # dished from the inside only, the outer face is flat

# screws: head style, thread host, stack thickness under the head, recess depth. One table cuts the holes and
# writes the spec's hole records, so the two cannot disagree.
SCREWS = {
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "skirt_r": dict(fastener="M2x10", head="csk", into="tapped", grip=UP_T),
    "skirt_l": dict(fastener="M2x10", head="csk", into="tapped", grip=UP_TL),
    "fork": dict(fastener="M3x8", head="button", into="through", grip=WALL + FORK_TAB_T),
    "stator": dict(fastener="M2x4", head="cap", into="tapped", grip=UP_T, cbore=1.2),
    "hub": dict(fastener="M2x6", head="button", into="tapped", grip=AXLE_FL_T + DISC_T),
    "switch": dict(fastener="M2x6", head="button", into="tapped", grip=0.5),
}


def derive():
    """What follows from the masters above. A sister robot that changes a master of its copy of this module calls it again."""
    global Y_IN, RX, WESC, BATTERY_AT, PACK_Y1, PACK_TOP, BAY_Y1, COVER_FRONT, SKIRT_REAR, LID_PLAN
    Y_IN = Y_NOSE - FORK_TAB_T - WALL    # inside face of the nose wall
    BATTERY_AT = (0.0, BAY_REAR + WALL + PACK_GAP + BATTERY[1] / 2, FLOOR_T + BATTERY[2] / 2 + SLIP)
    RX, WESC = (Pack.of(i, BOARD_YAW).at(*xy, FLOOR_T + tape) for i, xy, tape in ((RX_ID, RX_XY, RX_TAPE), (WESC_ID, WESC_XY, WESC_TAPE)))
    PACK_Y1, PACK_TOP = (BATTERY_AT[k] + BATTERY[k] / 2 for k in (1, 2))
    BAY_Y1 = PACK_Y1 + LEAD_GAP + WALL
    COVER_FRONT = ((COVER_FACE_Y, COVER_LIP_Z), (COVER_FACE_Y, COVER_FACE_Z), (COVER_TOP_Y, ZT + LID_T))      # its front face, (y, z), clear of every weapon
    SKIRT_REAR = ((SKIRT_BACK_Y, SKIRT_Z0), (BAY_Y1 + CLEAR, SKIRT_KNEE_Z))
    edge = WELL_X - WALL + LID_LAP
    (w0, w1, w2), (e0, e1) = LID_WAIST_Y, LID_EAR_Y
    LID_PLAN = ((SLOT_X, BAY_REAR), (BAY_X, BAY_REAR), (BAY_X, Y_REAR), (LID_SIDE_X, Y_REAR), (LID_SIDE_X, w0), (edge, w1),
                (edge, w2), (LID_EAR_X, e0), (LID_EAR_X, e1), (SLOT_X, e1))
    SCREWS["lid"]["grip"] = LID_T + WASHER_T
    SCREWS["fork"]["grip"] = WALL + FORK_TAB_T


derive()
M2_CLR, M2_TAP, M3_CLR = FC.clearance(2) / 2, FC.tap_drill(2) / 2, FC.clearance(3) / 2
HUB_HEAD_K = FC.head(2, "button")[1]


def record(name):
    return hole_plan((0, 0, 0), (0, 0, 1), **SCREWS[name])[1].hole


# ---------------------------------------------------------------- helpers
def pyz(face_or_pts, x0, x1):
    """(y, z) outline extruded along x."""
    s = Polygon(*face_or_pts, align=None) if isinstance(face_or_pts, (list, tuple)) else face_or_pts
    return Plane((x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(s, x1 - x0, dir=(0, 0, 1))


def cy(r, x, y0, y1, z):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)


def cz(r, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def rounded(pts, r):
    return fillet(Polygon(*pts, align=None).vertices(), r)


# ---------------------------------------------------------------- tub
SKIRT_X = SLOT_X + UP_T + CLEAR      # tub slot wall, the upright's skirt hangs in front of it
STEP_L = UP_TL - UP_T                # the left slot wall steps out by the thicker bearing upright


def chassis():
    """Two pods round the weapon slot and the battery bay between them, which stands out behind the pods to stay clear of the weapon.
    Lids, forks, corner blocks and the left slot wall are the robot's own solids."""
    plan = Plan(tuple((x, y, 0.0) for x, y in ((BAY_X, BAY_REAR), (BAY_X, Y_REAR), (WELL_X, Y_REAR), (WELL_X, Y_NOSE), (SLOT_X, Y_NOSE),
                                              (SLOT_X, SLOT_Y1), (SKIRT_X, SLOT_Y1), (SKIRT_X, BAY_Y1))))
    (fx, fy), (rx, ry) = LID_SCREWS
    # the front post runs into the nose wall, which is thicker by the fork tab let into it
    posts = [Post(s * x, y, r, min_gap=gap) for s in (1, -1)
             for x, y, r, gap in ((fx, fy, LID_BOSS_FRONT_R, WALL + FORK_TAB_T), (rx, ry, LID_BOSS_R, WALL))]
    end = BATTERY[0] / 2 + SNUG             # the rear lid posts and what joins them to the bay's side wall hold the pack's ends
    keep = [(-WELL_X, WELL_X, Y_IN, Y_NOSE), *((*sorted((s * end, s * BAY_X)), BAY_REAR, ry + LID_BOSS_R) for s in (1, -1))]
    shell = Shell(plan, WALL, 0.0, FLOOR_T, ZT, tuple(posts), tuple(keep), corner_r=FIL)
    tail = MOTOR_X + N10.tail
    ribs = tuple((tail + d - CRADLE_T / 2, tail + d + CRADLE_T / 2) for d in SADDLES)
    under = AXLE_Z - N10.height / 2
    seat = MotorSeat("motor", N10, MOTOR_X, AXLE_Y, AXLE_Z, ribs, CRADLE_T, SNUG, SLIP, slot_gap=CLEAR, grip=ZT - CRADLE_GAP - under,
                     walls=(MOTOR_X + CHEEK_FROM, WELL_X), stop=Stop.behind(N10, CRADLE_T, 0.0, SLIP))
    body = Pack.of(PACK).at(*BATTERY_AT[:2], FLOOR_T + SLIP)
    low = [Stop(1, PACK_STOP_T / 2, LEAD_GAP, PACK_STOP_Z - body.lo[2], CLEAR, s * x, axis=1) for x in PACK_STOPS_X for s in (1, -1)]
    lid = Lid(plan, ZT + MOTOR_POCKET, ZT + LID_T)      # the lids are lid_r and lid_l: this one says how high the motors may stand
    return Chassis(shell, lid, (seat,), (Cradle("battery", body, (), stops=tuple(low)),), loose=(("receiver", RX), ("weapon esc", WESC)))


def corner_block():
    """Hollow block outside the front of each pod, with the 2 mm wheel guard behind it."""
    cav = rounded(HOLLOW, HOLLOW_FIL)
    hollow = Pos(0, 0, FLOOR_T) * extrude(cav, HOLLOW_H, dir=(0, 0, 1))
    tent = Pos(0, 0, FLOOR_T + HOLLOW_H) * extrude(Polygon(*HOLLOW, align=None), TENT_H, dir=(0, 0, 1), taper=45)
    g = Polygon(*GUARD_YZ, align=None)
    tail = g.vertices().sort_by(lambda v: v.X - v.Y)[0]
    block = pxy(CORNER, 0, ZT) - hollow - tent + pyz(fillet(tail, GUARD_TAIL_R), *GUARD_X)
    n = Vector(Y_NOSE - CORNER_SIDE_Y, GUARD_X[1] - CORNER_NOSE_X, 0).normalized()
    mid = Vector((GUARD_X[1] + CORNER_NOSE_X) / 2, (Y_NOSE + CORNER_SIDE_Y) / 2, PORTHOLE_Z)
    return block - Plane(mid - n * WALL, z_dir=n) * Cylinder(PORTHOLE_R, 2 * WALL + 2)


def wedge72(tip):
    """Nose corner of the AWS 72 build: a pyramid from the full-height corner down to a point at the underside."""
    corner = bx(WELL_X - WALL, WEDGE72_X, WEDGE72_Y0, Y_NOSE, 0, ZT)
    face = corner.faces().sort_by(lambda f: f.center().X)[-1]
    return corner + loft([face, Vertex(*tip, 0)])


def skirt_boss(x, y, z, length=SKIRT_BOSS_L):
    """Boss behind the slot wall and a pad in front of it that the skirt clamps against."""
    r = SKIRT_BOSS_R
    return cx(r, x - CLEAR, x + length, y, z) + bx(x + 0.5, x + length, y - r, y + r, 0.5, z)


def tub():
    return tub_with(both(corner_block()))


def tub_aws72():
    return tub_with(wedge72(WEDGE72_TIP_R) + flip(wedge72(WEDGE72_TIP_L)))


def slot_walls(body):
    """The slot's left wall steps out by the thicker upright; both walls get the bosses of the skirt screws."""
    x = SKIRT_X + STEP_L
    body = body - bx(-x, -SLOT_X, BAY_Y1, SLOT_Y1, -1, ZT + 1) + bx(-x - WALL, -x, BAY_Y1 - WALL, Y_IN + 0.5, 0, ZT)
    for y, z in SKIRT_SCREWS:
        body = body + skirt_boss(SKIRT_X, y, z) + flip(skirt_boss(x, y, z, SKIRT_BOSS_L - STEP_L))
    return body


def tub_with(corners):
    reach = SKIRT_X + SKIRT_BOSS_L + 1
    # the fork tabs' recess in the nose, bolt and screw holes; the bay's front wall stops short of the weapon
    side = [bx(FORK_TAB_X[0] - SNUG, FORK_TAB_X[1] + SNUG, Y_NOSE - FORK_TAB_T, Y_NOSE + 1, -1, ZT + 1),
            *(cy(M3_CLR, x, Y_IN - 1, Y_NOSE, FORK_BOLT_Z) for x in FORK_BOLTS),
            *(cz(M2_TAP, x, y, ZT - SCREW_DEPTH, ZT + 1) for x, y in LID_SCREWS),
            *(cx(M2_TAP, SLOT_X, reach, y, z) for y, z in SKIRT_SCREWS)]
    cuts = [*side, *(flip(c) for c in side), bx(-SLOT_X, SLOT_X, BAY_Y1 - WALL - 0.5, BAY_Y1 + 1, BAY_FRONT_Z, ZT + 1)]
    return chassis().tub(adds=[corners], cuts=cuts, finish=slot_walls)


SCREW_DEPTH = 7.5


# ---------------------------------------------------------------- lids with upright + horn
def upright_face():
    """(y, z) outline: horn, saddle, ramp up to the bearing circle, skirt down inside the slot."""
    c, h = Vector(WPN_Y, WPN_Z), HORN
    arc = [c + Vector(*polar(UPRIGHT_R, a)) for a in UPRIGHT_ARC]
    heel, shelf = (HORN_HEEL_Y, ZT), (SKIRT_REAR[1][0], ZT)
    line = [arc[2], *SKIRT_FRONT, *SKIRT_REAR, shelf, heel, h["back"]]
    return make_face([Spline(h["back"], h["belly"], h["tip"], tangents=HORN_TANGENTS[0]), Line(h["tip"], h["tip2"]),
                      Spline(h["tip2"], h["neck"], h["saddle"], tangents=HORN_TANGENTS[1]), Line(h["saddle"], arc[0]),
                      ThreePointArc(*arc)] + [Line(a, b) for a, b in zip(line, line[1:])])


def lid_blank(x1):
    s = pxy(LID_PLAN, ZT, ZT + LID_T) + pyz(upright_face(), SLOT_X, x1)
    rib = pyz([(0, ZT + 0.5), (RIB_L, ZT + 0.5), (RIB_L, ZT + LID_T + 0.5), (0, ZT + LID_T + RIB_H)], -RIB_T / 2, RIB_T / 2)
    s += Pos(x1 - 0.5, RIB_Y, 0) * Rot(0, 0, RIB_ANGLE) * rib
    foot = Polygon((x1 - SNUG, ZT + 0.5), (x1 + FOOT, ZT + 0.5), (x1 + FOOT, ZT + LID_T), (x1 - SNUG, ZT + LID_T + FOOT), align=None)
    y0, y1 = HORN_HEEL_Y + 0.5, SKIRT_FRONT[1][0] + 0.5
    s += extrude(Plane((0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * foot, y1 - y0, dir=(0, 1, 0))
    # pocket that holds the gearmotor down in its cradle
    half = N10.width / 2 + CLEAR
    s -= bx(MOTOR_X + N10.tail - CLEAR, MOTOR_FACE_X + CLEAR, AXLE_Y - half, AXLE_Y + half, ZT - 1, ZT + MOTOR_POCKET)
    for x, y in LID_SCREWS:
        s += cz(LID_WASHER_R, x, y, ZT, ZT + LID_T)
        s -= cz(M2_CLR, x, y, ZT - 1, ZT + RIB_H)
    return s


def skirt_holes(s, x1, side):
    rec = record(f"skirt_{side}")
    h = rec["csk_depth"]
    for y, z in SKIRT_SCREWS:
        s -= cx(M2_CLR, SLOT_X - 1, x1 + 1, y, z)
        s -= Pos(SLOT_X + h / 2, y, z) * Rot(0, 90, 0) * Cone(rec["csk_d"] / 2, M2_CLR, h)
    return s


def lid_r():
    x1 = SLOT_X + UP_T
    s = skirt_holes(lid_blank(x1), x1, "r") - cx(BASE_HUB_R, SLOT_X - 1, x1 + 1, WPN_Y, WPN_Z)
    rec = record("stator")
    for dy, dz in STATOR_HOLES:
        s -= cx(M2_CLR, SLOT_X - 1, x1 + 1, WPN_Y + dy, WPN_Z + dz)
        s -= cx(rec["cbore_d"] / 2, x1 - rec["cbore_depth"], x1 + 2 * rec["cbore_depth"], WPN_Y + dy, WPN_Z + dz)
    # phase-lead port: window in the upright, slot in the lid behind it
    s -= pyz(rounded(PORT_YZ, PORT_FIL), SLOT_X - 1, x1 + PORT_L)
    return s - bx(x1, x1 + PORT_L, PORT_YZ[5][0], PORT_YZ[4][0], ZT - 1, ZT + LID_T + FOOT)


def lid_l():
    """Drawn on the right, then mirrored."""
    x1 = SLOT_X + UP_TL
    s = skirt_holes(lid_blank(x1), x1, "l") - cx(BEAR["ro"], SLOT_X - 1, x1 + 1, WPN_Y, WPN_Z)
    (sx, sy), (bx_, by_) = SWITCH_AT, SWITCH_BODY
    s -= bx(sx - bx_ / 2, sx + bx_ / 2, sy - by_ / 2, sy + by_ / 2, ZT - 1, ZT + LID_T + 1)
    for d in (-SWITCH_PITCH / 2, SWITCH_PITCH / 2):
        s += cz(SWITCH_BOSS_R, sx, sy + d, ZT + LID_T - SWITCH_BOSS_H, ZT + 0.5)
        s -= cz(M2_TAP, sx, sy + d, ZT + LID_T - SWITCH_BOSS_H - 1, ZT + LID_T + 1)
    py, pz, r = WPN_Y + PIN_AT[0], WPN_Z + PIN_AT[1], PIN_R + SNUG
    # finger room along the pin; where it would leave only a sliver of the gusset's back it takes that too
    back, gusset = py - r, RIB_Y - RIB_T / 2
    if 0 < back - gusset < WALL:
        back = gusset - SNUG
    s -= cx(r, SLOT_X - 1, x1 + 1, py, pz) + bx(x1, -PIN_X[0] + 1, back, py + r, ZT + LID_T, pz + 2 * r)
    return flip(s)


# ---------------------------------------------------------------- forks
def fork():
    """One printed fork: bolt tab let into the nose, flat-sided tapering prong. Centred on FORK_X."""
    tab = bx(FORK_TAB_X[0] - FORK_X, FORK_TAB_X[1] - FORK_X, Y_NOSE - FORK_TAB_T, Y_NOSE, 0, ZT)
    s = tab + pyz(PRONG, -FORK_T / 2, FORK_T / 2)
    root = [e for e in s.edges().filter_by(GeomType.LINE) if e.length > ZT / 2 and abs(e.center().Y - Y_NOSE) < SNUG
            and abs(abs(e.center().X) - FORK_T / 2) < SNUG]
    s = fillet(root, FORK_ROOT_R)
    for x in FORK_BOLTS:
        s -= cy(M3_CLR, x - FORK_X, Y_IN, Y_NOSE + 2, FORK_BOLT_Z)
    return s


# ---------------------------------------------------------------- weapon
def disc():
    """One 3 mm waterjet plate: four hooked teeth in front, a windowed tail that balances them. Axis x, centred."""
    def turn(p, k):
        r, a = math.hypot(*p), math.degrees(math.atan2(p[1], p[0]))
        return polar(r, a - k * TOOTH_PITCH)
    tips = [turn(HOOK[-1], k) for k in range(TEETH)]
    corners = [turn(HOOK_BACK[0], k) for k in range(TEETH)]
    edges = [Spline(*TAIL_TOP, *HOOK), Line(TAIL_UNDER[-1], TAIL_TOP[0]), Spline(corners[-1], *TAIL_UNDER)]
    edges += [Line(t, c) for t, c in zip(tips, corners)]
    edges += [Spline(corners[k], turn(HOOK_BACK[1], k), *(turn(p, k + 1) for p in HOOK)) for k in range(TEETH - 1)]
    s = make_face(edges) - Circle(DISC_BORE_R) - PolarLocations(BELL_PCD_R, 4, start_angle=45) * Circle(M2_CLR)
    s -= rounded(TAIL_WINDOW, WINDOW_FILLET)
    for w in WINDOWS:
        s -= window(*w)
    return Plane((-DISC_T / 2, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(s, DISC_T, dir=(0, 0, 1))


def window(a0, a1, r1):
    r0, am = WINDOW_R0, (a0 + a1) / 2
    f = make_face([ThreePointArc(polar(r1, a0), polar(r1, am), polar(r1, a1)), Line(polar(r1, a1), polar(r0, a1)),
                   ThreePointArc(polar(r0, a1), polar(r0, am), polar(r0, a0)), Line(polar(r0, a0), polar(r1, a0))])
    return fillet(f.vertices(), WINDOW_FILLET)


def axle():
    """One turned part: flange, undercut beside the screw heads, bearing shoulder, 5 mm journal. The flange's inboard face
    is at x = 0, the journal runs towards -x."""
    race = AXLE_FL_X - (BEAR_X0 + BEAR["w"])       # flange face to the inner race
    neck = AXLE_FL_T + HUB_HEAD_K + CLEAR
    s = cx(AXLE_FL_R, -AXLE_FL_T, 0, 0, 0) + cx(AXLE_NECK_R, -neck, 0, 0, 0) + cx(AXLE_SHOULDER_R, -race, -neck, 0, 0)
    s += cx(AXLE_R, AXLE_END_X - AXLE_FL_X, 0, 0, 0)
    s -= cx(MOTOR_SHAFT_R, -MOTOR_SHAFT_IN, 1, 0, 0)
    for y, z in HUB_SCREWS:
        s -= cx(M2_CLR, -AXLE_FL_T - 1, 1, y, z)
    return s


HUB_SCREWS = [polar(BELL_PCD_R, 45 + 90 * k) for k in range(4)]


def bearing():
    """Flanged ball bearing, x = 0 at the flange's outer face, body towards +x."""
    b = BEAR
    return cx(b["flange_r"], 0, b["flange_t"], 0, 0) + cx(b["ro"], 0, b["w"], 0, 0) - cx(b["ri"], -1, b["w"] + 1, 0, 0)


def shim():
    return cx(SHIM_R, 0, SHIM_T, 0, 0) - cx(AXLE_R, -1, 1, 0, 0)


# ---------------------------------------------------------------- washer, wheel, cover
def washer():
    return cz(WASHER_R, 0, 0, 0, WASHER_T) - cz(M2_CLR, 0, 0, -1, 1)


def wheel():
    """Printed TPU wheel, axis x, outer face at +x: grip ribs, flat face with three leaf windows, D-bore pushed on the 3 mm shaft."""
    rim = [polar(SPOKE_WINDOW_R, a) for a in (-SPOKE_WINDOW_A, 0, SPOKE_WINDOW_A)]
    hub = (SPOKE_WINDOW_IN, 0)
    leaf = make_face([ThreePointArc(*rim), Line(rim[-1], hub), Line(hub, rim[0])])
    leaf = fillet(leaf.vertices(), SPOKE_WINDOW_FIL)
    c = Circle(WHEEL_R) - PolarLocations(WHEEL_R, RIBS) * Rectangle(*RIB_CUT) - PolarLocations(0, SPOKES) * leaf
    s = Rot(0, 90, 0) * extrude(c, WHEEL_W / 2, both=True)
    a, b = -WHEEL_W / 2 - 1, -WHEEL_W / 2 + DISH_T
    s -= cx(DISH_R, a, b, 0, 0) - cx(DISH_HUB_R, a, b, 0, 0)
    r = N10.shaft_r
    return s - (cx(r, -WHEEL_W, WHEEL_W, 0, 0) - bx(-WHEEL_W, WHEEL_W, -r, r, N10.flat, 2 * r))


def cover():
    """Closed top and front lip over the pack, hollow between the ribs. The part below the lids is wider and trapped under them."""
    y0, top, under = BAY_REAR + WALL + SNUG / 2, ZT + LID_T, ZT - SNUG / 2
    pack_y, pack_z = PACK_Y1 + SNUG, PACK_TOP + SNUG
    s = pyz([(y0, COVER_LIP_Z), *COVER_FRONT, (y0, top)], -COVER_END, COVER_END)
    for k in (-1, 1):
        s -= bx(*sorted((k * COVER_X, k * (COVER_END + 1))), y0 - 1, BAY_Y1, under, top + 1)
    s += bx(-COVER_X, COVER_X, BAY_REAR, y0 + 1, ZT + SNUG / 2, top)
    s -= bx(-COVER_END - 1, COVER_END + 1, y0 - 1, pack_y, 0, pack_z)
    for k in (-1, 1):       # end tabs, up against the bay's front wall
        s += bx(*sorted((k * COVER_TAB_X, k * COVER_END)), pack_y, BAY_Y1 - WALL - COVER_FIT, COVER_LIP_Z, under)
    yh = y0 + COVER_T
    hollow = pyz([(yh, pack_z - 1), (pack_y, pack_z - 1), (pack_y, pack_z), (COVER_HOLLOW_Y1, top - COVER_T), (yh, top - COVER_T)],
                 -COVER_X + COVER_T, COVER_X - COVER_T)
    for x in COVER_RIBS:
        hollow -= bx(x - COVER_RIB_T / 2, x + COVER_RIB_T / 2, y0, BAY_Y1, 0, top)
    return s - hollow


PARTS = {f.__name__: f for f in (tub, tub_aws72, lid_r, lid_l, fork, disc, axle, bearing, shim, washer, wheel, cover)}


def build(part):
    s = PARTS[part]()
    sol = s.solids()
    if len(sol) != 1:
        raise ValueError(f"{part}: {len(sol)} solids, volumes {[round(x.volume, 1) for x in sol]}")
    return sol[0]


if __name__ == "__main__":
    import sys
    import time
    for k in sys.argv[1:] or PARTS:
        t = time.time()
        try:
            b = build(k)
            bb = b.bounding_box()
            print(f"{k:8s} vol {b.volume:8.0f} valid {b.is_valid} {tuple(round(v, 1) for v in bb.min)} {tuple(round(v, 1) for v in bb.max)} {time.time() - t:.1f}s")
        except Exception as ex:  # noqa: BLE001
            print(k, "FAIL", type(ex).__name__, ex)
