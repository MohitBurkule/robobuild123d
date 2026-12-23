"""Vector: masters and made parts (build123d). Units mm.

Sizes come from a camera solve on the one photo (reference/cameras.json, MEASURED.md), scaled on the M2 lid screw heads.
Frame: x across (robot right = +x, the belt side, near side in the photo), y forward from the wheel axle, z up from the
floor; make_spec.py moves everything down by the wheel radius so the axle sits at z = 0.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Circle, Cone, Cylinder, Plane, PolarLocations, Polygon, Pos, Rectangle, Rot,
                       extrude, fillet, mirror)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from robot.cad import fastener_catalog as FC  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402

# ---------------------------------------------------------------- masters
CLEAR = 0.25                     # printed running or drop-in fit, per side
SNUG = 0.15                      # printed locating fit, per side
WALL, FLOOR_T, LID_T = 1.6, 1.0, 1.3
LID_FIL = 0.8                    # lid corners, where the side steps in by one wall
FIL = 1.5                        # inside corners in plan

WHEEL_R = 15.6
ZA = 0.8                         # underside of the skins and forks
TONGUE_T = 2.4                   # skin tongue under the tub
ZB = ZA + TONGUE_T               # underside of the tub
ZF = ZB + FLOOR_T                # tub floor, top
ZT = 26.6                        # top of tub rim and lid
ZL = ZT - LID_T                  # underside of the lid
W_OUT = 31.6                     # half width of the white tub
W_IN = W_OUT - WALL
SKIN_T = 1.4
SKIN_X = W_OUT + SKIN_T          # half width over the amber skins
Y_REAR, Y_FRONT = -6.7, 61.4     # tub, outer faces
FLOOR_Y1 = 66.0

# weapon
AY, AZ = 90.0, 29.8              # weapon axle
UP_T = 3.6                       # upright thickness
UP_IN = W_OUT - UP_T
UP_Y0 = 38.0                     # the uprights are separate plates from here forward, printed flat
PHI = 40.5                       # tooth angle in the photo
TOOTH, TOOTH_T, TOOTH_GAP = 13.5, 2.0, 1.5
TOOTH_X1 = 16.8                  # right edge of the first tooth
TOOTH_FACE_R = 25.8              # outer face from the axis
SEAT_R = TOOTH_FACE_R - TOOTH_T
LOBE_W, LEDGE_W, LEDGE_DROP = 14.4, 2.0, 1.5
HUB_R = 11.2
JOINT_X = 17.4                   # drum to pulley face
SHAFT_R = 2.5
BEAR = dict(code="MF85ZZ", ri=2.5, ro=4.0, w=2.5, flange_r=4.6, flange_t=0.6)
SHIM_T, SHIM_R = 0.5, 3.0
ROT_END = UP_IN - SHIM_T - BEAR["flange_t"]      # end faces of drum and pulley

# belt drive
BELT_CS, BELT_ID = 2.0, 45.0     # stock O-ring
BELT_X = 22.4
R_BIG, R_SMALL = 15.0, 6.5       # pulley radii = belt centre line
MY, MZ = 50.0, 17.0              # weapon motor axis
BAY_X0, BAY_WALL = 0.6, 2.2      # motor mount wall: right face, thickness
BAY_Y0 = 39.5
MOTOR_BASE, MOTOR_FACE = -6.0, 6.0      # catalogue frame
MOTOR_X = BAY_X0 - MOTOR_BASE
BELL_X = MOTOR_X + MOTOR_FACE
BASE_PCD, BELL_PCD = 9.0, 5.0
SPUL_X1 = 25.6
SPUL_WEB, SPUL_BORE = 4.0, 4.7      # the web is as thick as the motor's shaft stub, so the screw heads sit past it
BPUL_WEB, BPUL_RIM_IN, BPUL_BOSS = 3.0, 11.7, 6.2
JOIN_R, JOIN_ANG = 8.8, (0.0, 120.0, 240.0)     # drum to pulley screws, world angles at rest
SPIG_R, SPIG_L = 6.0, 1.5
PIN_R, PIN_AT = 1.5, (-9.9, -8.4)               # lock pin, (y, z) from the axle: left upright into the rear lobe
PIN_IN = -20.5
CORE_R, CORE_X = 9.0, (-20.0, 10.5)             # hollow core of the drum

# horns
CSK_DEEPER = 0.2                # the M3 head is 1.7 mm high, a little more than the plain cone
HORN_T = 2.0
HORN = ((77.6, 57.2), (81.9, 51.7), (97.4, 37.0), (98.0, 32.5), (96.0, 25.4), (93.4, 22.4), (83.4, 20.8), (82.0, 22.8), (83.0, 28.5),
        (84.6, 34.0), (75.1, 55.0))
HORN_SLOT = ((82.4, 46.6), (87.1, 36.6), (91.6, 38.1))
HORN_SCREWS = ((94.2, 34.6), (85.8, 24.4))
HORN_TIP_R, HORN_R, SLOT_R = 1.6, 1.0, 0.8

# upright (y, z) and skin outlines
UP_BOTTOM, UP_NOSE = (84.6, ZB), (93.4, ZB + 8.8)
UPRIGHT = ((UP_Y0, ZB), UP_BOTTOM, UP_NOSE, (102.8, 43.2), (Y_FRONT + 0.4, ZT), (UP_Y0, ZT))
UP_R_TOP, UP_R_NOSE = 5.0, 2.0
SKIN_Y0, SKIN_TOP = 16.4, 25.4
SKIN_KNEE, SKIN_NOSE, TIP_Y, TIP_T = 63.4, (93.2, 10.9), 107.0, 0.9
FORK_IN = 27.4                   # inner face of fork and tongue
GUARD_X, GUARD_R, GUARD_FRONT = 37.9, WHEEL_R + 1.5, 36.0

# drive: N10 lying with its 10 mm side along y
N10_L, N10_W, N10_H = 22.5, 10.0, 12.0
N10_FACE = 11.25                 # gearbox face in the catalogue frame
N10_BOSS_R, N10_SHAFT_R, N10_FLAT = 2.0, 1.5, 1.0
DRIVE_X = W_IN - SNUG - N10_FACE
CRADLE_T = 1.4
WHEEL_X, WHEEL_W = 36.0, 6.8
RIM_R, RIM_IN, BAR_W, BOSS_R = 12.4, 10.2, 5.4, 3.4
PEG_R, PEG_L, PEG_ANG = 1.5, 3.4, (141.0, 231.0, 321.0)
RIBS, RIB_CUT = 40, (0.9, 1.0)

BATTERY = (36.0, 18.0, 11.0)
BATTERY_AT = (0.0, 18.0, ZF + BATTERY[2] / 2 + 0.1)

# lid
EAR_R = 2.9
LID_REAR, LID_RF, LID_LF = (25.5, -8.9), (32.8, 34.0), (-15.3, 56.4)
POST_H = 8.0
NAME_AT, NAME_PITCH, INLAY_T, INLAY_KEY = (-21.8, 18.0), 6.1, 0.5, 0.15
LETTER_W, LETTER_H, STROKE = 4.7, 8.0, 1.7
PANEL = ((-4.4, 10.8), (27.4, 36.2))

# rear switch
SW_Z, SW_BODY, SW_PITCH = 6.7, (11.0, 6.2), 15.0          # under the gearmotors
SW_BOSS_R, SW_BOSS_L = 2.3, 5.6

SKIN_SCREWS = (24.0, 70.0, 80.0)          # y, from below through the tongue
SKIN_SCREW_X = 29.7

UP_SCREWS = ((40.4, 8.0), (40.4, 22.0), (63.2, 6.6))     # (y, z), upright plates to the tub, hidden under the skins
UP_BLOCK_L = 6.5
BELT_ROOM = 1.1                                           # air round the belt where it passes the blocks
UP_WINDOW = (61.0, 75.0, 11.5, 21.5)                      # (y0, y1, z0, z1) lightening window, hidden by the skin
INS_R, INS_L = 1.6, 3.0                                   # M2 heat-set insert

SCREWS = {
    "plate": dict(fastener="M2x10", head="csk", into="tapped", grip=UP_T),
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "skin": dict(fastener="M2x8", head="csk", into="tapped", grip=TONGUE_T),
    "horn": dict(fastener="M2x6", head="button", into="insert", grip=HORN_T + UP_T - INS_L),
    "axle": dict(fastener="M3x8", head="button", into="tapped", grip=HORN_T),
    "base": dict(fastener="M2x4", head="button", into="tapped", grip=BAY_WALL),
    "bell": dict(fastener="M2x6", head="button", into="tapped", grip=SPUL_WEB),
    "join": dict(fastener="M2x10", head="button", into="tapped", grip=BPUL_WEB),
    "tooth": dict(fastener="M3x10", head="csk", into="tapped", grip=TOOTH_T),
    "switch": dict(fastener="M2x6", head="button", into="tapped", grip=0.5),
}
M2_CLR, M2_TAP, M3_CLR = FC.clearance(2) / 2, FC.tap_drill(2) / 2, FC.clearance(3) / 2


def record(name):
    return hole_plan((0, 0, 0), (0, 0, 1), **SCREWS[name])[1].hole


def screw_len(name):
    return FC.parse(SCREWS[name]["fastener"]).length


# ---------------------------------------------------------------- helpers
def bx(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def pxy(pts, z0, z1, r=0.0):
    s = Polygon(*pts, align=None)
    return Pos(0, 0, z0) * extrude(fillet(s.vertices(), r) if r else s, z1 - z0, dir=(0, 0, 1))


def pyz(f, x0, x1):
    s = Polygon(*f, align=None) if isinstance(f, (list, tuple)) else f
    return Plane((x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(s, x1 - x0, dir=(0, 0, 1))


def cx(r, x0, x1, y=0.0, z=0.0):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def cy(r, x, y0, y1, z):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)


def cz(r, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def flip(s):
    return mirror(s, about=Plane.YZ)


def both(s):
    return s + flip(s)


def polar(r, deg):
    return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))


def near(sk, pt, r):
    """Round the one corner of a sketch nearest to pt."""
    v = min(sk.vertices(), key=lambda q: math.hypot(q.X - pt[0], q.Y - pt[1]))
    return fillet(v, r)


# ---------------------------------------------------------------- white tub
def upright_face():
    s = near(Polygon(*UPRIGHT, align=None), UPRIGHT[3], UP_R_TOP)
    return near(s, UP_NOSE, UP_R_NOSE)


def cavities():
    """Plan of the closed compartment (drive, pack, weapon ESC) and of the open motor bay."""
    y0, y1 = Y_REAR + WALL, Y_FRONT - WALL
    xm, yb = BAY_X0 - BAY_WALL, BAY_Y0 - WALL
    rear = pxy([(-W_IN, y0), (W_IN, y0), (W_IN, yb), (-W_IN, yb)], ZF, ZT + 1, FIL)
    # the gearbox corners reach into the corners of the rear compartment
    rear += both(cz(1.0, W_IN - 0.6, y0 + 0.6, ZF + 2, ZT + 1))
    front = pxy([(-UP_IN - 5, yb - 9), (xm, yb - 9), (xm, y1), (-UP_IN - 5, y1)], ZF, ZT + 1, FIL)
    bay = pxy([(BAY_X0, BAY_Y0), (UP_IN + 5, BAY_Y0), (UP_IN + 5, FLOOR_Y1 + 20), (BAY_X0, FLOOR_Y1 + 20)], ZF, ZT + 20, FIL)
    return rear, front, bay


def cradle():
    """Pedestal, front rib and end stop of the right gearmotor; the lid ribs close the top."""
    x0, x1 = DRIVE_X + N10_FACE - N10_L, W_IN + 0.5
    zb, half = WHEEL_R - N10_H / 2 - SNUG / 2, N10_W / 2 + SNUG
    s = bx(x0 + 8, x1, half, half + CRADLE_T, ZF - 0.5, WHEEL_R + 2)
    s += bx(x1 - 10, x1 - 10 + CRADLE_T, Y_REAR + WALL - 0.5, half + 0.5, ZF - 0.5, zb)
    s += bx(x0 + 8, x0 + 8 + CRADLE_T, Y_REAR + WALL - 0.5, half + 0.5, ZF - 0.5, zb)
    return s + bx(x0 - SNUG - CRADLE_T, x0 - SNUG, 0.8, half + 0.5, ZF - 0.5, WHEEL_R - 4)


def pack_stops():
    """Low ribs round the pack."""
    (x, y, _), (l, w, _) = BATTERY_AT, BATTERY
    s = None
    for k in (-1, 1):
        xe = k * (l / 2 + SNUG)
        r = bx(*sorted((xe, xe + k * CRADLE_T)), y - 5, y + 5, ZF - 0.5, ZF + 6)
        for yy in (y - w / 2 - SNUG - CRADLE_T, y + w / 2 + SNUG):
            r += bx(*sorted((k * 4.0, k * 8.0)), yy, yy + CRADLE_T, ZF - 0.5, ZF + 4)
        s = r if s is None else s + r
    return s


def lid_posts():
    pilot = screw_len("lid") - LID_T + 0.5
    s = both(cz(EAR_R, *LID_REAR, ZB, ZL) + bx(LID_REAR[0] - EAR_R, LID_REAR[0] + EAR_R, LID_REAR[1], Y_REAR + 0.5, ZB, ZL))
    x, y = LID_RF
    s += cz(EAR_R, x, y, ZL - POST_H, ZL) + Pos(x, y, ZL - POST_H - 2.4) * Cone(0.5, EAR_R, 4.8, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    x, y = LID_LF
    lf = cz(EAR_R, x, y, ZF, ZL) + bx(x - EAR_R, x + EAR_R, y, Y_FRONT - 0.5, ZF, ZL)
    run = Y_FRONT - WALL - y + EAR_R
    s += lf & pyz([(Y_FRONT, ZL - POST_H - run), (Y_FRONT - WALL, ZL - POST_H - run), (Y_FRONT - WALL - run, ZL - POST_H), (Y_FRONT - WALL - run, ZL), (Y_FRONT, ZL)], x - 9, x + 9)
    return s, [(k * LID_REAR[0], LID_REAR[1]) for k in (-1, 1)] + [LID_RF, LID_LF], pilot


def plate_blocks():
    """Corner blocks the upright plates are screwed to, and their pilot holes (right side)."""
    y = UP_SCREWS[0][0]
    back = bx(UP_IN - UP_BLOCK_L, UP_IN, BAY_Y0 - WALL, y + 2.4, ZF - 0.5, ZL)
    back -= cx(R_SMALL + BELT_CS / 2 + BELT_ROOM, 0, SPUL_X1 + BELT_ROOM, MY, MZ)
    y, z = UP_SCREWS[2]
    lip = bx(UP_IN - UP_BLOCK_L, UP_IN, y - 2.8, y + 2.8, ZF - 0.5, z + 2.4)
    holes = None
    for y, z in UP_SCREWS:
        h = cx(M2_TAP, W_OUT - screw_len("plate") - 0.5, W_OUT, y, z)
        holes = h if holes is None else holes + h
    return back + lip, holes


def tub():
    rear, front, bay = cavities()
    outer = bx(-W_OUT, W_OUT, Y_REAR, UP_Y0, ZB, ZT) + bx(-UP_IN, UP_IN, UP_Y0 - 1, Y_FRONT, ZB, ZT) + bx(-UP_IN, UP_IN, Y_FRONT - 1, FLOOR_Y1, ZB, ZF)
    s = outer - rear - front - bay
    # the motor bay's back wall
    s += bx(BAY_X0 - BAY_WALL, UP_IN, BAY_Y0 - WALL, BAY_Y0, ZF - 0.5, ZT)
    blocks, pilots = plate_blocks()
    s += both(blocks)
    posts, pts, pilot = lid_posts()
    keep = bx(-60, 60, -30, 90, ZB, ZL)
    skin_boss = both((cz(2.8, SKIN_SCREW_X, SKIN_SCREWS[0], ZF - 0.5, ZF + 6) + bx(SKIN_SCREW_X, W_IN + 0.5, SKIN_SCREWS[0] - 2.8, SKIN_SCREWS[0] + 2.8, ZF - 0.5, ZF + 6))
                     & bx(0, W_OUT, 0, 60, 0, 40))
    s += (posts & keep) + both(cradle()) + pack_stops() + skin_boss
    # switch bosses on the rear wall
    for k in (-1, 1):
        x = k * SW_PITCH / 2
        s += (cy(SW_BOSS_R, x, Y_REAR, Y_REAR + SW_BOSS_L, SW_Z) + bx(x - SW_BOSS_R, x + SW_BOSS_R, Y_REAR + 0.5, Y_REAR + SW_BOSS_L, ZF - 0.5, SW_Z))
        s -= cy(M2_TAP, x, Y_REAR - 1, Y_REAR + SW_BOSS_L + 1, SW_Z)
    s -= bx(-SW_BODY[0] / 2, SW_BODY[0] / 2, Y_REAR - 1, Y_REAR + SW_BOSS_L + 1, SW_Z - SW_BODY[1] / 2, SW_Z + SW_BODY[1] / 2)
    # lid: pilots, and notches in the rim for the ears
    for x, y in pts:
        s -= cz(M2_TAP, x, y, ZL - pilot, ZL + 1)
    s -= both(bx(LID_REAR[0] - EAR_R - SNUG, LID_REAR[0] + EAR_R + SNUG, LID_REAR[1] - 5, Y_REAR + WALL + 1, ZL, ZT + 1))
    s -= bx(W_IN - 2, 60, LID_RF[1] - EAR_R - SNUG, LID_RF[1] + EAR_R + SNUG, ZL, ZT + 1)
    # gearmotor boss slots, open to the top
    r = N10_BOSS_R + CLEAR
    s -= both(cx(r, W_IN - 1, W_OUT + 1, 0, WHEEL_R) + bx(W_IN - 1, W_OUT + 1, -r, r, WHEEL_R, ZT + 1))
    # weapon motor: base screws, driver window in the left wall, phase leads through the bay's back wall
    for a in BASE_ANG:
        y, z = polar(BASE_PCD / 2, a)
        s -= cx(M2_CLR, BAY_X0 - BAY_WALL - 1, BAY_X0 + 1, MY + y, MZ + z)
    s -= cx(2.2, BAY_X0 - BAY_WALL - 1, BAY_X0 + 1, MY, MZ)
    s -= bx(BAY_X0 - BAY_WALL - 1, BAY_X0 + 1, BAY_Y0 + 0.6, BAY_Y0 + 3.8, MZ - 3.2, MZ + 3.2)
    s -= both(pilots)
    return s - both(cz(M2_TAP, SKIN_SCREW_X, SKIN_SCREWS[0], ZB - 1, ZA + screw_len("skin") + 0.5))


# ---------------------------------------------------------------- uprights: 3.6 mm nylon plates, printed flat
def upright_r():
    s = pyz(upright_face(), UP_IN, W_OUT)
    s -= cx(SHAFT_R + 0.05, 0, 50, AY, AZ)
    s -= cx(BASE_PCD / 2 + 2.2, 0, 50, MY, MZ)               # driver window for the motor's screws
    y0, y1, z0, z1 = UP_WINDOW
    w = Polygon((y0, z0), (y1, z0), (y1, z1), (y0, z1), align=None)
    s -= pyz(fillet(w.vertices(), FIL), 0, 50)
    for y, z in HORN_SCREWS:
        s -= cx(M2_CLR, 0, 50, y, z) + cx(INS_R, UP_IN - 1, UP_IN + INS_L, y, z)
    rec = record("plate")
    h = rec["csk_depth"]
    for y, z in UP_SCREWS:
        s -= cx(M2_CLR, 0, 50, y, z) + Pos(W_OUT - h / 2, y, z) * Rot(0, 90, 0) * Cone(M2_CLR, rec["csk_d"] / 2, h)
    for y in SKIN_SCREWS[1:]:
        s -= cz(M2_TAP, SKIN_SCREW_X, y, ZB - 1, ZA + screw_len("skin") + 0.5)
    return s


def upright_l():
    return flip(upright_r()) - cx(PIN_R + SNUG, -W_OUT - 1, -UP_IN + 1, AY + PIN_AT[0], AZ + PIN_AT[1])


BASE_ANG = tuple(45 + 90 * k for k in range(4))


# ---------------------------------------------------------------- amber skins with the forks
def skin_r():
    slope = [(SKIN_KNEE, SKIN_TOP), SKIN_NOSE, (TIP_Y, ZA + TIP_T), (TIP_Y, ZA)]
    side = near(Polygon((SKIN_Y0, ZA), (SKIN_Y0, SKIN_TOP), *slope, align=None), (SKIN_KNEE, SKIN_TOP), 6.0)
    s = pyz(side, W_OUT, SKIN_X)
    fork = [(SKIN_Y0 + 2, ZA), (SKIN_Y0 + 2, ZB), UP_BOTTOM, (UP_BOTTOM[0] + SKIN_NOSE[1] - ZB, SKIN_NOSE[1]), SKIN_NOSE, (TIP_Y, ZA + TIP_T), (TIP_Y, ZA)]
    s += pyz(fork, FORK_IN, SKIN_X)
    # wheel guard: flares out in plan, hollowed by the wheel's circle
    flare = pxy([(W_OUT, SKIN_Y0 - 14), (GUARD_X, SKIN_Y0 - 14), (GUARD_X, SKIN_Y0 + 4), (SKIN_X, GUARD_FRONT), (W_OUT, GUARD_FRONT)], ZA, SKIN_TOP)
    s = s + (flare - pyz(Pos(GUARD_R * 0, WHEEL_R) * Circle(GUARD_R), W_OUT - 1, GUARD_X + 1)) - bx(W_OUT - 6, 50, -20, 10.5, -5, 60)
    s = s - pyz(Pos(0, WHEEL_R) * Circle(GUARD_R), W_OUT - 1, GUARD_X + 1)
    # hollow behind the flare
    pocket = pxy([(W_OUT - 1, SKIN_Y0 + 5), (GUARD_X - 2.6, SKIN_Y0 + 5), (SKIN_X - 1.8, GUARD_FRONT - 5), (W_OUT - 1, GUARD_FRONT - 5)], ZB, SKIN_TOP - 1.8)
    s -= pocket & bx(W_OUT - 2, W_OUT + 10, SKIN_Y0 + 5, GUARD_FRONT, ZB + 0.2, SKIN_TOP - 1.8)
    for y in SKIN_SCREWS:
        rec = record("skin")
        s -= cz(M2_CLR, SKIN_SCREW_X, y, ZA - 1, ZB + 1)
        h = rec["csk_depth"]
        s -= Pos(SKIN_SCREW_X, y, ZA + h / 2) * Cone(rec["csk_d"] / 2, M2_CLR, h)
    # the lid post stands through the skin
    x, y = LID_RF
    r = EAR_R + CLEAR
    s -= cz(r, x, y, ZL - POST_H - 5.0, ZT + 1)
    return s


def skin_l():
    """Mirror of the right skin, without the post hole."""
    global LID_RF
    keep, LID_RF = LID_RF, (200.0, 34.0)
    try:
        return flip(skin_r())
    finally:
        LID_RF = keep


# ---------------------------------------------------------------- lid
def lid_plan(g):
    y0, y1 = Y_REAR + WALL + g, Y_FRONT - WALL - g
    xm, yb, x, xu = BAY_X0 - BAY_WALL - g, BAY_Y0 - WALL - g, W_IN - g, UP_IN - g
    return [(-x, y0), (x, y0), (x, yb), (xm, yb), (xm, y1), (-xu, y1), (-xu, yb), (-x, yb)]


def lid():
    s = pxy(lid_plan(SNUG), ZL, ZT, LID_FIL)
    for k in (-1, 1):
        s += cz(EAR_R, k * LID_REAR[0], LID_REAR[1], ZL, ZT) + bx(*sorted((k * LID_REAR[0] - EAR_R, k * LID_REAR[0] + EAR_R)), LID_REAR[1], 0, ZL, ZT)
    x, y = LID_RF
    s += cz(EAR_R, x, y, ZL, ZT) + bx(W_IN - 5, x, y - EAR_R, y + EAR_R, ZL, ZT)
    # ribs on the gearmotors and on the pack
    top, pack = WHEEL_R + N10_H / 2 + SNUG / 2, BATTERY_AT[2] + BATTERY[2] / 2 + 0.1
    for k in (-1, 1):
        s += bx(*sorted((k * 14.0, k * 28.0)), 1.0, 1.0 + CRADLE_T, top, ZL + 0.5)
        s += bx(*sorted((k * 16.6, k * 17.9)), BATTERY_AT[1] - CRADLE_T / 2, BATTERY_AT[1] + CRADLE_T / 2, pack, ZL + 0.5)
        s += bx(*sorted((k * 16.6, k * 17.9)), BATTERY_AT[1] - 4, BATTERY_AT[1] + 4, pack, ZL + 0.5)
    for x, y in [(k * LID_REAR[0], LID_REAR[1]) for k in (-1, 1)] + [LID_RF, LID_LF]:
        s -= cz(M2_CLR, x, y, ZL - 1, ZT + 1)
    key = Pos(0, 0, INLAY_KEY)              # the black prints bite this deep into the amber
    return s - key * panel() - key * name_block()


def panel():
    (x0, y0), (x1, y1) = PANEL
    return pxy([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], ZT - INLAY_T, ZT, 0.6)


def letters():
    """Block capitals from bars, one sketch per letter, origin at the letter's centre."""
    w, h, t = LETTER_W / 2, LETTER_H / 2, STROKE

    def bar(x0, x1, y0, y1):
        return Pos((x0 + x1) / 2, (y0 + y1) / 2) * Rectangle(x1 - x0, y1 - y0)
    frame = bar(-w, w, -h, h) - bar(-w + t, w - t, -h + t, h - t)
    v = Polygon((-w, h), (-w + t, h), (0, -h + 2 * t), (w - t, h), (w, h), (t / 2, -h), (-t / 2, -h), align=None)
    e = bar(-w, -w + t, -h, h) + bar(-w, w, h - t, h) + bar(-w, w - 0.8, -t / 2, t / 2) + bar(-w, w, -h, -h + t)
    c = frame - bar(w - t - 0.1, w + 1, -h + 1.6 * t, h - 1.6 * t)
    r = bar(-w, w, 0, h) - bar(-w + t, w - t, t, h - t) + bar(-w, -w + t, -h, h) + Polygon((-0.4, 0.4), (w - 0.4, 0.4), (w, -h), (w - 1.2 * t, -h), align=None)
    return v, e, c, bar(-w, w, h - t, h) + bar(-t / 2, t / 2, -h, h), frame, r


