"""Buzz Kill v2 (AWS 77): parametric parts, each in robot coordinates. build(part="tub").

x right, y forward, z up from the shell's underside. The shell is a set of planes through corner points that were solved
from six event photos (reference/MEASURED.md); every other size hangs off those planes, the motor axis or a bought part.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1])]

from build123d import (Axis, Box, Circle, Cylinder, Face, Line, Plane, Polygon, Pos, Rot, Shell, Solid, Spline, ThreePointArc,  # noqa: E402
                       Vector, Wire, extrude, fillet, make_face, sweep)

from robot.cad import fastener_catalog as FC  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402

# ------------------------------------------------------------------ measured shell corners (right side, x mirrored)
Z_TOP = 30.3
LID_B, LID_C, LID_D, LID_E = (37.7, 8.9), (51.3, -16.6), (51.3, -31.6), (28.0, -49.0)      # lid outline, notch side first
WAIST_1, WAIST_2 = (51.3, 1.7, 15.4), (47.6, 9.6, 14.5)
REAR_1, REAR_2, REAR_3 = (49.6, -40.8), (46.0, -48.2), (35.0, -53.4)                        # rear corners in plan
REAR_Z = 21.2                                                                               # top of the rear wall
CHIN = (41.1, 26.8)                                                                         # front end of the flat belly
TOE = (19.5, 45.8, -6.0)
SLOT_X, SLOT_Y = 16.5, -2.0                                                                 # weapon slot: half width, rear wall
WPN_Y, WPN_Z = 26.2, 27.5                                                                   # spin axis
BOSS_FACE, BOSS_R = 25.5, 12.5

# ------------------------------------------------------------------ our own choices
WALL, FLOOR, LID_T, LID_SKIN = 1.4, 1.2, 2.3, 1.2
GAP, SNUG, FIL = 0.3, 0.15, 1.1
Z_SEAM = Z_TOP - LID_T

# bought parts: BBB N10 gearmotor, DuraHubs 25, BE1806, Turnabot 2S 180, Malenki-Nano, 20 A ESC, slide switch
N10 = dict(back=11.25, face=11.25, shaft=20.25, w=12.0, h=10.0, boss=2.6)
WHEEL_R, WHEEL_W, WHEEL_BOSS = 12.5, 6.0, 2.0
AXLE_Z = FLOOR + N10["h"] / 2
GROUND = AXLE_Z - WHEEL_R
BE = dict(half=9.25, base_h=3.5, bell_r=11.5, holes=((8.0, 0.0), (6.0, 90.0)), bell_pcd=4.5, bell_n=4)
BOSS_T = 7.6
WM_X = BOSS_FACE - BOSS_T - BE["half"]                 # centre of the motor
BELL_X = WM_X - BE["half"]                             # bell's end face, the disc bolts on here
SCREW_ANGLE = 137.6                                    # the four base screws as they sit in the photo
PACK = (36.0, 18.0, 11.0)
PACK_AT = (0.0, SLOT_Y - WALL - FIL - 0.1 - PACK[1] / 2, FLOOR + PACK[2] / 2)
CRADLE_T = 1.0
AXLE_Y = PACK_AT[1] - PACK[1] / 2 - 2 * SNUG - CRADLE_T - N10["w"] / 2     # the motor cradles are the pack's rear stop
RX, RX_AT = (19.0, 32.0, 2.5), (-SLOT_X - WALL - 1.3 - SNUG - 9.5, 5.2, FLOOR + 1.25)
ESC, ESC_AT = (12.0, 23.0, 4.0), (34.6, 7.3, FLOOR + 2.0)
SWITCH_Y, SWITCH_PITCH = -38.0, 15.0
SWITCH_Z = Z_TOP - 1.75                                # its ears lie on the lid

LID_SCREWS = ((42.8, -32.8), (15.4, -5.6))
LID_BOSS_R, SCREW_L = 2.9, 8.0
POST_FOOT, PILOT_END = 1.0, 0.8                        # plastic under a lid screw's tip; shortfall of the pilot against the screw
WHEEL_GAP, SHAFT_OUT = 0.7, 0.2                        # wheel to lid post, end of the shaft past the tyre
WHEEL_X = LID_SCREWS[0][0] - LID_BOSS_R - WHEEL_GAP - WHEEL_W / 2          # the wheel lifts out past the lid post
MOTOR_X = WHEEL_X + WHEEL_W / 2 + SHAFT_OUT - N10["shaft"]

# hoop: 2 mm nylon line, plugged into two pods on the side walls (hot glue blobs on the real robot)
ROD_R = 1.0
HOOP_X, HOOP_Y, HOOP_LEAN = 53.9, -5.0, 13.9          # leg, leg's y at HOOP_Z1, backward lean of the hoop's plane (deg)
HOOP_Z0, HOOP_Z1, HOOP_TOP, HOOP_CROWN_R = 7.6, 18.0, 88.7, 33.0   # leg from z0 to z1, then two tangent arcs over the top
POD = dict(x=56.6, w=7.0, z0=1.0, z1=14.6)

# forks: blades bolted to the inside of each toe block
FORK_T, FORK_X1 = 2.6, SLOT_X - 0.1
FORK_BOLTS = ((26.0, 4.4), (34.0, 1.3))
FORK_TIP = (52.0, GROUND + 0.25)
FORK_SEAT = 4.0                                        # plastic under the fork bolt's head
FORK_HEAD_R = 1.95
FORK_LOW, FORK_NOSE, FORK_HEEL = 0.3, (3.0, 0.9), ((-4.0, 3.6), (1.5, 5.0))    # blade: underside, tip bevel, heel corners off the first bolt

# disc: polar outline (radius, angle) at the axis, traced through the solved camera
DISC_X = (1.0, 9.0)
DISC_BORE, DISC_WEB, DISC_WEB_R = 12.1, 1.4, 14.2
TEETH = ((16.0, 22.3), (-12.0, 21.4), (-36.0, 21.4), (-60.0, 21.4))
GULLET_R, TOOTH_LEAN, CUTTER_R = 18.7, 3.0, 1.0
HEEL_AT, HEEL_END, SPIN_CLR = (215, 245), 20, 1.2          # rear part of the outline; bore round the motor shaft
CROWN = ((20.0, 24), (20.2, 40), (20.9, 55), (21.1, 69), (20.6, 83), (19.6, 98), (18.8, 115), (18.8, 131), (20.1, 146), (21.6, 162))
HOOK = ((22.1, 169), (20.0, 173), (16.1, 175), (15.3, 195))
HEEL_R = 20.0                                          # lower rear part, hidden in the photo
WEIGHT_R, WEIGHT_AT, WEIGHT_SPAN = 19.6, 200.353, 146.002   # half-moon on the far face; angle and span balance the disc to the axis
LOCK_HOLE_R, DISC_HOLES = 1.1, ((18.0, 159.0), (16.2, 130.0))

GROOVES = (((27.2, -37.0), (23.2, 4.0)), ((36.1, -29.0), (28.8, 3.5)), ((46.3, -21.4), (34.2, 4.0)))
CHEVRONS = ((-8.6, -18.6, 7.5), (7.6, -18.6, 7.5), (-8.8, -8.0, 4.6), (8.8, -8.0, 4.6))
GROOVE_W, GROOVE_D, CHEVRON_LEAN = 1.3, 0.8, 0.85
LIP = 1.0                                              # upright band each side of the seam
SWITCH_CUT, SWITCH_BOSS_R, SWITCH_BOSS_Z = (5.6, 3.2), 2.2, Z_TOP - 6.4
BLADE_T, MOTOR_BLADE, PACK_BLADE = 1.2, 10.0, 12.0     # lid blades: thickness, lengths
RX_BLADE, ESC_BLADE = (-4.0, 5.5), (-2.0, -2.5, 5.5)   # y range; x offset and y range

# tub details
NOSE_Y = FORK_BOLTS[0][0] - FORK_HEAD_R - WALL         # solid plastic ahead of this
GUSSET_X, GUSSET_Y = 26.4, 11.0                        # solid under the motor boss
PORT = ((SLOT_X - 1.5, 21.6), (6.0, 19.4), (14.4, 21.2))   # phase leads: from the slot into the right arm
PORT_MOUTH, PORT_R = (14.4, 20.8), 1.2                  # y range of the notch in the slot wall; corner radius
BOSS_FOOT = ((-12.2, -2.8), (-12.4, -7.0), (-2.2, -16.9), (5.8, -21.9), (11.6, -4.8))      # boss outline below the round, off the spin axis
SHAFT_WELL_R = 3.0                                     # clears the motor's own shaft end
SINK, RIB = 0.4, 1.3                                   # ribs start inside the floor; rib thickness
CRADLE_H, CRADLE_BACK, CRADLE_FRONT, CRADLE_LIP, CRADLE_SPAN = 6.0, 1.2, 1.5, 2.0, 1.5
BOARD_RIB, RX_RIB_H, ESC_RIB_H = (5.0, 3.0), 2.2, 3.0  # half lengths of the ribs beside a board
PACK_POST, PACK_POST_H, PACK_POST_Y = 1.6, 6.0, 5.0
PACK_NOSE_X, PACK_NOSE_Z = (5.0, 9.0), (2.0, 8.0)
WHEEL_CLR, WHEEL_CLR_X = 1.4, 1.2
TOE_FLAT, TOE_TIP = 0.6, 1.5                           # flat on the toe's outer edge; length taken off its tip
TOE_ROOT, TOE_TOP = 6.0, 4.0                           # overlap of the toe wedge with the shell
SEAM_LAP, EDGE_IN = 0.5, 0.3

M2_CLR, M2_TAP = FC.clearance(2) / 2, FC.tap_drill(2) / 2
SCREWS = {
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "stator": dict(fastener="M2x10", head="button", into="tapped", grip=BOSS_T),
    "disc": dict(fastener="M2x3", head="button", into="tapped", grip=DISC_WEB),
    "fork": dict(fastener="M2x10", head="button", into="through", grip=FORK_SEAT + FORK_T + 0.1),
    "switch": dict(fastener="M2x6", head="button", into="tapped", grip=0.5),
}


def record(key):
    return hole_plan((0, 0, 0), (0, 0, 1), **SCREWS[key])[1].hole


# ------------------------------------------------------------------ helpers
def bx(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def cx(r, x0, x1, y, z):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))


def cz(r, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))


def pyz(pts, x0, x1):
    return Plane((x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(Polygon(*pts, align=None), x1 - x0, dir=(0, 0, 1))


def flip(s):
    return s.mirror(Plane.YZ)


def both(s):
    return s + flip(s)


def polar(r, deg):
    return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))


def through(a, b, c, inside=(0.0, -20.0, 10.0)):
    """Half space n.p <= d whose face holds the three points."""
    a, b, c = (np.array(v, float) for v in (a, b, c))
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n)
    return (n, n @ a) if n @ np.array(inside) <= n @ a else (-n, -n @ a)


SAME_POINT, ON_FACE, SAME_PLACE = 6, 1e-4, 0.02          # decimals; mm; mm


def poly(planes):
    """Convex solid bounded by half spaces."""
    from scipy.spatial import HalfspaceIntersection
    from scipy.optimize import linprog
    A = np.array([n for n, _ in planes])
    d = np.array([v for _, v in planes])
    c = linprog([0, 0, 0, -1], A_ub=np.c_[A, np.ones(len(A))], b_ub=d, bounds=[(None, None)] * 3 + [(0, None)]).x[:3]
    V = np.unique(np.round(HalfspaceIntersection(np.c_[A, -d], c).intersections, SAME_POINT), axis=0)
    faces = []
    for n, v in zip(A, d):
        on = V[np.abs(V @ n - v) < ON_FACE]
        if len(on) <= 2:
            continue
        m = on.mean(0)
        u = on[0] - m
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        on = on[np.argsort(np.arctan2((on - m) @ w, (on - m) @ u))]
        faces.append(Face(Wire.make_polygon([Vector(*p) for p in on], close=True)))
    return Solid(Shell(faces))


# ------------------------------------------------------------------ shell planes
def at(p, z):
    return (*p, z)


def side_planes():
    """Right-hand faces, named."""
    b, c, d, e = (at(p, Z_TOP) for p in (LID_B, LID_C, LID_D, LID_E))
    x = at(REAR_3, REAR_Z)

    def upright(p, q):
        return through(at(p, 0), at(q, 0), at(p, 10))
    return {
        "side": upright(LID_C, LID_D), "rear1": upright(LID_D, REAR_1), "rear2": upright(REAR_1, REAR_2), "rear3": upright(REAR_2, REAR_3),
        "slope_rear": through(d, e, x), "flank": through(b, c, WAIST_1), "cheek": through(b, WAIST_2, TOE),
        "jaw": upright(WAIST_1[:2], CHIN),
    }


def middle_planes():
    up, y = np.array([0, 0, 1.0]), np.array([0, 1.0, 0])
    r = through((0, LID_E[1], Z_TOP), (1, LID_E[1], Z_TOP), (0, REAR_3[1], REAR_Z))
    ramp = through((0, LID_B[1], Z_TOP), (1, LID_B[1], Z_TOP), (0, *TOE[1:]))
    return {"top": (up, Z_TOP), "belly": (-up, 0.0), "back": (-y, -REAR_3[1]), "slope_back": r, "ramp": ramp}


def hull(inset=0.0, floor=None, top=None):
    """The closed outer body, or the same faces moved inwards by `inset`."""
    out = []
    for name, (n, d) in {**side_planes(), **middle_planes()}.items():
        if name == "top":
            d = top if top is not None else d - inset
        elif name == "belly":
            d = d - (floor if floor is not None else inset)
        else:
            d = d - inset
        out.append((n, d))
        if name in side_planes():
            out.append((n * [-1, 1, 1], d))
    return poly(out)


def rim(z, inset, z0, z1):
    """Upright prism on the hull's outline at height z: takes the knife edge off a slanted wall at the seam."""
    out = [(np.array([0, 0, 1.0]), z1), (np.array([0, 0, -1.0]), -z0)]
    mid = middle_planes()
    walls = [*side_planes().values(), mid["back"], mid["slope_back"], mid["ramp"]]
    walls += [(n * [-1, 1, 1], d) for n, d in side_planes().values()]
    for n, d in walls:
        across = math.hypot(n[0], n[1])
        out.append((np.array([n[0], n[1], 0]) / across, (d - inset - n[2] * z) / across))
    return poly(out)


