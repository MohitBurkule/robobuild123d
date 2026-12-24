"""Vector: masters and made parts (build123d). Units mm.

Sizes come from a camera solve on the one photo (reference/cameras.json, MEASURED.md), scaled on the M2 lid screw heads.
Frame: x across (robot right = +x, the belt side, near side in the photo), y forward from the wheel axle, z up from the
floor; make_spec.py moves everything down by the wheel radius so the axle sits at z = 0.
"""

from __future__ import annotations

import math
import sys
from functools import partial
from pathlib import Path

from build123d import (Align, Axis, Box, Circle, Cone, Cylinder, Plane, PolarLocations, Polygon, Pos, Rectangle, Rot,
                       extrude, fillet, mirror)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import corners  # noqa: E402
from robot.cad import fastener_catalog as FC  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402

# ---------------------------------------------------------------- masters
CLEAR = 0.25                     # printed running or drop-in fit, per side
PRESS = 0.03                     # undersize of a bore pressed on a shaft
SNUG = 0.15                      # printed locating fit, per side
WALL, FLOOR_T, LID_T = 1.6, 1.0, 1.3
FIL = 1.1                        # inside corners in plan
ROUND = 1.05                     # every other inside corner of a print
LID_FIL = 0.35                    # outside corners of the lid
EAT = 0.5                        # how far one block runs into the next
FAR = 60.0                       # longer than any part, for cutters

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
Y_REAR, Y_FRONT = -7.0, 61.4     # tub, outer faces
FLOOR_Y1 = 66.0

# weapon
AY, AZ = 90.0, 29.8              # weapon axle
UP_T = 3.6                       # upright thickness
UP_IN = W_OUT - UP_T
UP_Y0 = 39.2                     # the uprights are separate plates from here forward, printed flat
PHI = 40.5                       # tooth angle in the photo
TOOTH, TOOTH_T, TOOTH_GAP = 13.5, 2.0, 1.5
TOOTH_X1 = 16.8                  # right edge of the first tooth
TOOTH_FACE_R = 25.8              # outer face from the axis
SEAT_R = TOOTH_FACE_R - TOOTH_T
TEETH = 3                        # in each of the two rows
LOBE_W, LEDGE_W, LEDGE_DROP, LOBE_FIL = 14.4, 2.0, 1.5, 4.0
HUB_R = 11.2
JOINT_X = 17.4                   # drum to pulley face
SHAFT_R, AXLE_CORE = 2.5, 26.45   # fixed axle, half length of its solid middle, which runs through both bearings
BEAR = dict(code="MF85ZZ", ri=2.5, ro=4.0, w=2.5, flange_r=4.6, flange_t=0.6)
SHIM_T, SHIM_R = 0.5, 3.0
ROT_END = UP_IN - SHIM_T - BEAR["flange_t"]      # end faces of drum and pulley

# belt drive
BELT_CS, BELT_ID = 2.0, 45.0     # stock O-ring
BELT_X = 22.4
R_BIG, R_SMALL = 15.0, 6.5       # pulley radii = belt centre line
MY, MZ = 50.0, 17.0              # weapon motor axis
BAY_X0, BAY_WALL = 0.6, 2.2      # motor mount wall: right face, thickness
MOTOR_BASE, MOTOR_FACE = -6.0, 6.0      # catalogue frame
MOTOR_X = BAY_X0 - MOTOR_BASE
BELL_X = MOTOR_X + MOTOR_FACE
BASE_PCD, BELL_PCD, BASE_BORE, BELL_BORE = 9.0, 5.0, 2.2, 2.0
SPUL_X1 = 25.6
SPUL_WEB, SPUL_BORE = 4.0, 4.7      # the web is as thick as the motor's shaft stub, so the screw heads sit past it
BPUL_WEB, BPUL_RIM_IN, BPUL_BOSS = 2.5, 12.7, 5.6
JOIN_R, JOIN_ANG = 8.8, (80.0, 200.0, 320.0)     # drum to pulley screws, world angles at rest
SPIG_R, SPIG_L, SPIG_RUN = 5.4, 1.5, 1.6         # cone that centres the pulley in the drum
PIN_R, PIN_AT = 1.5, (-9.9, -8.4)               # lock pin, (y, z) from the axle: left upright into the rear lobe
PIN_IN, PIN_TIP = -20.5, 1.9      # end of its hole, and the cone it ends in
CORE_R, CORE_X, CORE_RUN = 9.5, (-18.0, 6.0), 6.1             # hollow core of the drum

