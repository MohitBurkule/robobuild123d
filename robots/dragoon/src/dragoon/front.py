"""Black front pods (tines, ledge or hollow wedge), their steel tips or blades, and the clear side plates."""

import math

import build123d as bd

from . import params as P
from .geo import blend, box, flip, inner_edges, one, rod, slab

INNER_X = {1.0: P.SLOT_R, -1.0: P.SLOT_L}


def _tip_frame():
    """Plane of the steel tip's top face at its rear edge: x across, y down the slope, z out of the face."""
    a = math.radians(P.TIP_DEG)
    down = bd.Vector(0, math.cos(a), -math.sin(a))
    up = bd.Vector(0, math.sin(a), math.cos(a))
    edge = bd.Vector(0, P.TIP_Y, P.TIP_Z + P.TIP_LAND * math.cos(a))
    return bd.Plane(origin=edge - down * P.TIP_L, x_dir=(1, 0, 0), z_dir=up), down, up


def tip_screw(x):
    """Head-side point on the tip's top face and the drive direction."""
    pl, down, up = _tip_frame()
    at = pl.origin + down * (P.TIP_L / 3)
    return (x, at.Y, at.Z), tuple(-up)


def build_tip(x):
    pl, _, _ = _tip_frame()
    plate = bd.Pos(x, 0, 0) * (pl * bd.Pos(0, P.TIP_L / 2, -P.TIP_T / 2) * bd.Box(P.TINE_W, P.TIP_L, P.TIP_T))
    # ease the rear lower edge, so that the tip clears the rounded corner of its seat
    heel = min(plate.solid().edges().filter_by(bd.Axis.X), key=lambda e: e.position_at(0.5).Y + e.position_at(0.5).Z * P.EPS)
    plate = plate.solid().chamfer(P.TIP_EASE, None, [heel])
    return one(plate.cut(box(-P.PLATE_HW - P.RUN, P.PLATE_HW + P.RUN, 0, P.TIP_Y + P.TIP_L, -P.TIP_L, P.TIP_Z)))


def _tine(x):
    pl, down, up = _tip_frame()
    seat = pl.origin - up * P.TIP_T
    low = P.TIP_Z + P.TIP_LAND
    toe = seat + down * ((seat.Z - low - P.TINE_TOE) / -down.Z)     # ends where the plastic under the tip gets too thin to print
    lip = pl.origin + bd.Vector(0, 0, P.TIP_LAND)
    yz = ((P.PLATE_Y1 - P.PLATE_T / 2, P.PLATE_Z0), (P.PLATE_Y1, P.PLATE_Z0), (toe.Y, low), (toe.Y, toe.Z),
          (seat.Y, seat.Z), (lip.Y, lip.Z), (lip.Y - P.TINE_LIP, lip.Z + P.TIP_LAND), (P.PLATE_Y1, P.TINE_ROOT_Z),
          (P.PLATE_Y1 - P.PLATE_T / 2, P.TINE_ROOT_Z))
    return slab(yz, x - P.TINE_W / 2, x + P.TINE_W / 2)


def build_pod(side):
    plate = box(INNER_X[side], side * P.PLATE_HW, P.FRONT_Y, P.PLATE_Y1, P.PLATE_Z0, P.PLATE_Z1)
    if P.FRONT == "tines":
        return one(plate.fuse(*(_tine(side * x) for x in P.TINE_X)))
    skirt = box(_nose_inner(side), side * P.NOSE_HW, P.PLATE_Y1 - P.SKIRT_T, P.PLATE_Y1, P.LEDGE_Z, P.PLATE_Z0 + P.SKIRT_T)
    return one(plate.fuse(skirt, _nose_floor(side), *_nose_webs(side)))


def cut_slot(pod, side):
    """The fork's slot, open on top. Below the fork the two ribs stay joined."""
    if P.FRONT == "tines":
        return pod
    x, half = side * P.FORK_X, P.FORK_T / 2 + P.FIT / 2
    line = [*P.TANG, (P.FORK[-1][0], P.TANG[-1][1])] if P.FRONT == "wedge" else _fork_low()   # no thin lip under the prong
    low = [(y, z - P.FIT / 2) for y, z in line]
    low[0] = (P.FRONT_Y - P.RUN, low[0][1])
    yz = low + [(low[-1][0], P.DECK_Z), (low[0][0], P.DECK_Z)]
    if P.FRONT == "wedge":
        # The small outer pocket gets a thicker floor: it carries the outer front corner back to the fork screws.
        # Added after the rounding, which crashes OpenCascade on it.
        pod = pod.fuse(box(x + side * (half + P.RIB_T / 2), side * (P.NOSE_HW - P.WEDGE_WEB / 2), P.PLATE_Y1 - P.SKIRT_T / 2, _nose_end() - P.RUN,
                           P.LEDGE_Z, P.LEDGE_Z + P.LEDGE_T + P.WEDGE_PAD))
    slot = slab(yz, x - half, x + half)
    out = one(pod.cut(slot))
    left = out.intersect(slot)
    if left and sum(q.volume for q in left.solids()) > P.EPS:
        raise ValueError(f"the slot of the {P.FRONT} pod was not cut")
    return out


