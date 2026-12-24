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

from build123d import Axis, Circle, Cone, Cylinder, Line, Plane, Polygon, Pos, Rot, Solid, Spline, Vector, extrude, fillet, loft, make_face, make_hull  # noqa: E402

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
TAIL_X, TAIL_Y = 24.9, -58.3
CREASE_Y, CREASE_Z, POD_TOP_Z, NOSE_Z = -6.0, 10.8, 15.0, 2.9
CORNER = ((31.0, -19.0), (33.4, -17.2), (36.2, -13.4), (38.2, -8.6), (38.7, -6.0))      # rounded outer corner of a pod in plan
FORK_X, FORK_W, FORK_TIP, FORK_BACK = 20.85, 4.54, 41.8, 10.0
PANEL_T, PANEL_AT, PANEL_TOE = 2.2, (45.1, 37.0), 2.05                                    # outer face at the tip; toe angle
PANEL = ((-52.5, 14.4), (-54.6, 12.6), (-55.4, 9.5), (-52.8, 3.6), (-40.0, 1.6), (33.0, 0.5), (37.3, 0.5), (37.3, 1.4), (21.0, 5.0), (-7.0, 11.1), (-17.0, 12.6), (-35.0, 15.0))
FENDER = ((-35.0, ((34.7, 23.7), (37.5, 20.6), (41.2, 14.0))), (-17.0, ((33.6, 17.4), (38.0, 13.6), (41.8, 11.6))))
BLOCK_X, BLOCK = (0.6, 8.0), ((-5.5, 26.6), (-18.6, 43.8), (-21.0, 43.2), (-34.0, 31.6), (-34.0, 17.7), (-15.6, 17.7))
STUB_R, STUB_X = 2.35, -31.0

# ------------------------------------------------------------------ our own choices
BELLY, FLOOR, WALL, LID_T = 0.6, 1.8, 1.4, 1.5         # underside, top of the floor, walls, lid
SNUG, FIL = 0.15, 1.1
STEP_T = 1.3                                           # the lid's upright band between deck and pods
LID_Y1 = 2.0                                           # the lid ends here on the pods
WHEEL_R, WHEEL_W, WHEEL_X, WHEEL_Y = 11.0, 6.4, 33.6, -46.0
N10 = dict(face=11.25, back=11.25, shaft=20.25, w=12.0, h=10.0)
MOTOR_X = 34.0 - N10["shaft"]
PACK, PACK_AT = (36.0, 18.0, 11.0), (-9.9, -29.6, 10.1)
RX, RX_AT = (32.0, 19.0, 2.5), (-9.9, -29.9, FLOOR + 1.25)
ESC, ESC_AT = (23.0, 12.0, 4.0), (21.8, -11.4, FLOOR + 2.0)
MOTOR_HALF = 7.4                                       # Repeat 2004: half of its length over base and bell
BELL_X = DISC_X - DISC_T
WM_X = BELL_X - MOTOR_HALF
BASE_X = WM_X - MOTOR_HALF
BOLT_R, BOLT_AT, SHAFT_R = 7.5, 90.0, 1.5
ARM_T, ARM_R = 5.2, 12.0                               # left upright: plate and head
SEAT = 3.6                                             # both uprights stand on this height inside the pods
FOOT_L = dict(x=(-30.2, BASE_X), y=(-11.0, 9.2), h=5.0, screws=((-27.6, -8.4), (-27.6, 6.6), (-21.8, -8.4), (-21.8, 6.6)))
FOOT_R = dict(x=(2.4, 16.0), y=(3.2, 18.2), h=4.8, screws=((8.8, 5.8), (8.8, 15.6), (13.4, 5.8), (13.4, 15.6)))
CARRIER_X = (2.4, 6.2)
BRG = dict(r=3.5, flange_r=4.05, flange=0.8, w=3.0, x0=4.2)
LID_SCREWS = ((26.6, -38.6), (21.6, -55.0), (34.6, -4.6))
POST_R = 2.6
SWITCH_AT, SWITCH_PITCH = (17.6, -32.0), 15.0
SIDE_SCREWS = ((-29.0, 5.0), (4.0, 4.2))               # guard to tub, y and z
RAIL_SCREW = (40.6, 17.0)
RAIL_X = 38.9
BLOCK_SCREWS = ((4.3, -30.5), (4.3, -22.5))
FORK_SCREWS = (13.5, 22.0)
FORK_SEAT = 2.4

