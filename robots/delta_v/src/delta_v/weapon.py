"""Hooked single-tooth disc, hub, shaft, motor tower and bearing post."""

from __future__ import annotations

import math
from functools import lru_cache

import build123d as bd

from . import params as P
from .cad import box, circ, cyl, rect, yz_sketch

# Disc outline in the tooth frame (tooth along +u, hook side at +v). Points are (r, deg) about the axle, the mean of
# aws72 and aws74 traced through a solved camera: a snail, full round rim up to a deep narrow gullet under a sharp hook.
HOOK_DEG = 7.6                         # hook corner, on the tip circle
HEEL = (31.3, -8.5)                    # back corner of the tip land, a little lower than the hook
GULLET = (26.6, 5.6)                   # bottom of the gullet
GULLET_ROOT = 21.0                     # where the gullet runs out into the rim, degrees
GULLET_BLEND = 6.0                     # radius that rolls the rim over into the gullet
WINDOW = ((27.4, -1.0), (20.9, 3.7), (21.1, -18.7), (23.3, -18.0), (26.9, -9.7))
WINDOW_CORNER = 1.0


RIM_ROOT_R = 1.12
LAP = 0.1                             # overlap of joined solids
BELL_ROOM = 0.15
SHAFT_END, PILOT_END = 2.5, 0.4       # shaft past the bearing, pilot past the tower
THROUGH = 30.0                        # cutters that go right through
TOL = 0.01
FOOT_HALF = 3.0                       # half width of a foot along y
WINDOW_R = 2.0
WINDOW_SILL, WINDOW_TOP = 3.5, 11.8   # tower window: above the pad, below the axle
POST_LEG, POST_SILL = 3.0, 4.0        # post window: legs beside it, sill below it
POST_HEAD_HALF = 5.5                  # half width of the post arm at the axle
POST_BEVEL = 1.35
RACE_LIP = 1.2                        # shoulder behind the bearing's outer race


def _pol(r, deg):
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a))


def _rim_at(c, deg):
    """Point of the rim circle (centre `c`) on the ray from the axle at `deg`."""
    ux, uy = _pol(1.0, deg)
    along = c[0] * ux + c[1] * uy
    r = along + math.sqrt(along ** 2 - c[0] ** 2 - c[1] ** 2 + P.DISC_R ** 2)
    return (r * ux, r * uy)


def _outline(c):
    """Disc face in the tooth frame; the rim circle is centred at `c`, off the axle, to balance the tooth."""
    heel, hook = _pol(*HEEL), _pol(P.TIP_R, HOOK_DEG)
    # front edge: tangent from the heel to the rim circle
    dx, dy = heel[0] - c[0], heel[1] - c[1]
    t = math.atan2(dy, dx) - math.acos(P.DISC_R / math.hypot(dx, dy))
    tan = (c[0] + P.DISC_R * math.cos(t), c[1] + P.DISC_R * math.sin(t))
    root = _rim_at(c, GULLET_ROOT)
    far = (c[0] - P.DISC_R, c[1])
    face = bd.make_face([bd.ThreePointArc(root, far, tan), bd.Line(tan, heel), bd.Line(heel, hook), bd.ThreePointArc(hook, _pol(*GULLET), root)])
    sk = bd.fillet(face.vertices().sort_by_distance((*root, 0))[0], GULLET_BLEND)
    sk -= circ(0, 0, P.SLEEVE_R + 0.1)
    win = bd.make_face(bd.Polyline(*[_pol(r, g) for r, g in WINDOW], close=True))
    return sk - bd.fillet(win.vertices(), WINDOW_CORNER)


@lru_cache(maxsize=1)
def rim_centre():
    """Rim centre that puts the disc's centroid, bolt holes included, on the axle."""
    c = [0.0, 0.0]
    for _ in range(12):
        m = _outline(tuple(c)).center(bd.CenterOf.MASS)
        c = [c[0] - 0.8 * m.X, c[1] - 0.8 * m.Y]
    return tuple(c)