def toe():
    """Right toe: the wedge that carries on below the belly plane."""
    s, m = side_planes(), middle_planes()
    p = (SLOT_X, CHIN[1], 0.0)
    belly = through(at(CHIN, 0.0), p, TOE, inside=(SLOT_X, CHIN[1], Z_TOP))
    edge = s["cheek"][0] + belly[0]                    # a flat instead of the knife edge between cheek and belly
    edge = edge / np.linalg.norm(edge)
    blunt = (edge, edge @ np.array(TOE) - TOE_FLAT)
    return poly([s["cheek"], m["ramp"], belly, blunt, (np.array([0, 1.0, 0]), TOE[1] - TOE_TIP), (np.array([-1.0, 0, 0]), -SLOT_X), (np.array([0, -1.0, 0]), -(CHIN[1] - TOE_ROOT)),
                 (np.array([0, 0, 1.0]), TOE_TOP), s["jaw"]])


FAR = 90.0                                             # past every face


def slot(grow=0.0, z0=-FAR, z1=FAR):
    return bx(-SLOT_X - grow, SLOT_X + grow, SLOT_Y - grow, FAR, z0, z1)


def notches(body, turn=20.0, eps=0.01):
    """Inside corners of a print sharper than `turn` degrees."""
    faces = {}
    for f in body.faces():
        for e in f.edges():
            faces.setdefault(hash(e), []).append((e, f))
    out = []
    for pair in faces.values():
        if len(pair) != 2:
            continue
        (e, f1), (_, f2) = pair
        p = e.position_at(0.5)
        n1, n2 = f1.normal_at(p), f2.normal_at(p)
        if n1.get_angle(n2) < turn:
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not f1.is_inside(p + u * eps, eps / 10):
            u = u * -1
        if u.dot(n2) > eps:
            out.append(e)
    return out


