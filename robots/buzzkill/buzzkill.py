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
N10 = dict(back=12.75, face=11.25, shaft=20.25, w=12.0, h=10.0, boss=2.6)
WHEEL_R, WHEEL_W, WHEEL_BOSS = 12.5, 6.0, 2.0
AXLE_Z = FLOOR + N10["h"] / 2
MOTOR_X = 27.0
WHEEL_X = MOTOR_X + N10["shaft"] - WHEEL_W / 2 - 0.45
GROUND = AXLE_Z - WHEEL_R
BE = dict(half=9.25, base_h=3.5, bell_r=11.5, holes=((8.0, 0.0), (6.0, 90.0)), bell_pcd=4.5)
BOSS_T = 7.6
WM_X = BOSS_FACE - BOSS_T - BE["half"]                 # centre of the motor
BELL_X = WM_X - BE["half"]                             # bell's end face, the disc bolts on here
SCREW_ANGLE = 137.6                                    # the four base screws as they sit in the photo
PACK = (36.0, 18.0, 11.0)
PACK_AT = (0.0, SLOT_Y - WALL - FIL - 0.1 - PACK[1] / 2, FLOOR + PACK[2] / 2)
CRADLE_T = 1.0
AXLE_Y = PACK_AT[1] - PACK[1] / 2 - 2 * SNUG - CRADLE_T - N10["w"] / 2     # the motor cradles are the pack's rear stop
RX, RX_AT = (19.0, 32.0, 2.5), (-29.2, 5.2, FLOOR + 1.25)
ESC, ESC_AT = (12.0, 23.0, 4.0), (34.6, 7.3, FLOOR + 2.0)
SWITCH_Y, SWITCH_PITCH = -38.0, 15.0
SWITCH_Z = Z_TOP - 1.75                                # its ears lie on the lid

LID_SCREWS = ((42.8, -32.8), (15.4, -5.6))
LID_BOSS_R, SCREW_L = 2.9, 8.0

# hoop: 2 mm nylon line, plugged into two pods on the side walls (hot glue blobs on the real robot)
ROD_R = 1.0
HOOP_X, HOOP_Y, HOOP_LEAN = 53.9, -5.0, 13.9          # leg, leg's y at HOOP_Z1, backward lean of the hoop's plane (deg)
HOOP_Z0, HOOP_Z1, HOOP_TOP, HOOP_CROWN_R = 7.6, 18.0, 88.7, 33.0   # leg from z0 to z1, then two tangent arcs over the top
POD = dict(x=56.6, w=7.0, z0=1.0, z1=14.6)

# forks: blades bolted to the inside of each toe block
FORK_T, FORK_X1 = 2.6, SLOT_X - 0.1
FORK_BOLT, FORK_NUB, FORK_NUB_R = (26.6, 4.4), (33.2, 2.0), 1.4
FORK_TIP = (52.0, GROUND + 0.25)
FORK_SEAT = 4.0                                        # plastic under the fork bolt's head
FORK_HEAD_R = 2.3

# disc: polar outline (radius, angle) at the axis, traced through the solved camera
DISC_X = (1.0, 9.0)
DISC_BORE, DISC_WEB, DISC_WEB_R = 12.1, 1.4, 14.2
TEETH = ((16.0, 22.3), (-12.0, 21.4), (-36.0, 21.4), (-60.0, 21.4))
GULLET_R, TOOTH_LEAN, CUTTER_R = 18.7, 3.0, 1.0
CROWN = ((20.0, 24), (20.2, 40), (20.9, 55), (21.1, 69), (20.6, 83), (19.6, 98), (18.8, 115), (18.8, 131), (20.1, 146), (21.6, 162))
HOOK = ((22.1, 169), (20.0, 173), (16.1, 175), (15.3, 195))
HEEL_R = 20.0                                          # lower rear part, hidden in the photo
WEIGHT_R, WEIGHT_AT, WEIGHT_SPAN = 19.6, 200.353, 146.002   # half-moon on the far face; angle and span balance the disc to the axis
DISC_HOLES = ((18.0, 159.0), (16.2, 130.0))

GROOVES = (((27.2, -37.0), (23.2, 4.0)), ((36.1, -29.0), (28.8, 3.5)), ((46.3, -21.4), (34.2, 4.0)))
CHEVRONS = ((-8.6, -18.6, 7.5), (7.6, -18.6, 7.5), (-8.8, -8.0, 4.6), (8.8, -8.0, 4.6))
GROOVE_W, GROOVE_D = 1.3, 0.8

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


