"""Pyro (AWS 71): parametric parts in robot coordinates. build(part="tub").

x right, y forward, z up from the floor, origin under the middle of the front pods. Every outside size was read off the one
event photo through a solved camera (reference/MEASURED.md); inside sizes hang off bought parts.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]

from build123d import Axis, CenterArc, chamfer, Circle, Cone, Cylinder, Line, Plane, Polygon, Pos, Rot, Solid, Spline, Vector, extrude, fillet, loft, make_face, make_hull  # noqa: E402

from robot.cad import fastener_catalog as FC  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402
from shapes import FAR, both, bx, cx, cz, flip, one, polar, pyz, soften  # noqa: E402

# ------------------------------------------------------------------ measured from the photo
AXIS_Y, AXIS_Z = 15.4, 30.5                            # weapon axis
DISC_X, DISC_T, DISC_R = -2.16, 2.0, 26.9              # right face, thickness, mean radius
TOOTH_AT = 141.5                                       # first tooth (deg from forward, up positive)
RIM = ((0, 1.075), (6, 1.06), (22, 1.015), (35, 0.993), (80, 0.99), (110, 1.005), (122, 0.985), (135, 0.955), (150, 0.92), (163, 0.905), (173, 0.905))
WIN_R, WIN_SPAN = (12.3, 21.3), (-22.0, 129.0)         # window radii and one window's angles
HUB_R, HUB_X = 7.57, 1.5
HOUSE_R, HOUSE_X, CAP_X, CAP_R, CAP_HOLE = 8.2, 8.0, 11.8, 5.6, 2.4
SLOT_X, POD_X, POD_Y1 = 6.3, 38.7, 30.0                # pods: inner side, outer side, front
DECK_X, DECK_Y0, DECK_Y1, DECK_Z = 29.6, -42.0, -19.0, 17.7
TAIL_X, TAIL_Y = 25.1, -58.3
CREASE_Y, CREASE_Z, POD_TOP_Z, NOSE_Z = -6.0, 10.8, 15.0, 2.9
CORNER = ((31.0, -19.0), (33.4, -17.2), (36.2, -13.4), (38.2, -8.6), (38.7, -6.0))      # rounded outer corner of a pod in plan
FORK_X, FORK_W, FORK_TIP, FORK_BACK = 20.85, 4.54, 41.8, 10.6
PANEL_T, PANEL_AT, PANEL_TOE = 2.2, (45.1, 37.0), 2.05                                    # outer face at the tip; toe angle
PANEL = ((-52.5, 14.4), (-54.6, 12.6), (-55.4, 9.5), (-52.8, 3.6), (-40.0, 1.6), (33.0, 0.5), (37.3, 0.5), (37.3, 1.4), (21.0, 5.0), (-7.0, 11.1), (-17.0, 12.6), (-35.0, 15.0))
FENDER = ((-35.0, ((34.7, 23.7), (37.5, 20.6), (41.2, 14.0))), (-17.0, ((33.6, 17.4), (38.0, 13.6), (41.8, 11.6))))
BLOCK_X, BLOCK = (0.6, 8.0), ((-5.5, 26.6), (-18.6, 43.8), (-21.0, 43.2), (-34.0, 31.6), (-34.0, 17.7), (-15.6, 17.7))
STUB_R, STUB_X = 2.35, -31.0

# ------------------------------------------------------------------ our own choices
BELLY, FLOOR, WALL, LID_T = 0.4, 1.6, 1.4, 1.5         # underside, top of the floor, walls, lid
SNUG, FIL = 0.15, 1.1
SLOT_Y0 = -15.2                                         # rear end of the weapon slot
STEP_T = 1.3                                           # the lid's upright band between deck and pods
LID_Y1 = 0.8                                           # the lid ends here on the pods
WHEEL_R, WHEEL_W, WHEEL_X, WHEEL_Y = 11.0, 6.4, 33.6, -45.3
N10 = dict(face=11.25, back=11.25, shaft=20.25, w=12.0, h=10.0)
MOTOR_X = TAIL_X - WALL - .06 - N10["face"]
BED = 0.8                                              # pads under the receiver, clear of the floor's corner radius
PACK, PACK_AT = (36.0, 18.0, 11.0), (-9.2, -26.2, FLOOR + 5.65)
RX, RX_AT = (19.0, 32.0, 2.5), (18.55, -19.0, FLOOR + BED + 1.25)
ESC, ESC_AT = (12.0, 23.0, 4.0), (19.2, -17.0, FLOOR + BED + 2.5 + .2 + 2.0)
MOTOR_HALF = 7.4                                       # Repeat 2004: half of its length over base and bell
BELL_X = DISC_X - DISC_T
WM_X = BELL_X - MOTOR_HALF
BASE_X = WM_X - MOTOR_HALF
BOLT_R, BOLT_AT, SHAFT_R = 7.5, 90.0, 1.5
ARM_T, ARM_R = 5.2, 12.0                               # left upright: plate and head
SEAT = 3.2                                             # both uprights stand on this height inside the pods
FOOT_L = dict(x=(-30.2, BASE_X), y=(-11.0, 9.4), h=5.4, screws=((-27.4, -8.0), (-27.4, 6.2), (-21.9, -8.0), (-21.9, 6.2)))
FOOT_R = dict(x=(2.4, 16.8), y=(2.6, 17.4), h=5.4, screws=((8.9, 5.4), (8.9, 13.2), (14.1, 5.4), (14.1, 13.2)))
CARRIER_X = (2.4, 6.2)
BRG = dict(r=3.5, flange_r=4.05, flange=0.8, w=3.0, x0=4.2)
LID_SCREWS = ((TAIL_X - WALL + 2.6, -38.6), (21.6, -55.0), (34.6, -2.0))
POST_R = 2.6
SWITCH_AT, SWITCH_PITCH = (18.5, -32.9), 15.0
SIDE_SCREWS = ((-27.6, 5.0), (4.0, 4.2))               # guard to tub, y and z
RAIL_SCREW = (40.6, 17.0)
RAIL_X = 39.2
BLOCK_SCREWS = ((4.3, -30.5), (4.3, -23.2))
FORK_SCREWS = (12.4,)
FORK_SEAT = 2.2
RAIL_GRIP, LUG_Z = 2.0, 3.9                             # rail over the lug; top of the lug
INSERT_R, INSERT_L = 1.6, 3.0                          # M2 heat-set insert

SCREWS = {
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "stator": dict(fastener="M3x8", head="button", into="tapped", grip=ARM_T),
    "disc": dict(fastener="M3x5", head="csk", into="tapped", grip=DISC_T),
    "foot": dict(fastener="M2x5", head="button", into="insert", grip=SEAT - BELLY - 1.4),
    "fork": dict(fastener="M2x6", head="button", into="tapped", grip=FORK_SEAT - BELLY - 0.9),
    "side": dict(fastener="M2x8", head="button", into="tapped", grip=PANEL_T),
    "rail": dict(fastener="M2x5", head="button", into="insert", grip=RAIL_GRIP),
    "block": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "switch": dict(fastener="M2x6", head="button", into="tapped", grip=0.5),
}
M2_CLR, M2_TAP, M3_CLR = FC.clearance(2) / 2, FC.tap_drill(2) / 2, FC.clearance(3) / 2
LEAD_SLOT = (-17.6, -13.2)                             # x range
HEAD_R, HEAD_K = 2.0, 1.4


def record(key):
    return hole_plan((0, 0, 0), (0, 0, 1), **SCREWS[key])[1].hole


# ------------------------------------------------------------------ outer body
def slope(y):
    return CREASE_Z + (NOSE_Z - CREASE_Z) * (y - CREASE_Y) / (POD_Y1 - CREASE_Y)


def facet(y):
    return POD_TOP_Z + (CREASE_Z - POD_TOP_Z) * (y - DECK_Y1) / (CREASE_Y - DECK_Y1)


def pz(pts, z0, z1):
    return Pos(0, 0, z0) * extrude(Polygon(*pts, align=None), z1 - z0, dir=(0, 0, 1))


def rounded(face, r, keep=lambda v: True):
    """Round the corners of a flat face one by one, a smaller radius where the full one does not fit."""
    todo = [v.center() for v in face.vertices() if keep(v.center())]
    for p in todo:
        for k in (1.0, 0.7, 0.4):
            near = [v for v in face.vertices() if (v.center() - p).length < 1e-4]
            if not near:
                break
            try:
                new = fillet(near, r * k)
            except Exception:  # noqa: BLE001
                continue
            if new.area > 0.9 * face.area:
                face = new
                break
    return face


def plan(d=0.0, y1=POD_Y1):
    """Outline seen from above, moved inwards by d; slot between the pods left open."""
    right = [(TAIL_X - d, TAIL_Y + d), (TAIL_X - d, DECK_Y0 + d), (DECK_X - d, DECK_Y0 + d), (DECK_X - d, DECK_Y1 - 1.4)]
    right += [(x - d, y) for x, y in CORNER if y < y1] + [(POD_X - d, y1 - d), (SLOT_X + d, y1 - d), (SLOT_X + d, SLOT_Y0 - d)]
    return Polygon(*right, *((-x, y) for x, y in reversed(right)), align=None)


def tops(y0=TAIL_Y - 2, y1=POD_Y1 + 2):
    """Top line from the side, back to front: deck, step, facet, slope."""
    return [(y0, DECK_Z), (DECK_Y1, DECK_Z), (DECK_Y1, POD_TOP_Z), (CREASE_Y, CREASE_Z), (y1, slope(y1))]


def under_top(z0, drop=0.0, band=0.0):
    """Everything under the top line lowered by `drop`, the step moved back by `band`."""
    a, b, c, d, e = tops()
    line = [(a[0], a[1] - drop), (b[0] - band, b[1] - drop), (c[0] - band, facet(c[0] - band) - drop), (d[0], d[1] - drop), (e[0], e[1] - drop)]
    return pyz([(a[0], z0), *line, (e[0], z0)], -FAR, FAR)


def upright(face, z0, z1=40):
    return Pos(0, 0, z0) * extrude(face, z1 - z0, dir=(0, 0, 1))


def body(z0=BELLY):
    """Closed outer body."""
    return upright(rounded(plan(), 1.6, lambda p: abs(abs(p.X) - SLOT_X) < .1 and p.Y < 0 or abs(abs(p.X) - TAIL_X) < .1 and p.Y > TAIL_Y + 1), z0) & under_top(z0)


# ------------------------------------------------------------------ tub
def rect(x0, x1, y0, y1):
    return Polygon((x0, y0), (x1, y0), (x1, y1), (x0, y1), align=None)


def post(x, y):
    """Outline of the post under a lid screw, run into the nearest wall."""
    if y < DECK_Y0:
        return rect(x - POST_R, FAR, TAIL_Y - 1, y + POST_R)
    if y < DECK_Y1:
        return rect(x - POST_R, FAR, DECK_Y0 - .5, y + POST_R)
    return rect(x - POST_R, FAR, y - POST_R, y + POST_R + 9)


def foot_box(f, side, grow=0.0, z1=None):
    """Foot of an upright, or with `grow` its pocket: rounded corners, eased lower edge."""
    (x0, x1), (y0, y1) = f["x"], f["y"]
    s = upright(rounded(rect(x0 - grow, x1 + grow, y0 - grow, y1 + grow), 1.5), SEAT, z1 or SEAT + f["h"])
    low = s.edges().group_by(Axis.Z)[0]
    return fillet(low, 1.05) if grow else chamfer(low, 1.15)


def foot_column(f):
    """What fits down the pocket: the foot's rounded outline, eased below."""
    return foot_box(f, 1, 0.0, 40)