def soften(body, r=FIL, keep=lambda e: True):
    """Round the inside corners in one kernel call; halve the set where the kernel refuses."""
    def rounded(group):
        try:
            new = body.fillet(r, group)
        except Exception:  # noqa: BLE001
            return None
        return new if new.is_valid and len(new.solids()) == 1 and 0.9 < new.volume / body.volume < 1.2 else None
    best, taken, queue, left = body, [], [[e for e in notches(body) if keep(e)]], 0
    while queue:
        group = queue.pop(0)
        new = rounded(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            queue[:0] = [group[:len(group) // 2], group[len(group) // 2:]]
        else:
            left += len(group)
    if left:
        print(f"soften: {left} corners left square, {len(taken)} rounded", file=sys.stderr)
    return best


def one(s):
    sol = s.solids()
    if len(sol) != 1:
        raise ValueError(f"{len(sol)} solids: {[round(v.volume, 1) for v in sol]}")
    return sol[0]


# ------------------------------------------------------------------ tub
def lid_boss(x, y):
    """Post under a lid screw, run into the nearest wall."""
    r, z0 = LID_BOSS_R, Z_SEAM - SCREW_L - POST_FOOT
    if y < PACK_AT[1]:                                 # beside the wheel: a shelf from the side wall, closed to the rear wall
        return cz(r, x, y, z0, Z_SEAM) + bx(x, LID_C[0], REAR_3[1], y + r, z0, Z_SEAM) + bx(x - r, x, REAR_3[1], y, z0, Z_SEAM)
    return cz(r, x, y, z0, Z_SEAM) + bx(x - r, x + r, y, SLOT_Y - WALL / 2, z0, Z_SEAM)      # behind the slot, over the battery


def not_hollow():
    """Where the shell stays solid: round the slot, the nose, under the motor boss."""
    return slot(WALL) + bx(-FAR, FAR, NOSE_Y, FAR, -FAR, FAR) + bx(SLOT_X, GUSSET_X, GUSSET_Y, FAR, -FAR, FAR)


def tub_shell():
    outer = hull(top=Z_SEAM)
    body = outer + both(toe()) - slot() - (hull(WALL, FLOOR, Z_SEAM + 1) - not_hollow())
    for x, y in LID_SCREWS:
        body += both(lid_boss(x, y) & hull(EDGE_IN, top=Z_SEAM))
    return body


def motor_boss():
    """Round upright the weapon motor is bolted to, run down into the ramp."""
    side = pyz([(WPN_Y + y, WPN_Z + z) for y, z in BOSS_FOOT], BOSS_FACE - BOSS_T, BOSS_FACE)
    return cx(BOSS_R, BOSS_FACE - BOSS_T, BOSS_FACE, WPN_Y, WPN_Z) + side


def stator_holes():
    for r, a in BE["holes"]:
        for k in (0, 180):
            y, z = polar(r, SCREW_ANGLE + a + k)
            yield WPN_Y + y, WPN_Z + z


def pod():
    p, w = POD, POD["w"] / 2
    x0 = LID_C[0] - 0.6
    prof = Polygon((x0, p["z0"]), (p["x"], p["z0"] + p["x"] - x0), (p["x"], p["z1"]), (x0, p["z1"]), align=None)
    return extrude(Plane((0, HOOP_Y + 1.6 - w, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * prof, 2 * w, dir=(0, 1, 0))


def cradle():
    """Ribs round the right gearmotor: rear stop, two sides, two posts against the gearbox face."""
    y0, y1, t, z0, z1 = AXLE_Y - N10["w"] / 2 - SNUG, AXLE_Y + N10["w"] / 2 + SNUG, CRADLE_T, FLOOR - SINK, FLOOR + CRADLE_H
    xb, xf = MOTOR_X - N10["back"] - SNUG, MOTOR_X + N10["face"] + SNUG
    front = xf + CRADLE_FRONT
    s = bx(xb - CRADLE_BACK, xb, AXLE_Y - CRADLE_SPAN, AXLE_Y + CRADLE_SPAN, z0, z1)
    s += bx(xb, front, y0 - t, y0, z0, z1) + bx(xb, front, y1, y1 + t, z0, z1)
    return s + bx(xf, front, y0 - t, y0 + CRADLE_LIP, z0, z1) + bx(xf, front, y1 - CRADLE_LIP, y1 + t, z0, z1)


def board_stops(at_, size, h):
    """Low ribs on the four sides of a board lying on the floor."""
    (x, y, _), (w, l, _), (ly, lx) = at_, size, BOARD_RIB
    z0, z1 = FLOOR - SINK, FLOOR + h
    a, b = w / 2 + SNUG, l / 2 + SNUG
    ends = [bx(x - lx, x + lx, y + k * b, y + k * (b + RIB), z0, z1) for k in (-1, 1)]
    sides = [bx(x + k * a, x + k * (a + RIB), y - ly, y + ly, z0, z1) for k in (-1, 1)]
    return ends[0] + ends[1] + sides[0] + sides[1]


def pack_stops():
    """Two posts at each end of the pack and two sloped noses on the slot wall, above its foot radius."""
    (x, y, _), (l, w, _) = PACK_AT, PACK
    z0, a = FLOOR - SINK, l / 2 + SNUG
    s = [bx(x + sx * a, x + sx * (a + RIB), y + v - PACK_POST, y + v + PACK_POST, z0, FLOOR + PACK_POST_H)
         for sx in (1, -1) for v in (-PACK_POST_Y, PACK_POST_Y)]
    front, wall, (low, high) = y + w / 2 + SNUG, SLOT_Y - WALL / 2, PACK_NOSE_Z
    nose = [(wall, FLOOR + low), (front, FLOOR + low + wall - front), (front, FLOOR + high), (wall, FLOOR + high + wall - front)]
    return s[0] + s[1] + s[2] + s[-1] + both(pyz(nose, x + PACK_NOSE_X[0], x + PACK_NOSE_X[1]))


def wheel_slot():
    y, x = math.sqrt(WHEEL_R ** 2 - (AXLE_Z - FLOOR) ** 2) + WHEEL_CLR, WHEEL_W / 2 + WHEEL_CLR_X
    s = bx(WHEEL_X - x, WHEEL_X + x, AXLE_Y - y, AXLE_Y + y, -FLOOR, FLOOR + SEAM_LAP)
    return fillet(s.edges().filter_by(Axis.Z), PORT_R)


def port():
    """Lead channel behind the slot wall, and a notch down from the ramp beside the motor's leads."""
    (x0, x1), (y0, y1), (z0, z1) = PORT
    lane = bx(SLOT_X, x1, y0, y1, z0, z1)
    notch = bx(x0, SLOT_X + WALL, *PORT_MOUTH, z0, WPN_Z)
    return fillet(lane.edges().filter_by(Axis.X), PORT_R) + fillet(notch.edges().filter_by(Axis.X), PORT_R)


def fork_cuts():
    """Right side: access wells and holes for the fork bolts."""
    a, b = (cx(M2_CLR, SLOT_X - 1, SLOT_X + FORK_SEAT + 1, y, z) + cx(FORK_HEAD_R, SLOT_X + FORK_SEAT, FAR, y, z) for y, z in FORK_BOLTS)
    return a + b


def tub():
    s = one(tub_shell() + motor_boss() + both(pod()))
    s = soften(s)
    posts = both(lid_boss(*LID_SCREWS[0]))
    s -= rim(Z_SEAM - LIP, WALL, Z_SEAM - LIP, Z_SEAM + 1) - not_hollow() - posts
    s -= both(wheel_slot()) + both(fork_cuts()) + port()
    s -= cx(SHAFT_WELL_R, SLOT_X - 1, BOSS_FACE + 1, WPN_Y, WPN_Z)                     # hole behind the motor's own shaft end
    for y, z in stator_holes():
        s -= cx(M2_CLR, SLOT_X - 1, BOSS_FACE + 1, y, z)
    for x, y in LID_SCREWS:
        s -= both(cz(M2_TAP, x, y, Z_SEAM - SCREW_L + LID_T - PILOT_END, Z_SEAM + 1))
    leg = POD["w"] + POD["z1"]
    foot = hoop_plane() * Pos(HOOP_X, (HOOP_Z0 - HOOP_Z1) / math.cos(math.radians(HOOP_LEAN)) + leg / 2, 0) * Rot(90, 0, 0) * Cylinder(ROD_R, leg)
    s -= both(foot)
    s += both(cradle()) + board_stops(RX_AT, RX, RX_RIB_H) + board_stops(ESC_AT, ESC, ESC_RIB_H) + pack_stops()
    return one(s)


# ------------------------------------------------------------------ lid
def groove(p, q):
    a, b = Vector(*p), Vector(*q)
    d = b - a
    return Pos(*(a + d / 2), Z_TOP - GROOVE_D / 2 + 0.5) * Rot(0, 0, math.degrees(math.atan2(d.Y, d.X))) * Box(d.length, GROOVE_W, GROOVE_D + 1)


def pusher(x, y, w, l, z):
    return bx(x - w / 2, x + w / 2, y - l / 2, y + l / 2, z + SNUG, Z_SEAM + SEAM_LAP)


def lid():
    s = (hull() & rim(Z_SEAM + LIP, 0, Z_SEAM, Z_TOP + 1)) - slot()
    for x, y, h in CHEVRONS:
        s -= groove((x - h * CHEVRON_LEAN, y - h), (x, y)) + groove((x + h * CHEVRON_LEAN, y - h), (x, y))
    for p, q in GROOVES:
        s -= both(groove(p, q))
    for x, y in LID_SCREWS:
        s -= both(cz(M2_CLR, x, y, Z_SEAM - 1, Z_TOP + 1))
    # switch: opening for the body, two bosses under its ears
    (a, b), p = SWITCH_CUT, SWITCH_PITCH / 2
    opening = bx(-a, a, SWITCH_Y - b, SWITCH_Y + b, 0, FAR)
    s -= opening
    s += both(cz(SWITCH_BOSS_R, p, SWITCH_Y, SWITCH_BOSS_Z, Z_SEAM + SEAM_LAP) - opening)
    s -= both(cz(M2_TAP, p, SWITCH_Y, 0, Z_TOP + 1))
    # blades that hold motors, pack and boards down
    t, (rx0, rx1), (ex, e0, e1) = BLADE_T, RX_BLADE, ESC_BLADE
    s += both(pusher(MOTOR_X, AXLE_Y, MOTOR_BLADE, t, AXLE_Z + N10["h"] / 2))
    s += pusher(PACK_AT[0], PACK_AT[1], PACK_BLADE, t, PACK_AT[2] + PACK[2] / 2)
    s += pusher(RX_AT[0], (rx0 + rx1) / 2, t, rx1 - rx0, RX_AT[2] + RX[2] / 2)
    s += pusher(ESC_AT[0] + ex, (e0 + e1) / 2, t, e1 - e0, ESC_AT[2] + ESC[2] / 2)
    return one(s)


# ------------------------------------------------------------------ loose parts
def fork(side=1):
    """Right fork: flat blade, nose on the floor, heel on two bolts."""
    (by, bz), (ty, tz), (back, blunt), (h0, h1) = FORK_BOLTS[0], FORK_TIP, FORK_NOSE, FORK_HEEL
    pts = [(by + h0[0], FORK_LOW), (by + h0[0], bz + h0[1]), (by + h1[0], bz + h1[1]), (ty - 1, tz + 2 * blunt), (ty, tz + blunt), (ty, tz),
           (ty - back, tz), (by + 2, FORK_LOW)]
    s = pyz(pts, FORK_X1 - FORK_T, FORK_X1)
    for y, z in FORK_BOLTS:
        s -= cx(M2_CLR, 0, FAR, y, z)
    return one(s) if side > 0 else one(flip(s))


def hoop_plane():
    return Plane(Pos(0, HOOP_Y, HOOP_Z1) * Rot(90 + HOOP_LEAN, 0, 0))


def hoop():
    """Leg, side arc, crown arc, mirrored: an oval whose side arcs leave the legs vertically. Drawn flat in hoop_plane()."""
    k, a, r = (HOOP_TOP - HOOP_Z1) / math.cos(math.radians(HOOP_LEAN)), HOOP_X, HOOP_CROWN_R
    big = (a * a + k * k - 2 * k * r) / (2 * (a - r))
    c1, c2 = Vector(a - big, 0), Vector(0, k - r)
    joint = c1 + (c2 - c1).normalized() * big
    mid = c1 + ((Vector(a, 0) - c1).normalized() + (joint - c1).normalized()).normalized() * big
    foot = -(HOOP_Z1 - HOOP_Z0) / math.cos(math.radians(HOOP_LEAN))

    def m(v):
        return Vector(-v.X, v.Y)
    path = [Line((a, foot), (a, 0)), ThreePointArc((a, 0), mid, joint), ThreePointArc(joint, (0, k), m(joint)),
            ThreePointArc(m(joint), m(mid), (-a, 0)), Line((-a, 0), (-a, foot))]
    wire = Wire(path)
    return one(sweep(Plane(origin=wire @ 0, z_dir=wire % 0) * Circle(ROD_R), wire))


def disc_face(heel=HEEL_R):
    """Closed polar outline, clockwise from the hook: heel, teeth, crown."""
    crown = [polar(r, a) for r, a in CROWN]
    hook = [polar(r, a) for r, a in HOOK]
    edges = [Spline(*crown, polar(*HOOK[0]))]
    edges += [Line(p, q) for p, q in zip(hook, hook[1:])]
    start = polar(heel, HEEL_AT[0])
    end = polar(GULLET_R, TEETH[-1][0] - HEEL_END + 360)
    edges += [Line(hook[-1], start), Spline(start, polar(heel, HEEL_AT[1]), end)]
    here = end
    roots = [polar(*CROWN[0])] + [polar(GULLET_R, a + TOOTH_LEAN) for a, _ in TEETH[1:]]
    for (a, r), root in zip(reversed(TEETH), reversed(roots)):       # climbing towards the crown: sloped back, steep cutting face
        tip = polar(r, a)
        edges += [Line(here, tip), Line(tip, root)]
        here = root
    f = make_face(edges)
    inner = roots + [hook[0], *hook[2:], start]
    return fillet([v for v in f.vertices() if min((v.center() - Vector(*q)).length for q in inner) < SAME_PLACE], CUTTER_R)


def bell_holes():
    return [polar(BE["bell_pcd"], (k + 0.5) * 90) for k in range(BE["bell_n"])]


def disc(heel=HEEL_R, weight_at=WEIGHT_AT, span=WEIGHT_SPAN):
    """In its own frame: spin axis on x through the origin, y and z as on the robot."""
    pl = Plane((DISC_X[0], 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    s = pl * extrude(disc_face(heel), DISC_X[1] - DISC_X[0], dir=(0, 0, 1))
    a0, a1 = weight_at - span / 2, weight_at + span / 2
    moon = make_face([Line((0, 0), polar(WEIGHT_R, a0)), ThreePointArc(polar(WEIGHT_R, a0), polar(WEIGHT_R, weight_at), polar(WEIGHT_R, a1)),
                      Line(polar(WEIGHT_R, a1), (0, 0))])
    web = moon + Circle(DISC_WEB_R)
    web = fillet([v for v in web.vertices() if abs(v.center().length - DISC_WEB_R) < SAME_PLACE], CUTTER_R)
    s += Plane((BELL_X - DISC_WEB, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(web, DISC_X[0] - BELL_X + DISC_WEB, dir=(0, 0, 1))
    s -= cx(DISC_BORE, BELL_X, FAR, 0, 0) + cx(SPIN_CLR, -FAR, FAR, 0, 0)
    for y, z in bell_holes():
        s -= cx(M2_CLR, -FAR, FAR, y, z)
    for r, a in DISC_HOLES:
        y, z = polar(r, a)
        s -= cx(LOCK_HOLE_R, -FAR, FAR, y, z)
    return one(s)


PARTS = {"tub": tub, "lid": lid, "fork_r": fork, "fork_l": lambda: fork(-1), "hoop": hoop, "disc": disc}


def build(part):
    return PARTS[part]()


if __name__ == "__main__":
    import time
    for k in sys.argv[1:] or PARTS:
        t = time.time()
        try:
            b = build(k)
            c = b.center()
            print(f"{k:7s} vol {b.volume:7.0f} valid {b.is_valid} {b.bounding_box()} com {tuple(round(v, 2) for v in c)} {time.time() - t:.1f}s")
        except Exception as ex:  # noqa: BLE001
            print(k, "FAIL", type(ex).__name__, ex)
