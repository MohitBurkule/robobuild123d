"""Rounds the inside corners of a printed part near its screws, where a sharp notch would start a crack."""
from build123d import Vector

PROBE = 0.05        # how far beside an edge to look for material
ROUNDS = 4          # neighbouring edges change after each fillet: look again


def _concave(solid, edge, faces):
    if len(faces) != 2:
        return False
    m = edge.position_at(0.5)
    n1, n2 = (f.normal_at(m) for f in faces)
    return abs(n1.dot(n2)) < 1 - PROBE and solid.is_inside(m + (n1 - n2) * PROBE) and solid.is_inside(m - (n1 - n2) * PROBE)


def _reach(edge, spot):
    return edge.distance_to(Vector(*spot))


def inside_edges(solid, spots, reach):
    """Concave edges within `reach` of any (x, y, z) spot."""
    owners = {}
    for f in solid.faces():
        for e in f.edges():
            owners.setdefault(e, []).append(f)
    near = [e for e in owners if any(_reach(e, s) < reach for s in spots)]
    return [e for e in near if _concave(solid, e, owners[e])]


def ease(solid, spots, reach, radii):
    """Fillet every inside edge near the spots with the first radius that gives a valid solid; leave the rest alone."""
    solid = solid.solids()[0]
    for _ in range(ROUNDS):
        start = solid
        for e in inside_edges(solid, spots, reach):
            solid = _one(solid, e, radii)
        if solid is start:
            break
    return solid


def _one(solid, edge, radii):
    for r in radii:
        try:
            new = solid.fillet(r, [edge])
        except Exception:  # noqa: BLE001 - OpenCascade refuses edges that ended or moved with an earlier fillet
            continue
        if new.is_valid and len(new.solids()) == 1:
            return new.solids()[0]
    return solid