def name_block():
    """The name, letters joined by a thin web below the surface."""
    s = Pos(0, 0, -0.25) * extrude(Rectangle(5 * NAME_PITCH, 1.4), 0.5, dir=(0, 0, 1))
    for i, f in enumerate(letters()):
        s += Pos((i - 2.5) * NAME_PITCH, 0, 0) * extrude(f, INLAY_T, dir=(0, 0, 1))
    return Pos(*NAME_AT, ZT - INLAY_T) * Rot(0, 0, -90) * s


# ---------------------------------------------------------------- horns
def horn():
    """Aluminium plate, outline and slot traced from the photo. x = 0 at the inner face."""
    s = Polygon(*HORN, align=None)
    s = fillet(s.vertices(), HORN_R)
    s -= fillet(Polygon(*HORN_SLOT, align=None).vertices(), SLOT_R)
    for y, z in HORN_SCREWS:
        s -= Pos(y, z) * Circle(M2_CLR)
    s -= Pos(AY, AZ) * Circle(M3_CLR)
    return pyz(s, 0, HORN_T)


# ---------------------------------------------------------------- rotor (x as in the robot, y/z from the axle, teeth at PHI)
def tooth_x(i):
    return TOOTH_X1 - TOOTH / 2 - i * (TOOTH + TOOTH_GAP)


