"""Rounds the inside corners next to the screws: a sharp one there is where a print cracks."""
import math
from collections import Counter

import build123d as bd

EPS = 0.03           # probe step off an edge, and how far a bead sinks into the walls
SHORTEST = 0.5       # mm, edges below this are left alone
SLOP = 5e-3          # mm3
OPEN = (40, 165)     # degrees of air for a corner worth rounding
MESH_MM, MESH_RAD = 0.02, 0.2
PASSES = 2           # rounding one edge splits others: look again


def soften(part, segments, r, reach, keep=None, ways=None):
    """Round every concave edge closer than `reach` to one of the screw axes. One that will not take the radius, or
    would grow into the neighbour `keep`, is left as it is."""
    solid = part.solids()[0] if len(part.solids()) == 1 else part
    base = 0.0 if keep is None else _overlap(solid, keep)
    seen = set()
    ways = ways or (_fillet, _bead)
    for _ in range(PASSES):
        near = [e for e in solid.edges() if e.length > SHORTEST and _key(e) not in seen and _near(e, segments, reach)]
        for key in [_key(e) for e in sorted(near, key=lambda e: -e.length)]:
            seen.add(key)
            edge = next((e for e in solid.edges() if _key(e) == key), None)
            corner = edge and _corner(solid, edge)
            if not corner:
                continue
            for way in ways:
                new = way(solid, edge, r, corner)
                if new is not None and _sound(new) and (keep is None or _overlap(new, keep) <= base + SLOP):
                    solid = new.solids()[0]
                    break
    return bd.Part() + solid


def _corner(solid, edge):
    """The two directions that run off a concave edge along its faces, or None."""
    faces = [f for f in solid.faces() if any(_key(e) == _key(edge) for e in f.edges())]
    if len(faces) != 2:
        return None
    mid, axis = edge @ 0.5, edge % 0.5
    n1, n2 = (f.normal_at(mid) for f in faces)
    along = []
    for n, other in ((n1, n2), (n2, n1)):
        t = axis.cross(n).normalized()
        along.append(t if t.dot(other) > 0 else -t)
    if not OPEN[0] < along[0].get_angle(along[1]) < OPEN[1]:
        return None
    return along if solid.is_inside(mid + (along[0] - n1) * EPS) else None


def _fillet(solid, edge, r, _):
    try:
        return solid.fillet(r, [edge])
    except (ValueError, RuntimeError):
        return None


def _bead(solid, edge, r, along):
    """The same round corner added as its own strip, for straight edges whose ends defeat the fillet."""
    if edge.geom_type != bd.GeomType.LINE:
        return None
    half = math.radians(along[0].get_angle(along[1])) / 2
    out = (along[0] + along[1]).normalized()
    root = edge @ 0
    centre = root + out * (r / math.sin(half))
    a, b = (root + t * (r / math.tan(half)) for t in along)
    a2, b2 = (q - (centre - q).normalized() * EPS for q in (a, b))
    sides = bd.Polyline(b, b2, root - out * EPS, a2, a).edges()
    try:
        face = bd.make_face([bd.ThreePointArc(a, centre - out * r, b), *sides]).faces()[0]
        return solid + bd.Solid.extrude(face, edge @ 1 - root)
    except (ValueError, RuntimeError):
        return None


def _near(edge, segments, reach):
    return any(edge.distance_to(s) < reach for s in segments)


def _key(edge):
    m = edge @ 0.5
    return tuple(round(c, 2) for c in (m.X, m.Y, m.Z))


def _sound(s):
    if not (s.is_valid and len(s.solids()) == 1 and len(s.shells()) == 1):
        return False
    points, tris = s.tessellate(MESH_MM, MESH_RAD)
    ids = {}
    index = [ids.setdefault(tuple(round(c, 5) for c in p), len(ids)) for p in points]
    seen = Counter()
    for a, b, c in tris:
        a, b, c = index[a], index[b], index[c]
        if len({a, b, c}) == 3:
            seen.update(((a, b), (b, c), (c, a)))
    return all(seen[(b, a)] == n for (a, b), n in seen.items())       # closed: every edge is run both ways


def _overlap(a, b):
    both = a & b
    return sum(q.volume for q in both.solids()) if both else 0.0
