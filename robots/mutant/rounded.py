"""Printed part with every inside corner rounded: builds the spec shape, then fillets its concave edges.

A notch is where a print cracks. Edges are found by geometry (material on both sides of the corner), so new ribs and
bosses are covered without listing them."""

from build123d import Solid
from robot.shapes import to_solid

PROBE = 0.03                  # step off an edge to see which side is solid, mm
SHORT = 0.6                   # edges shorter than this cannot carry a fillet, mm
ROUNDS = 4                    # new corners appear where fillets meet: look again
TURN = 0.7                    # cosine of the shallowest corner worth rounding


def concave_edges(solid):
    faces = {}
    for f in solid.faces():
        for e in f.edges():
            faces.setdefault(e, []).append(f)
    out = []
    for e, fs in faces.items():
        if len(fs) != 2 or e.length < SHORT:
            continue
        m = e.position_at(0.5)
        n1, n2 = (f.normal_at(m) for f in fs)
        if n1.dot(n2) < TURN and solid.is_inside(m + (n1 - n2) * PROBE) and solid.is_inside(m + (n2 - n1) * PROBE):
            out.append(e)
    return out


def largest(solid):
    """One closed solid, or None when the kernel gave something broken."""
    parts = solid.solids()
    if len(parts) != 1 or not parts[0].is_valid or parts[0].volume <= 0:
        return None
    return parts[0]


def attempt(solid, radius, edges):
    """Fillet as many edges as the kernel can: all together, else each half."""
    if not edges:
        return solid
    try:
        done = largest(solid.fillet(radius, edges))
        if done is not None and abs(done.volume - solid.volume) < solid.volume / 5:
            return done
    except Exception:  # noqa: BLE001 - the kernel refuses some corner clusters
        pass
    return None


def build(shape, radius):
    solid = to_solid(shape)
    solid = largest(solid) or solid
    if not isinstance(solid, Solid):
        return solid
    for _ in range(ROUNDS):
        todo, before = [concave_edges(solid)], solid.volume
        while todo:
            group = todo.pop()
            keys = [e.position_at(0.5) for e in group]
            live = [e for e in concave_edges(solid) if min((e.position_at(0.5) - k).length for k in keys) < PROBE] if keys else []
            done = attempt(solid, radius, live)
            if done is not None:
                solid = done
            elif len(group) > 1:
                half = len(group) // 2
                todo += [group[:half], group[half:]]
        if abs(solid.volume - before) < PROBE:
            break
    return solid