def room():
    """The hollow of the tub: one outline with rounded corners, rounded along the floor too."""
    r = FOOT_R
    f = plan(WALL, LID_Y1 - 1.0 + WALL)
    for x, y in LID_SCREWS:
        f -= post(x, y)
        f -= post(x, y).mirror(Plane.YZ)
    f -= rect(SLOT_X, r["x"][1] + 1.5, r["y"][0] - 1.6, FAR)
    f = max(f.faces(), key=lambda q: q.area)
    s = upright(rounded(f, 1.5), FLOOR)
    return one(fillet(s.edges().group_by(Axis.Z)[0], 1.05))


def tab(x0, x1, y0, y1, z1, wall):
    """Block on the outside of the right wall at x0, blended into it."""
    s = bx(x0 - 1, x0, y0 - 2.2, y1 + 2.2, BELLY, wall) + bx(x0 - .5, x1, y0, y1, BELLY, z1)
    return soften(one(s), 1.05)


def drive_cradle():
    """Ribs round the right gearmotor."""
    y0, y1, z1 = WHEEL_Y - N10["w"] / 2 - SNUG, WHEEL_Y + N10["w"] / 2 + SNUG, WHEEL_R + 1
    bed = bx(MOTOR_X - 9, MOTOR_X + 9, WHEEL_Y - 3.5, WHEEL_Y + 3.5, FLOOR - .4, WHEEL_R - N10["h"] / 2 - .05)
    s = bed + bx(MOTOR_X - 8, MOTOR_X + 8, y1, y1 + 1.3, FLOOR - .4, z1) + bx(MOTOR_X - 8, MOTOR_X + 6, TAIL_Y + 1, y0, FLOOR - .4, z1)
    return s