def _place(sk, x0, x1):
    """Tooth-frame sketch -> spinning part at its rest angle, in axle coordinates (x, y, z about the axle)."""
    return yz_sketch(bd.Rot(0, 0, P.TOOTH_DEG) * sk, x0, x1)


def lug_points():
    """(y, z) offsets of the four clamp bolts, 45 degrees off the tooth."""
    return [_pol(P.LUG_PCD_R, P.TOOTH_DEG + 45 + 90 * k) for k in range(4)]


def build_disc():
    """Laser-cut plate; the bore is countersunk on the hub side to clear the round root of the hub's sleeve."""
    disc = _place(_outline(rim_centre()), P.DISC_X0, P.DISC_X1)
    r = P.SLEEVE_R + 0.1
    return disc - bd.Pos(P.DISC_X1, 0, 0) * bd.Rot(0, 90, 0) * bd.Cone(r - 0.1, r + 0.9, 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))


def build_hub():
    """Four-lug clamp flange with a sleeve that centres the disc on the motor bell."""
    sk = circ(0, 0, P.HUB_CAP_R)
    for y, z in lug_points():
        a = math.degrees(math.atan2(z, y))
        sk += circ(y, z, P.LUG_R) + bd.Rot(0, 0, a) * rect(0, P.LUG_PCD_R, -P.LUG_R, P.LUG_R)
    hub = yz_sketch(sk, P.DISC_X1, P.HUB_X1)
    hub += yz_sketch(circ(0, 0, P.SLEEVE_R) - circ(0, 0, P.BELL_R + BELL_ROOM), P.DISC_X0 + LAP, P.DISC_X1 + TOL)
    return hub - cyl(P.HUB_BORE / 2, (-THROUGH, 0, 0), (THROUGH, 0, 0))


def build_shaft():
    """Turned stub: thin pilot through the motor bore, stepped seat in the hub, body through hub and bearing."""
    end = P.BEARING_X0 + P.BEARING_W + SHAFT_END
    body = cyl(P.HUB_BORE / 2, (P.DISC_X1 + LAP / 2, 0, 0), (P.HUB_X1 + 2 * LAP, 0, 0)) + cyl(P.SHAFT_D / 2, (P.HUB_X1 + LAP, 0, 0), (end, 0, 0))
    return body + cyl(P.PILOT_D / 2, (P.TOWER_X0 - PILOT_END, 0, 0), (P.DISC_X1 + LAP, 0, 0))


def build_bearing():
    x0, x1 = P.BEARING_X0, P.BEARING_X0 + P.BEARING_W
    return cyl(P.BEARING_D / 2, (x0, 0, 0), (x1, 0, 0)) - cyl(P.SHAFT_D / 2, (x0 - 1, 0, 0), (x1 + 1, 0, 0))


def _d_shape(r, z_low):
    """The D of the tower: half round top on straight sides, down to z_low."""
    return circ(P.AXLE_Y, P.AXLE_Z, r) + rect(P.AXLE_Y - r, P.AXLE_Y + r, z_low, P.AXLE_Z)


