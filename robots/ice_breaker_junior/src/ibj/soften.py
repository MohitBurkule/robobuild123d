"""Rounds the inside corners next to the screws: a sharp one there is where a print cracks."""
import build123d as bd

EPS = 0.02           # probe step off an edge
STRAIGHT = 1e-3


def _concave(solid, edge):
    """True for a straight edge with material on 270 degrees of it: a point just off both faces is then still air,
    while a point just off one face, on the far side of the other, is inside."""
    if edge.geom_type != bd.GeomType.LINE or edge.length < 1:
        return False
    mid, axis = edge @ 0.5, edge % 0.5
    side = axis.cross(bd.Vector(0, 0, 1) if abs(axis.Z) < 1 - STRAIGHT else bd.Vector(1, 0, 0)).normalized()
    up = axis.cross(side)
    probes = [mid + (side * a + up * b).normalized() * EPS for a, b in
              ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))]
    return sum(solid.is_inside(p) for p in probes) > len(probes) / 2 + 1


def _near(edge, segments, reach):
    return any(edge.distance_to(s) < reach for s in segments)


def soften(part, segments, r, reach):
    """Fillet every concave straight edge closer than `reach` to one of the screw axes; one that will not take the
    radius is left as it is."""
    solid = part.solids()[0] if len(part.solids()) == 1 else part
    judged = {}
    while True:
        todo = []
        for e in solid.edges():
            k = _key(e)
            if k not in judged:
                judged[k] = _near(e, segments, reach) and _concave(solid, e)
            if judged[k]:
                todo.append(e)
        if not todo:
            return bd.Part() + solid
        edge = max(todo, key=lambda e: e.length)
        judged[_key(edge)] = False
        try:
            new = solid.fillet(r, [edge])
        except (ValueError, RuntimeError):
            continue
        if new.is_valid and len(new.solids()) == 1:
            solid = new.solids()[0]


def _key(edge):
    m = edge @ 0.5
    return tuple(round(c, 2) for c in (m.X, m.Y, m.Z))
