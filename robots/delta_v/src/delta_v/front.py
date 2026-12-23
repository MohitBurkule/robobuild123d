"""AWS72 front: two bolt-on wedge pods with four barbed steel forks, and the sleepy eye stickers."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .cad import box, circ, flip, rect, rounded, yz, yz_sketch

X0, X1 = P.SLOT_HALF, P.HALF_W
FORK_BOX = 1.75                    # half width of the solid block round a fork
POCKET_R = 1.95                    # M2 button head and driver
ROOM_R = 1.12                      # inside corners of the pod
FORK_FILLET = 0.3                  # inside corners of the cut strip


def _profile(e=0.0):
    """Wedge side view, shrunk by a wall `e` on every closed side (the back is open)."""
    slope = (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L
    d = e * math.hypot(1, slope)
    y1 = P.WEDGE_L - e
    back = -1.0 if e else 0.0
    return [(back, P.Z_BOT + e), (back, P.Z_KNEE - slope * back - d), (y1, P.Z_KNEE - slope * y1 - d), (y1, P.Z_BOT + e)]


def fork_outline():
    """Laser-cut strip in its own frame (y along the strip, z up): T tail, shank, barbed chisel tip."""
    n, h, b = P.FORK_LEN, P.FORK_SHANK, P.FORK_BARB
    return [(0, 0), (n, 0), (n, 0.5), (n - 7.4, b), (n - 8.2, h - 0.7), (P.WEDGE_L + 1, h), (P.FORK_TAIL_L, h), (P.FORK_TAIL_L, P.FORK_TAIL), (0, P.FORK_TAIL)]


def build_fork():
    sk = bd.make_face(bd.Polyline(*fork_outline(), close=True))
    sk = bd.offset(bd.offset(sk, FORK_FILLET, kind=bd.Kind.INTERSECTION), -FORK_FILLET, kind=bd.Kind.ARC)
    return yz_sketch(sk, -P.FORK_T / 2, P.FORK_T / 2)


def _fork_slot(x, g=0.12):
    """Way in for a fork from behind: the barb's full height, stepped up for the tail, open to the floor in front."""
    h, y0, y1 = P.FORK_T / 2 + g, -1.0, 40.0
    slot = box(-h, h, y0, y1, -g, P.FORK_BARB + g) + box(-h, h, y0, P.FORK_TAIL_L + g, -g, P.FORK_TAIL + g)
    return bd.Pos(x, *P.FORK_AT) * bd.Rot(-P.FORK_PITCH, 0, 0) * slot + box(x - h, x + h, 8.0, y1, 0, 2.5)


def _driver_slots(part, sign):
    """The screwdriver reaches the plate through slots with upright walls, so the ramp has no feather edges."""
    w = P.WEDGE_WALL
    for x, z in P.WEDGE_SCREWS:
        x *= sign
        z0, y1 = z - POCKET_R, min(P.ramp_y(z - POCKET_R), P.WEDGE_L - w - 1.5)
        part -= box(x - POCKET_R, x + POCKET_R, P.ramp_y(z + POCKET_R + w), y1, z0, P.Z_TOP)
        part -= box(x - POCKET_R, x + POCKET_R, P.ramp_y(z0 + 1.6 * w), y1, z0 - 1.6 * w, z0 + w)   # right through the skin in front
    return part


def build_horn(sign):
    """AWS74: screw plate with one horn at the outer edge that carries a long fork."""
    xi, xn = P.HORN_X
    plan = bd.make_face(bd.Polyline((X1, 0), (X1, P.WEDGE_L), (xn, P.WEDGE_L), (xi, P.WEDGE_GRIP), (X0, P.WEDGE_GRIP), (X0, 0), close=True))
    root = [v for v in plan.vertices() if abs(v.X - xi) < 1e-6]
    part = bd.extrude(bd.Plane.XY * bd.fillet(root, 4.0), P.Z_TOP) & yz(_profile(), X0, X1)
    for x in P.FORK_X:
        part -= _fork_slot(x)
    x, z = P.WEDGE_SCREWS[1]           # this screw sits in a scoop in the inner side of the horn
    part -= box(xi - 3, x + POCKET_R, P.WEDGE_GRIP, P.WEDGE_L + 1, z - POCKET_R, P.Z_TOP)
    return part if sign > 0 else flip(part)


