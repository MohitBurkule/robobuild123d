"""AWS72 front: two bolt-on wedge pods with four barbed steel forks, and the sleepy eye stickers."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .cad import box, circ, cyl, flip, rect, rounded, yz, yz_sketch

X0, X1 = P.SLOT_HALF, P.HALF_W
FORK_BOX = 1.75                    # half width of the solid block round a fork
POCKET_R = 1.95                    # M2 button head and driver
ROOM_R = 1.12                      # inside corners of the pod
FORK_FILLET = 0.3                  # inside corners of the cut strip
KEY_R = 1.1                        # round key along the edges of a fork slot
TAIL_R = 1.0                       # front corner of the fork tail
FORK_G = 0.12                      # air round a fork in its slot
FORK_LAND = 0.5                    # blunt edge at the fork tip
BARB_L, BARB_NECK = 7.4, 0.8       # barb length and the step behind it
FORK_EXIT = (8.0, 60.0)            # the slot is open to the floor from here to there
SKIN_CUT = 1.6                     # driver slots cut this many walls below their floor where they break through the ramp
SLOT_STOP = 1.5                    # driver slots end this far behind the nose
HORN_ROOT_R = 3.0
SCOOP_Z, SCOOP_X = 5.3, 34.6       # floor and outer side of the scoop for the two outer screws
TOL = 0.01
BLADE_CORNER = 3.0                 # front corners of the blade: a square corner chips on the first hit
BLADE_LAND, BLADE_GAP = 1.2, 0.05
WIDE_ROOF_R = 1.05                 # room corner over the screw heads of the wide wedge, stays clear of the driver
BOSS_HALF = 2.2                    # solid block round a blade screw
PLATE_RIM, PLATE_PAD = 1.6, 2.9     # the screw plate of the wide wedge is open below and beside its screws, the tub closes it
PLATE_LOW, PLATE_HIGH = 5.5, 11.4
WIDE_ROOF_T, SEAT_T = (1.5, 1.9), (2.6, 1.0)    # roof at the plate and under the blade; the driver slots take a third of it away
BELLY_RISE = 1.0                   # the solid nose thins from below towards the tip, like its load
FLOOR_T = 0.92                     # floor of the wide wedge
ROOM_END = 18.6                    # the wide wedge is hollow up to here
STEP_R, STEP_BEVEL = 1.08, 0.75    # round corner of the blade step, bevel of the blade that clears it
NOSE_MIN = 2.0                     # blunt nose of the wide wedge under the blade
WIDE_BOT = 0.4                     # the wide wedge runs lower than the tub: a deeper box, and it backs the blade almost to its tip
UNDER_REAR, UNDER_FRONT = 2.5, 3.5 # solid ends of the pod's floor
GROOVE_Y, GROOVE_SKIN = (1.2, 16.0), 1.3
EYE_T = 0.2                        # printed vinyl
EYE_RIM, EYE_LID, PUPIL_R = 0.4, 0.35, 2.0      # dark rim, half the lid line, pupil
EYE_BRIDGE, EYE_CORNER_R = (2.6, 3.8), 0.15     # a narrow bridge under the lid line keeps it one piece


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
    return [(0, 0), (n, 0), (n, FORK_LAND), (n - BARB_L, b), (n - BARB_L - BARB_NECK, h - BARB_NECK), (P.WEDGE_L + 1, h), (P.FORK_TAIL_L, h), (P.FORK_TAIL_L, P.FORK_TAIL), (0, P.FORK_TAIL)]


def build_fork():
    sk = bd.make_face(bd.Polyline(*fork_outline(), close=True))
    tail = [v for v in sk.vertices() if abs(v.X - P.FORK_TAIL_L) < TOL and abs(v.Y - P.FORK_TAIL) < TOL]
    sk = bd.fillet(tail, TAIL_R)
    sk = bd.offset(bd.offset(sk, FORK_FILLET, kind=bd.Kind.INTERSECTION), -FORK_FILLET, kind=bd.Kind.ARC)
    return yz_sketch(sk, -P.FORK_T / 2, P.FORK_T / 2)


def _fork_slot(x, g=FORK_G):
    """Way in for a fork from behind: the barb's full height, stepped up for the tail, open to the floor in front."""
    h, y0, (ye, y1) = P.FORK_T / 2 + g, -1.0, FORK_EXIT
    ze = P.FORK_AT[1] - ye * math.sin(math.radians(P.FORK_PITCH))     # reaches the slot, so no thin web is left
    slot = box(-h, h, y0, y1, -g, P.FORK_BARB + g) + box(-h, h, y0, P.FORK_TAIL_L + g, -g, P.FORK_TAIL + g)
    front = [e for e in slot.edges().filter_by(bd.Axis.X) if abs(e.center().Y - P.FORK_TAIL_L - g) < TOL and abs(e.center().Z - P.FORK_TAIL - g) < TOL]
    slot = slot.fillet(TAIL_R + g, front)
    # a round key along every closed edge of the slot: no notch where the horn or pod is bent
    dz = math.sqrt(KEY_R ** 2 - h ** 2)
    slot += cyl(KEY_R, (0, y0, dz - g), (0, ye, dz - g)) + cyl(KEY_R, (0, y0, P.FORK_BARB + g - dz), (0, ye, P.FORK_BARB + g - dz))
    end = (0, P.FORK_TAIL_L + g - dz, P.FORK_TAIL + g - dz)
    slot += cyl(KEY_R, (0, y0, end[2]), end) + bd.Pos(*end) * bd.Sphere(KEY_R)
    return bd.Pos(x, *P.FORK_AT) * bd.Rot(-P.FORK_PITCH, 0, 0) * slot + box(x - h, x + h, ye, y1, 0, ze)