def tub():
    outer = body()
    lid_line = under_top(BELLY, LID_T, STEP_T) + bx(-FAR, FAR, LID_Y1, FAR, -FAR, 40)
    s = one(outer - room())
    s += foot_seat() & outer
    s = one(one(s) & lid_line)
    s -= foot_box(FOOT_R, 1, SNUG, 40) + foot_box(FOOT_L, -1, SNUG, 40)
    for f in (FOOT_R, FOOT_L):
        for x, y in f["screws"]:
            s -= cz(M2_CLR, x, y, -1, SEAT + 1) + cz(HEAD_R + .2, x, y, -1, BELLY + HEAD_K)
    # forks: slot open to the nose and to the top, screw from below
    a = FORK_W / 2 + SNUG
    slot = upright(rounded(rect(FORK_X - a, FORK_X + a, FORK_BACK - SNUG, FAR), 1.1), FORK_SEAT)
    s -= both(fillet(slot.edges().group_by(Axis.Z)[0], 1.0))
    for y in FORK_SCREWS:
        s -= both(cz(M2_CLR, FORK_X, y, -1, FORK_SEAT + .5) + cz(HEAD_R + .2, FORK_X, y, -1, BELLY + .9))
    # outside: lug under the rail, blocks behind the guard's side screws
    (yr, zr), (yf, zf), ly = *SIDE_SCREWS, RAIL_SCREW[1]
    s += both(tab(POD_X, 42.6, ly - 4, ly + 4, LUG_Z, 5.2))
    s += both(tab(DECK_X, panel_x(yr - 5) - PANEL_T - .1, yr - 3.2, yr + 3.2, 9.0, 12.0))
    s += both(tab(POD_X, panel_x(yf - 5) - PANEL_T - .1, yf - 3.5, yf + 3.5, 6.4, 7.5))
    s += both(drive_cradle()) + board_ribs()
    for x, y in LID_SCREWS:
        s -= both(cz(M2_TAP, x, y, top_at(y) - SCREW_L["lid"] - .2, 40))
    for y, z in SIDE_SCREWS:
        s -= both(cx(M2_TAP, panel_x(y) - 9, panel_x(y), y, z))
    s -= both(cz(INSERT_R, *RAIL_SCREW, LUG_Z - INSERT_L - .1, 9))
    s -= both(bx(TAIL_X - WALL - .2, TAIL_X + 1, WHEEL_Y - 2.6, WHEEL_Y + 2.6, WHEEL_R - 2.6, 40))       # drive shafts drop into open slots
    return one(s)