# horns
CSK_DEEPER = 0.2                # the M3 head is 1.7 mm high, a little more than the plain cone
HORN_T = 2.0
WASHER_T, WASHER_R = 1.0, 3.2     # under the axle screws, the ring in the photo
HORN = ((77.6, 57.2), (81.9, 51.7), (97.4, 37.0), (98.0, 32.5), (96.0, 25.4), (93.4, 22.4), (83.4, 20.8), (82.0, 22.8), (83.0, 28.5),
        (84.6, 34.0), (75.1, 55.0))
HORN_SLOT = ((82.4, 46.6), (87.1, 36.6), (91.6, 38.1))
HORN_SCREWS = ((94.2, 34.6), (86.0, 24.9))
HORN_TIP_R, HORN_R, SLOT_R = 1.6, 1.0, 0.8

# upright (y, z) and skin outlines
UP_BOTTOM, UP_NOSE = (84.6, ZB), (93.4, ZB + 8.8)
UPRIGHT = ((UP_Y0, ZB), UP_BOTTOM, UP_NOSE, (102.8, 43.2), (Y_FRONT + 0.4, ZT), (UP_Y0, ZT))
UP_R_TOP, UP_R_NOSE = 5.0, 2.0
SKIN_Y0, SKIN_TOP = 16.4, 25.4
SKIN_KNEE, SKIN_NOSE, TIP_Y, TIP_T = 63.4, (93.2, 10.9), 107.0, 0.9
TONGUE_END = 3.0
TONGUE_IN, FORK_IN = 26.7, 27.95  # inner face of the tongue under the tub, and of the fork beside the drum
GUARD_X, GUARD_R, GUARD_FRONT = 37.9, WHEEL_R + 1.5, 36.0
GUARD_Y0, GUARD_Y1 = 10.5, 20.4          # lowest rear end, end of the full width
GUARD_LIP, GUARD_T = (15.2, 23.5), 1.4  # square lip over the wheel (y, z from); wall of the hollow
GUARD_HOLLOW = 28.8                     # the hollow ends short of the lid post's hole
FORK_Y0, KNEE_R = SKIN_Y0 + 2, 6.0

# drive: N10 lying with its 10 mm side along y
N10_L, N10_W, N10_H = 22.5, 10.0, 12.0
N10_FACE = 11.25                 # gearbox face in the catalogue frame
N10_BOSS_R, N10_SHAFT_R, N10_FLAT = 2.0, 1.5, 1.0
DRIVE_GAP = 0.35                 # clears the rounded corners of the tub
DRIVE_X = W_IN - DRIVE_GAP - N10_FACE
PEDESTALS, STOP_DROP = (7.5, 15.0), 4.0          # along the gearmotor from its inner end; end stop below the shaft
CRADLE_T, CRADLE_Y0 = 1.4, 1.2   # ribs round the gearmotor; the end stop starts clear of the switch
WHEEL_X, WHEEL_W = 36.0, 6.8
RIM_R, RIM_IN, BAR_W, BOSS_R = 12.4, 10.9, 5.4, 3.4
BAR_IN, PEG_IN = 2.4, 0.3        # bar set back from the inner face, pegs from the rim's edge
PEG_R, PEG_L, PEG_ANG = 1.5, 3.4, (141.0, 231.0, 321.0)
RIBS, RIB_CUT = 40, (0.9, 1.0)

BATTERY = (36.0, 18.0, 11.0)
PACK_GAP, PACK_TOP = 0.36, 0.1   # beside and below the pack, under the lid ribs
BATTERY_AT = (0.0, 18.0, ZF + BATTERY[2] / 2 + PACK_GAP)
STOP_H, STOP_L, STOP_X, STOP_W = 6.0, 5.0, 4.0, 4.0      # ribs round the pack: height, half length; the ones across it
STOP_FRONT = 8.0                 # half length of the front one, which also hides the weapon ESC from the switch opening

# lid
EAR_R = 2.9
LID_REAR, LID_RF, LID_LF = (25.5, -8.9), (32.8, UP_Y0 - WALL - SNUG - EAR_R), (-15.3, 56.4)
POST_H, UNDERSIDE = 11.0, 50.0   # height of the front right post on the wall; slope under all posts, degrees
NAME_AT, NAME_PITCH = (-21.2, 18.0), 6.1
INLAY_T, INLAY_KEY = 0.9, 0.5    # black print, and how much of it is melted into the amber below
LETTER_W, LETTER_H, STROKE = 4.7, 8.0, 1.7
LETTER_SLIM, LETTER_OPEN = 0.8, 1.6      # short bar of the E; mouth of the C in strokes
LID_RIB_X, LID_RIB_Y, PACK_RIB_X, PACK_RIB_L = (14.0, 28.0), 1.0, (17.2, 18.5), 4.0
PANEL = ((-4.4, 10.8), (27.4, 36.2))

