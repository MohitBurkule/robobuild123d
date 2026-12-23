"""Fills the inside corners next to the screws: a sharp one there is where a print cracks."""
import math
from collections import Counter, defaultdict

import build123d as bd

EPS = 0.03           # probe step off an edge
SHORTEST = 0.5       # mm, edges below this are left alone
SLOP = 1e-4          # mm3
OPEN = (30, 130)     # degrees of air for a corner worth filling
FLAT, CURVE_SINK, CURVE_MAX = 1e-4, 0.05, 0.6     # wall offset that counts as curved, landing depth in it, largest curve
FLATS = (-1 / 3, 1 / 3)       # inner corners of the three flats, as parts of the arc
STEPS = 8            # stretches an edge is probed in
MESH_MM, MESH_RAD = 0.02, 0.2


def soften(part, segments, r, reach, holes, keep=None):
    """Fill every concave edge closer than `reach` to a screw axis with a gusset that stands in for a fillet of radius
    `r`. `holes` stay open. A gusset that would grow into the neighbour `keep` or break the solid is left out."""
    solid = part.solids()[0] if len(part.solids()) == 1 else part
    faces = _touching(solid)
    strips = []
    for e in solid.edges():
        if e.length > SHORTEST and e.geom_type == bd.GeomType.LINE and _near(e, segments, reach):
            along = _corner(solid, e, faces[_key(e)])
            strip = along and _strip(solid, e, r, along, faces[_key(e)], holes)
            if strip and (keep is None or _overlap(strip, keep) <= SLOP):
                for h in holes:
                    strip = strip - h if _overlap(strip, h) > 0 else strip
                strips += strip.solids()
    solid = _join(solid, strips)
    for key in [_key(e) for e in _rings(solid, segments, reach, holes)]:
        edge = next((e for e in solid.edges() if _key(e) == key), None)
        new = edge and _ring(solid, edge, r)
        if new and _sound(new) and (keep is None or _overlap(new - solid, keep) <= SLOP):
            solid = new.solids()[0]
    return bd.Part() + solid


def _rings(solid, segments, reach, bores):
    """Concave circular edges at the foot of bosses and rims, not the ones that belong to a screw hole."""
    faces = _touching(solid)
    for e in solid.edges():
        if e.geom_type == bd.GeomType.CIRCLE and e.length > 1 and _near(e, segments, reach):
            if _corner(solid, e, faces[_key(e)]) and all(e.distance_to(h) > EPS for h in bores):
                yield e


def _ring(solid, edge, r):
    try:
        return solid.chamfer(r, None, [edge])
    except (ValueError, RuntimeError):
        return None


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


def _strip(solid, edge, r, along, faces, holes):
    """Bar that fills the corner with flats between points of the fillet arc, over the longest stretch of the edge
    where both walls are wide enough for it, or None."""
    half = math.radians(along[0].get_angle(along[1])) / 2
    leg = r / math.tan(half)
    feet = [[_foot(solid, edge @ (k / STEPS), t * leg, f, holes) for t, f in zip(along, faces)] for k in range(STEPS + 1)]
    runs, start = [], None
    for k, pair in enumerate(feet + [[None]]):
        if None in pair:
            runs, start = runs + ([(start, k - 1)] if start is not None else []), None
        elif start is None:
            start = k
    first, last = max(runs, key=lambda q: q[1] - q[0], default=(0, 0))
    root, run = edge @ (first / STEPS), edge @ (last / STEPS) - edge @ (first / STEPS)
    if first == last or any((q + run - p).length > FLAT for p, q in zip(feet[last], feet[first])):
        return None
    out = (along[0] + along[1]).normalized()
    centre, across = root + out * (r / math.sin(half)), (along[1] - along[0]).normalized()
    sweep = math.pi / 2 - half
    arc = [centre + (across * math.sin(sweep * u) - out * math.cos(sweep * u)) * r for u in FLATS]
    face = bd.make_face(bd.Polyline(root - out * EPS, feet[first][0], *arc, feet[first][1], close=True))
    return bd.Solid.extrude(face.faces()[0], run)


def _foot(solid, root, step, face, holes):
    """Where the gusset lands on a wall, or None if the wall ends before that."""
    if face.geom_type == bd.GeomType.PLANE and any(h.is_inside(root + step) for h in holes):
        return root + step          # the screw hole is cut out of the gusset afterwards
    gap, _, on = bd.Vertex(*(root + step)).distance_to_with_closest_points(face)
    n = face.normal_at(on)
    if gap > (FLAT if face.geom_type == bd.GeomType.PLANE else CURVE_MAX) or not solid.is_inside(on - n * EPS) or solid.is_inside(on + n * EPS):
        return None
    return on - n * (CURVE_SINK if gap > FLAT else 0)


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