def foot_seat():
    """Raised floor under the left upright."""
    l = FOOT_L
    return bx(l["x"][0] - 1.6, -SLOT_X, l["y"][0] - 1.6, LID_Y1, BELLY, SEAT) + bx(l["x"][0] - 1.6, -SLOT_X, LID_Y1 - 1.2, FORK_BACK - .5, BELLY, 40)


SCREW_L = {k: float(v["fastener"].split("x")[1]) for k, v in SCREWS.items()}


def top_at(y):
    return DECK_Z if y < DECK_Y1 else facet(y) if y < CREASE_Y else slope(y)


def seat_at(y):
    """Height a lid screw's head sits at: a flat spot where the lid slopes."""
    return top_at(y) if y < DECK_Y1 else top_at(y + HEAD_R)


def board_ribs():
    """Rear stop of the pack, pads under the receiver."""
    z0 = FLOOR - .4
    (px, py, _), (rx, ry, _), (l, w, _) = PACK_AT, RX_AT, PACK
    back = py - w / 2 - SNUG
    s = bx(px - 13, px - 6, back - 1.35, back, z0, 8) + bx(px + 6, px + 13, back - 1.35, back, z0, 8)
    s += bx(-DECK_X + WALL - .4, px - l / 2 - SNUG, py - 4, py + 4, z0, 10)
    for y in (ry - 13, ry + 13):
        s += bx(rx - 6, rx + 6, y - 1.5, y + 1.5, z0, FLOOR + BED)
    return s


