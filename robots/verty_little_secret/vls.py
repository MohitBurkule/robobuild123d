"""Verty Little Secret: masters and made parts (build123d). Units mm.

Sizes come from a camera solve over the three reference photos (AWS 72, 74, 76), scaled on the BE1806's bolt pattern.
Frame: x across (robot right = +x, the weapon motor side), y forward, z up from the pod's underside; make_spec.py moves
everything down by AXLE_Z so the wheel axles sit at z = 0. Right-hand parts are drawn, left-hand parts are mirrored.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Circle, Cone, Cylinder, GeomType, Plane, Polygon, Pos, Rectangle, Rot,
                       SlotCenterToCenter, Vector, extrude, fillet, make_face, mirror, Polyline, Spline, Line,
                       ThreePointArc)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from robot.cad import fastener_catalog as FC  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402

# ---------------------------------------------------------------- masters
CLEAR = 0.25            # printed fit, per side
WALL = 1.5              # tub wall
FLOOR_T = 1.2
LID_T = 1.6
ZT = 15.4               # top of the tub walls = underside of the lids
Y_REAR = -0.5
Y_NOSE = 57.6           # face the forks bolt to
SLOT_X = 12.7           # half width of the weapon slot
BAY_Y1 = 23.0           # front of the centre battery bay

# drive
AXLE_Y, AXLE_Z = 11.1, 10.1
WHEEL_R, WHEEL_W = 14.6, 9.0
WHEEL_X = 56.0
MOTOR_FACE_X = 47.0     # gearbox plate against the tub side wall
MOTOR_X = MOTOR_FACE_X - 11.25
MOTOR_SCREW_Y = 4.5
FLOOR_Z = AXLE_Z - WHEEL_R

# weapon (BE1806 along x, stator on the right upright)
WPN_Y, WPN_Z = 45.0, 29.6
UP_T = 3.5              # upright thickness, right (motor)
UP_TL = 4.5             # upright thickness, left (bearing)
STATOR_X = SLOT_X       # motor base on the upright's slot face
WM_X = STATOR_X - 9.25  # catalog motor centre
BELL_X = WM_X - 9.25    # bell top face
DISC_T = 3.0
DISC_X = BELL_X - DISC_T / 2
AXLE_FL_T, AXLE_FL_R = 1.4, 6.8
AXLE_SHOULDER_R = 3.1   # carries the bearing inner race
AXLE_NECK_R = 2.65      # undercut beside the hub screw heads
AXLE_FL_X = BELL_X - DISC_T
AXLE_R = 2.5
MOTOR_SHAFT_R, MOTOR_SHAFT_IN = 1.0, 2.0   # the BE1806 shaft end pilots the axle
BEAR = dict(code="MR85ZZ", ri=2.5, ro=4.0, w=2.5)
BEAR_PROUD = 0.5        # inner race stands proud of the upright so the turning nut clears it
BEAR_X0 = -SLOT_X - UP_TL - BEAR_PROUD   # outboard face of the bearing
NUT_T = 5.0             # M5 nyloc, DIN 985
AXLE_END_X = BEAR_X0 - NUT_T - 0.8
BELL_PCD_R = 4.5
STATOR_HOLES = ((6.0, 0.0), (-6.0, 0.0), (0.0, 8.0), (0.0, -8.0))  # (y, z) about the axle

# lid
LID_SCREWS = ((45.0, 50.2), (21.4, 1.9))
SKIRT_SCREWS = ((29.0, 5.0), (48.5, 5.0))      # (y, z), through the upright's skirt into the tub's slot wall
SKIRT_BOSS_R, SKIRT_BOSS_L = 2.5, 6.6
SKIRT_Z0 = 1.8

# outer corner block + wheel guard
GUARD_X = (69.2, 71.2)
WELL_X = 48.6
WELL_Y = 28.2
HOLLOW_H = 8.0          # straight part of the corner block's cavity, a 45 deg tent above it

# fork
FORK_X = 29.7
FORK_T = 5.0
FORK_BOLTS = (FORK_X - 7.8, FORK_X + 7.8)
FORK_BOLT_Z = 10.4
FORK_TAB_T = 2.5
FORK_TAB_X = (14.6, 45.0)
TIP_Y = 95.0

BATTERY = (36.0, 18.0, 11.0)
BATTERY_AT = (0.0, Y_REAR + WALL + 0.2 + BATTERY[1] / 2, FLOOR_T + 5.6)


# screws: head style, thread host, stack thickness under the head, recess depth. One table cuts the holes and
# writes the spec's hole records, so the two cannot disagree.
SCREWS = {
    "lid": dict(fastener="M2x8", head="button", into="tapped", grip=LID_T),
    "skirt_r": dict(fastener="M2x10", head="csk", into="tapped", grip=UP_T),
    "skirt_l": dict(fastener="M2x10", head="csk", into="tapped", grip=UP_TL),
    "fork": dict(fastener="M3x8", head="button", into="through", grip=WALL + FORK_TAB_T),
    "drive": dict(fastener="M1.6x3", head="cap", into="tapped", grip=WALL, cbore=0.0),
    "stator": dict(fastener="M2x5", head="cap", into="tapped", grip=UP_T, cbore=0.8),
    "hub": dict(fastener="M2x6", head="button", into="tapped", grip=AXLE_FL_T + DISC_T),
    "switch": dict(fastener="M2x6", head="button", into="tapped", grip=0.5),
}
M2_CLR, M2_TAP, M3_CLR = FC.clearance(2.0) / 2, FC.tap_drill(2.0) / 2, FC.clearance(3.0) / 2
M16_CLR = FC.clearance(1.6) / 2


def record(name):
    return hole_plan((0, 0, 0), (0, 0, 1), **SCREWS[name])[1].hole


# ---------------------------------------------------------------- helpers
def bx(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def pxy(pts, z0, z1, r=None):
    s = Polygon(*pts, align=None)
    if r:
        s = fillet(s.vertices(), r)
    return Pos(0, 0, z0) * extrude(s, z1 - z0, dir=(0, 0, 1))


def pyz(face_or_pts, x0, x1):
    """(y, z) outline extruded along x."""
    s = Polygon(*face_or_pts, align=None) if isinstance(face_or_pts, (list, tuple)) else face_or_pts
    return Plane((x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(s, x1 - x0, dir=(0, 0, 1))


def cx(r, x0, x1, y, z):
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


# ---------------------------------------------------------------- tub
CORNER = [(WELL_X, WELL_Y), (GUARD_X[1], WELL_Y), (GUARD_X[1], 32.0), (52.0, Y_NOSE), (WELL_X - 3, Y_NOSE)]


def tub():
    xi = SLOT_X + UP_T + CLEAR           # the upright's skirt hangs in front of this wall
    pod = pxy([(0, Y_REAR), (WELL_X, Y_REAR), (WELL_X, WELL_Y), (WELL_X, Y_NOSE), (SLOT_X, Y_NOSE), (SLOT_X, 54.4),
               (xi, 54.4), (xi, BAY_Y1), (0, BAY_Y1)], 0, ZT)
    y_in = Y_NOSE - FORK_TAB_T - WALL
    cav = pxy([(-1, Y_REAR + WALL), (WELL_X - WALL, Y_REAR + WALL), (WELL_X - WALL, 21.0), (WELL_X - WALL, y_in),
               (xi + WALL, y_in), (xi + WALL, BAY_Y1 - WALL), (-1, BAY_Y1 - WALL)], FLOOR_T, ZT + 1)
    # corner block: hollow from below the roof, 45 deg tent ceiling so it prints without support
    corner = pxy(CORNER, 0, ZT)
    inner = Polygon((WELL_X + 0.6, WELL_Y + WALL), (GUARD_X[1] - 3.2, WELL_Y + WALL), (52.0 - 1.2, Y_NOSE - 5.6),
                    (WELL_X + 0.6, Y_NOSE - 5.6), align=None)
    hollow = Pos(0, 0, FLOOR_T) * extrude(inner, HOLLOW_H, dir=(0, 0, 1))
    tent = Pos(0, 0, FLOOR_T + HOLLOW_H) * extrude(inner, 4.6, dir=(0, 0, 1), taper=45)
    # wheel guard: 2 mm plate behind the corner block, rounded tail, swept-up belly
    g = Polygon((0.0, 11.0), (2.0, 4.6), (9.0, 1.4), (15.0, 0.0), (WELL_Y + 1, 0.0), (WELL_Y + 1, ZT), (0.0, ZT), align=None)
    tail = [v for v in g.vertices() if v.Y > ZT - 0.1 and v.X < 1]
    g = fillet(tail, 3.5)
    side = pod - cav + (corner - hollow - tent) + pyz(g, *GUARD_X)
    # access hole in the slanted face
    n = Vector(Y_NOSE - 32.0, GUARD_X[1] - 52.0, 0).normalized()
    mid = Vector((GUARD_X[1] + 52.0) / 2, (Y_NOSE + 32.0) / 2, 7.4)
    side -= Plane(mid - n * 3.2, z_dir=n) * Cylinder(5.0, 7.0)
    # fork tab recess in the nose, bolt holes
    side -= bx(FORK_TAB_X[0] - 0.15, FORK_TAB_X[1] + 0.15, Y_NOSE - FORK_TAB_T, Y_NOSE + 1, -1, ZT + 1)
    for x in FORK_BOLTS:
        side -= cy(M3_CLR, x, 50, 60, FORK_BOLT_Z)
    # drive motor cradle: side ribs, end stop, shaft + screw holes in the side wall
    m0 = MOTOR_X - 11.3
    for y0, y1 in ((AXLE_Y - 6.15 - 1.4, AXLE_Y - 6.15), (AXLE_Y + 6.15, AXLE_Y + 6.15 + 1.4)):
        side += bx(MOTOR_X + 2.2, WELL_X - 0.5, y0, y1, 0.5, ZT - 0.4)
    for y in (AXLE_Y - 4.0, AXLE_Y + 4.0):
        side += bx(MOTOR_X - 9, WELL_X - 0.5, y - 0.8, y + 0.8, 0.5, AXLE_Z - 5.1)
    side += bx(m0 - 1.4, m0 - 0.15, AXLE_Y + 4.4, AXLE_Y + 7.4, 0.5, ZT - 0.4)
    side -= cx(2.3, WELL_X - 3, WELL_X + 1, AXLE_Y, AXLE_Z)
    for s in (-1, 1):
        side -= cx(M16_CLR, WELL_X - 3, WELL_X + 1, AXLE_Y + s * MOTOR_SCREW_Y, AXLE_Z)
    # battery end stop
    side += bx(BATTERY[0] / 2 + 0.15, BATTERY[0] / 2 + 1.5, Y_REAR + WALL - 0.5, Y_REAR + WALL + 4.0, 0.5, ZT - 1.6)
    # front stops: low ribs, the leads pass over them
    for x in (6.0, 15.0):
        side += bx(x, x + 1.2, BATTERY_AT[1] + BATTERY[1] / 2 + 0.2, BAY_Y1 - WALL + 0.5, 0.5, 5.0)
    # lid bosses
    fx, fy = LID_SCREWS[0]
    rx, ry = LID_SCREWS[1]
    y_in = Y_NOSE - FORK_TAB_T - WALL
    side += (cz(2.8, fx, fy, 0.5, ZT) + bx(fx, WELL_X - 0.5, fy - 3, y_in + 0.5, 0.5, ZT) + bx(fx - 3, fx, fy, y_in + 0.5, 0.5, ZT))
    side += cz(3.0, rx, ry, 0.0, ZT)
    for x, y in LID_SCREWS:
        side -= cz(M2_TAP, x, y, ZT - 7.5, ZT + 1)
    # skirt screw bosses on the slot wall
    for y, z in SKIRT_SCREWS:
        side += cx(SKIRT_BOSS_R, xi + 0.2, xi + SKIRT_BOSS_L, y, z) + bx(xi + 0.2, xi + SKIRT_BOSS_L, y - SKIRT_BOSS_R, y + SKIRT_BOSS_R, 0.5, z)
        side -= cx(M2_TAP, xi - 0.5, xi + SKIRT_BOSS_L + 1, y, z)
    s = both(side)
    # left: the tub's slot wall steps in by the thicker bearing upright
    d = UP_TL - UP_T
    s -= bx(-xi - d, -SLOT_X, BAY_Y1, 54.4, -1, ZT + 1)
    s += bx(-xi - d - WALL, -xi - d, BAY_Y1 - WALL, y_in + 0.5, 0, ZT)
    for y, z in SKIRT_SCREWS:
        s -= cx(M2_TAP, -xi - SKIRT_BOSS_L - 1, -xi, y, z)
    return s


# ---------------------------------------------------------------- lids with upright + horn
def upright_face(r=12.5):
    """(y, z) outline: horn, saddle, ramp up to the bearing circle, skirt down inside the slot."""
    c = Vector(WPN_Y, WPN_Z)
    a0 = 125.0
    p0 = c + Vector(*polar(r, a0))
    front = c + Vector(*polar(r, -20.0))
    y_s = BAY_Y1 + CLEAR
    saddle = Vector(18.6, 24.4)
    tip = Vector(1.6, 37.6)
    heel = Vector(7.6, ZT)
    skirt = Vector(52.8, SKIRT_Z0 + 5.0)
    e = [Line(heel, (7.7, 26.0)), Spline((7.7, 26.0), (5.6, 32.6), tip, tangents=[(0, 1), (-0.65, 0.76)]),
         Line(tip, tip + Vector(1.6, 0.9)),
         Spline(tip + Vector(1.6, 0.9), (12.6, 33.6), saddle, tangents=[(1, -0.18), (0.42, -0.9)]),
         Line(saddle, p0), ThreePointArc(p0, c + Vector(*polar(r, 50)), front),
         Line(front, (54.1, 16.0)), Line((54.1, 16.0), skirt), Line(skirt, (49.0, SKIRT_Z0)), Line((49.0, SKIRT_Z0), (26.4, SKIRT_Z0)),
         Line((26.4, SKIRT_Z0), (y_s, 8.0)), Line((y_s, 8.0), (y_s, ZT)), Line((y_s, ZT), heel)]
    return make_face(e)


LID_PLAN = [(SLOT_X, Y_REAR), (WELL_X - 0.2, Y_REAR), (WELL_X - 0.2, 17.0), (46.2, 24.0), (46.2, 46.0), (48.0, 48.5),
            (48.0, 54.0), (SLOT_X, 54.0)]


def lid(side="r"):
    t = UP_T if side == "r" else UP_TL
    plate = pxy(LID_PLAN, ZT, ZT + LID_T)
    s = plate + pyz(upright_face(), SLOT_X, SLOT_X + t)
    x1 = SLOT_X + t
    # gusset from the upright to the front lid screw, foot fillet along the upright
    rib = pyz([(0, ZT + 0.5), (24.5, ZT + 0.5), (24.5, ZT + LID_T + 0.4), (0, 26.0)], -1.0, 1.0)
    s += Pos(x1 - 0.3, 47.6, 0) * Rot(0, 0, -71) * rib
    s += extrude(Plane((0, 8.2, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) *
                Polygon((x1 - 0.2, ZT + 0.5), (x1 + 2.0, ZT + 0.5), (x1 + 2.0, ZT + LID_T), (x1 - 0.2, ZT + LID_T + 2.2),
                        align=None), 45.0, dir=(0, 1, 0))
    for x, y in LID_SCREWS:
        s += cz(3.6, x, y, ZT, ZT + LID_T)
        s -= cz(M2_CLR, x, y, ZT - 1, ZT + 9)
    for y, z in SKIRT_SCREWS:
        s -= cx(M2_CLR, SLOT_X - 1, x1 + 0.1, y, z)
        rec = record(f"skirt_{side}")
        s -= Pos(SLOT_X + rec["csk_depth"] / 2, y, z) * Rot(0, 90, 0) * Cone(rec["csk_d"] / 2, M2_CLR, rec["csk_depth"])
    if side == "r":
        s -= cx(3.2, SLOT_X - 1, x1 + 1, WPN_Y, WPN_Z)
        for dy, dz in STATOR_HOLES:
            rec = record("stator")
            s -= cx(M2_CLR, SLOT_X - 1, x1 + 1, WPN_Y + dy, WPN_Z + dz)
            s -= cx(rec["cbore_d"] / 2, x1 - rec["cbore_depth"], x1 + 3, WPN_Y + dy, WPN_Z + dz)
        # phase-lead port: hexagonal window in the upright, slot in the lid behind it
        port = Polygon((29.8, 21.4), (33.4, 24.4), (37.0, 22.6), (37.6, 19.2), (36.6, ZT - 1), (30.6, ZT - 1), align=None)
        s -= pyz(fillet(port.vertices(), 0.8), SLOT_X - 1, x1 + 3.5)
        s -= bx(x1 - 0.1, x1 + 4.5, 30.6, 36.6, ZT - 1, ZT + 4)
    else:
        s -= cx(BEAR["ro"], x1 + BEAR_PROUD - BEAR["w"], x1 + 3, WPN_Y, WPN_Z)
        s -= cx(AXLE_SHOULDER_R + 0.6, SLOT_X - 1, x1, WPN_Y, WPN_Z)
        sx, sy = SWITCH_AT
        s -= bx(sx - 3.1, sx + 3.1, sy - 5.5, sy + 5.5, ZT - 1, ZT + 6)
        for d in (-SWITCH_PITCH / 2, SWITCH_PITCH / 2):
            s += cz(2.2, sx, sy + d, ZT + LID_T - 6.2, ZT + 0.5)
            s -= cz(M2_TAP, sx, sy + d, ZT - 6, ZT + 6)
        s -= cx(PIN_R + 0.15, SLOT_X - 1, x1 + 12, WPN_Y + PIN_AT[0], WPN_Z + PIN_AT[1])
        s = flip(s)
    return s


SWITCH_AT = (24.6, 28.7)
SWITCH_PITCH = 15.0


# ---------------------------------------------------------------- forks
def fork():
    """One printed fork: bolt tab let into the nose, flat-sided tapering prong. Centred on FORK_X."""
    tab = bx(FORK_TAB_X[0] - FORK_X, FORK_TAB_X[1] - FORK_X, Y_NOSE - FORK_TAB_T, Y_NOSE, 0, ZT)
    lip = FLOOR_Z + 0.4
    prong = pyz([(Y_NOSE - 1, ZT), (Y_NOSE + 2, ZT), (TIP_Y - 1.0, lip + 3.2), (TIP_Y, lip + 1.0), (TIP_Y, lip), (TIP_Y - 5.0, lip),
                 (Y_NOSE - 1, 0)], -FORK_T / 2, FORK_T / 2)
    s = tab + prong
    root = [e for e in s.edges().filter_by(GeomType.LINE) if abs(e.center().Y - Y_NOSE) < 0.01 and abs(abs(e.center().X) - FORK_T / 2) < 0.01
            and e.length > 8]
    s = fillet(root, 2.0)
    for x in FORK_BOLTS:
        s -= cy(M3_CLR, x - FORK_X, 50, 62, FORK_BOLT_Z)
    return s


# ---------------------------------------------------------------- weapon
# lightening windows of one half of the plate: (start, end) angle, between two radii
WINDOW_R = (9.4, 14.6)
WINDOWS = ((78.0, 104.0), (116.0, 152.0))
WINDOW_FILLET = 1.7
PIN_R = 1.5
# the locking pin sits in the corner of the front lower window, 0.15 off its rounded corner: (y, z) about the axle
_PIN_RAD = WINDOW_R[1] - WINDOW_FILLET
PIN_AT = tuple(_PIN_RAD * f(math.radians(WINDOWS[1][0] + 180.0) + math.asin(WINDOW_FILLET / _PIN_RAD)) for f in (math.cos, math.sin))


def disc():
    """One 3 mm waterjet plate, two double-hooked claws, two crescent windows a side. Axis x, centred."""
    def half(k):
        a = 180.0 * k
        P = lambda r, d: polar(r, d + a)  # noqa: E731
        return [
            Spline(P(18.6, -58), P(19.6, -30), P(20.6, -8), P(21.4, 6), P(22.3, 17)),
            Line(P(22.3, 17), P(22.4, 20.5)),
            Spline(P(22.4, 20.5), P(16.8, 26), P(15.6, 40), P(17.4, 54), P(22.5, 60), tangents=[P(1, 215), P(1, 72)]),
            Line(P(22.5, 60), P(22.4, 65.5)),
            Spline(P(22.4, 65.5), P(18.0, 82), P(17.4, 100), P(18.6, 122), tangents=[P(1, 200), P(1, 208)]),
        ]
    s = make_face(half(0) + half(1))
    s -= Circle(1.3)
    for k in range(4):
        s -= Pos(*polar(BELL_PCD_R, 45 + 90 * k)) * Circle(M2_CLR)
    for k in (0, 180):
        for a0, a1 in WINDOWS:
            s -= _arc_window(*WINDOW_R, a0 + k, a1 + k)
    return Plane((-DISC_T / 2, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(s, DISC_T, dir=(0, 0, 1))


def _arc_window(r0, r1, a0, a1):
    p = lambda r, a: polar(r, a)  # noqa: E731
    am = (a0 + a1) / 2
    f = make_face([ThreePointArc(p(r1, a0), p(r1, am), p(r1, a1)), Line(p(r1, a1), p(r0, a1)),
                   ThreePointArc(p(r0, a1), p(r0, am), p(r0, a0)), Line(p(r0, a0), p(r1, a0))])
    return fillet(f.vertices(), WINDOW_FILLET)


def axle():
    """One turned part: flange, undercut beside the screw heads, bearing shoulder, 5 mm journal. The flange's inboard face
    is at x = 0, the journal runs towards -x."""
    L = AXLE_FL_X - AXLE_END_X
    race = AXLE_FL_X - (BEAR_X0 + BEAR["w"])       # flange face to the inner race
    neck = AXLE_FL_T + FC.head(2.0, "button")[1] + 0.3
    s = cx(AXLE_FL_R, -AXLE_FL_T, 0, 0, 0) + cx(AXLE_NECK_R, -neck, 0, 0, 0) + cx(AXLE_SHOULDER_R, -race, -neck, 0, 0)
    s += cx(AXLE_R, -L, 0, 0, 0)
    s -= cx(MOTOR_SHAFT_R + 0.02, -MOTOR_SHAFT_IN, 1, 0, 0)
    for k in range(4):
        y, z = polar(BELL_PCD_R, 45 + 90 * k)
        s -= cx(M2_CLR, -AXLE_FL_T - 1, 1, y, z)
    return s


def ring(ro, ri, w):
    return Rot(0, 90, 0) * (Cylinder(ro, w) - Cylinder(ri, w + 2))


# ---------------------------------------------------------------- wheel, clamp
def wheel():
    """Printed TPU wheel, axis x: 36 grip ribs, round lightening holes, bore pressed on the 3 mm D-shaft."""
    from build123d import PolarLocations
    n = 36
    c = Circle(WHEEL_R)
    c -= PolarLocations(WHEEL_R, n) * Rectangle(1.0, 1.2)
    c -= PolarLocations(8.4, 5) * Circle(3.1)
    s = extrude(c, WHEEL_W / 2, both=True)
    s -= Cylinder(1.5, 40)
    for z in (-WHEEL_W / 2, WHEEL_W / 2):
        s -= Pos(0, 0, z) * (Cylinder(12.4, 6.0) - Cylinder(3.6, 8.0))
    return Rot(0, 90, 0) * s


def clamp():
    """Battery clamp plate, trapped between the pack and the two lids."""
    y0, y1 = Y_REAR + WALL + CLEAR, BAY_Y1 - WALL - CLEAR
    top = BATTERY_AT[2] + BATTERY[2] / 2 + 0.1
    s = bx(-17.6, 17.6, y0, y1, ZT - 1.3, ZT - 0.05)
    for y in (y0 + 3, (y0 + y1) / 2, y1 - 3):
        s += bx(-17.6, 17.6, y - 0.6, y + 0.6, top, ZT - 1)
    return s


PARTS = {"tub": tub, "lid_r": lambda: lid("r"), "lid_l": lambda: lid("l"), "fork": fork, "disc": disc, "axle": axle, 
         "wheel": wheel, "clamp": clamp,
         "bearing": lambda: ring(BEAR["ro"], BEAR["ri"], BEAR["w"])}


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