# rear switch
SW_Z, SW_BODY, SW_PITCH = 7.35, (11.0, 6.2), 15.0          # under the gearmotors
SW_BOSS_R, SW_BOSS_L = 2.15, 5.6

SKIN_SCREWS = (24.0, 67.0, 78.0)          # y, from below through the tongue
SKIN_SCREW_X = 29.7
SKIN_BOSS_R, SKIN_BOSS_H = 2.8, 6.0

UP_SCREWS = ((42.2, 8.0), (42.2, 23.4), (63.2, 6.6))     # (y, z), upright plates to the tub, hidden under the skins
UP_BLOCK_L, UP_BLOCK_E, UP_LIP_W = 6.5, 2.4, 2.8            # block length, wall round a pilot, half width of the front lip
LEAD_HOLE = (0.9, 4.1, 3.2)                               # motor leads through the bay wall: y from, y to, half height
DRIVER_R = 1.4
BELT_ROOM = 1.1                                           # air round the belt where it passes the blocks
UP_WINDOW = ((60.0, 10.4), (77.0, 10.4), (77.0, 17.0), (66.0, 22.4), (60.0, 22.4))     # (y, z), lightening, hidden by the skin
WINDOW_R = BASE_PCD / 2 + 2.2                             # driver window for the motor's screws
INS_R, INS_L = 1.6, 3.0                                   # M2 heat-set insert