def spun(s):
    return Rot(PHI, 0, 0) * s


def drum():
    """Hub with two opposite tooth rows (one row alone is far out of balance), ledge behind each row, hollow core."""
    w = LOBE_W / 2
    lobe = Polygon((0, -w - LEDGE_W), (SEAT_R + LEDGE_DROP, -w - LEDGE_W), (SEAT_R + LEDGE_DROP, -w), (SEAT_R, -w), (SEAT_R, w), (0, w), align=None)
    prof = Circle(HUB_R) + lobe + Rot(0, 0, 180) * lobe
    prof = fillet([v for v in prof.vertices() if math.hypot(v.X, v.Y) < HUB_R + 0.5], 4.0)
    s = spun(pyz(prof, -ROT_END, JOINT_X))
    (x0, x1), r, run = CORE_X, BEAR["ro"], CORE_R - BEAR["ro"]
    s -= cx(r, -60, 60) + cx(SPIG_R + SNUG, JOINT_X - SPIG_L - 0.2, JOINT_X + 1) + cx(CORE_R, x0, x1)
    s -= Pos(x1 + run / 2, 0, 0) * Rot(0, 90, 0) * Cone(CORE_R, r, run) + Pos(x0 - run / 2, 0, 0) * Rot(0, 90, 0) * Cone(r, CORE_R, run)
    depth = screw_len("tooth") - TOOTH_T + 0.5
    for i in range(3):
        for k in (1, -1):
            s -= spun(Pos(tooth_x(i), k * (SEAT_R - depth / 2 + 0.5), 0) * Rot(90, 0, 0) * Cylinder(FC.tap_drill(3) / 2, depth + 1))
    for a in JOIN_ANG:
        y, z = polar(JOIN_R, a)
        s -= cx(M2_TAP, JOINT_X - (screw_len("join") - BPUL_WEB + 0.5), JOINT_X + 1, y, z)
    return s - cx(PIN_R + SNUG, -60, PIN_IN, *PIN_AT)


