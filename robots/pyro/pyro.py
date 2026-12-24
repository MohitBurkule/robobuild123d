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
HOUSE_R, HOUSE_X, CAP_X, CAP_R, CAP_HOLE = 8.2, 8.0, 11.8, 5.6, 2.65
SLOT_X, POD_X, POD_Y1 = 6.3, 38.7, 30.0                # pods: inner side, outer side, front
DECK_X, DECK_Y0, DECK_Y1, DECK_Z = 29.6, -42.0, -19.0, 17.7
SHOULDER_Y = -17.7                                     # the pods start to widen here
TAIL_X, TAIL_Y = 25.3, -58.3
CREASE_Y, CREASE_Z, POD_TOP_Z, NOSE_Z = -6.0, 10.8, 15.0, 2.9
CORNER = ((33.6, -15.8), (36.2, -13.4), (38.2, -8.6), (38.7, -6.0))      # rounded outer corner of a pod in plan
FORK_X, FORK_W, FORK_TIP, FORK_BACK = 20.85, 4.54, 41.8, 10.6
PANEL_T, PANEL_AT, PANEL_TOE = 2.2, (45.1, 37.0), 2.05                                    # outer face at the tip; toe angle
PANEL = ((-52.5, 14.4), (-54.6, 12.6), (-55.4, 9.5), (-52.8, 3.6), (-40.0, 1.6), (33.0, 0.5), (37.3, 0.5), (37.3, 1.4), (21.6, 5.0), (14.4, 5.0), (13.2, 6.7), (-7.0, 11.1), (-17.0, 12.6), (-35.0, 15.0))
FENDER = ((-35.0, ((34.7, 23.7), (37.5, 20.6), (41.2, 14.0))), (-17.0, ((33.6, 17.4), (38.0, 13.6), (41.8, 11.6))))
BLOCK_X, BLOCK = (0.6, 8.0), ((-5.5, 26.6), (-18.6, 43.8), (-21.0, 43.2), (-34.0, 31.6), (-34.0, 17.7), (-15.6, 17.7))
STUB_R, STUB_X = 2.35, -31.0