SCREWS = {
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "stator": dict(fastener="M3x8", head="button", into="tapped", grip=ARM_T),
    "disc": dict(fastener="M3x5", head="csk", into="tapped", grip=DISC_T),
    "foot": dict(fastener="M2x6", head="button", into="tapped", grip=SEAT - BELLY - 1.4),
    "fork": dict(fastener="M2x5", head="button", into="tapped", grip=FORK_SEAT - BELLY),
    "side": dict(fastener="M2x8", head="button", into="tapped", grip=PANEL_T),
    "rail": dict(fastener="M2x5", head="button", into="tapped", grip=2.2),
    "block": dict(fastener="M2x6", head="button", into="tapped", grip=LID_T),
    "switch": dict(fastener="M2x5", head="button", into="tapped", grip=0.5),
}
M2_CLR, M2_TAP, M3_CLR = FC.clearance(2) / 2, FC.tap_drill(2) / 2, FC.clearance(3) / 2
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


def pod_plan(d=0.0):
    """Right pod in plan, sides moved inwards by d."""
    corner = [(x - d, y) for x, y in CORNER]
    return [(SLOT_X + d, DECK_Y1 - 2), (CORNER[0][0] - d, DECK_Y1 - 2), *corner, (POD_X - d, POD_Y1 - d), (SLOT_X + d, POD_Y1 - d)]


def body(d=0.0, z0=BELLY, top=0.0, front=POD_Y1):
    """Closed outer body; d moves the side walls in, `top` lowers every upper face."""
    t = top
    pod = pz(pod_plan(d), z0, 40) & pyz([(DECK_Y1 - 3, z0), (DECK_Y1 - 3, POD_TOP_Z - t), (DECK_Y1, POD_TOP_Z - t), (CREASE_Y, CREASE_Z - t), (POD_Y1, NOSE_Z - t), (POD_Y1, z0)], -FAR, FAR)
    mid = bx(-DECK_X + d, DECK_X - d, DECK_Y0 + d, DECK_Y1 - (STEP_T if t else d), z0, DECK_Z - t)
    neck = bx(-SLOT_X - 1, SLOT_X + 1, DECK_Y1 - 4, DECK_Y1 + 3.8 - d, z0, POD_TOP_Z - t)
    tail = bx(-TAIL_X + d, TAIL_X - d, TAIL_Y + d, DECK_Y0 + 1 + 2 * d, z0, DECK_Z - t)
    return (mid + tail + neck + both(pod)) & bx(-FAR, FAR, -FAR, front, -FAR, FAR)


# ------------------------------------------------------------------ tub
def post(x, y):
    """Post under a lid screw, run into the nearest wall."""
    if y < DECK_Y0:
        s = bx(x - POST_R, TAIL_X - .5, TAIL_Y + .5, y + POST_R, FLOOR - .4, 40)
    elif y < DECK_Y1:
        s = bx(x - POST_R, DECK_X - .5, DECK_Y0 + .5, y + POST_R, FLOOR - .4, 40)
    else:
        s = bx(x - POST_R, POD_X - .5, y - POST_R, y + POST_R, FLOOR - .4, 40)
    return s


def foot_box(f, side, grow=0.0, z1=None):
    (x0, x1), (y0, y1) = f["x"], f["y"]
    return bx(x0 - grow, x1 + grow, y0 - grow, y1 + grow, SEAT, z1 or SEAT + f["h"])


def solid_parts():
    """Where the pods stay solid: seats of the uprights, nose, lug under the rail."""
    r, l = FOOT_R, FOOT_L
    return (bx(SLOT_X, r["x"][1] + 1.6, r["y"][0] - 1.6, POD_Y1, BELLY, 40) + bx(l["x"][0] - 1.6, -SLOT_X, l["y"][0] - 1.6, POD_Y1, BELLY, SEAT)
            + both(bx(SLOT_X, POD_X, FORK_BACK - 1.6, POD_Y1, BELLY, 40)))


def drive_cradle():
    """Ribs round the right gearmotor."""
    y0, y1, z1 = WHEEL_Y - N10["w"] / 2 - SNUG, WHEEL_Y + N10["w"] / 2 + SNUG, WHEEL_R + 1
    bed = bx(MOTOR_X - 9, MOTOR_X + 9, WHEEL_Y - 3.5, WHEEL_Y + 3.5, FLOOR - .4, WHEEL_R - N10["h"] / 2 - .05)
    s = bed + bx(MOTOR_X - 8, MOTOR_X + 8, y1, y1 + 1.3, FLOOR - .4, z1) + bx(MOTOR_X - 8, MOTOR_X + 6, TAIL_Y + 1, y0, FLOOR - .4, z1)
    return s


