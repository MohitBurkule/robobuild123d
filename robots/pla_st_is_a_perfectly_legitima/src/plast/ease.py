"""Rounds the inside corners of a printed part near its screws, where a sharp notch would start a crack."""
from build123d import Vector

PROBE = 0.05        # how far beside an edge to look for material
SLIVER = 0.06       # an edge shorter than this is a leftover no slicer or mesher handles well
UPRIGHT = 1.15      # upright corners get a little more, so no three equal fillets meet in a sphere (those mesh badly)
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
    return sorted((e for e in near if _concave(solid, e, owners[e])), key=lambda e: -abs(e.tangent_at(0.5).Z))   # upright first


def ease(solid, spots, reach, radii):
    """Fillet every inside edge near the spots with the first radius that gives a clean solid; leave the rest alone."""
    solids = solid.solids()
    if len(solids) != 1:
        raise ValueError(f"a printed part must be one solid, got {len(solids)}")
    solid = solids[0]
    for _ in range(ROUNDS):
        start = solid
        for e in inside_edges(solid, spots, reach):
            upright = abs(e.tangent_at(0.5).Z) > 1 - PROBE
            solid = _one(solid, e, [r * UPRIGHT if upright else r for r in radii])
        if solid is start:
            break
    return solid


def _slivers(solid):
    return sum(e.length < SLIVER for e in solid.edges())


def _one(solid, edge, radii):
    for r in radii:
        try:
            new = solid.fillet(r, [edge])
        except Exception:  # noqa: BLE001 - OpenCascade refuses edges that ended or moved with an earlier fillet
            continue
        if new.is_valid and len(new.solids()) == 1 and _slivers(new) <= _slivers(solid):
            return new.solids()[0]
    return solid


def ease_many(solid, spots, reach, radii):
    """Like ease(), for parts with a hundred inside edges: fillets whole groups at once and halves a group that fails."""
    solid = solid.solids()[0]
    for r in radii:
        solid = _group(solid, inside_edges(solid, spots, reach), r)
    return solid


def _group(solid, edges, r):
    if not edges:
        return solid
    now = {_key(e): e for e in solid.edges()}
    here = [now[k] for k in map(_key, edges) if k in now]
    if here:
        try:
            new = solid.fillet(r, here)
            if new.is_valid and len(new.solids()) == 1 and _slivers(new) <= _slivers(solid):
                return new.solids()[0]
        except Exception:  # noqa: BLE001 - one edge in the group does not take the radius
            pass
    if len(edges) == 1:
        return solid
    half = len(edges) // 2
    return _group(_group(solid, edges[:half], r), edges[half:], r)


def _key(edge):
    """Middle of an edge, to find it again after a fillet somewhere else on the part."""
    m = edge.position_at(0.5)
    return tuple(round(v, 2) for v in m)