def _driver_slots(part, sign):
    """The screwdriver reaches the plate through slots with upright walls, so the ramp has no feather edges."""
    w = P.WEDGE_WALL
    for x, z in P.WEDGE_SCREWS:
        x *= sign
        z0, y1 = z - POCKET_R, min(P.ramp_y(z - POCKET_R), P.WEDGE_L - w - SLOT_STOP)
        part -= box(x - POCKET_R, x + POCKET_R, P.ramp_y(z + POCKET_R + w), y1, z0, P.Z_TOP)
        part -= box(x - POCKET_R, x + POCKET_R, P.ramp_y(z0 + SKIN_CUT * w), y1, z0 - SKIN_CUT * w, z0 + w)   # right through the skin in front
    return part


def build_horn(sign):
    """AWS74: screw plate with one horn at the outer edge that carries a long fork."""
    xi, xn = P.HORN_X
    plan = bd.make_face(bd.Polyline((X1, 0), (X1, P.WEDGE_L), (xn, P.WEDGE_L), (xi, P.WEDGE_GRIP), (X0, P.WEDGE_GRIP), (X0, 0), close=True))
    root = [v for v in plan.vertices() if abs(v.X - xi) < TOL]
    part = bd.extrude(bd.Plane.XY * bd.fillet(root, HORN_ROOT_R), P.Z_TOP) & yz(_profile(), X0, X1)
    for x in P.FORK_X:
        part -= _fork_slot(x)
    # the two outer screws sit in a scoop in the inner side of the horn
    scoop = box(X0, SCOOP_X, P.WEDGE_GRIP, P.WEDGE_L + 1, SCOOP_Z, P.Z_TOP)
    scoop = scoop.fillet(ROOM_R + P.FIT, [e for e in scoop.edges().filter_by(bd.Axis.Z) if abs(e.center().X - SCOOP_X) < TOL and abs(e.center().Y - P.WEDGE_GRIP) < TOL])
    part -= scoop.fillet(ROOM_R, [e for e in scoop.edges() if all(abs(v.Z - SCOOP_Z) < TOL for v in e.vertices()) and e.center().X > X0 + TOL and e.center().Y < P.WEDGE_L])
    return part if sign > 0 else flip(part)