def tub():
    outer = body()
    room = body(WALL, FLOOR, 0, front=FORK_BACK + 2)
    s = outer - (room - solid_parts())
    s = one(s)
    skin = body(-1, BELLY - 1, LID_T, front=LID_Y1)                     # what the lid may not take
    above = body(-1, BELLY - 1, -5, front=LID_Y1) - skin
    s -= above
    for x, y in LID_SCREWS:
        s += both(post(x, y)) & skin & outer
    s = soften(one(s))
    # seats of the uprights
    s -= foot_box(FOOT_R, 1, SNUG, 40) + foot_box(FOOT_L, -1, SNUG, 40)
    for f in (FOOT_R, FOOT_L):
        for x, y in f["screws"]:
            s -= cz(M2_CLR, x, y, -1, SEAT + 1) + cz(HEAD_R + .2, x, y, -1, BELLY + HEAD_K)
    # forks: slot from the nose, screws from below
    a = FORK_W / 2 + SNUG
    s -= both(bx(FORK_X - a, FORK_X + a, FORK_BACK - SNUG, FAR, FORK_SEAT, 40))
    for y in FORK_SCREWS:
        s -= both(cz(M2_CLR, FORK_X, y, -1, FORK_SEAT + 1) + cz(HEAD_R + .2, FORK_X, y, -1, BELLY + .9))
    # guards: lug under the rail, side blocks
    lug = bx(POD_X - 1, 42.6, RAIL_SCREW[1] - 4, RAIL_SCREW[1] + 4, BELLY, 3.7)
    s += both(lug)
    (yr, zr), (yf, zf) = SIDE_SCREWS
    s += both(bx(DECK_X - 1, panel_x(yr) - PANEL_T - .1, yr - 4, yr + 4, BELLY, 10.0) + bx(POD_X - 1, panel_x(yf) - PANEL_T - .1, yf - 3.5, yf + 3.5, BELLY, 7.6))
    s += both(drive_cradle())
    for x, y in LID_SCREWS:
        s -= both(cz(M2_TAP, x, y, top_at(y) - SCREW_L["lid"] - .2, 40))
    for y, z in SIDE_SCREWS:
        s -= both(cx(M2_TAP, panel_x(y) - 9, panel_x(y), y, z))
    s -= both(cz(M2_TAP, *RAIL_SCREW, 0, 4))
    # drive shafts leave through open slots
    s -= both(bx(TAIL_X - WALL - .2, TAIL_X + 1, WHEEL_Y - 2.6, WHEEL_Y + 2.6, WHEEL_R - 2.6, 40))
    s += board_ribs()
    return one(s)


SCREW_L = {k: float(v["fastener"].split("x")[1]) for k, v in SCREWS.items()}


def top_at(y):
    return DECK_Z if y < DECK_Y1 else facet(y) if y < CREASE_Y else slope(y)


def board_ribs():
    """Stops round pack, receiver and weapon ESC."""
    z0 = FLOOR - .4
    px, py, _ = PACK_AT
    a = px + PACK[0] / 2 + SNUG
    s = bx(a, a + 1.4, py - 7, py + 7, z0, 11)
    ex, ey, _ = ESC_AT
    w, l = ESC[0] / 2 + SNUG, ESC[1] / 2 + SNUG
    s += bx(ex - 5, ex + 5, ey - l - 1.3, ey - l, z0, 5) + bx(ex - 5, ex + 5, ey + l, ey + l + 1.3, z0, 5)
    s += bx(ex + w, ex + w + 1.3, ey - 3, ey + 3, z0, 5) + bx(ex - w - 1.3, ex - w, ey - 3, ey + 3, z0, 5)
    return s


# ------------------------------------------------------------------ lid
def lid():
    s = body(0, BELLY, 0, front=LID_Y1 - .15) - body(-1, BELLY - 1, LID_T, front=FAR)
    s = one(s)
    r, l = FOOT_R, FOOT_L
    s -= bx(l["x"][0] - .4, -SLOT_X + 2, l["y"][0] - .4, FAR, 0, 40)
    for x, y in LID_SCREWS:
        s -= both(cz(M2_CLR, x, y, 0, 40))
    x, y = SWITCH_AT
    p = SWITCH_PITCH / 2
    s -= bx(x - 5.7, x + 5.7, y - 3.2, y + 3.2, 0, 40)
    ears = bx(x + 5.7, x + 5.7 + 4.6, y - 2.9, y + 2.9, DECK_Z - 6, DECK_Z - LID_T + .3) + bx(x - 5.7 - 4.6, x - 5.7, y - 2.9, y + 2.9, DECK_Z - 6, DECK_Z - LID_T + .3)
    s += ears
    for k in (-p, p):
        s -= cz(M2_TAP, x + k, y, 0, 40)
    for bx_, by in BLOCK_SCREWS:
        s -= cz(M2_CLR, bx_, by, 0, 40)
    # pegs that hold motors, pack and ESC down
    s += both(bx(MOTOR_X - 6, MOTOR_X + 6, WHEEL_Y - .7, WHEEL_Y + .7, WHEEL_R + N10["h"] / 2 + .1, DECK_Z - .5))
    s += bx(PACK_AT[0] - 10, PACK_AT[0] + 6, PACK_AT[1] - .7, PACK_AT[1] + .7, PACK_AT[2] + PACK[2] / 2 + .1, DECK_Z - .5)
    ex, ey, ez = ESC_AT
    s += bx(ex - .7, ex + .7, ey - 3.5, ey + 1, ez + ESC[2] / 2 + SNUG, facet(ey) - .6)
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
    s = None
    for x, y in f["screws"]:
        h = cz(M2_TAP, x, y, 0, BELLY + HEAD_K + SCREW_L["foot"] + .3)
        s = h if s is None else s + h
    return s


