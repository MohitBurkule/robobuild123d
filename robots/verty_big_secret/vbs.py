"""Verty Big Secret: Verty Little Secret's chassis under a bigger weapon (build123d). Units mm.

The cameras of the AWS 72, 74 and 76 photos, solved together with those of Verty Little Secret, put every shared chassis point (lid
screws, nose corners, fork tips, horns, guards) in the same place on both robots, so tub, forks, wheels and drive come from that
robot's `vls.py`. Drawn here is what differs: uprights that carry the motor 10 mm higher (AWS 74 and 76), a battery bay moved clear
of the bigger sweep, the two weapons, each traced from its photo. Same frame as vls.py. The AWS 72 build (low uprights, spiral weapon, other forks)
is in ../verty_big_secret_aws72.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

from build123d import Circle, Cylinder, Line, Plane, PolarLocations, Polygon, Pos, Spline, ThreePointArc, Vector, extrude, fillet, make_face

VLS = Path(__file__).resolve().parents[1] / "verty_little_secret" / "vls.py"


def chassis(name):
    """A private copy of the sibling's module, so its masters can be changed without touching the sibling."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, VLS)
        sys.modules[name] = m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    return sys.modules[name]


V = chassis(f"{__name__}_chassis")
bx, cx, cz, pxy, pyz, rounded = V.bx, V.cx, V.cz, V.pxy, V.pyz, V.rounded

# ---------------------------------------------------------------- masters
V.WALL = 1.2                            # three 0.4 mm lines; the bigger weapon uses up the sibling's mass margin
V.FLOOR_T = 1.0
V.LID_T = 1.4
V.LEAD_GAP = 3.4                        # the smallest gap the leads pass; the sibling has room to spare
V.LEAD_Z = dict(w_rx_wesc=2.7, w_bat_sw=4.6, w_sw_wesc=6.7, w_rx_r=9.1)    # one stack: these weapons stay clear above it
V.LEAD_MID_Z, V.LEAD_DY = {}, {}
V.COVER_FACE_Y = 17.9                   # further back: these weapons sweep wider
V.WPN_Z = 39.3                          # weapon axle, solved from the motor screws in the AWS 74 and 76 photos
TIP_R = 36.9                            # biggest radius of a weapon on the tall uprights
V.PACK_STOP_Z = 1.7
V.SKIRT_FRONT = ((54.1, 16.0), (53.4, 6.8), (49.8, V.SKIRT_Z0))           # leaves a full wall round the front skirt screw
V.derive()

# AWS 74 corner blocks: a shell with 1.2 mm walls and a 1.3 mm guard
GUARD_T, CORNER_H = 1.3, 9.6
CORNER_HOLLOW = ((V.WELL_X, V.WELL_Y + 1.2), (70.0, V.WELL_Y + 1.2), (70.0, 31.6), (53.9, 53.4), (V.WELL_X, 53.4))      # up to the pod's own side wall

# upright (y, z) in the slot face plane: saddle behind the motor circle, then up its back
SADDLE_BACK = ((23.5, 27.6), (29.2, 33.4))
UPRIGHT_ARC = (176.0, 85.0, -12.0)
SADDLE_DIR, SADDLE_END_DIR = (0.86, 0.5), (0.05, 1.0)

