"""Small solid helpers shared by the part modules."""

from functools import partial

import build123d as b

from robot.shapes import cut, for_side as flip, one as _one, slab_x, slab_z, solid_box as box, solid_rod as rod  # noqa: F401

from . import params as P

one = partial(_one, clean="first")


def yz(points, x0, x1, r=0.0):
    """Polygon in the YZ plane extruded from x0 to x1, its corners rounded by r."""
    s = slab_x(points, x0, x1)
    return s.fillet(r, s.edges().filter_by(b.Axis.X)) if r else s


def xy(points, z0, z1, r=0.0):
    """Polygon in plan extruded from z0 to z1."""
    s = slab_z(points, z0, z1)
    return s.fillet(r, s.edges().filter_by(b.Axis.Z)) if r else s


def fuse(first, *rest):
    return one(first.fuse(*rest)) if rest else first


TURN = 40.0         # degrees of turn from which an inside corner needs a radius
EPS = 0.01


def inside_corners(solid, turn=TURN):
    """Straight or curved concave edges turning by more than `turn`."""
    faces = {}
    for f in solid.faces():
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
        # beside an inside corner there is material on the outer side of one face and the inner side of the other
        if solid.is_inside(p + (n1 - n2).normalized() * EPS, EPS / 10):
            out.append(e)
    return out


def soften(solid, r=P.CORNER_R, turn=TURN):
    """Round every inside corner in one kernel call; edge sets the kernel refuses are bisected."""
    def tried(group):
        try:
            new = solid.fillet(r, group)
        except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
            return None
        found = new.solids()
        good = len(found) == 1 and found[0].is_valid and 0 < found[0].volume - solid.volume < solid.volume / 5
        return found[0] if good else None

    best, taken, queue = solid, [], [inside_corners(solid, turn)]
    while queue:
        group = queue.pop(0)
        new = tried(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
    return best