def arm():
    """Left upright: the motor's base bolts on its inner face; black stub on the outside."""
    f = FOOT_L
    (y0, y1) = f["y"]
    x1, x0 = BASE_X, BASE_X - ARM_T
    s = pyz(hull(ring_points(AXIS_Y, AXIS_Z, ARM_R) + [(y0, SEAT), (y1, SEAT), (y0, 13)]), x0, x1)
    s += foot_box(f, -1)
    s = soften(one(s), 1.6)
    s += cx(STUB_R, STUB_X, x0 + 1, AXIS_Y, AXIS_Z)
    s -= cx(2.9, x1 - 1.4, x1 + 1, AXIS_Y, AXIS_Z) + cx(1.9, x1 - 3.2, x1 + 1, AXIS_Y, AXIS_Z)
    for y, z in bolt_circle():
        s -= cx(M3_CLR, x0 - 1, x1 + 1, AXIS_Y + y, AXIS_Z + z)
    return one(s - foot_taps(f))


def carrier():
    """Right upright: housing of the outboard bearing, foot in the right pod, shoulder behind the name block."""
    f, (x0, x1) = FOOT_R, CARRIER_X
    (y0, y1) = f["y"]
    s = pyz(hull(ring_points(AXIS_Y, AXIS_Z, HOUSE_R) + [(y0, SEAT), (y1, SEAT), (-4.0, 13.0), (-11.5, 21.5)]), x0, x1)
    s -= bx(-FAR, FAR, -FAR, y0, -FAR, 12.4) & pyz([(-FAR, -FAR), (-FAR, 60), (y0 - 14, facet(-11.0) + .6), (CREASE_Y, CREASE_Z + .6), (y0, slope(y0) + .6), (y0, -FAR)], -FAR, FAR)
    s += foot_box(f, 1)
    s = soften(one(s), 1.6)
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
        from build123d import CenterArc
        win = make_face([CenterArc((0, 0), r1, w0 + turn, w1 - w0), Line(polar(r1, w1 + turn), polar(r0, w1 + turn)),
                         CenterArc((0, 0), r0, w0 + turn, w1 - w0), Line(polar(r0, w0 + turn), polar(r1, w0 + turn))])
        f -= fillet(win.vertices(), 1.5)
    f = f.faces()[0]
    s = Plane((-DISC_T, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(f, DISC_T, dir=(0, 0, 1))
    s -= cx(SHAFT_R + .1, -FAR, FAR, 0, 0)
    for y, z in bolt_circle():
        s -= cx(M3_CLR, -FAR, FAR, y, z) + Pos(-.75, y, z) * Rot(0, 90, 0) * Cone(1.5, 3.05, 1.55)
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
    s -= bx(RAIL_X - 1, 42.8, ly - 4.2, ly + 4.2, 0, 3.8)
    yf = SIDE_SCREWS[1][0]
    s -= bx(RAIL_X - 1, panel_x(yf) - PANEL_T, yf - 3.7, yf + 3.7, 0, 7.8)
    s = one(s)
    s -= cz(M2_CLR, lx, ly, 0, 40) + cz(HEAD_R + .1, lx, ly, slope(ly) + .05, 40)
    for y, z in SIDE_SCREWS:
        s -= cx(M2_CLR, 30, 60, y, z)
    return one(s)


def fork():
    """Right ground fork: wedge bar, heel in the pod, tip on the floor."""
    b, t = FORK_BACK, FORK_TIP
    pts = [(b, FORK_SEAT), (b, slope(b) + .5), (POD_Y1, NOSE_Z + .7), (t, .9), (t, 0), (POD_Y1 + 3, 0), (POD_Y1 + .3, FORK_SEAT)]
    s = pyz(pts, FORK_X - FORK_W / 2, FORK_X + FORK_W / 2)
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
    s = cx(WHEEL_R, -WHEEL_W / 2, WHEEL_W / 2, 0, 0) - cx(8.6, 1.0, WHEEL_W, 0, 0) + cx(3.4, -WHEEL_W / 2, WHEEL_W / 2, 0, 0)
    s -= cx(1.5, -FAR, FAR, 0, 0) - bx(-FAR, FAR, -5, 5, 1.0, 5)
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