# ---------------------------------------------------------------- weapons: outlines (y, z) about the axle, traced from the photos.
# A run is a list of points: two points make a line, more a smooth curve. Runs meet at corners.
WINDOW_FIL, ROOT_FIL = 0.8, 1.0
PIN_CORNER = ((13.6, -10.0), (6.4, -14.4), (4.6, -8.8))      # window corner the locking pin sits in, the same on both tall weapons
FIN = dict(
    outline=(
        ((-20.8, 30.4), (-14.0, 31.4), (-8.0, 30.6), (-2.0, 28.4), (3.0, 24.0), (11.0, 15.6), (15.5, 10.8), (18.0, 6.6), (22.0, 3.6), (28.0, 4.0)),
        ((28.0, 4.0), (27.9, 3.0)),
        ((27.9, 3.0), (26.0, -3.8)),
        ((26.0, -3.8), (20.6, -6.4), (18.0, -11.0), (19.4, -14.8), (23.3, -17.2)),
        ((23.3, -17.2), (22.8, -18.4)),
        ((22.8, -18.4), (16.84, -20.31), (3.95, -20.76), (-7.9, -18.77), (-17.05, -11.81), (-19.95, -1.03), (-17.8, 6.5), (-14.8, 13.0),
         (-14.4, 18.0), (-16.4, 24.4), (-21.0, 29.4)),
        ((-21.0, 29.4), (-20.8, 30.4))),
    windows=(
        ((-13.0, 28.0), (-6.0, 27.2), (-1.0, 24.7), (3.8, 18.6), (-4.0, 17.4), (-11.4, 15.2), (-10.8, 21.0)),
        ((-13.6, 6.0), (-10.8, 10.8), (-7.0, 14.2), (-1.0, 15.6), (4.0, 14.9), (9.2, 11.6), (6.0, 7.6)),
        ((8.6, 5.4), (13.8, 8.6), (15.4, -3.0), *PIN_CORNER)),
)
SAW = dict(
    outline=(
        ((-2.6, 28.4), (5.5, 26.0)),
        ((5.5, 26.0), (8.0, 21.6), (11.0, 17.8), (14.4, 17.2), (17.6, 20.8)),
        ((17.6, 20.8), (18.4, 20.6)),
        ((18.4, 20.6), (21.2, 14.7)),
        ((21.2, 14.7), (20.3, 7.0), (24.0, 1.6), (29.8, 3.4)),
        ((29.8, 3.4), (29.5, 2.2)),
        ((29.5, 2.2), (25.4, -5.8)),
        ((25.4, -5.8), (19.4, -9.0), (17.8, -13.4), (22.2, -17.6)),
        ((22.2, -17.6), (21.6, -18.8)),
        ((21.6, -18.8), (7.18, -22.22), (-0.89, -25.0), (-9.25, -22.93), (-16.19, -17.33), (-20.16, -10.5), (-20.6, -3.8)),
        ((-20.6, -3.8), (-29.8, -2.0)),
        ((-29.8, -2.0), (-28.6, 3.2), (-23.0, 8.6), (-14.0, 15.4), (-6.0, 20.8), (-1.8, 22.6)),
        ((-1.8, 22.6), (-2.6, 28.4))),
    roots=((-20.6, -3.8), (-1.8, 22.6)),
    windows=(
        ((-26.0, 0.8), (-17.5, 9.0), (-8.6, 3.8), (-9.1, 0.6)),
        ((-8.8, -2.5), (-6.6, -6.4), (-12.66, -14.96), (-16.25, -9.12), (-16.9, -3.2)),
        ((-3.5, -8.5), (1.4, -9.1), (5.0, -19.4), (-1.37, -21.0), (-7.06, -19.62), (-9.8, -17.1)),
        ((5.0, -8.1), (8.3, -3.9), (9.1, 1.0), (16.4, 3.2), (18.8, -1.8), (16.8, -6.2), (13.8, -11.0), (13.8, -16.6), (8.3, -17.6)),
        ((-5.4, 7.4), (-7.0, 5.9), (-15.0, 10.9), (-8.7, 15.4)),
        ((8.1, 4.3), (6.3, 6.7), (3.7, 8.4), (0.9, 9.2), (-2.2, 8.9), (-5.4, 16.8), (2.4, 20.2), (8.8, 14.6), (15.8, 12.8), (15.8, 6.8)),
    ))


def saw():
    """AWS 74: four hooked teeth on the front half of a spoked ring, a step tooth and a wide rim behind them for balance."""
    return weapon(SAW)


def in_corner(a, c, b, d):
    """The point `d` from both edges of the corner a-c-b."""
    a, c, b = (Vector(*p) for p in (a, c, b))
    u, v = (a - c).normalized(), (b - c).normalized()
    half = math.radians(u.get_angle(v)) / 2
    p = c + (u + v).normalized() * (d / math.sin(half))
    return p.X, p.Y


V.PIN_AT = in_corner(*PIN_CORNER, V.PIN_R + V.SNUG)