def poly(planes):
    """Convex solid bounded by half spaces."""
    from scipy.spatial import HalfspaceIntersection
    from scipy.optimize import linprog
    A = np.array([n for n, _ in planes])
    d = np.array([v for _, v in planes])
    c = linprog([0, 0, 0, -1], A_ub=np.c_[A, np.ones(len(A))], b_ub=d, bounds=[(None, None)] * 3 + [(0, None)]).x[:3]
    V = np.unique(np.round(HalfspaceIntersection(np.c_[A, -d], c).intersections, 6), axis=0)
    faces = []
    for n, v in zip(A, d):
        on = V[np.abs(V @ n - v) < 1e-4]
        if len(on) < 3:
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


def toe():
    """Right toe: the wedge that carries on below the belly plane."""
    s, m = side_planes(), middle_planes()
    p = (SLOT_X, CHIN[1], 0.0)
    belly = through(at(CHIN, 0.0), p, TOE, inside=(20, 30, 5))
    return poly([s["cheek"], m["ramp"], belly, (np.array([-1.0, 0, 0]), -SLOT_X), (np.array([0, -1.0, 0]), -(CHIN[1] - 6)),
                 (np.array([0, 0, 1.0]), 4.0), s["jaw"]])


def slot(grow=0.0, z0=-20.0, z1=60.0):
    return bx(-SLOT_X - grow, SLOT_X + grow, SLOT_Y - grow, 80, z0, z1)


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
NOSE_Y = 24.4                                          # solid plastic ahead of this
GUSSET_X, GUSSET_Y = 26.4, 11.0                        # solid under the motor boss
PORT = ((SLOT_X - 1.5, 21.6), (4.6, 16.0), (22.4, 26.9))   # phase leads: from the slot into the right arm


def lid_boss(x, y):
    """Post under a lid screw, run into the nearest wall; hangs from the wall with a 45 degree foot."""
    r, z0 = LID_BOSS_R, Z_SEAM - SCREW_L - 1.0
    if y < AXLE_Y + WHEEL_R:                           # over the wheel: a shelf from the side wall
        z0 = AXLE_Z + WHEEL_R + 1.3
        return cz(r, x, y, z0, Z_SEAM) + bx(x, 60, y - r, y + r, z0, Z_SEAM)
    # behind the slot's rear wall, over the battery
    post = cz(r, x, y, z0, Z_SEAM) + bx(x - r, x + r, y, SLOT_Y - WALL / 2, z0, Z_SEAM)
    lean = z0 - 2 * r - 0.2
    return post + pyz([(SLOT_Y - WALL / 2, lean), (SLOT_Y - WALL / 2, z0 + 0.1), (y - r, z0 + 0.1)], x - r, x + r)


def tub_shell():
    outer = hull(top=Z_SEAM)
    cav = hull(WALL, FLOOR, Z_SEAM + 1) - slot(WALL) - bx(-80, 80, NOSE_Y, 80, -20, 60) - bx(SLOT_X, GUSSET_X, GUSSET_Y, 80, -20, 60)
    body = outer + both(toe()) - slot() - cav
    for x, y in LID_SCREWS:
        body += both(lid_boss(x, y) & hull(0.3, top=Z_SEAM))
    return body


def motor_boss():
    """Round upright the weapon motor is bolted to, run down into the ramp."""
    c = (WPN_Y, WPN_Z)
    foot = [(c[0] + BOSS_R * math.cos(math.radians(a)), c[1] + BOSS_R * math.sin(math.radians(a))) for a in (196, 254)]
    low = [(13.8, 20.5), (24.0, 10.6), (32.0, 5.6)]
    s = cx(BOSS_R, BOSS_FACE - BOSS_T, BOSS_FACE, *c)
    side = pyz([(c[0] - 12.2, c[1] - 2.8), low[0], low[1], low[2], (c[0] + 11.6, c[1] - 4.8)], BOSS_FACE - BOSS_T, BOSS_FACE)
    return s + side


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
    y0, y1, t, z0, z1 = AXLE_Y - N10["w"] / 2 - SNUG, AXLE_Y + N10["w"] / 2 + SNUG, CRADLE_T, FLOOR - 0.4, FLOOR + 7.0
    xb, xf = MOTOR_X - N10["back"] - SNUG, MOTOR_X + N10["face"] + SNUG
    s = bx(xb - 1.2, xb, y0 - t, y0 + 4, z0, z1) + bx(xb - 1.2, xb, y1 - 4, y1 + t, z0, z1)
    s += bx(xb - 1.2, xf + 1.5, y0 - t, y0, z0, z1) + bx(xb - 1.2, xf + 1.5, y1, y1 + t, z0, z1)
    return s + bx(xf, xf + 1.5, y0 - t, y0 + 2.0, z0, z1) + bx(xf, xf + 1.5, y1 - 2.0, y1 + t, z0, z1)