def _blade_line(y, drop=0.0):
    """Top face of the ramp and blade, or a line `drop` (square to it) below."""
    slope = (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L
    return P.Z_KNEE - slope * y - drop * math.hypot(1, slope)


def _blade_y(z, drop=0.0):
    slope = (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L
    return (P.Z_KNEE - drop * math.hypot(1, slope) - z) / slope


def _notch(y0, y1, r):
    """Disc slot through wedge and blade, front corners round."""
    n = box(-X0, X0, y0, y1, 0, P.Z_TOP)
    return n.fillet(r, n.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1])


def _room(x0, x1, y0, y1, *drop):
    """Hollow under the ramp with every corner round: floor of one wall, roof `drop` below the ramp (rear, front)."""
    z = WIDE_BOT + FLOOR_T
    room = yz([(y0, z), (y0, _blade_line(y0, drop[0])), (y1, _blade_line(y1, drop[-1])), (y1, z)], x0, x1)
    room = room.fillet(ROOM_R, room.edges().filter_by(bd.Axis.Z))
    return room.fillet(WIDE_ROOF_R, [e for e in room.edges() if e.geom_type != bd.GeomType.LINE or abs(e.tangent_at(0.5).Z) < 1 - TOL])


def build_wide_wedge():
    """AWS76: one wedge over the full width, notched for the disc, with a step in the ramp for the blade."""
    t, yb = P.BLADE_T, P.BLADE_Y
    ye = _blade_y(WIDE_BOT + NOSE_MIN, t)
    side = bd.make_face(bd.Polyline((0, WIDE_BOT), (0, P.Z_KNEE), (yb, _blade_line(yb)), (yb, _blade_line(yb, t)), (ye, WIDE_BOT + NOSE_MIN), (ye, WIDE_BOT + BELLY_RISE), (ROOM_END, WIDE_BOT), close=True))
    step = [v for v in side.vertices() if abs(v.X - yb) < TOL and abs(v.Y - _blade_line(yb, t)) < TOL]
    side = bd.fillet(step, STEP_R)
    part = yz_sketch(side, -X1, X1) - _notch(-1, P.SLOT_END, ROOM_R)
    # one closed box on each side: floor, ramp and the seat of the blade keep their skin, so the nose bends as a full-width box
    g, w = P.WEDGE_GRIP, P.WEDGE_WALL
    seat = [t + s for s in SEAT_T]
    xa, xb = P.BLADE_SCREWS
    room = _room(X0 + w, X1 - w, g, yb - BOSS_HALF, *WIDE_ROOF_T) + _room(xa + BOSS_HALF, xb - BOSS_HALF, g + ROOM_R, ROOM_END, *seat)
    part -= room + flip(room)
    part -= _room(BOSS_HALF - xa, xa - BOSS_HALF, P.SLOT_END + w, ROOM_END, seat[1])
    window = rect(X0 + PLATE_RIM, X1 - PLATE_RIM, P.Z_BOT + w, PLATE_HIGH)
    window -= rect(P.WEDGE_SCREWS[0][0] - PLATE_PAD, P.WEDGE_SCREWS[1][0] + PLATE_PAD, PLATE_LOW, PLATE_HIGH)
    window = bd.Plane.XZ * rounded(window, ROOM_R)
    window = bd.extrude(window, g + ROOM_R, both=True)
    part -= window + flip(window)
    # the driver passes over the floor of the room: upright slots through ramp and seat, up to where the seat drops below it
    for x, z in P.WEDGE_SCREWS:
        low = z - POCKET_R
        slot = rounded(rect(x - POCKET_R, x + POCKET_R, P.ramp_y(z + POCKET_R + w), _blade_y(low, t) + P.FIT), ROOM_R)
        slot = bd.extrude(bd.Plane.XY.offset(low - seat[0]) * slot, P.Z_TOP)
        part -= slot + flip(slot)
    return part


def build_blade():
    """Polycarbonate strip along the ramp, ground flat where it meets the floor, notched for disc and screwdriver."""
    y0, t, z = P.BLADE_Y + BLADE_GAP, P.BLADE_T, P.BLADE_TIP_Z
    low = _blade_line(y0, t)
    blade = yz([(y0, _blade_line(y0)), (_blade_y(z + BLADE_LAND), z + BLADE_LAND), (_blade_y(z + BLADE_LAND), z), (_blade_y(z, t), z),
                (y0 + STEP_BEVEL, _blade_line(y0 + STEP_BEVEL, t)), (y0, low + STEP_BEVEL)], -X1, X1)
    outline = rect(-X1, X1, 0, _blade_y(z + BLADE_LAND))
    outline = bd.fillet(outline.vertices().group_by(bd.Axis.Y)[-1], BLADE_CORNER)
    blade &= bd.extrude(bd.Plane.XY * outline, P.Z_TOP)
    blade -= _notch(0, P.SLOT_END, ROOM_R)
    for s in (-1, 1):
        for x, zs in P.WEDGE_SCREWS:
            slot = box(s * x - POCKET_R, s * x + POCKET_R, 0, min(P.ramp_y(zs - POCKET_R), P.WEDGE_L - P.WEDGE_WALL - SLOT_STOP), 0, P.Z_TOP)
            blade -= slot.fillet(ROOM_R, slot.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1])
    return blade