def fin():
    """AWS 76: one tall fin with two claws under it, balanced by its solid lower rear quarter."""
    return weapon(FIN)


def weapon(w):
    s = make_face([curve(r) for r in w["outline"]])
    if "roots" in w:
        s = fillet([min(s.vertices(), key=lambda v, p=p: (v.X - p[0]) ** 2 + (v.Y - p[1]) ** 2) for p in w["roots"]], ROOT_FIL)
    for pts in w["windows"]:
        s -= rounded(pts, WINDOW_FIL)
    s -= Circle(V.DISC_BORE_R)
    s -= PolarLocations(V.BELL_PCD_R, 4, start_angle=45) * Circle(V.M2_CLR)
    return Plane((-V.DISC_T / 2, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * extrude(s, V.DISC_T, dir=(0, 0, 1))


def curve(pts):
    return Line(*pts) if len(pts) == 2 else Spline(*pts)


# ---------------------------------------------------------------- tub, uprights
def corner_block():
    """vls.corner_block with thinner walls, open underneath."""
    cavity = rounded(CORNER_HOLLOW, V.HOLLOW_FIL)
    hollow = Pos(0, 0, -1) * extrude(cavity, 1 + CORNER_H, dir=(0, 0, 1))
    tent = Pos(0, 0, CORNER_H) * extrude(Polygon(*CORNER_HOLLOW, align=None), V.TENT_H, dir=(0, 0, 1), taper=45)
    g = Polygon(*V.GUARD_YZ, align=None)
    tail = g.vertices().sort_by(lambda v: v.X - v.Y)[0]
    block = pxy(V.CORNER, 0, V.ZT) - hollow - tent + pyz(fillet(tail, V.GUARD_TAIL_R), V.GUARD_X[1] - GUARD_T, V.GUARD_X[1])
    n = Vector(V.Y_NOSE - V.CORNER_SIDE_Y, V.GUARD_X[1] - V.CORNER_NOSE_X, 0).normalized()
    mid = Vector((V.GUARD_X[1] + V.CORNER_NOSE_X) / 2, (V.Y_NOSE + V.CORNER_SIDE_Y) / 2, V.PORTHOLE_Z)
    return block - Plane(mid - n * V.WALL, z_dir=n) * Cylinder(V.PORTHOLE_R, 2 * V.WALL + 2)


def upright_face():
    """vls.upright_face with the motor circle higher and a concave run up to it from the saddle."""
    c, h = Vector(V.WPN_Y, V.WPN_Z), V.HORN
    arc = [c + Vector(*V.polar(V.UPRIGHT_R, a)) for a in UPRIGHT_ARC]
    heel, shelf = (V.HORN_HEEL_Y, V.ZT), (V.SKIRT_REAR[1][0], V.ZT)
    line = [arc[2], *V.SKIRT_FRONT, *V.SKIRT_REAR, shelf, heel, h["back"]]
    return make_face([Spline(h["back"], h["belly"], h["tip"], tangents=V.HORN_TANGENTS[0]), Line(h["tip"], h["tip2"]),
                      Spline(h["tip2"], h["neck"], h["saddle"], tangents=V.HORN_TANGENTS[1]),
                      Spline(h["saddle"], *SADDLE_BACK, arc[0], tangents=(SADDLE_DIR, SADDLE_END_DIR)),
                      ThreePointArc(*arc)] + [Line(a, b) for a, b in zip(line, line[1:])])


low_upright_face = V.upright_face       # the sibling's outline, for the AWS 72 build
V.corner_block, V.upright_face = corner_block, upright_face


V.PARTS.update({f.__name__: f for f in (fin, saw)})
build = V.build

if __name__ == "__main__":
    for k in sys.argv[1:] or V.PARTS:
        b = build(k)
        bb, c = b.bounding_box(), b.center()
        print(f"{k:8s} vol {b.volume:7.0f} valid {b.is_valid} {tuple(round(v, 1) for v in bb.min)} {tuple(round(v, 1) for v in bb.max)}"
              f" com {c.Y:.2f} {c.Z:.2f}")