def tooth():
    """13.5 mm square of 2 mm steel, countersunk M3. Flat in xy, outer face up, centred."""
    rec = record("tooth")
    s = extrude(Rectangle(TOOTH, TOOTH) - Circle(M3_CLR), TOOTH_T, dir=(0, 0, 1))
    return s - Pos(0, 0, TOOTH_T - (rec["csk_depth"] + CSK_DEEPER) / 2) * Cone(M3_CLR, rec["csk_d"] / 2, rec["csk_depth"] + CSK_DEEPER)


def groove(r, x):
    from build123d import Torus
    return Pos(x, 0, 0) * Rot(0, 90, 0) * Torus(r, BELT_CS / 2 + 0.05)


def pulley():
    x1 = ROT_END
    s = cx(R_BIG, JOINT_X, x1) - cx(BPUL_RIM_IN, JOINT_X + BPUL_WEB, x1 + 1) + cx(BPUL_BOSS, JOINT_X + 1, x1)
    s += cx(SPIG_R, JOINT_X - SPIG_L, JOINT_X + 1)
    s -= cx(BEAR["ro"], -60, 60) + groove(R_BIG, BELT_X)
    for a in JOIN_ANG:
        s -= cx(M2_CLR, 0, JOINT_X + BPUL_WEB + 1, *polar(JOIN_R, a))
    return s