def _fork_line(lift):
    """Points of the band's lower edge, raised by `lift`."""
    return [(y, z + lift) for y, z in P.FORK]


def _fork_low():
    """Lower outline of the fork: a deep tang for the screws, then the band."""
    return [*P.TANG, *(q for q in P.FORK if q[0] > P.TANG[-1][0])]


def _nose_inner(side):
    """Inner end of the pod's floor and webs: the plate's end, or a little outside it."""
    return side * max(abs(INNER_X[side]), P.NOSE_IN)


def _nose_end():
    return P.PLATE_Y1 + P.NOSE_L


def _nose_floor(side):
    """Flat slab just off the floor, its front corners cut on the ledge pods."""
    x0, x1, c = _nose_inner(side), side * P.NOSE_HW, P.NOSE_CUT
    y0, y1 = P.PLATE_Y1 - P.PLATE_T, _nose_end()
    pts = ((x0, y0), (x1, y0), (x1, y1 - c), (x1 - side * c, y1), (x0 + side * c, y1), (x0, y1 - c)) if c else \
        ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    return bd.extrude(bd.Pos(0, 0, P.LEDGE_Z) * bd.Polygon(*pts, align=None), P.LEDGE_T, dir=(0, 0, 1)).solid()


def _nose_webs(side):
    """The two ribs that hold the blade, and on a wedge the sloped webs at both ends of the pod."""
    x, half, y1 = side * P.FORK_X, P.FORK_T / 2 + P.FIT / 2 + P.RIB_T, _nose_end()
    low = P.LEDGE_Z + P.LEDGE_T / 2
    behind = P.FRONT_Y + P.PLATE_T / 2
    if P.FRONT == "wedge":
        yz = ((behind, low), (y1, low), (y1, P.WEDGE_TOE), (P.PLATE_Y1, P.PLATE_Z1), (behind, P.PLATE_Z1))
        inner, outer = _nose_inner(side), side * P.NOSE_HW
        spans = ((x - half, x + half), (inner, inner + side * P.WEDGE_WEB_IN[side]), (outer - side * P.WEDGE_WEB, outer))
        return [slab(yz, *s) for s in spans]
    top = [(y, z) for y, z in _fork_line(P.FORK_H * P.RIB_GRIP) if behind < y < y1]
    first, last = top[0], P.LEDGE_Z + P.LEDGE_T
    return [slab(((behind, low), (y1, low), (y1, last), *top[::-1], (behind, first[1])), x - half, x + half)]


def fork_grip():
    return P.FORK_T + P.FIT + 2 * P.RIB_T


def fork_screws(side):
    """Head-side points and drive direction of the two cross screws, from the outside of the robot inwards."""
    x = side * (P.FORK_X + P.FORK_T / 2 + P.FIT / 2 + P.RIB_T)
    out = [(x, y, z) for y, z in P.FORK_SCREWS]
    return out, (-side, 0, 0)


def fork_window(side):
    """Cutter for the round-ended window in the outer web of a wedge pod, through which the cross screws go in."""
    heads, _ = fork_screws(side)
    r, reach = P.WINDOW_R, side * P.PLATE_HW
    (x, y0, z0), (_, y1, z1) = heads
    x += side * P.RUN
    ends = [rod((x, y, z), (side, 0, 0), r, abs(reach - x)) for y, z in ((y0, z0), (y1, z1))]
    k = r / math.hypot(y1 - y0, z1 - z0)
    dy, dz = (z1 - z0) * k, (y0 - y1) * k      # half the window's width, square to the line between the screws
    return ends[0].fuse(ends[1], slab(((y0 + dy, z0 + dz), (y0 - dy, z0 - dz), (y1 - dy, z1 - dz), (y1 + dy, z1 + dz)), *sorted((x, reach))))


def build_fork(side):
    """Waterjet-cut titanium fork standing on edge, ground to a chisel point."""
    high = _fork_line(P.FORK_H)
    y, z = P.FORK[-1]
    high[-1] = (y - P.FORK_H, z + P.FORK_H) if P.FRONT == "ledge" else high[-1]
    yz = _fork_low() + [(y, z + P.FORK_LAND)] + high[::-1]
    x = side * P.FORK_X
    fork = slab(yz, x - P.FORK_T / 2, x + P.FORK_T / 2)
    return blend(fork, [e.position_at(0.5) for e in inner_edges(fork, 10.0)], P.FORK_ROUND)


def build_guard(side):
    g = slab(P.GUARD_YZ, P.GUARD_X0, P.GUARD_X0 + P.GUARD_T, P.RUN)
    return one(g if side > 0 else flip(g))
