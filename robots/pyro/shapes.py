"""Small solid helpers for Pyro: boxes, bars, side profiles and inside-corner rounding."""
from __future__ import annotations

import math
import sys

from build123d import Box, Cylinder, GeomType, Plane, Polygon, Pos, Rot, extrude

FAR = 90.0                                             # past every face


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


def cove(body, e, r, sink=0.02, bury=0.2):
    """Filler for one straight inside corner between two flat faces: a strip with a hollow of radius r, or None."""
    p, t = e @ 0.5, (e % 0.5).normalized()
    faces = [f for f in body.faces() if any(q.is_same(e) for q in f.edges())]
    if e.geom_type != GeomType.LINE or len(faces) != 2 or any(f.geom_type != GeomType.PLANE for f in faces):
        return None
    us = []
    for f in faces:
        u = f.normal_at(p).cross(t).normalized()
        us.append(u if f.is_inside(p + u * 0.01, 0.001) else u * -1)
    (u1, u2), (n1, n2) = us, [f.normal_at(p) for f in faces]
    half = math.radians(u1.get_angle(u2)) / 2
    out = (u1 + u2).normalized()
    reach = (r - sink) / math.tan(half) - math.sqrt(r * r - (r - sink) ** 2)
    frame = Plane(origin=p - t * (e.length / 2), x_dir=out, z_dir=t)
    flat = [frame.to_local_coords(q) for q in (p - out * bury, p + u1 * reach - n1 * bury, p + u1 * reach, p + u2 * reach, p + u2 * reach - n2 * bury)]
    strip = extrude(Polygon(*((v.X, v.Y) for v in flat), align=None), e.length, dir=(0, 0, 1))
    strip -= Pos((r - sink) / math.sin(half), 0, e.length / 2) * Cylinder(r, e.length + 1)
    return frame * strip


def soften(body, r=1.1, keep=lambda e: True):
    """Round the inside corners in one kernel call; halve the set where the kernel refuses, fill what stays square."""
    def rounded(group):
        try:
            new = body.fillet(r, group)
        except Exception:  # noqa: BLE001
            return None
        return new if new.is_valid and len(new.solids()) == 1 and 0.9 < new.volume / body.volume < 1.2 else None
    best, taken, queue = body, [], [[e for e in notches(body) if keep(e)]]
    while queue:
        group = queue.pop(0)
        new = rounded(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            queue[:0] = [group[:len(group) // 2], group[len(group) // 2:]]
    left = [e for e in notches(best) if keep(e) and e.length > 0.3]
    for e, strip in [(e, cove(best, e, r)) for e in left]:
        new = best + strip if strip is not None else None
        if new is not None and new.is_valid and len(new.solids()) == 1:
            best = new.solids()[0]
        else:
            print(f"soften: corner left square at {tuple(round(v, 1) for v in e @ 0.5)}, {e.length:.1f} long", file=sys.stderr)
    return best


def one(s):
    sol = s.solids()
    if len(sol) != 1:
        raise ValueError(f"{len(sol)} solids: {[round(v.volume, 1) for v in sol]}")
    return sol[0]
