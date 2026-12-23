"""Rounds the inside corners of a printed part, where a sharp notch would start a crack."""

PROBE = 0.05  # how far beside an edge to look for material
SLIVER = 0.06  # an edge shorter than this is a leftover no slicer handles well
UPRIGHT = 1.15  # upright corners get a little more, so no three equal fillets meet in a sphere (those mesh badly)
ROUNDS = 2  # neighbouring edges change after each fillet: look again


def _concave(solid, edge, faces):
    if len(faces) != 2:
        return False
    m = edge.position_at(0.5)
    n1, n2 = (f.normal_at(m) for f in faces)
    d = (n1 - n2) * PROBE
    return abs(n1.dot(n2)) < 1 - PROBE and solid.is_inside(m + d) and solid.is_inside(m - d)


def inside_edges(solid, skip):
    """Concave edges, upright ones first; `skip(midpoint, direction)` leaves an edge sharp."""
    owners = {}
    for f in solid.faces():
        for e in f.edges():
            owners.setdefault(e, []).append(f)
    found = [e for e in owners if not skip(e.position_at(0.5), e.tangent_at(0.5))]
    return sorted((e for e in found if _concave(solid, e, owners[e])), key=lambda e: -abs(e.tangent_at(0.5).Z))


def ease(solid, radii, skip=lambda at, along: False):
    """Fillet every inside edge with the first radius that gives a clean solid; leave the rest alone."""
    solid = solid.solids()[0]
    for _ in range(ROUNDS):
        start = solid
        for e in inside_edges(solid, skip):
            up = UPRIGHT if abs(e.tangent_at(0.5).Z) > 1 - PROBE else 1
            solid = _one(solid, e, [r * up for r in radii])
        if solid is start:
            break
    return solid


def _slivers(solid):
    return sum(e.length < SLIVER for e in solid.edges())


def _one(solid, edge, radii):
    for r in radii:
        try:
            new = solid.fillet(r, [edge])
        except Exception:  # noqa: BLE001, S112 - OpenCascade refuses edges that ended or moved with an earlier fillet
            continue
        if new.is_valid and len(new.solids()) == 1 and _slivers(new) <= _slivers(solid):
            return new.solids()[0]
    return solid