def blade_screws():
    """(point on the ramp, unit axis into it) of the four countersunk blade screws."""
    slope = (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L
    n = math.hypot(1, slope)
    return [((s * x, P.BLADE_SCREW_Y, _blade_line(P.BLADE_SCREW_Y)), (0, -slope / n, -1 / n)) for s in (1, -1) for x in P.BLADE_SCREWS]


def build_wedge(sign):
    """Pod printed on its back: 3 mm screw plate, thin ramp, solid cheeks that hold the forks."""
    w = P.WEDGE_WALL
    x0, x1 = P.FORK_X[0] + FORK_BOX, P.FORK_X[1] - FORK_BOX
    # one plain room between the cheeks, every inside corner rounded
    room = yz(_profile(w), x0, x1) & box(x0, x1, P.WEDGE_GRIP, P.WEDGE_L, 0, P.Z_TOP)
    room = bd.fillet(room.edges().filter_by(bd.Axis.X), ROOM_R + P.FIT)
    room = bd.fillet(room.edges().filter_by(bd.Axis.X, reverse=True), ROOM_R)
    part = yz(_profile(), X0, X1) - room
    for x in P.FORK_X:
        part -= _fork_slot(x)
    part = _driver_slots(part, sign=1)
    # open underside between the forks: weight, and the inside prints without support
    part -= box(x0 + 1, x1 - 1, P.WEDGE_GRIP + UNDER_REAR, P.WEDGE_L - UNDER_FRONT, 0, P.Z_BOT + w + FORK_G)
    # groove from below beside the inner fork, up to a thin roof
    roof = [(y, P.Z_KNEE - (P.Z_KNEE - P.NOSE_Z) / P.WEDGE_L * y - GROOVE_SKIN) for y in GROOVE_Y]
    part -= yz([(GROOVE_Y[0], 0), *roof, (GROOVE_Y[1], 0)], X0 + P.SKIN, P.FORK_X[0] - FORK_BOX - FORK_G)
    return part if sign > 0 else flip(part)


def _facet_plane(sign):
    """Sketch plane on the eye facet: x = robot right, y = up the slope."""
    run, rise = -P.Y_CREST, P.Z_TOP - P.Z_KNEE
    n = bd.Vector(0, rise, run).normalized()
    return bd.Plane(origin=(sign * P.EYE_X, P.Y_CREST / 2, (P.Z_TOP + P.Z_KNEE) / 2), x_dir=(-1, 0, 0), z_dir=n)


def eye_sketch():
    """White of a half-shut eye: upper half disc and a thick C below the lid line."""
    r = P.EYE_R
    ring = circ(0, 0, r - EYE_RIM)
    upper = ring & rect(-r, r, EYE_LID, r)
    lower = (ring - circ(0, -EYE_LID, PUPIL_R)) & rect(-r, r, -r, -EYE_LID)
    eye = upper + lower + rect(*EYE_BRIDGE, -1, 1)
    return bd.fillet(eye.vertices(), EYE_CORNER_R)


def eye_sticker(sign):
    """Vinyl eye on the facet."""
    return bd.extrude(_facet_plane(sign) * eye_sketch(), EYE_T)