def board_stops(at_, size, h):
    """Low ribs on the four sides of a board lying on the floor."""
    (x, y, _), (w, l, _) = at_, size
    t, z0, z1, g = 1.1, FLOOR - 0.4, FLOOR + h, SNUG
    a, b = w / 2 + g, l / 2 + g
    return (bx(x - a - t, x - a, y - 5, y + 5, z0, z1) + bx(x + a, x + a + t, y - 5, y + 5, z0, z1)
            + bx(x - 3, x + 3, y - b - t, y - b, z0, z1) + bx(x - 3, x + 3, y + b, y + b + t, z0, z1))


def pack_stops():
    (x, y, _), (l, w, _) = PACK_AT, PACK
    t, z0, z1, a = 1.1, FLOOR - 0.4, FLOOR + 6.0, l / 2 + SNUG
    s = [bx(x + sx * a, x + sx * (a + t), y + v - 1.6, y + v + 1.6, z0, z1) for sx in (1, -1) for v in (-5.0, 5.0)]
    return s[0] + s[1] + s[2] + s[3]


def wheel_slot():
    y = math.sqrt(WHEEL_R ** 2 - (AXLE_Z - FLOOR) ** 2) + 1.4
    s = bx(WHEEL_X - WHEEL_W / 2 - 1.2, WHEEL_X + WHEEL_W / 2 + 1.2, AXLE_Y - y, AXLE_Y + y, -5, FLOOR + 0.5)
    return fillet(s.edges().filter_by(Axis.Z), 1.2)


def port():
    (x0, x1), (y0, y1), (z0, z1) = PORT
    b = bx(x0, x1, y0, y1, z0, z1)
    return fillet(b.edges().filter_by(Axis.X), 1.2)


def fork_cuts():
    """Right side: access well and hole for the fork bolt."""
    y, z = FORK_BOLT
    return cx(M2_CLR, SLOT_X - 1, SLOT_X + 5, y, z) + cx(FORK_HEAD_R, SLOT_X + FORK_SEAT, 60, y, z)


def tub():
    s = one(tub_shell() + motor_boss() + both(pod()))
    s = soften(s)
    s -= both(wheel_slot()) + both(fork_cuts()) + port()
    s -= cx(4.0, SLOT_X - 1, BOSS_FACE + 1, WPN_Y, WPN_Z)                     # hole behind the motor's own shaft end
    for y, z in stator_holes():
        s -= cx(M2_CLR, SLOT_X - 1, BOSS_FACE + 1, y, z)
    for x, y in LID_SCREWS:
        s -= both(cz(M2_TAP, x, y, Z_SEAM - SCREW_L + LID_T - 0.8, Z_SEAM + 1))
    foot = hoop_plane() * Pos(HOOP_X, (HOOP_Z0 - HOOP_Z1) / math.cos(math.radians(HOOP_LEAN)) + 10, 0) * Rot(90, 0, 0) * Cylinder(ROD_R, 20)
    s -= both(foot)
    s += both(cradle()) + board_stops(RX_AT, RX, 2.2) + board_stops(ESC_AT, ESC, 3.0) + pack_stops()
    s += both(cx(FORK_NUB_R, SLOT_X - FORK_T + 0.4, SLOT_X + 1, *FORK_NUB))
    return one(s)


# ------------------------------------------------------------------ lid
def groove(p, q):
    a, b = Vector(*p), Vector(*q)
    d = b - a
    return Pos(*(a + d / 2), Z_TOP - GROOVE_D / 2 + 0.5) * Rot(0, 0, math.degrees(math.atan2(d.Y, d.X))) * Box(d.length, GROOVE_W, GROOVE_D + 1)


def pusher(x0, x1, y0, y1, z):
    return bx(x0, x1, y0, y1, z + SNUG, Z_SEAM + 0.5)


