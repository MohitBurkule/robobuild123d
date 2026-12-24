"""Small solid helpers for Pyro: boxes, bars, side profiles and inside-corner rounding."""
from __future__ import annotations

import math
import sys

from build123d import Box, Cylinder, Plane, Polygon, Pos, Rot, extrude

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


def soften(body, r=1.1, keep=lambda e: True):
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