# ------------------------------------------------------------------ lid
def lid():
    front = bx(-FAR, FAR, -FAR, LID_Y1 - .15, -FAR, FAR)
    s = one((body() - under_top(BELLY - 5, LID_T, STEP_T)) & front)
    r, l = FOOT_R, FOOT_L
    s -= bx(l["x"][0] - .4, -SLOT_X + 2, l["y"][0] - .4, FAR, 0, 40)
    for x, y in LID_SCREWS:
        s -= both(cz(M2_CLR, x, y, 0, 40) + cz(HEAD_R + .2, x, y, seat_at(y), 40))
    x, y = SWITCH_AT
    p = SWITCH_PITCH / 2
    s -= bx(x - 5.7, x + 5.7, y - 3.2, y + 3.2, 0, 40)
    ears = bx(x + 5.7, x + 9.3, y - 2.5, y + 2.5, DECK_Z - 7, DECK_Z - LID_T + .3) + bx(x - 9.3, x - 5.7, y - 2.5, y + 2.5, DECK_Z - 7, DECK_Z - LID_T + .3)
    s += ears
    for k in (-p, p):
        s -= cz(M2_TAP, x + k, y, 0, 40)
    for bx_, by in BLOCK_SCREWS:
        s -= cz(M2_CLR, bx_, by, 0, 40)
    s -= bx(x - 10.4, x + 10.4, y - 3.2, y + 3.2, DECK_Z - LID_T + .3, 40)
    # pegs that hold motors, pack and ESC down
    s += both(bx(MOTOR_X - 6, MOTOR_X + 6, WHEEL_Y - .7, WHEEL_Y + .7, WHEEL_R + N10["h"] / 2 + .1, DECK_Z - .5))
    s += bx(PACK_AT[0] - 10, PACK_AT[0] + 6, PACK_AT[1] - .7, PACK_AT[1] + .7, PACK_AT[2] + PACK[2] / 2 + .1, DECK_Z - .5)
    s -= bx(*LEAD_SLOT, DECK_Y1 - 2, l["y"][0], 12, DECK_Z - LID_T)            # weapon leads: through the step, up to the motor
    end = PACK_AT[0] + PACK[0] / 2 + SNUG
    s += bx(end, end + 1.2, PACK_AT[1] - 1, PACK_AT[1] + 6, RX_AT[2] + RX[2] / 2 + .3, DECK_Z - .5)
    ex, ey, ez = ESC_AT
    w, l, z0 = ESC[0] / 2 + SNUG, ESC[1] / 2 + SNUG, ez - ESC[2] / 2 + .4
    s += bx(ex - .7, ex + .7, ey - 5, ey + 5, ez + ESC[2] / 2 + .05, facet(ey) - .6) & under_top(0, .5)
    for y0, y1 in ((ey - 6, ey - 4), (ey + 3, ey + 5)):
        s += (bx(ex + w, ex + w + 1.3, y0, y1, z0, 40) + bx(ex - w - 1.3, ex - w, y0, y1, z0, 40)) & under_top(0, .5)
    ends = bx(ex - 1.2, ex + 1.2, ey - l - 1.0, ey - l, z0, 40)
    for x0 in (ex - 5, ex + 2.6):
        ends += bx(x0, x0 + 2.4, ey + l, ey + l + 1.0, z0, 40)
    s += ends & under_top(0, .5)
    return one(s)