def lid():
    s = (hull() & bx(-80, 80, -80, 80, Z_SEAM, Z_TOP + 1)) - slot()
    for x, y, h in CHEVRONS:
        s -= groove((x - h * 0.85, y - h), (x, y)) + groove((x + h * 0.85, y - h), (x, y))
    for p, q in GROOVES:
        s -= both(groove(p, q))
    for x, y in LID_SCREWS:
        s -= both(cz(M2_CLR, x, y, Z_SEAM - 1, Z_TOP + 1))
    # switch: opening for the body, two bosses under its ears
    s -= bx(-5.6, 5.6, SWITCH_Y - 3.2, SWITCH_Y + 3.2, Z_SEAM - 1, Z_TOP + 1)
    for sx in (-1, 1):
        s += cz(2.2, sx * SWITCH_PITCH / 2, SWITCH_Y, Z_TOP - 6.4, Z_SEAM + 0.5) - bx(-5.6, 5.6, SWITCH_Y - 3.2, SWITCH_Y + 3.2, 0, 60)
        s -= cz(M2_TAP, sx * SWITCH_PITCH / 2, SWITCH_Y, 0, Z_TOP + 1)
    # blades that hold motors, pack and boards down
    t = 0.6
    s += both(pusher(MOTOR_X - 5, MOTOR_X + 5, AXLE_Y - t, AXLE_Y + t, AXLE_Z + N10["h"] / 2))
    s += pusher(PACK_AT[0] - 6, PACK_AT[0] + 6, PACK_AT[1] - t, PACK_AT[1] + t, PACK_AT[2] + PACK[2] / 2)
    s += pusher(RX_AT[0] - t, RX_AT[0] + t, -4, 5.5, RX_AT[2] + RX[2] / 2)
    s += pusher(ESC_AT[0] - t - 2, ESC_AT[0] + t - 2, -2.5, 5.5, ESC_AT[2] + ESC[2] / 2)
    return one(s)


# ------------------------------------------------------------------ loose parts
def fork(side=1):
    """Right fork: flat blade, nose on the floor, heel on the bolt."""
    (by, bz), (ty, tz) = FORK_BOLT, FORK_TIP
    pts = [(by - 4.4, 0.3), (by - 4.4, bz + 3.6), (by + 1.5, bz + 5.0), (ty - 1.0, tz + 1.9), (ty, tz + 0.9), (ty, tz), (ty - 3.0, tz), (by + 2, 0.3)]
    s = pyz(pts, FORK_X1 - FORK_T, FORK_X1)
    s -= cx(M2_CLR, 0, 40, by, bz) + cx(FORK_NUB_R + 0.1, 0, 40, *FORK_NUB)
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
    start = polar(heel, 215)
    end = polar(GULLET_R, TEETH[-1][0] - 20 + 360)
    edges += [Line(hook[-1], start), Spline(start, polar(heel, 245), end)]
    here = end
    for a, r in reversed(TEETH):                       # climbing towards the crown: sloped back, steep cutting face
        tip, root = polar(r, a), polar(GULLET_R if a < 10 else CROWN[0][0], a + TOOTH_LEAN if a < 10 else CROWN[0][1])
        edges += [Line(here, tip), Line(tip, root)]
        here = root
    f = make_face(edges)
    inner = [polar(GULLET_R, a + TOOTH_LEAN) for a, _ in TEETH[1:]] + [crown[0], hook[0], hook[2], hook[3], start]
    return fillet([v for v in f.vertices() if min((v.center() - Vector(*q)).length for q in inner) < 0.05], CUTTER_R)


def disc(heel=HEEL_R, weight_at=WEIGHT_AT, span=WEIGHT_SPAN):
    """In its own frame: spin axis on x through the origin, y and z as on the robot."""
    pl = Plane((DISC_X[0], 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    s = pl * extrude(disc_face(heel), DISC_X[1] - DISC_X[0], dir=(0, 0, 1))
    a0, a1 = weight_at - span / 2, weight_at + span / 2
    moon = make_face([Line((0, 0), polar(WEIGHT_R, a0)), ThreePointArc(polar(WEIGHT_R, a0), polar(WEIGHT_R, weight_at), polar(WEIGHT_R, a1)),
                      Line(polar(WEIGHT_R, a1), (0, 0))])
    web = moon + Circle(DISC_WEB_R)
    web = fillet([v for v in web.vertices() if abs(v.center().length - DISC_WEB_R) < 0.01], CUTTER_R)
    s += Plane((BELL_X - DISC_WEB, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(web, DISC_X[0] - BELL_X + DISC_WEB, dir=(0, 0, 1))
    s -= cx(DISC_BORE, BELL_X, 20, 0, 0) + cx(1.2, -10, 10, 0, 0)
    for k in range(4):
        y, z = polar(BE["bell_pcd"], 45 + 90 * k)
        s -= cx(M2_CLR, -10, 10, y, z)
    for r, a in DISC_HOLES:
        y, z = polar(r, a)
        s -= cx(1.1, -10, 20, y, z)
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