SCREWS = {
    "plate": dict(fastener="M2x10", head="csk", into="tapped", grip=UP_T),
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "skin": dict(fastener="M2x8", head="csk", into="tapped", grip=TONGUE_T),
    "horn": dict(fastener="M2x5", head="button", into="insert", grip=HORN_T),
    "axle": dict(fastener="M3x8", head="button", into="tapped", grip=HORN_T + WASHER_T),
    "base": dict(fastener="M2x4", head="button", into="tapped", grip=BAY_WALL),
    "bell": dict(fastener="M2x6", head="button", into="tapped", grip=SPUL_WEB),
    "join": dict(fastener="M2x8", head="button", into="tapped", grip=BPUL_WEB),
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


def coned(x0, r0, x1, r1):
    """Cone along x, radius r0 at x0 and r1 at x1."""
    return Pos((x0 + x1) / 2, 0, 0) * Rot(0, 90, 0) * Cone(r0, r1, x1 - x0)


def union(items):
    out = None
    for i in items:
        out = i if out is None else out + i
    return out


# ---------------------------------------------------------------- white tub
def upright_face():
    s = near(near(Polygon(*UPRIGHT, align=None), UPRIGHT[3], UP_R_TOP), UP_BOTTOM, UP_R_TOP)
    return near(s, UP_NOSE, UP_R_NOSE)


def room(g, left, r):
    """Plan of the closed compartment (drives, pack, weapon ESC), shrunk by g, outer corners rounded by r. `left` is its
    edge beside the left upright."""
    y0, ys, y1 = Y_REAR + WALL + g, UP_Y0 - WALL - g, Y_FRONT - WALL - g
    x, xi, xm = W_IN - g, UP_IN - WALL - g, BAY_X0 - BAY_WALL - g
    yl = UP_Y0 - WALL + g + 2 * ROUND + SNUG
    s = Polygon((-x, y0), (x, y0), (x, ys), (xm, ys), (xm, y1), (-left, y1), (-left, yl), (-xi, yl), (-xi, ys), (-x, ys), align=None)
    s = fillet([v for v in s.vertices() if abs(v.X + xi) > SNUG and math.hypot(v.X - xm, v.Y - ys) > SNUG], r)      # the short step is under the plate block
    return near(s, (xm, ys), FIL)


def cavities():
    """The closed compartment and the open motor bay."""
    bay = [(BAY_X0, UP_Y0), (FAR, UP_Y0), (FAR, FAR + FLOOR_Y1), (BAY_X0, FAR + FLOOR_Y1)]
    return Pos(0, 0, ZF) * extrude(room(0, W_OUT, FIL), FAR, dir=(0, 0, 1)), pxy(bay, ZF, FAR, FIL)


def cradle():
    """Pedestals and front rib of the right gearmotor; the lid ribs close the top."""
    x0, x1 = DRIVE_X + N10_FACE - N10_L, W_IN + EAT
    zb, half, y0 = WHEEL_R - N10_H / 2 - SNUG / 2, N10_W / 2 + SNUG, Y_REAR + WALL - EAT
    s = bx(x0 + PEDESTALS[0], x1, half, half + CRADLE_T, ZF - EAT, WHEEL_R + 2)
    for x in (x0 + PEDESTALS[0], x0 + PEDESTALS[1]):
        s += bx(x, x + CRADLE_T, y0, half + EAT, ZF - EAT, zb)
    return s


def end_stop():
    """Rib behind the right gearmotor's inner end."""
    x1 = DRIVE_X + N10_FACE - N10_L - SNUG
    return bx(x1 - CRADLE_T, x1, CRADLE_Y0, N10_W / 2 + SNUG + EAT, ZF - EAT, WHEEL_R - STOP_DROP)


def pack_stops():
    """Low ribs round the pack."""
    (x, y, _), (l, w, _) = BATTERY_AT, BATTERY
    side = bx(l / 2 + PACK_GAP, l / 2 + PACK_GAP + CRADLE_T, y - STOP_L, y + STOP_L, ZF - EAT, ZF + STOP_H)
    front, rear = y + w / 2 + PACK_GAP, y - w / 2 - PACK_GAP
    side += bx(0, STOP_FRONT, front, front + CRADLE_T, ZF - EAT, ZF + STOP_H) + bx(STOP_X, STOP_X + STOP_W, rear - CRADLE_T, rear, ZF - EAT, ZF + STOP_H)
    return both(side)


def leaning(post, wall, out, z):
    """The part of a post above a plane that starts at height z on its wall and rises outwards, steeper than 45 degrees, so
    it prints without support. `out` is the unit vector (x, y) away from the wall."""
    rise = math.tan(math.radians(UNDERSIDE))
    pl = Plane((*wall, z), x_dir=(*out, 0), z_dir=(out[1], -out[0], 0))
    return post & (pl * Pos(0, 0, -FAR) * extrude(Polygon((-1, -rise), (FAR, FAR * rise), (-1, FAR * rise), align=None), 2 * FAR, dir=(0, 0, 1)))


def lid_posts():
    """Posts under the four lid screws: two outside the rear wall, one through the right skin, one on the front wall."""
    pilot, r = screw_len("lid") - LID_T + EAT, EAR_R
    z = ZL - pilot - LID_T - 2 * r * math.tan(math.radians(UNDERSIDE))
    x, y = LID_REAR
    rear = leaning(cz(r, x, y, ZB, ZL) + bx(x - r, x + r, y, Y_REAR + EAT, ZB, ZL), (x, Y_REAR), (0, -1), z)
    x, y = LID_RF
    s = both(rear) + leaning(cz(r, x, y, ZB, ZL) & bx(W_IN + EAT, FAR, 0, FAR, 0, FAR), (W_OUT, y), (1, 0), ZL - POST_H)
    x, y = LID_LF
    yw = Y_FRONT - WALL
    s += leaning(cz(r, x, y, ZF, ZL) + bx(x - r, x + r, y, yw + EAT, ZF, ZL), (x, yw), (0, -1), z)
    return s, [(k * LID_REAR[0], LID_REAR[1]) for k in (-1, 1)] + [LID_RF, LID_LF], pilot


def lid_seat():
    """Room for the lid in the rim. Round each post the rim is cut wider, so its corner can be rounded clear of the lid."""
    s = Pos(0, 0, ZL) * extrude(lid_outline(0), 2 * LID_T, dir=(0, 0, 1))
    r, (xf, yf), inn = EAR_R + 2 * ROUND + SNUG, LID_LF, 2 * ROUND
    wide = [(-LID_REAR[0] - r, -LID_REAR[0] + r, -FAR, Y_REAR + WALL + inn), (LID_REAR[0] - r, LID_REAR[0] + r, -FAR, Y_REAR + WALL + inn),
            (W_IN - inn, FAR, LID_RF[1] - r, FAR), (xf - r, xf + r, yf - r, 2 * FAR), (-FAR, -UP_IN + WALL + inn, UP_Y0 - WALL - r, UP_Y0 + 2 * WALL)]
    for x0, x1, y0, y1 in wide:
        b = bx(x0, x1, y0, y1, ZL, ZT + 2 * ROUND)
        s += fillet(b.edges().group_by(Axis.Z)[0], ROUND)
    return s


def plate_blocks():
    """Corner blocks the upright plates are screwed to, and their pilot holes (right side)."""
    y, _ = UP_SCREWS[0]
    back = bx(UP_IN - UP_BLOCK_L, UP_IN, UP_Y0 - WALL, y + UP_BLOCK_E, ZF - EAT, ZL)
    back -= cx(R_SMALL + BELT_CS / 2 + BELT_ROOM, 0, FAR, MY, MZ)
    y, z = UP_SCREWS[2]
    lip = bx(UP_IN - UP_BLOCK_L, UP_IN, y - UP_LIP_W, y + UP_LIP_W, ZF - EAT, z + UP_BLOCK_E)
    return back + lip, union(cx(M2_TAP, W_OUT - screw_len("plate") - EAT, W_OUT, y, z) for y, z in UP_SCREWS)


def switch_bosses():
    """Bosses behind the rear wall for the switch's two screws, standing on the floor; and their pilots."""
    y1 = Y_REAR + SW_BOSS_L
    r, x = SW_BOSS_R, SW_PITCH / 2
    return both(cy(r, x, Y_REAR, y1, SW_Z) + bx(x - r, x + r, Y_REAR + EAT, y1, ZF - EAT, SW_Z)), both(cy(M2_TAP, x, Y_REAR - 1, y1 - 1, SW_Z))


def skin_boss():
    y, r = SKIN_SCREWS[0], SKIN_BOSS_R
    plan = Pos((SKIN_SCREW_X - r + W_IN + EAT) / 2, y) * Rectangle(W_IN + EAT - SKIN_SCREW_X + r, 2 * r)
    inner = [v for v in plan.vertices() if v.X < SKIN_SCREW_X]
    return Pos(0, 0, ZF - EAT) * extrude(fillet(inner, FIL), SKIN_BOSS_H + EAT, dir=(0, 0, 1))


def motor_wall_holes():
    """Weapon motor: base screws with a driver lane from the left, shaft end, phase leads."""
    x0, x1 = BAY_X0 - BAY_WALL - 1, BAY_X0 + 1
    s = cx(BASE_BORE, x0, x1, MY, MZ)
    for a in BASE_ANG:
        y, z = polar(BASE_PCD / 2, a)
        s += cx(M2_CLR, x0, x1, MY + y, MZ + z) + cx(DRIVER_R, -UP_IN, x0 - EAT, MY + y, MZ + z)
    y0, y1, h = LEAD_HOLE
    lead = Polygon((UP_Y0 + y0, MZ - h), (UP_Y0 + y1, MZ - h), (UP_Y0 + y1, MZ + h), (UP_Y0 + y0, MZ + h), align=None)
    return s + pyz(fillet(lead.vertices(), FIL), x0, x1)


def tub():
    closed, bay = cavities()
    outer = bx(-W_OUT, W_OUT, Y_REAR, UP_Y0, ZB, ZT) + bx(-UP_IN, UP_IN, UP_Y0 - 1, Y_FRONT, ZB, ZT) + bx(-UP_IN, UP_IN, Y_FRONT - 1, FLOOR_Y1, ZB, ZF)
    blocks, pilots = plate_blocks()
    posts, pts, pilot = lid_posts()
    bosses, switch_pilots = switch_bosses()
    s = outer - closed - bay + both(blocks) + posts + both(skin_boss() + end_stop()) + bosses
    s = corners.soften(one(s), ROUND)
    low = [e for e in s.edges() if abs(e.center().Z - ZB) < SNUG and abs(abs(e.center().X) - W_OUT) < SNUG]
    s = fillet(low, ROUND)                                                                      # room for the rounded seam of the skins
    s -= lid_seat()
    s += both(cradle()) + pack_stops()
    hole = Rectangle(*SW_BODY)                                   # square body: the corners are rounded outwards
    for v in Rectangle(*SW_BODY).vertices():
        hole += Pos(*(c - math.copysign(FIL / math.sqrt(2), c) for c in (v.X, v.Y))) * Circle(FIL)
    hole &= Pos(0, FAR + ZF - SW_Z) * Rectangle(FAR, 2 * FAR)     # not into the floor
    s -= switch_pilots + Plane((0, Y_REAR + SW_BOSS_L + 2 * ROUND, SW_Z), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * extrude(hole, SW_BOSS_L + 2 * ROUND + 1, dir=(0, 0, 1))
    s -= union(cz(M2_TAP, x, y, ZL - pilot, ZL + 1) for x, y in pts)
    r = N10_BOSS_R + CLEAR                                                                      # gearmotor boss slots, open to the top
    s -= both(cx(r, W_IN - 1, W_OUT + 1, 0, WHEEL_R) + bx(W_IN - 1, W_OUT + 1, -r, r, WHEEL_R, ZT + 1))
    s -= motor_wall_holes() + both(pilots)
    return s - both(cz(M2_TAP, SKIN_SCREW_X, SKIN_SCREWS[0], ZB - 1, ZA + screw_len("skin") + EAT))


def one(s):
    sol = s.solids()
    if len(sol) != 1:
        raise ValueError(f"{len(sol)} separate pieces")
    return sol[0]


# ---------------------------------------------------------------- uprights: 3.6 mm nylon plates, printed flat
def upright_r():
    s = pyz(upright_face(), UP_IN, W_OUT)
    low = [e for e in s.edges() if abs(e.center().X - W_OUT) < SNUG and e.center().Z < UP_NOSE[1]]
    root = [e for e in s.edges() if abs(e.center().X - UP_IN) < SNUG and abs(e.center().Y - UP_Y0) < SNUG]
    s = fillet(low + root, ROUND + SNUG)                         # room for the rounded seams of the skin and of the tub
    window = Polygon(*UP_WINDOW, align=None)
    s -= cx(SHAFT_R + SNUG / 3, 0, FAR, AY, AZ) + cx(WINDOW_R, 0, FAR, MY, MZ) + pyz(fillet(window.vertices(), FIL), 0, FAR)
    for y, z in HORN_SCREWS:
        s -= cx(INS_R, 0, FAR, y, z)                             # the insert sits flush under the horn, which it pulls against
    rec = record("plate")
    for y, z in UP_SCREWS:
        s -= cx(M2_CLR, 0, FAR, y, z) + Pos(0, y, z) * coned(W_OUT - rec["csk_depth"], M2_CLR, W_OUT, rec["csk_d"] / 2)
    return s - union(cz(M2_TAP, SKIN_SCREW_X, y, ZB - 1, ZA + screw_len("skin") + EAT) for y in SKIN_SCREWS[1:])


def upright_l():
    return flip(upright_r()) - cx(PIN_R + SNUG, -FAR, 0, AY + PIN_AT[0], AZ + PIN_AT[1])


BASE_ANG = tuple(45 + 90 * k for k in range(4))


# ---------------------------------------------------------------- amber skins with the forks
def guard():
    """Wheel guard: flares out in plan, hollow, cut out by the wheel's circle."""
    def flare(t, y0, z1):
        y1 = GUARD_FRONT - t * (GUARD_FRONT - GUARD_Y1) / (GUARD_X - SKIN_X)
        return pxy([(W_OUT - t, y0), (GUARD_X - t, y0), (GUARD_X - t, GUARD_Y1), (W_OUT, y1), (W_OUT - t, y1)], ZA, z1)
    wheel = pyz(Pos(0, WHEEL_R) * Circle(GUARD_R), W_OUT - 1, GUARD_X + 1)
    y, z = GUARD_LIP
    s = flare(0, GUARD_Y0, SKIN_TOP) & bx(W_OUT, GUARD_X, 0, GUARD_FRONT, 0, FAR)
    return s, wheel + bx(W_OUT - 1, FAR, 0, y, z, FAR), flare(GUARD_T, SKIN_Y0 + 2 * GUARD_T, SKIN_TOP - GUARD_T) & bx(0, FAR, 0, GUARD_HOLLOW, ZB, FAR)


def tongue():
    """Plate under tub and upright for the three skin screws; it steps back at an angle before the drum's teeth."""
    y1, x1 = SKIN_SCREWS[-1] + TONGUE_END, FORK_IN
    return pxy([(TONGUE_IN, FORK_Y0), (W_OUT, FORK_Y0), (W_OUT, y1 + WALL), (x1, y1 + WALL), (TONGUE_IN, y1)], ZA, ZB)


def skin_r(post=True):
    slope = [(SKIN_KNEE, SKIN_TOP), SKIN_NOSE, (TIP_Y, ZA + TIP_T), (TIP_Y, ZA)]
    side = near(Polygon((SKIN_Y0, ZA), (SKIN_Y0, SKIN_TOP), *slope, align=None), (SKIN_KNEE, SKIN_TOP), KNEE_R)
    fork = [(FORK_Y0, ZA), (FORK_Y0, ZB), UP_BOTTOM, (UP_BOTTOM[0] + SKIN_NOSE[1] - ZB, SKIN_NOSE[1]), *slope[1:]]
    full, wheel, hollow = guard()
    s = pyz(side, W_OUT, SKIN_X) + pyz(fork, FORK_IN, SKIN_X) + tongue() + full - wheel - hollow
    s = corners.soften(one(s), ROUND, where=lambda e: abs(e.center().X - W_OUT) < SNUG)
    rec = record("skin")
    for y in SKIN_SCREWS:
        s -= cz(M2_CLR, SKIN_SCREW_X, y, ZA - 1, ZB + 1)
        s -= Pos(SKIN_SCREW_X, y, ZA + rec["csk_depth"] / 2) * Cone(rec["csk_d"] / 2, M2_CLR, rec["csk_depth"])
    if post:                                     # the lid post and its rounded root stand through the skin
        r = EAR_R + ROUND + SNUG
        hole = cz(r, *LID_RF, ZL - POST_H - EAR_R, FAR)
        s -= fillet(hole.edges().group_by(Axis.Z)[0], r / 2)
    return s


def skin_l():
    """Mirror of the right skin, without the post hole."""
    return flip(skin_r(post=False))


# ---------------------------------------------------------------- lid
def lid_outline(g=SNUG):
    """The lid in plan: the compartment less a gap g, and the ears over the posts outside it. g = 0 is its seat in the rim."""
    s, r = room(g, UP_IN - g, LID_FIL), EAR_R + SNUG - g
    for x, y in ((-LID_REAR[0], LID_REAR[1]), LID_REAR):
        s += Pos(x, y) * Circle(r) + Pos(x, y / 2) * Rectangle(2 * r, -y)
    w = N10_BOSS_R + CLEAR - g                # tabs that close the slots over the gearmotor bosses
    s += Rectangle(2 * (W_OUT + (1 if g == 0 else 0)), 2 * w)
    x, y = LID_RF
    return corners.soften_plan(s + Pos(x, y) * Circle(r) + Pos(x - EAR_R, y) * Rectangle(2 * EAR_R, 2 * r) + Pos(x - 2 * EAR_R, y) * Rectangle(2 * EAR_R, 2 * r), ROUND)


def lid():
    s = Pos(0, 0, ZL) * extrude(lid_outline(), LID_T, dir=(0, 0, 1))
    # ribs on the gearmotors and on the pack
    top, pack, y = WHEEL_R + N10_H / 2 + SNUG / 2, BATTERY_AT[2] + BATTERY[2] / 2 + PACK_TOP, BATTERY_AT[1]
    s += both(bx(*LID_RIB_X, LID_RIB_Y, LID_RIB_Y + CRADLE_T, top, ZL + EAT) + bx(*PACK_RIB_X, y - PACK_RIB_L, y + PACK_RIB_L, pack, ZL + EAT))
    s += both(bx(W_IN, W_OUT, -N10_BOSS_R, N10_BOSS_R, WHEEL_R + N10_BOSS_R + CLEAR + SNUG, ZL + EAT))
    s = corners.soften(one(s), ROUND)
    for x, y in ((-LID_REAR[0], LID_REAR[1]), LID_REAR, LID_RF, LID_LF):
        s -= cz(M2_CLR, x, y, ZL - 1, ZT + 1)
    for black in (panel, *LETTERS):          # pockets for the black prints, which melt INLAY_KEY into the amber
        s -= Pos(0, 0, INLAY_KEY) * black()
    return s


def panel():
    (x0, y0), (x1, y1) = PANEL
    return pxy([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], ZT - INLAY_T, ZT, ROUND)


def letters():
    """Block capitals from bars, one sketch per letter, origin at the letter's centre."""
    w, h, t = LETTER_W / 2, LETTER_H / 2, STROKE

    def bar(x0, x1, y0, y1):
        return Pos((x0 + x1) / 2, (y0 + y1) / 2) * Rectangle(x1 - x0, y1 - y0)
    frame, stem = bar(-w, w, -h, h) - bar(-w + t, w - t, -h + t, h - t), bar(-w, -w + t, -h, h)
    v = Polygon((-w, h), (-w + t, h), (0, -h + 2 * t), (w - t, h), (w, h), (t / 2, -h), (-t / 2, -h), align=None)
    e = stem + bar(-w, w, h - t, h) + bar(-w, w - LETTER_SLIM, -t / 2, t / 2) + bar(-w, w, -h, -h + t)
    c = frame - bar(0, w + 1, -h + LETTER_OPEN * t, h - LETTER_OPEN * t)
    r = stem + bar(-w, w, 0, h) - bar(-w + t, w - t, t, h - t) + Polygon((w - t, -h), (w, -h), (t, t / 2), (-t / 2, t / 2), align=None)
    return v, e, c, bar(-w, w, h - t, h) + bar(-t / 2, t / 2, -h, h), frame, r


def letter(i):
    """Letter i of the name, in place in the lid."""
    x = (i - (len(NAME) - 1) / 2) * NAME_PITCH
    return Pos(*NAME_AT, ZT - INLAY_T) * Rot(0, 0, -90) * Pos(x, 0, 0) * extrude(letters()[i], INLAY_T, dir=(0, 0, 1))


NAME = "VECTOR"
LETTERS = [partial(letter, i) for i in range(len(NAME))]


# ---------------------------------------------------------------- horns
def washer():
    return cx(WASHER_R, 0, WASHER_T) - cx(M3_CLR, -1, WASHER_T + 1)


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
    prof = fillet([v for v in prof.vertices() if math.hypot(v.X, v.Y) < HUB_R + EAT], LOBE_FIL)
    s = spun(pyz(prof, -ROT_END, JOINT_X))
    (x0, x1), r = CORE_X, BEAR["ro"]
    s -= cx(r, -FAR, FAR) + cx(CORE_R, x0, x1) + coned(x1, CORE_R, x1 + CORE_RUN, r) + coned(x0 - CORE_RUN, r, x0, CORE_R)
    s -= Pos(SNUG, 0, 0) * spigot(2 * SNUG)
    depth = screw_len("tooth") - TOOTH_T + EAT
    for i in range(TEETH):
        for k in (1, -1):
            s -= spun(Pos(tooth_x(i), k * (SEAT_R - depth / 2 + EAT), 0) * Rot(90, 0, 0) * Cylinder(FC.tap_drill(3) / 2, depth + 1))
    for a in JOIN_ANG:
        s -= cx(M2_TAP, JOINT_X - (screw_len("join") - BPUL_WEB + EAT), JOINT_X + 1, *polar(JOIN_R, a))
    r = PIN_R + SNUG
    return s - cx(r, -FAR, PIN_IN, *PIN_AT) - Pos(0, *PIN_AT) * coned(PIN_IN, r, PIN_IN + PIN_TIP, 0)


def spigot(g):
    """Cone on the pulley's face, grown by g for its seat in the drum."""
    return coned(JOINT_X - SPIG_L, SPIG_R + g, JOINT_X, SPIG_R + SPIG_RUN + g)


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
    s = corners.soften(one(s), ROUND) + spigot(0)
    s -= cx(BEAR["ro"], -FAR, FAR) + groove(R_BIG, BELT_X)
    return s - union(cx(M2_CLR, 0, JOINT_X + BPUL_WEB + 1, *polar(JOIN_R, a)) for a in JOIN_ANG)


def motor_pulley():
    """Cup bolted on the bell; x = 0 at the bell face."""
    l = SPUL_X1 - BELL_X
    s = cx(R_SMALL, 0, l) - cx(SPUL_BORE, SPUL_WEB, l + 1) - groove(R_SMALL, BELT_X - BELL_X) - cx(BELL_BORE, -1, l)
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
    """Solid through the bearings, M3 thread in both ends."""
    return cx(SHAFT_R, -W_OUT, W_OUT) - both(cx(FC.tap_drill(3) / 2, AXLE_CORE, W_OUT + 1))


def bearing():
    """x = 0 at the outer face of the flange, body towards -x."""
    b = BEAR
    return cx(b["flange_r"], -b["flange_t"], 0) + cx(b["ro"], -b["w"], 0) - cx(b["ri"], -9, 9)


def shim():
    return cx(SHIM_R, 0, SHIM_T) - cx(SHAFT_R + 0.05, -1, 1)


# ---------------------------------------------------------------- wheels
def hub():
    h, r = WHEEL_W / 2, N10_SHAFT_R - PRESS
    bar = Rot(PEG_ANG[0], 0, 0) * bx(-h + BAR_IN, h, -RIM_IN - EAT, RIM_IN + EAT, -BAR_W / 2, BAR_W / 2)
    s = cx(RIM_R, -h, h) - cx(RIM_IN, -h - 1, h + 1) + bar + cx(BOSS_R, -h, h)
    s += union(cx(PEG_R, 0, h + PEG_L, *polar(RIM_R - PEG_R - PEG_IN, a)) for a in PEG_ANG)
    return s - (cx(r, -FAR, FAR) - bx(-FAR, FAR, -2 * r, PRESS - N10_FLAT, -r, r))       # the gearbox lies on its side: flat towards the rear


def tyre():
    c = Circle(WHEEL_R) - Circle(RIM_R) - PolarLocations(WHEEL_R, RIBS) * Rectangle(*RIB_CUT)
    return Rot(0, 90, 0) * extrude(c, WHEEL_W / 2, both=True)


PARTS = {f.__name__: f for f in (tub, upright_r, upright_l, skin_r, skin_l, lid, panel, horn, washer, drum, tooth, pulley, motor_pulley, belt, shaft, bearing, shim, hub, tyre)}
PARTS.update({f"letter_{i}": f for i, f in enumerate(LETTERS)})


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
