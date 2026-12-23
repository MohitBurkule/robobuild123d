"""Fills the inside corners next to the screws: a sharp one there is where a print cracks."""
from collections import Counter, defaultdict

import build123d as bd

EPS = 0.03           # probe step off an edge
SHORTEST = 0.5       # mm, edges below this are left alone
SLOP = 5e-3          # mm3
OPEN = (40, 165)     # degrees of air for a corner worth filling
ENDS = (0.05, 0.5, 0.95)      # where along an edge its walls are probed
MESH_MM, MESH_RAD = 0.02, 0.2


def soften(part, segments, leg, reach, holes, keep=None):
    """Put a 45 degree gusset, `leg` wide on each wall, in every concave edge closer than `reach` to a screw axis.
    `holes` stay open. A gusset that would grow into the neighbour `keep` or break the solid is left out."""
    solid = part.solids()[0] if len(part.solids()) == 1 else part
    faces = _touching(solid)
    strips = []
    for e in solid.edges():
        if e.length > SHORTEST and e.geom_type == bd.GeomType.LINE and _near(e, segments, reach):
            along = _corner(solid, e, faces[_key(e)])
            strip = along and _backed(solid, e, leg, along) and _strip(e, leg, along)
            if strip and (keep is None or _overlap(strip, keep) <= SLOP):
                for h in holes:
                    strip = strip - h if _overlap(strip, h) > 0 else strip
                strips += strip.solids()
    return bd.Part() + _join(solid, strips)


def _touching(solid):
    """Faces by the edge they share."""
    out = defaultdict(list)
    for f in solid.faces():
        for key in {_key(e) for e in f.edges()}:
            out[key].append(f)
    return out


def _corner(solid, edge, faces):
    """The two directions that run off a concave edge between its two `faces`, or None."""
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


def _join(solid, strips):
    """All strips in one go; if that breaks the solid, halve the pile until the bad ones are alone and dropped."""
    if not strips:
        return solid
    new = solid + strips
    if _sound(new):
        return new.solids()[0]
    if len(strips) == 1:
        return solid
    half = len(strips) // 2
    return _join(_join(solid, strips[:half]), strips[half:])


def _backed(solid, edge, leg, along):
    """Both walls are as wide as the gusset, all along it: otherwise it would stick out as a knife edge."""
    out = (along[0] + along[1]).normalized() * EPS
    return all(solid.is_inside(edge @ u + t * leg - out) and not solid.is_inside(edge @ u + t * leg + out)
               for t in along for u in ENDS)


def _strip(edge, leg, along):
    """Three-sided bar that fills the corner; its flat face leans evenly on both walls."""
    root = edge @ 0
    face = bd.make_face(bd.Polyline(root, root + along[0] * leg, root + along[1] * leg, close=True))
    return bd.Solid.extrude(face.faces()[0], edge @ 1 - root)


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
    index = [ids.setdefault(tuple(round(c, 8) for c in p), len(ids)) for p in points]
    seen = Counter()
    for a, b, c in tris:
        a, b, c = index[a], index[b], index[c]
        if len({a, b, c}) == 3:
            seen.update(((a, b), (b, c), (c, a)))
    return all(n == 1 and seen[(b, a)] == 1 for (a, b), n in seen.items())       # closed: every edge runs once each way


def _overlap(a, b):
    both = a & b
    return sum(q.volume for q in both.solids()) if both else 0.0