def motor_pulley():
    """Cup bolted on the bell; x = 0 at the bell face."""
    l = SPUL_X1 - BELL_X
    s = cx(R_SMALL, 0, l) - cx(SPUL_BORE, SPUL_WEB, l + 1) - groove(R_SMALL, BELT_X - BELL_X) - cx(1.2, -1, l)
    for k in range(4):
        s -= cx(M2_CLR, -1, l, *polar(BELL_PCD / 2, 45 + 90 * k))
    return s


def belt():
    """O-ring stretched round both pulleys (robot coordinates)."""
    c, r1, r2 = math.hypot(AY - MY, AZ - MZ), R_SMALL, R_BIG
    th, off = math.degrees(math.atan2(AZ - MZ, AY - MY)), math.degrees(math.asin((r2 - r1) / c))
    from build123d import Line, ThreePointArc, Wire, sweep
    M, A = (MY, MZ), (AY, AZ)

    def on(o, r, a):
        return (o[0] + polar(r, a)[0], o[1] + polar(r, a)[1])
    up, dn = th + 90 + off, th - 90 - off
    path = Wire([Line(on(M, r1, up), on(A, r2, up)), ThreePointArc(on(A, r2, up), on(A, r2, th), on(A, r2, dn)),
                 Line(on(A, r2, dn), on(M, r1, dn)), ThreePointArc(on(M, r1, dn), on(M, r1, th + 180), on(M, r1, up))])
    pl = Plane((BELT_X, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    path = pl * path
    return sweep(Plane(path @ 0, z_dir=path % 0) * Circle(BELT_CS / 2), path=path)


def shaft():
    s = cx(SHAFT_R, -W_OUT, W_OUT)
    return s - cx(FC.tap_drill(3) / 2, -W_OUT - 1, W_OUT + 1)      # drilled right through for weight, tapped M3 at both ends


def bearing():
    """x = 0 at the outer face of the flange, body towards -x."""
    b = BEAR
    return cx(b["flange_r"], -b["flange_t"], 0) + cx(b["ro"], -b["w"], 0) - cx(b["ri"], -9, 9)


def shim():
    return cx(SHIM_R, 0, SHIM_T) - cx(SHAFT_R + 0.05, -1, 1)


# ---------------------------------------------------------------- wheels
def hub():
    h = WHEEL_W / 2
    ring = cx(RIM_R, -h, h) - cx(RIM_IN, -h - 1, h + 1)
    bar = Rot(PEG_ANG[0], 0, 0) * bx(-h + 2.4, h, -RIM_IN - 0.5, RIM_IN + 0.5, -BAR_W / 2, BAR_W / 2)
    s = ring + bar + cx(BOSS_R, -h, h)
    for a in PEG_ANG:
        s += cx(PEG_R, 0, h + PEG_L, *polar(RIM_R - PEG_R - 0.3, a))
    r = N10_SHAFT_R
    return s - (cx(r, -9, 9) - bx(-9, 9, -2 * r, -N10_FLAT, -r, r))       # the gearbox lies on its side: flat towards the rear


def tyre():
    c = Circle(WHEEL_R) - Circle(RIM_R) - PolarLocations(WHEEL_R, RIBS) * Rectangle(*RIB_CUT)
    return Rot(0, 90, 0) * extrude(c, WHEEL_W / 2, both=True)


PARTS = {f.__name__: f for f in (tub, upright_r, upright_l, skin_r, skin_l, lid, panel, name_block, horn, drum, tooth, pulley, motor_pulley, belt, shaft, bearing, shim, hub, tyre)}


def build(part):
    s = PARTS[part]()
    sol = s.solids()
    if len(sol) != 1:
        raise ValueError(f"{part}: {len(sol)} solids, volumes {[round(x.volume, 1) for x in sol]}")
    return sol[0]


if __name__ == "__main__":
    import time
    for k in sys.argv[1:] or PARTS:
        t = time.time()
        try:
            b = build(k)
            bb = b.bounding_box()
            print(f"{k:12s} vol {b.volume:8.0f} valid {b.is_valid} {tuple(round(v, 1) for v in bb.min)} {tuple(round(v, 1) for v in bb.max)} {time.time() - t:.1f}s")
        except Exception as ex:  # noqa: BLE001
            print(k, "FAIL", type(ex).__name__, ex)