def build_tower():
    """Motor plate, drum rim round the bell and two screw feet on the tub floor."""
    z0 = P.Z_PAD
    y0, y1 = P.AXLE_Y - P.TOWER_R, P.AXLE_Y + P.TOWER_R
    outer = _d_shape(P.TOWER_R, z0)
    drum = yz_sketch(_d_shape(P.TOWER_R - P.TOWER_WALL, z0 - 2 * FOOT_HALF), P.TOWER_X1, P.TOWER_RIM_X + 1)   # room for the bell, round where it meets the plate
    drum = drum.fillet(RIM_ROOT_R, [e for e in drum.edges() if all(abs(v.X - P.TOWER_X1) < TOL for v in e.vertices())])
    waist = rect(P.AXLE_Y + P.TOWER_FOOT_DY[0] - FOOT_HALF, P.AXLE_Y + P.TOWER_FOOT_DY[1] + FOOT_HALF, z0, P.TOWER_WAIST_Z + 1)
    part = yz_sketch((outer & rect(-90, 0, P.TOWER_WAIST_Z, 90)) + waist, P.TOWER_X0, P.TOWER_X1)
    rim = yz_sketch(outer, P.TOWER_X1 - TOL, P.TOWER_RIM_X) - drum
    rim -= box(P.TOWER_X1 - 1, 0, y0 - 1, y1 + 1, 0, P.TOWER_RIM_Z)
    rim -= box(-(P.SLOT_HALF + P.WALL + 2 * LAP), 0, y0 - 1, y1 + 1, 0, P.Z_TOP + 2 * P.FIT)
    part += rim
    # window in the lower plate: weight, and the way through for the phase leads
    part -= yz_sketch(bd.fillet(rect(P.AXLE_Y + P.TOWER_FOOT_DY[0] + FOOT_HALF, P.AXLE_Y + P.TOWER_FOOT_DY[1] - FOOT_HALF, z0 + WINDOW_SILL, P.AXLE_Z - WINDOW_TOP).vertices(), WINDOW_R), P.TOWER_X0 - 1, P.TOWER_X1 + 1)
    for dy in P.TOWER_FOOT_DY:
        part += box(P.TOWER_X0, P.TOWER_X0 + P.FOOT, P.AXLE_Y + dy - FOOT_HALF, P.AXLE_Y + dy + FOOT_HALF, z0, P.Z_FLOOR + P.FOOT_H)
    c = (P.AXLE_Y, P.AXLE_Z)
    return part - cyl(P.STEADY_R, (-THROUGH, *c), (0, *c))


def build_post():
    """Outboard bearing carrier: housing on a tapered arm down to the tub floor."""
    z0, hx = P.Z_PAD, P.BEARING_X0 + P.BEARING_W + 1.0
    y0, y1 = P.AXLE_Y - P.POST_HALF_Y, P.AXLE_Y + P.POST_HALF_Y
    yf0, yf1 = P.AXLE_Y + P.POST_FOOT_DY[0] - FOOT_HALF, P.AXLE_Y + P.POST_FOOT_DY[1] + FOOT_HALF
    arm = rect(y0, y1, z0, P.Z_TOP + 1) + bd.make_face(bd.Polyline(
        (y0, P.Z_TOP + 1), (y1, P.Z_TOP + 1), (P.AXLE_Y + POST_HEAD_HALF, P.AXLE_Z), (P.AXLE_Y - POST_HEAD_HALF, P.AXLE_Z), close=True))
    arm += rect(yf0, yf1, z0, P.Z_FLOOR + P.FOOT_H)
    post = yz_sketch(arm, P.POST_X0, P.POST_X0 + P.POST_T)
    post -= yz_sketch(bd.fillet(rect(y0 + POST_LEG, y1 - POST_LEG, z0 + POST_SILL, P.Z_TOP - POST_LEG).vertices(), WINDOW_R), 0, THROUGH)
    for dy in P.POST_FOOT_DY:
        post += box(P.POST_X0, P.POST_X0 + P.FOOT, P.AXLE_Y + dy - FOOT_HALF, P.AXLE_Y + dy + FOOT_HALF, z0, P.Z_FLOOR + P.FOOT_H)
    # bevel under the inner edge: clears the cove at the foot of the slot wall
    e = POST_BEVEL
    post -= bd.extrude(bd.Plane.XZ.offset(-y1 - 1) * bd.make_face(bd.Polyline((P.POST_X0 - 1, z0 - 1), (P.POST_X0 + e + 1, z0 - 1), (P.POST_X0 - 1, z0 + e + 1), close=True)), y1 - yf0 + 2)
    c = (P.AXLE_Y, P.AXLE_Z)
    post += cyl(P.HOUSING_R, (P.POST_X0, *c), (hx, *c))
    post -= cyl(P.BEARING_D / 2, (P.BEARING_X0, *c), (hx + 1, *c))
    return post - cyl(P.BEARING_D / 2 - RACE_LIP, (0, *c), (hx, *c))