def _blade_line(y, drop=0.0):
    """Top face of the ramp and blade, or a line `drop` (square to it) below."""
    slope = (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L
    return P.Z_KNEE - slope * y - drop * math.hypot(1, slope)


def _blade_y(z, drop=0.0):
    slope = (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L
    return (P.Z_KNEE - drop * math.hypot(1, slope) - z) / slope


def build_wide_wedge():
    """AWS76: one wedge over the full width, notched for the disc, open underneath."""
    w, y1, t = P.WEDGE_WALL + 0.2, P.WEDGE_L, P.BLADE_T
    part = yz([(0, P.Z_BOT), (0, P.Z_KNEE), (y1, P.NOSE_Z), (y1, _blade_line(y1, t)), (_blade_y(P.Z_BOT, t), P.Z_BOT)], -X1, X1)
    part -= box(-X0, X0, -1, P.SLOT_END, 0, P.Z_TOP)
    g, ye = P.WEDGE_GRIP, y1 - 2.5
    roof = [(g, 0), (g, _blade_line(g, w)), (ye, _blade_line(ye, w)), (ye, 0)]
    room = rect(-X1 + w, X1 - w, g, ye) - rect(-X0 - w, X0 + w, g - 1, P.SLOT_END + w)
    room = bd.extrude(bd.Plane.XY * rounded(room, ROOM_R), P.Z_TOP) & yz(roof, -X1, X1)
    part -= room
    for s in (-1, 1):
        part = _driver_slots(part, s)
    return part


def build_blade():
    """Polycarbonate strip along the ramp, ground flat where it meets the floor."""
    y0, t, z = P.WEDGE_L + 0.05, P.BLADE_T, P.BLADE_TIP_Z
    return yz([(y0, _blade_line(y0)), (_blade_y(z + 0.5), z + 0.5), (_blade_y(z + 0.5), z), (_blade_y(z, t), z), (y0, _blade_line(y0, t))], -X1, X1)


def build_wedge(sign):
    """Pod printed on its back: 3 mm screw plate, thin ramp, solid cheeks that hold the forks."""
    w = P.WEDGE_WALL
    x0, x1 = P.FORK_X[0] + FORK_BOX, P.FORK_X[1] - FORK_BOX
    # one plain room between the cheeks, every inside corner rounded
    room = yz(_profile(w), x0, x1) & box(x0, x1, P.WEDGE_GRIP, P.WEDGE_L, 0, P.Z_TOP)
    room = bd.fillet(room.edges().filter_by(bd.Axis.X), ROOM_R + 0.15)
    room = bd.fillet(room.edges().filter_by(bd.Axis.X, reverse=True), ROOM_R)
    part = yz(_profile(), X0, X1) - room
    for x in P.FORK_X:
        part -= _fork_slot(x)
    part = _driver_slots(part, sign=1)
    # open underside between the forks: weight, and the inside prints without support
    part -= box(x0 + 1, x1 - 1, P.WEDGE_GRIP + 2.5, P.WEDGE_L - 3.5, 0, P.Z_BOT + w + 0.1)
    # groove from below beside the inner fork, up to a 1.2 mm roof
    roof = [(y, P.Z_KNEE - (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L * y - 1.3) for y in (1.2, 16.0)]
    part -= yz([(1.2, 0), roof[0], roof[1], (16.0, 0)], X0 + 1.2, P.FORK_X[0] - 1.9)
    return part if sign > 0 else flip(part)


def _facet_plane(sign):
    """Sketch plane on the eye facet: x = robot right, y = up the slope."""
    run, rise = -P.Y_CREST, P.Z_TOP - P.Z_KNEE
    n = bd.Vector(0, rise, run).normalized()
    return bd.Plane(origin=(sign * P.EYE_X, P.Y_CREST / 2, (P.Z_TOP + P.Z_KNEE) / 2), x_dir=(-1, 0, 0), z_dir=n)


EYE_T = 0.2                        # printed vinyl


def eye_sketch():
    """White of a half-shut eye: upper half disc and a thick C below the lid line."""
    r = P.EYE_R
    ring = circ(0, 0, r - 0.4)
    upper = ring & rect(-r, r, 0.35, r)
    lower = (ring - circ(0, -0.35, 2.0)) & rect(-r, r, -r, -0.35)
    eye = upper + lower + rect(2.6, 3.8, -1, 1)      # a narrow bridge under the lid line keeps it one piece
    return bd.fillet(eye.vertices(), 0.15)


def eye_sticker(sign):
    """Vinyl eye on the facet."""
    return bd.extrude(_facet_plane(sign) * eye_sketch(), EYE_T)