# ------------------------------------------------------------------ weapon
def ring_points(y, z, r, n=48):
    return [(y + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def hull(pts):
    from scipy.spatial import ConvexHull
    return [pts[i] for i in ConvexHull(pts).vertices]


def bolt_circle():
    return [polar(BOLT_R, BOLT_AT + 120 * k) for k in range(3)]


def foot_taps(f):
    """Bores for the heat-set inserts, open at the foot's underside."""
    s = None
    for x, y in f["screws"]:
        h = cz(INSERT_R, x, y, 0, SEAT + INSERT_L + .1) + cz(M2_CLR, x, y, 0, SEAT + INSERT_L + .9)
        s = h if s is None else s + h
    return s


def arm():
    """Left upright: the motor's base bolts on its inner face; black stub on the outside."""
    f = FOOT_L
    (y0, y1) = f["y"]
    x1, x0 = BASE_X, BASE_X - ARM_T
    s = pyz(hull(ring_points(AXIS_Y, AXIS_Z, ARM_R) + [(y0, SEAT + 1.3), (y1, SEAT + 1.3), (y0, 13)]), x0, x1)
    s += foot_box(f, -1)
    s = one(soften(one(s), 1.6) & (foot_column(f) + bx(-FAR, FAR, -FAR, FAR, slope(2.0), FAR)))
    s += cx(STUB_R, STUB_X, x0 + 1, AXIS_Y, AXIS_Z)
    s -= cx(2.9, x1 - 1.4, x1 + 1, AXIS_Y, AXIS_Z) + cx(1.9, x1 - 3.2, x1 + 1, AXIS_Y, AXIS_Z)
    for y, z in bolt_circle():
        s -= cx(M3_CLR, x0 - 1, x1 + 1, AXIS_Y + y, AXIS_Z + z)
    return one(s - foot_taps(f))


def carrier():
    """Right upright: housing of the outboard bearing, foot in the right pod, shoulder behind the name block."""
    f, (x0, x1) = FOOT_R, CARRIER_X
    (y0, y1) = f["y"]
    s = pyz(hull(ring_points(AXIS_Y, AXIS_Z, HOUSE_R) + [(y0, SEAT + 1.3), (y1, SEAT + 1.3), (-4.0, 13.0), (-11.5, 21.5)]), x0, x1)
    s -= bx(-FAR, FAR, -FAR, y0, -FAR, 12.4) & pyz([(-FAR, -FAR), (-FAR, 60), (y0 - 14, facet(-11.0) + .6), (CREASE_Y, CREASE_Z + .6), (y0, slope(y0) + .6), (y0, -FAR)], -FAR, FAR)
    s += foot_box(f, 1) & pyz([(-20, 0), (-20, slope(-20)), (POD_Y1, slope(POD_Y1)), (POD_Y1, 0)], -FAR, FAR)
    s = one(soften(one(s), 1.6) & (foot_column(f) + bx(-FAR, FAR, -FAR, FAR, slope(1.0), FAR)))
    s += cx(HOUSE_R, x0, HOUSE_X, AXIS_Y, AXIS_Z)
    s += Pos((HOUSE_X + CAP_X) / 2, AXIS_Y, AXIS_Z) * Rot(0, 90, 0) * Cone(HOUSE_R, CAP_R, CAP_X - HOUSE_X)
    b = BRG
    s -= cx(b["flange_r"] + .15, x0 - 1, b["x0"] + b["flange"], AXIS_Y, AXIS_Z) + cx(b["r"], x0, b["x0"] + b["w"], AXIS_Y, AXIS_Z) + cx(CAP_HOLE, x0, FAR, AXIS_Y, AXIS_Z)
    return one(s - foot_taps(f))


def rim_points():
    out = []
    for turn in (0, 180):
        out.append([polar(DISC_R * k, TOOTH_AT - turn - a) for a, k in RIM])
    return out


def disc():
    """In its own frame: spin axis on x through the origin."""
    a, b = rim_points()
    root_a, root_b = (polar(DISC_R * .915, TOOTH_AT - t - 178) for t in (0, 180))
    edges = [Spline(*a), Line(a[-1], root_a), Line(root_a, b[0]), Spline(*b), Line(b[-1], root_b), Line(root_b, a[0])]
    f = make_face(edges)
    f = fillet([v for v in f.vertices() if min((v.center() - Vector(*q)).length for q in (root_a, root_b)) < .02], .8)
    (r0, r1), (w0, w1) = WIN_R, WIN_SPAN
    for turn in (0, 180):
        win = make_face([CenterArc((0, 0), r1, w0 + turn, w1 - w0), Line(polar(r1, w1 + turn), polar(r0, w1 + turn)),
                         CenterArc((0, 0), r0, w0 + turn, w1 - w0), Line(polar(r0, w0 + turn), polar(r1, w0 + turn))])
        f -= fillet(win.vertices(), 1.5)
    f = f.faces()[0]
    s = Plane((-DISC_T, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(f, DISC_T, dir=(0, 0, 1))
    s -= cx(SHAFT_R + .1, -FAR, FAR, 0, 0)
    for y, z in bolt_circle():
        s -= cx(M3_CLR, -FAR, FAR, y, z) + Pos(-.85, y, z) * Rot(0, 90, 0) * Cone(1.4, 3.15, 1.75)
    return one(s)


def hub():
    """Turned collar between the disc and the bearing's inner ring, in the disc's frame."""
    x1 = HUB_X - DISC_X
    s = cx(HUB_R, 0, x1, 0, 0) + cx(2.3, 0, BRG["x0"] - DISC_X, 0, 0) - cx(SHAFT_R, -1, FAR, 0, 0)
    return one(s)


def bearing():
    b = BRG
    s = cx(b["r"], 0, b["w"], 0, 0) + cx(b["flange_r"], 0, b["flange"], 0, 0) - cx(1.5, -1, 9, 0, 0)
    return one(s)


# ------------------------------------------------------------------ guards, forks, name block, wheels
def panel_x(y):
    """Outer face of the right guard at y."""
    x, y1 = PANEL_AT
    return x - (y1 - y) * math.tan(math.radians(PANEL_TOE))


def guard():
    """Right guard: toed-in side plate, rail along the pod, fender in front of the wheel."""
    x, y1 = PANEL_AT
    s = Pos(x, y1, 0) * Rot(0, 0, -PANEL_TOE) * Pos(0, -y1, 0) * pyz(PANEL, -PANEL_T, 0)
    rail = pyz([(-7.0, BELLY), (36.9, BELLY), (36.9, 1.4), (21.0, 5.0), (-7.0, 11.1)], RAIL_X, 50) & pz([(RAIL_X, -8), (RAIL_X, 28.5), (42.4, 37), (panel_x(37) - .3, 37), (panel_x(-8) - .3, -8)], -5, 40)
    s += rail
    secs = []
    for y, (a, b, c) in FENDER:
        t = 1.5
        pts = [a, b, c, (c[0] - t, c[1] - .6), (b[0] - 1.35, b[1] - .9), (a[0] - .9, a[1] - 1.4)]
        secs.append(Plane((0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * Polygon(*pts, align=None))
    s += loft(secs, ruled=True)
    lx, ly = RAIL_SCREW
    s -= bx(RAIL_X - 1, 42.8, ly - 6.0, ly + 6.0, 0, LUG_Z + .05)
    yf = SIDE_SCREWS[1][0]
    s -= bx(RAIL_X - 1, panel_x(yf) - PANEL_T, yf - 5.5, yf + 5.5, 0, 7.8)
    s = one(s)
    s -= cz(M2_CLR, lx, ly, 0, 40) + cz(HEAD_R + .1, lx, ly, LUG_Z + RAIL_GRIP, 40)
    for y, z in SIDE_SCREWS:
        s -= cx(M2_CLR, 30, 60, y, z)
    return one(s)


def fork():
    """Right ground fork: wedge bar, heel in the pod, tip on the floor."""
    b, t = FORK_BACK, FORK_TIP
    pts = [(b, FORK_SEAT), (b, slope(b) + .5), (POD_Y1, NOSE_Z + .7), (t, .9), (t, 0), (POD_Y1 + 3, 0), (POD_Y1 + .3, FORK_SEAT)]
    s = pyz(pts, FORK_X - FORK_W / 2, FORK_X + FORK_W / 2)
    low = [e for e in s.edges() if e.length > 2 and abs((e @ 0).Z - FORK_SEAT) < .01 and abs((e @ 1).Z - FORK_SEAT) < .01 and (e @ .5).Y < POD_Y1]
    s = chamfer(low, 1.1)
    s = chamfer([e for e in s.edges().filter_by(Axis.Z) if (e @ .5).Y < b + .1 and e.length > 2], 0.8)
    for i, y in enumerate(FORK_SCREWS):
        s -= cz(M2_TAP, FORK_X, y, 0, BELLY + .9 + SCREW_L["fork"] + .2)
    return one(s)


def block():
    """Blue name block on the deck, beside the disc."""
    x0, x1 = BLOCK_X
    s = pyz(BLOCK, x0, x1)
    core = [(-9.5, 24.4), (-18.9, 40.6), (-20.6, 40.4), (-32.6, 30.4), (-32.6, 23.7), (-15.0, 23.7)]
    s -= pyz(core, x0 + 1.4, x1 - 1.4)
    for x, y in BLOCK_SCREWS:
        s -= cz(M2_TAP, x, y, 0, DECK_Z + SCREW_L["block"] - LID_T + .2)
    return one(s)


def wheel():
    """In its own frame, axle on x."""
    s = cx(WHEEL_R, -WHEEL_W / 2, WHEEL_W / 2, 0, 0) - cx(8.6, 1.0, WHEEL_W, 0, 0) + cx(3.0, TAIL_X + .5 - WHEEL_X, WHEEL_W / 2, 0, 0)
    s -= cx(1.5, -FAR, FAR, 0, 0) - bx(-FAR, FAR, -5, 5, 1.05, 5)
    return one(s)


PARTS = {"tub": tub, "lid": lid, "arm": arm, "carrier": carrier, "disc": disc, "hub": hub, "bearing": bearing, "guard_r": guard, "guard_l": lambda: flip(guard()),
         "fork_r": fork, "fork_l": lambda: flip(fork()), "block": block, "wheel": wheel}


def build(part):
    return PARTS[part]()


if __name__ == "__main__":
    import time
    for k in sys.argv[1:] or PARTS:
        t = time.time()
        try:
            b = build(k)
            c = b.center()
            bb = b.bounding_box()
            print(f"{k:8s} vol {b.volume:7.0f} valid {b.is_valid} {tuple(bb.min)} {tuple(bb.max)} com {tuple(round(v, 2) for v in c)} {time.time() - t:.1f}s", flush=True)
        except Exception as ex:  # noqa: BLE001
            import traceback
            print(k, "FAIL", type(ex).__name__, ex, traceback.format_exc()[-300:])