# ------------------------------------------------------------------ our own choices
BELLY, FLOOR, WALL, LID_T = 0.4, 1.6, 1.4, 1.5         # underside, top of the floor, walls, lid
SNUG, GAP, TOUCH = 0.15, 0.1, 0.05                     # clearance round a held part, over a held part, between clamped faces
TAIL_WALL = 0.95                                       # room for both gearmotors back to back
R1, R2 = 1.05, 1.6                                     # inside corners: least radius that counts, and the roomy one
RIB, RIB_LOW = 1.5, 7.0                                # rib thickness; half length of the gearmotor's ribs
ROOT = 0.4                                             # how far a rib runs into the plate that carries it
SLOT_Y0 = -15.2                                        # rear end of the weapon slot
STEP_T = 1.3                                           # the lid's upright band between deck and pods
LID_Y1 = 0.8                                           # the lid ends here on the pods
WHEEL_R, WHEEL_W, WHEEL_X, WHEEL_Y = 11.0, 6.4, 33.6, -45.3
RIM_R, WEB_X, AXLE_R, AXLE_FLAT = 8.6, 1.0, 1.5, 1.05   # wheel: hollow rim, web, D bore
WHEEL_HUB_R = 3.0
N10 = dict(face=11.25, w=12.0, h=10.0)
MOTOR_X = TAIL_X - TAIL_WALL - .06 - N10["face"]
CRADLE_TOP = WHEEL_R + 1
BED = 0.8                                              # pads under the receiver, clear of the floor's corner radius
PACK = (36.0, 18.0, 11.0)
PACK_AT = (.48 + WALL - DECK_X + PACK[0] / 2, WHEEL_Y + N10["w"] / 2 + SNUG + RIB + SNUG + PACK[1] / 2, FLOOR + PACK[2] / 2 + .19)      # its back rests on the motors' ribs, its lower edge clears the rounded floor
RX, RX_AT = (19.0, 32.0, 2.5), (18.55, -19.0, FLOOR + BED + 1.25)
RX_PADS = 13.0                                         # pads this far before and behind the receiver's middle
ESC, ESC_AT = (12.0, 23.0, 4.0), (19.2, -17.0, FLOOR + BED + 2.5 + .2 + 2.0)
CAGE = dict(gap=0.4, len=2.0, back=-8.0, front=3.0, toe=2.4, toe_x=2.6)      # the lid's ribs round the weapon ESC
MOTOR_HALF = 7.4                                       # Repeat 2004: half of its length over base and bell
BELL_X = DISC_X - DISC_T
WM_X = BELL_X - MOTOR_HALF
BASE_X = WM_X - MOTOR_HALF
BOLT_R, BOLT_AT, SHAFT_R = 7.5, 45.0, 1.5              # both halves of the motor carry three taps on this circle
ARM_T, ARM_R, STUB_ROOT = 5.2, 12.0, 1.6               # left upright: plate, head, flare of the black stub
ARM_BORE = ((2.9, 1.4), (1.9, 3.2))                    # (radius, depth) of the steps that clear the motor's shaft end
SEAT, FOOT_H = 2.7, 5.9                                # both uprights stand on this height inside the pods
NECK = 3.0                                             # it goes straight up this far, then widens to its head
SHOULDER = 2.8                                         # an upright's plate starts this far inside its foot
CARRIER_X = (2.7, 6.2)
FOOT_L = dict(x=(-30.9, BASE_X), y=(-12.1, 8.3), screws=((-27.2, -8.9), (-27.2, 5.1), (-22.6, -4.5), (-22.6, 0.7)))
FOOT_PROUD = 0.5                                       # the right foot stands this far above the pod's slope
FOOT_R = dict(x=(CARRIER_X[0], 16.2), y=(2.2, 13.4), screws=((9.4, 4.9), (9.4, 10.2), (13.7, 7.55)))
BACK = ((-4.0, 13.0), (-11.5, 21.5))                   # shoulder of the right upright behind the name block (y, z)
BRG = dict(r=3.5, flange_r=4.05, flange=0.8, w=3.0, x0=4.2)
POST_R, POST_IN = 1.9, 14.0
LID_SCREWS = ((TAIL_X - TAIL_WALL + POST_R, -40.2), (21.6, -55.0), (34.6, -1.7))
LID_LEAN = (0.0, 0.0, math.degrees(math.atan2(CREASE_Z - NOSE_Z, POD_Y1 - CREASE_Y)))          # the front pair stands square on the slope
SWITCH_AT, SWITCH_PITCH = (18.05, -32.9), 15.0
SWITCH, SWITCH_EAR = (10.6, 5.8), 0.5                  # body from above; thickness of the ears that lie on the deck
SWITCH_GAP = 0.35                                      # leaves room for the opening's corner radius
SWITCH_POST = 1.7                                      # radius of the posts its screws go into
SIDE_SCREWS = ((-27.6, 5.0), (4.0, 4.2))               # guard to tub, y and z
TABS = ((DECK_X, 3.2, 9.0), (POD_X, 2.8, 5.9))          # tub blocks behind them: wall, half width, top
RAIL_SCREW, RAIL_X = (40.85, 17.0), 38.75
LUG_X, LUG_W, LUG_Z = 43.35, 3.0, 4.0                   # lug under the rail
RAIL_GRIP = 1.0
NOTCH = 1.2                                            # air beside the lug and the tabs
BLOCK_PEGS, PEG_R = ((4.3, -28.0), (4.3, -22.5)), 1.6  # locating pegs under the glued name block
HEEL_W = 5.06                                          # the drawn bar, wide enough for its inserts (photo: FORK_W)
FORK_SEAT, FORK_LOW, FORK_STEP, FORK_TIP_T = 2.6, 0.3, 22.4, 0.9        # heel height, underside, where it steps down, tip
FORK_PROUD = (2.0, 2.0)                                # above the pod's slope at heel and nose
FORK_SCREWS = (13.1, 17.9)
RAIL_TOP = LUG_Z + RAIL_GRIP                            # flat under the screw head
RAIL_SIDE = ((-9.0, 1.14), (33.0, 0.5), (36.9, 0.5), (36.9, 1.4), (21.6, RAIL_TOP), (14.4, RAIL_TOP), (13.2, 6.7), (-7.0, 11.1), (-9.0, 11.4))
RAIL_DIP = 5                                           # corner behind the screw head, in both outlines
RAIL_PLAN = ((RAIL_X, -7.0), (RAIL_X, 28.5), (42.4, 37.0))
FENDER_T = (1.5, 0.6, 1.35, 0.9, 0.9, 1.4)             # inner corners of the fender sheet from the outer ones
INSERT_R, INSERT_L, INSERT_DOME = 1.6, 3.0, 1.02                          # M2 heat-set insert
LEAD_X, LEAD_Y, LEAD_TOP = -12.6, -2.5, 15.0                           # weapon leads come up through the lid here, under the motor
HEAD_R, HEAD_K, HEAD_GAP = 1.75, 1.4, 0.2               # button head M2, its counterbore
CSK = (1.4, 3.15, 1.75, 0.85)                          # M3 countersink: small and large radius, height, middle below the face
WIN_CORNER, TOOTH_ROOT = 1.5, (0.8, 0.915, 178.0)      # disc: window corners; tooth root radius, height, angle
ACCESS_R = 1.7                                         # scallops in the hub, a hex key reaches the disc's screws
HUB_NOSE = 2.3

SCREWS = {
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "stator": dict(fastener="M2.5x8", head="button", into="tapped", grip=ARM_T),
    "disc": dict(fastener="M3x5", head="csk", into="tapped", grip=DISC_T),
    "foot": dict(fastener="M2x4", head="button", into="insert", grip=SEAT - BELLY - HEAD_K),
    "fork": dict(fastener="M2x4", head="button", into="insert", grip=FORK_SEAT - BELLY - HEAD_K),
    "side": dict(fastener="M2x8", head="button", into="tapped", grip=PANEL_T),
    "rail": dict(fastener="M2x4", head="button", into="insert", grip=RAIL_GRIP),
    "switch": dict(fastener="M2x6", head="button", into="tapped", grip=SWITCH_EAR),
}
SCREW_L = {k: float(v["fastener"].split("x")[1]) for k, v in SCREWS.items()}
M2_CLR, M2_TAP, M25_CLR, M3_CLR = FC.clearance(2) / 2, FC.tap_drill(2) / 2, FC.clearance(2.5) / 2, FC.clearance(3) / 2
HEAD_BORE = HEAD_R + HEAD_GAP


def record(key):
    return hole_plan((0, 0, 0), (0, 0, 1), **SCREWS[key])[1].hole


# ------------------------------------------------------------------ outer body
def slope(y):
    return CREASE_Z + (NOSE_Z - CREASE_Z) * (y - CREASE_Y) / (POD_Y1 - CREASE_Y)


def facet(y):
    return POD_TOP_Z + (CREASE_Z - POD_TOP_Z) * (y - DECK_Y1) / (CREASE_Y - DECK_Y1)


def pz(pts, z0, z1):
    return Pos(0, 0, z0) * extrude(Polygon(*pts, align=None), z1 - z0, dir=(0, 0, 1))


def rounded(face, r, keep=lambda v: True, tries=(1.0, 0.7, 0.4), eps=1e-4):
    """Round the corners of a flat face one by one, a smaller radius where the full one does not fit."""
    todo = [v.center() for v in face.vertices() if keep(v.center())]
    for p in todo:
        for k in tries:
            near = [v for v in face.vertices() if (v.center() - p).length < eps]
            if not near:
                break
            try:
                new = fillet(near, r * k)
            except Exception:  # noqa: BLE001
                continue
            if new.area > face.area / 2:
                face = new
                break
    return face


def plan(d=0.0, y1=POD_Y1, tail=0.0):
    """Outline seen from above, moved inwards by d (by `tail` beside the wheels, with a simpler corner); slot between the pods left open."""
    right = [(TAIL_X - tail, TAIL_Y + d), (TAIL_X - tail, DECK_Y0 + d), (DECK_X - d, DECK_Y0 + d), (DECK_X - d, SHOULDER_Y)]
    right += [(x - d, y) for x, y in (CORNER if not d else CORNER[-1:]) if y < y1] + [(POD_X - d, y1 - d), (SLOT_X + d, y1 - d), (SLOT_X + d, SLOT_Y0 - d)]
    return Polygon(*right, *((-x, y) for x, y in reversed(right)), align=None)


def tops(y0=TAIL_Y - 2, y1=POD_Y1 + 2):
    """Top line from the side, back to front: deck, step, facet, slope."""
    return [(y0, DECK_Z), (DECK_Y1, DECK_Z), (DECK_Y1, POD_TOP_Z), (CREASE_Y, CREASE_Z), (y1, slope(y1))]


def side(pts, r, at):
    """Side outline (y, z) with the corners `at` rounded."""
    return rounded(Polygon(*pts, align=None), r, lambda v: any(math.dist((v.X, v.Y), pts[i]) < TOUCH for i in at))


def across(face, x0=-FAR, x1=FAR):
    """A side outline as a slab from x0 to x1."""
    return Plane((x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(face, x1 - x0, dir=(0, 0, 1))


def under_top(z0):
    """Everything under the body's top line."""
    line = tops()
    return across(side([(line[0][0], z0), *line, (line[-1][0], z0)], R1, [line.index((DECK_Y1, POD_TOP_Z)) + 1]))


def under_lid(drop=LID_T, band=STEP_T, y1=LID_Y1):
    """Everything under the lid, and all of the pods in front of it; corners rounded as the seam between lid and tub."""
    y0 = tops()[0][0]
    step = DECK_Y1 - band
    pts = [(y0, -FAR), (y0, DECK_Z - drop), (step, DECK_Z - drop), (step, facet(step) - drop), (CREASE_Y, CREASE_Z - drop), (y1, slope(y1) - drop), (y1, FAR), (FAR, FAR), (FAR, -FAR)]
    return across(side(pts, R1, (2, 3, 5)))


def upright(face, z0, z1=FAR):
    return Pos(0, 0, z0) * extrude(face, z1 - z0, dir=(0, 0, 1))


def body(z0=BELLY):
    """Closed outer body."""
    inner = [(x, y) for x, y in ((SLOT_X, SLOT_Y0), (TAIL_X, DECK_Y0), (DECK_X, DECK_Y0), (DECK_X, SHOULDER_Y))]
    return upright(rounded(plan(), R2, lambda p: any(math.dist((abs(p.X), p.Y), q) < TOUCH for q in inner)), z0) & under_top(z0)


# ------------------------------------------------------------------ tub
def rect(x0, x1, y0, y1):
    return Polygon((x0, y0), (x1, y0), (x1, y1), (x0, y1), align=None)


def post(x, y):
    """Outline of the post under a lid screw, run into the nearest wall."""
    if y < DECK_Y0:
        return rect(x - POST_R, FAR, TAIL_Y - 1, y + POST_R)
    if y < DECK_Y1:
        return rect(x - POST_R, FAR, DECK_Y0 - .5, y + POST_R)
    return rect(x - POST_R, FAR, y - POST_IN, y + POST_R + POST_IN)


def foot_box(f, grow=0.0, z1=None):
    """Foot of an upright, or with `grow` its pocket: rounded corners and rounded lower edge."""
    (x0, x1), (y0, y1) = f["x"], f["y"]
    s = upright(rounded(rect(x0 - grow, x1 + grow, y0 - grow, y1 + grow), R2 - ROOT + grow), SEAT, z1 or SEAT + FOOT_H)
    return fillet(s.edges().group_by(Axis.Z)[0], R1 if grow else R1 - SNUG)


def pit(face, z, step=0.08):
    """Hollow over an outline from z up, rounded in plan and along its floor; takes the largest plan radius the kernel accepts."""
    r = R2
    while r > R1:
        s = upright(rounded(face, r), z)
        try:
            new = fillet(s.edges().group_by(Axis.Z)[0], R1)
            if new.is_valid:
                return new
        except Exception:  # noqa: BLE001
            pass
        r -= step
    raise ValueError("no plan radius works")


def room():
    """The hollow of the tub: rounded in plan and along the floor, the floor higher under the left upright."""
    f = plan(WALL, LID_Y1 - 1 + WALL, TAIL_WALL)
    for x, y in LID_SCREWS:
        f -= post(x, y)
        f -= post(x, y).mirror(Plane.YZ)
    low = f - rect(-FAR, FOOT_L["x"][1] + SNUG + WALL, FOOT_L["y"][0] - 2 * WALL, FAR)
    s = None
    for g, z in ((f, SEAT), (low, FLOOR)):
        n = pit(max(g.faces(), key=lambda q: q.area), z)
        s = n if s is None else s + n
    return one(s)


def toed(s):
    """Turns a solid drawn square, x from the guard's outer face, into the toed-in frame of the right guard."""
    x, y1 = PANEL_AT
    return Pos(x, y1, 0) * Rot(0, 0, -PANEL_TOE) * Pos(0, -y1, 0) * s


def slab(x0, x1):
    """Layer parallel to the toed-in right guard, x measured from the guard's outer face."""
    x, y1 = PANEL_AT
    return Pos(x, y1, 0) * Rot(0, 0, -PANEL_TOE) * bx(x0, x1, -FAR * 2, FAR, -FAR, FAR)


def hollow_corner(x, z, r, y0, y1):
    """What a radius r leaves in the corner of a wall at x and a floor at z, along y."""
    return bx(x - ROOT, x + r, y0, y1, z - ROOT, z + r) - Pos(x + r, (y0 + y1) / 2, z + r) * Rot(90, 0, 0) * Cylinder(r, 2 * FAR)


def tab(wall_x, x1, y0, y1, z1):
    """Block on the outside of the right wall at wall_x, up to z1, blended into it on both sides."""
    f = rect(wall_x - 1, wall_x, y0 - 2 * R1, y1 + 2 * R1) + rect(wall_x - .5, x1, y0, y1)
    f = rounded(f.faces()[0], R1, lambda v: abs(v.X - wall_x) < TOUCH and y0 - TOUCH < v.Y < y1 + TOUCH)
    return upright(f, BELLY, z1)


def side_tab(wall_x, y0, y1, z1):
    """Block behind a side screw of the guard: its face follows the toed-in plate, blended into the wall above it too."""
    s = tab(wall_x, POD_X + 9, y0, y1, z1)
    if wall_x == POD_X:
        return s - slab(-PANEL_T - TOUCH, FAR) - under_guard(R1 + SNUG, z1)
    strip = hollow_corner(wall_x, z1, R1, y0 - R1, y1 + R1)
    return s - slab(-PANEL_T - TOUCH, FAR) - under_guard(R1 + SNUG, z1) + (strip & Pos(0, 0, R1) * s)


def drive_cradle():
    """Ribs round the right gearmotor; the pack leans on the front one."""
    half, z0 = N10["w"] / 2 + SNUG, FLOOR - ROOT
    x0, x1 = MOTOR_X - RIB_LOW - 1, MOTOR_X + RIB_LOW
    s = bx(x0, x1, WHEEL_Y - half / 2, WHEEL_Y + half / 2, z0, WHEEL_R - N10["h"] / 2 - TOUCH)
    s += bx(x0, x1, WHEEL_Y + half, WHEEL_Y + half + RIB, z0, CRADLE_TOP)
    return s + bx(x0, x1 - 2 * RIB, TAIL_Y + 1, WHEEL_Y - half, z0, CRADLE_TOP)


def motor_stop():
    """Peg between the two gearmotors' backs, clear of their terminals."""
    x = MOTOR_X - N10["face"] - SNUG
    return bx(-x, x, WHEEL_Y - 1, WHEEL_Y + 1, FLOOR - ROOT, WHEEL_R)


def fork_slot():
    """Room for the right fork: a flat seat under the heel, open below in front of it. The seat's corner radius lies beside the heel."""
    a, back, step = HEEL_W / 2 + SNUG, FORK_BACK - SNUG - R1, FORK_STEP - R1 - SNUG
    heel = upright(rounded(rect(FORK_X - a - R1, FORK_X + a + R1, back, step + R1), R1), FORK_SEAT)
    return fillet(heel.edges().group_by(Axis.Z)[0], R1) + upright(rounded(rect(FORK_X - a, FORK_X + a, step, FAR), R1), -FAR)


def tub():
    outer = body()
    s = one(outer - room())
    s = one(s & under_lid())
    for f in (FOOT_R, FOOT_L):
        s -= foot_box(f, SNUG, FAR)
        for x, y in f["screws"]:
            s -= cz(M2_CLR, x, y, -1, SEAT + 1) + cz(HEAD_BORE, x, y, -1, BELLY + HEAD_K)
    s -= both(fork_slot())
    for y in FORK_SCREWS:
        s -= both(cz(M2_CLR, FORK_X, y, -1, FORK_SEAT + .5) + cz(HEAD_BORE, FORK_X, y, -1, BELLY + HEAD_K))
    s -= both(shelf(RAIL_SCREW[1], LUG_W, LUG_Z) + shelf(SIDE_SCREWS[1][0], *TABS[1][1:]))
    s += both(tab(POD_X, LUG_X, RAIL_SCREW[1] - LUG_W, RAIL_SCREW[1] + LUG_W, LUG_Z) & lug_edge())
    for (y, _), (wall, w, top) in zip(SIDE_SCREWS, TABS):
        s += both(side_tab(wall, y - w, y + w, top))
    s += both(drive_cradle()) + board_ribs() + motor_stop()
    for i in range(len(LID_SCREWS)):
        s -= both(lid_bore(M2_TAP, i, -SCREW_L["lid"] - SNUG, 2))
    for y, z in SIDE_SCREWS:
        s -= both(cx(M2_TAP, panel_x(y) - SCREW_L["side"] - 1, panel_x(y), y, z))
    s -= both(cz(INSERT_R, *RAIL_SCREW, -1, FAR))
    w = AXLE_R + 1
    slot = bx(0, 2 * WALL, WHEEL_Y - w, WHEEL_Y + w, WHEEL_R, FAR) + cx(w, 0, 2 * WALL, WHEEL_Y, WHEEL_R)
    s -= both(Pos(TAIL_X - WALL - ROOT, 0, 0) * slot)       # drive shafts drop into open slots
    return one(s)


def lid_bore(r, i, z0, z1):
    """Bore of lid screw i along its axis, z from the seat."""
    x, y = LID_SCREWS[i]
    return Pos(x, y, top_at(y)) * Rot(-LID_LEAN[i], 0, 0) * cz(r, 0, 0, z0, z1)


def top_at(y):
    return DECK_Z if y < DECK_Y1 else facet(y) if y < CREASE_Y else slope(y)


def board_ribs():
    """Front stop of the pack, pads under the receiver."""
    z0 = FLOOR - ROOT
    (px, py, pz_), (rx, ry, _) = PACK_AT, RX_AT
    front = py + PACK[1] / 2 + SNUG
    s = bx(-DECK_X + WALL - ROOT, px - RIB_LOW, front, front + RIB, z0, pz_ + PACK[2] / 3)
    pad = RX[0] / 2 - 2
    for y in (ry - RX_PADS, ry + RX_PADS):
        s += bx(rx - pad, rx + pad, y - RIB, y + RIB, z0, FLOOR + BED)
    return s


# ------------------------------------------------------------------ lid
def lid_pegs():
    """Blades and ribs under the lid that hold the pack and the weapon ESC."""
    top = DECK_Z - .5
    (px, py, pz_), (ex, ey, ez), t = PACK_AT, ESC_AT, RIB / 2
    s = bx(px - PACK[0] / 4, px + PACK[0] / 4, py - t, py + t, pz_ + PACK[2] / 2 + GAP, top)
    w, l, z0, c = ESC[0] / 2 + SNUG, ESC[1] / 2 + SNUG, ez - ESC[2] / 2 + CAGE["gap"], CAGE
    cage = bx(ex - t, ex + t, ey + c["back"], ey + c["front"] + c["len"], ez + ESC[2] / 2 + TOUCH, FAR)
    for y in (ey + c["back"], ey + c["front"]):
        cage += bx(ex + w, ex + w + RIB, y, y + c["len"], z0, FAR) + bx(ex - w - RIB, ex - w, y, y + c["len"], z0, FAR)
    cage += bx(ex - t, ex + t, ey - l - 1, ey - l, z0, FAR)
    for x in (ex - c["toe_x"] - c["toe"], ex + c["toe_x"]):
        cage += bx(x, x + c["toe"], ey + l, ey + l + 1, z0, FAR)
    return s + (cage & across(Polygon(*((y, z - .5) for y, z in tops()), (FAR, 0), (-FAR, 0), align=None)))


def lid():
    s = one((body() - under_lid()) & bx(-FAR, FAR, -FAR, LID_Y1 - SNUG, -FAR, FAR))
    (x0, x1), (y0, _) = FOOT_L["x"], FOOT_L["y"]
    window = rect(x0 - ROOT, x1 + ROOT, y0 - ROOT, FAR) + rect(x1, LEAD_X, LEAD_Y, FAR)
    s -= upright(rounded(window.faces()[0], R1), 0)
    screen = bx(x1 + 2 * RIB, LEAD_X, LEAD_Y - 2 * RIB, LEAD_Y - RIB, slope(LEAD_Y) - LID_T / 2, LEAD_TOP)
    s = soften(one(s + screen), R1, lambda e: x1 < (e @ .5).X < LEAD_X + 1 and abs((e @ .5).Y - LEAD_Y + 1.5 * RIB) < RIB)
    x, y = SWITCH_AT
    (w, h), p, g = SWITCH, SWITCH_PITCH / 2, SWITCH_GAP
    end = PACK_AT[0] + PACK[0] / 2 + SNUG
    s += cz(SWITCH_POST, x + p, y, DECK_Z + SWITCH_EAR - SCREW_L["switch"], DECK_Z - .5)
    post_l = Pos(x - p, y) * Circle(SWITCH_POST) + rect(end, end + RIB, y, y + PACK[1] / 3)                 # also the stop at the pack's end
    s += upright(rounded(post_l.faces()[0], R1, lambda v: v.Y < y + SWITCH_POST + TOUCH), RX_AT[2] + RX[2] / 2 + GAP * 2, DECK_Z - .5)
    s = soften(one(s), R1, lambda e: x - w < (e @ .5).X < x + w and (e @ .5).Y < DECK_Y1 - 2 and abs((e @ .5).Z - DECK_Z + LID_T) < TOUCH)
    s += both(bx(MOTOR_X - RIB_LOW, MOTOR_X + RIB_LOW, WHEEL_Y - RIB / 2, WHEEL_Y + RIB / 2, WHEEL_R + N10["h"] / 2 + GAP, DECK_Z - .5))
    s = soften(one(s + lid_pegs()), R1, lambda e: (e @ .5).X > ESC_AT[0] - ESC[0] and SWITCH_AT[1] + 4 < (e @ .5).Y < DECK_Y1 - 2 and abs((e @ .5).Z - DECK_Z + LID_T) < TOUCH)
    s -= upright(rounded(rect(x - w / 2 - g, x + w / 2 + g, y - h / 2 - g, y + h / 2 + g), R1), 0)
    for i in range(len(LID_SCREWS)):
        s -= both(lid_bore(M2_CLR, i, -SCREW_L["lid"], 2))
    for a in (x - p, x + p):
        s -= cz(M2_TAP, a, y, 0, FAR)
    for a, b in BLOCK_PEGS:
        s -= cz(PEG_R + GAP, a, b, 0, FAR)
    return one(s)


# ------------------------------------------------------------------ weapon
def ring_points(y, z, r, n=48):
    return [(y + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def hull(pts):
    from scipy.spatial import ConvexHull
    return [pts[i] for i in ConvexHull(pts).vertices]


def bolt_circle():
    return [polar(BOLT_R, BOLT_AT + 120 * k) for k in range(3)]


def insert_bore(x, y, z):
    """Bore for a heat-set insert pushed in from below at z, with a domed end."""
    s = cz(INSERT_R, x, y, z - 2, z + INSERT_L + INSERT_DOME)
    return fillet(s.edges().group_by(Axis.Z)[-1], INSERT_DOME)


def foot_taps(f):
    """Bores for the heat-set inserts, open at the foot's underside."""
    s = None
    for x, y in f["screws"]:
        h = insert_bore(x, y, SEAT)
        s = h if s is None else s + h
    return s


def foot_plate(f, r, x0, x1, extra=()):
    """Plate of an upright: straight neck on its foot, then widening to a round head on the weapon axis."""
    y0, y1, top = f["y"][0] + SHOULDER, f["y"][1] - SHOULDER, SEAT + FOOT_H
    face = Polygon(*hull(ring_points(AXIS_Y, AXIS_Z, r) + [(y0, top + NECK), (y1, top + NECK), *extra]), align=None) + rect(y0, y1, SEAT + 1, top + NECK)
    return across(rounded(face.faces()[0], R1 + GAP, lambda v: top < v.Y < top + NECK + 1), x0, x1)


def arm():
    """Left upright: the motor's base bolts on its inner face; black stub on the outside."""
    f, x1, x0 = FOOT_L, BASE_X, BASE_X - ARM_T
    s = soften(one(foot_box(f) + foot_plate(f, ARM_R, x0, x1)), R1)
    s = soften(one(s + cx(STUB_R, STUB_X, x0 + 1, AXIS_Y, AXIS_Z)), R1 + GAP, lambda e: (e @ .5).Z > AXIS_Y + SEAT)
    for r, deep in ARM_BORE:
        s -= cx(r, x1 - deep, x1 + 1, AXIS_Y, AXIS_Z)
    for y, z in bolt_circle():
        s -= cx(M25_CLR, x0 - 1, x1 + 1, AXIS_Y + y, AXIS_Z + z)
    return one(s - foot_taps(f))


def carrier():
    """Right upright: housing of the outboard bearing, foot in the right pod, shoulder behind the name block."""
    f, (x0, x1), b = FOOT_R, CARRIER_X, BRG
    s = foot_box(f, 0, FAR) & Pos(0, 0, FOOT_PROUD) * under_top(0)
    s += foot_plate(f, HOUSE_R, x0, x1, BACK)
    s = soften(one(s), R1)
    s += cx(HOUSE_R, x0, HOUSE_X, AXIS_Y, AXIS_Z)
    s += Pos((HOUSE_X + CAP_X) / 2, AXIS_Y, AXIS_Z) * Rot(0, 90, 0) * Cone(HOUSE_R, CAP_R, CAP_X - HOUSE_X)
    s -= cx(b["flange_r"] + SNUG, x0 - 1, b["x0"] + b["flange"], AXIS_Y, AXIS_Z) + cx(b["r"], x0, b["x0"] + b["w"], AXIS_Y, AXIS_Z)
    return one(s - cx(CAP_HOLE, x0, FAR, AXIS_Y, AXIS_Z) - foot_taps(f))


def rim_points():
    out = []
    for turn in (0, 180):
        out.append([polar(DISC_R * k, TOOTH_AT - turn - a) for a, k in RIM])
    return out


def disc():
    """In its own frame: spin axis on x through the origin."""
    a, b = rim_points()
    root_r, root_h, root_at = TOOTH_ROOT
    root_a, root_b = (polar(DISC_R * root_h, TOOTH_AT - t - root_at) for t in (0, 180))
    edges = [Spline(*a), Line(a[-1], root_a), Line(root_a, b[0]), Spline(*b), Line(b[-1], root_b), Line(root_b, a[0])]
    f = make_face(edges)
    f = fillet([v for v in f.vertices() if min((v.center() - Vector(*q)).length for q in (root_a, root_b)) < TOUCH], root_r)
    (r0, r1), (w0, w1) = WIN_R, WIN_SPAN
    for turn in (0, 180):
        win = make_face([CenterArc((0, 0), r1, w0 + turn, w1 - w0), Line(polar(r1, w1 + turn), polar(r0, w1 + turn)),
                         CenterArc((0, 0), r0, w0 + turn, w1 - w0), Line(polar(r0, w0 + turn), polar(r1, w0 + turn))])
        f -= fillet(win.vertices(), WIN_CORNER)
    f = f.faces()[0]
    s = Plane((-DISC_T, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(f, DISC_T, dir=(0, 0, 1))
    s -= cx(SHAFT_R + GAP, -FAR, FAR, 0, 0)
    r0, r1, h, x = CSK
    for y, z in bolt_circle():
        s -= cx(M3_CLR, -FAR, FAR, y, z) + Pos(-x, y, z) * Rot(0, 90, 0) * Cone(r0, r1, h)
    return one(s)


def hub():
    """Turned collar between the disc and the bearing's inner ring, in the disc's frame; scallops let a hex key reach the disc's screws."""
    s = cx(HUB_R, 0, HUB_X - DISC_X, 0, 0) + cx(HUB_NOSE, 0, BRG["x0"] - DISC_X, 0, 0) - cx(SHAFT_R, -1, FAR, 0, 0)
    for y, z in bolt_circle():
        s -= cx(ACCESS_R, -1, FAR, y, z)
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


def notch(y, w, top, x1=None):
    """Room in the guard for a block of the tub: out to x1, or to the guard's side plate; all its corners rounded."""
    far = [x1 or panel_x(v) - PANEL_T for v in (y - w, y + w)]
    f = Polygon((POD_X - 2 * R1, y - w), (far[0], y - w), (far[1], y + w), (POD_X - 2 * R1, y + w), align=None)
    s = upright(rounded(f, R1, lambda v: v.X > POD_X), -FAR, top)
    return fillet([e for e in s.edges().group_by(Axis.Z)[-1] if (e @ .5).X > POD_X - R1], R1)


def shelf(y, w, z):
    """The pod's side stands back above a lug at z, so that the corner there can be round without touching the rail."""
    w += 2 * R1
    s = upright(rounded(rect(POD_X - R1, FAR, y - w, y + w), R1), z)
    return fillet(s.edges().group_by(Axis.Z)[0], R1)


def under_guard(r, z):
    """What a radius r leaves in the corner between the guard's inner face and a ceiling at z."""
    x, y1 = PANEL_AT
    return Pos(x, y1, 0) * Rot(0, 0, -PANEL_TOE) * Rot(0, 180, 0) * hollow_corner(PANEL_T, -z, r, -FAR, 0)


def lug_edge():
    """Keeps the lug's outer upper edge out of the rounded corner of the guard's notch."""
    s = bx(0, LUG_X, 0, POD_Y1, 0, LUG_Z)
    return fillet(s.edges().filter_by(Axis.Y).sort_by(lambda e: (e @ .5).X + (e @ .5).Z)[-1:], R1) + bx(0, POD_X + R1, 0, POD_Y1, 0, FAR)


def rail():
    """Rail beside the pod, blended into the side plate at its rear end."""
    (xr, yr), _, (xf, yf) = RAIL_PLAN
    wall = [(panel_x(y) - PANEL_T, y) for y in (yr - 2 * R1, yf)]
    f = Polygon(*RAIL_PLAN, (xf + 1, yf), (FAR, yf), (FAR, yr), align=None) + Polygon(wall[0], wall[1], (FAR, yf), (FAR, yr - 2 * R1), align=None)
    f = rounded(f.faces()[0], R1, lambda v: abs(v.Y - yr) < TOUCH and v.X > xr + 1)
    return upright(f, -1) & toed(across(side(RAIL_SIDE, R1, [RAIL_DIP]), -FAR, FAR))


def guard():
    """Right guard: toed-in side plate, rail along the pod, fender in front of the wheel."""
    s = toed(across(side(PANEL, R1, [PANEL.index(RAIL_SIDE[RAIL_DIP])]), -PANEL_T, 0))
    s = one(s + (rail() - slab(-1, FAR)))
    secs = []
    for y, (a, b, c) in FENDER:
        t = FENDER_T
        pts = [a, b, c, (c[0] - t[0], c[1] - t[1]), (b[0] - t[2], b[1] - t[3]), (a[0] - t[4], a[1] - t[5])]
        secs.append(Plane((0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * Polygon(*pts, align=None))
    s += loft(secs, ruled=True)
    (lx, ly), (yf, _), (_, w, top) = RAIL_SCREW, SIDE_SCREWS[1], TABS[1]
    s -= notch(ly, LUG_W + NOTCH, LUG_Z + TOUCH, LUG_X + GAP)
    s -= notch(yf, w + NOTCH, top + ROOT)
    s = one(s)
    s -= cz(M2_CLR, lx, ly, 0, FAR)
    for y, z in SIDE_SCREWS:
        s -= cx(M2_CLR, 0, FAR, y, z)
    return one(s)


def fork():
    """Right ground fork: wedge bar, heel seated in the pod and stepped down in front of the seat, tip just off the floor."""
    b, t, z = FORK_BACK, FORK_TIP, FORK_LOW
    heel, nose = FORK_PROUD
    pts = [(b, FORK_SEAT), (b, slope(b) + heel), (POD_Y1, NOSE_Z + nose), (t, z + FORK_TIP_T), (t, z), (FORK_STEP, z), (FORK_STEP, FORK_SEAT)]
    s = across(side(pts, R1, (6,)), FORK_X - HEEL_W / 2, FORK_X + HEEL_W / 2)
    for y in FORK_SCREWS:
        s -= insert_bore(FORK_X, y, FORK_SEAT)
    return one(s)


def block():
    """Blue name block on the deck, beside the disc, with two pegs that go through the lid."""
    s = pyz(BLOCK, *BLOCK_X)
    for x, y in BLOCK_PEGS:
        s += cz(PEG_R, x, y, DECK_Z - LID_T, DECK_Z + 1)
    return one(s)


def wheel():
    """In its own frame, axle on x."""
    w = WHEEL_W / 2
    s = cx(WHEEL_R, -w, w, 0, 0) - cx(RIM_R, WEB_X, WHEEL_W, 0, 0) + cx(WHEEL_HUB_R, TAIL_X + .5 - WHEEL_X, w, 0, 0)
    s -= cx(AXLE_R, -FAR, FAR, 0, 0) - bx(-FAR, FAR, -FAR, FAR, AXLE_FLAT, FAR)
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
