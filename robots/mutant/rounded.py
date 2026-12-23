"""Printed part with every inside corner rounded: builds the spec shape, then fills its concave edges.

A notch is where a print cracks. Edges are found by geometry (material on both sides of the corner), so new ribs and
bosses are covered without listing them. Each edge gets its own fillet bar and all bars are fused in one step, which
takes seconds where the kernel's own fillet needs minutes on a tub with a hundred edges."""

import math

from build123d import Axis, Edge, Face, GeomType, Solid, Wire
from robot.shapes import to_solid

PROBE = 0.03                  # step off an edge to see which side is solid, mm
ALONG = (0.04, 0.5, 0.96)      # where along an edge the faces are probed
NEAR = 0.3                    # share of the radius used to look round a wall end
SQUARE = 0.2                  # |cosine| up to which two faces count as square to each other
SHRINK = 0.75                 # next radius to try when a face is too narrow for the fillet
QUARTER = 90.0                # degrees between two walls of an outside corner
BATCH = 12                    # bars fused per kernel call
SMALLEST = 0.4                # below this a fillet does nothing


def corners(solid):
    """(edge, midpoint, outward normals) of every square concave edge."""
    faces = {}
    for f in solid.faces():
        for e in f.edges():
            faces.setdefault(e, []).append(f)
    for e, fs in faces.items():
        if len(fs) != 2:
            continue
        m = e.position_at(0.5)
        n1, n2 = (f.normal_at(m) for f in fs)
        if abs(n1.dot(n2)) < SQUARE and solid.is_inside(m + (n1 - n2) * PROBE) and solid.is_inside(m + (n2 - n1) * PROBE):
            yield e, m, n1, n2


def fits(solid, edge, m, n1, n2, r):
    """Both faces reach at least r from the corner and nothing stands in the way of the fillet."""
    ends = [edge.position_at(q) for q in ALONG] if edge.geom_type == GeomType.LINE else [m]
    on_face = [solid.is_inside(q + a * (r - PROBE) - b * PROBE) for q in ends for a, b in ((n1, n2), (n2, n1))]
    return all(on_face) and not solid.is_inside(m + (n1 + n2) * (r / 2))


def bar(edge, m, n1, n2, r, past=(0.0, 0.0)):
    """Fillet bar along a straight or circular edge: the corner between the faces minus a cylinder of radius r."""
    sink = (n1 + n2) * PROBE                      # overlap into both walls so the fuse is clean
    a, b, hub = m + n1 * r, m + n2 * r, m + (n1 + n2) * r
    mid = hub - (n1 + n2) * (r / math.sqrt(2))
    if edge.geom_type == GeomType.LINE:           # `past`: run on beyond the start / end
        t = edge.tangent_at(0.5)
        shift = t * (-edge.length / 2 - past[0])
        path = t * (edge.length + sum(past))
    p = [a - n2 * PROBE, m - sink, b - n1 * PROBE]
    pts = [a, p[0], p[1], p[2], b]
    edges = [Edge.make_line(u, v) for u, v in zip(pts, pts[1:])] + [Edge.make_three_point_arc(b, mid, a)]
    face = Face(Wire(edges))
    if edge.geom_type == GeomType.LINE:
        return Solid.extrude(face.translate(shift), path)
    start, end = edge.position_at(0), edge.position_at(1)
    c = edge.arc_center
    axis = Axis(c, edge.normal())
    full = (end - start).length < PROBE
    turn = 360.0 if full else math.degrees(edge.length / edge.radius)
    return Solid.revolve(face if full else face.rotate(axis, -turn / 2), turn, axis)


def around(solid, edge, n1, n2, r):
    """Where a wall ends on a face that goes on, carry the fillet round the wall's outside corner."""
    out = []
    for i, way in ((0, -1), (1, 1)):
        end, t = edge.position_at(i), edge.tangent_at(i) * way
        for up, side in ((n1, n2), (n2, n1)):
            near = r * NEAR
            open_ahead = not solid.is_inside(end + (t + up) * near) and not solid.is_inside(end + (t + up - side) * near)
            if open_ahead and solid.is_inside(end + t * (r - near) - up * PROBE):
                a, b = end + up * r, end + side * r
                hub = b + up * r
                mid = hub - (up + side) * (r / math.sqrt(2))
                low = end - up * PROBE
                face = Face(Wire([Edge.make_line(a, low), Edge.make_line(low, b - up * PROBE), Edge.make_line(b - up * PROBE, b),
                                  Edge.make_three_point_arc(b, mid, a)]))
                turn = up if up.cross(side).dot(t) > 0 else up * -1      # quarter turn from this wall to the next
                out.append(Solid.revolve(face, QUARTER, Axis(end, turn)))
    return out


def joined(solid, bars):
    """Fuse the bars in batches; a batch the kernel cannot do is split until only the bad bar is left out."""
    todo = [bars[i:i + BATCH] for i in range(0, len(bars), BATCH)]
    while todo:
        batch = todo.pop()
        most = sum(b.volume for b in batch)
        try:
            new = solid.fuse(*batch)
            good = len(new.solids()) == 1 and new.is_valid and -PROBE < new.volume - solid.volume < most + PROBE
        except Exception:  # noqa: BLE001 - kernel failure, handled like a bad result
            good = False
        if good:
            solid = new.solids()[0]
        elif len(batch) > 1:
            half = len(batch) // 2
            todo += [batch[:half], batch[half:]]
    return solid


def clusters(found):
    """Concave edges grouped into chains that share end points."""
    groups = []
    for item in found:
        ends = [item[0].position_at(q) for q in (0, 1)]
        touching = [g for g in groups if any((a - b).length < PROBE for a in ends for b in g[1])]
        merged = ([item], ends)
        for g in touching:
            merged = (merged[0] + g[0], merged[1] + g[1])
            groups.remove(g)
        groups.append(merged)
    return [g[0] for g in groups]


def chain_fillets(solid, radius):
    """The kernel's own fillet, one chain at a time: clean result, but it refuses some chains (left for the bars)."""
    for chain in clusters(list(corners(solid))):
        try:
            done = solid.fillet(radius, [e for e, *_ in chain])
            if len(done.solids()) == 1 and done.is_valid and abs(done.volume - solid.volume) < solid.volume / BATCH:
                solid = done.solids()[0]
        except Exception:  # noqa: BLE001 - refused chain
            continue
    return solid


def build(shape, radius, keep=(), chains=False, within=None):
    """`keep`: seats cut again afterwards. `chains`: let the kernel try first (cleaner; it crashes on the tub).
    `within`: outer hull; bars that end on it run through and are trimmed to it."""
    hull = to_solid(within) if within else None
    solid = to_solid(shape)
    if chains:
        solid = chain_fillets(solid, radius)
    bars = []
    for e, m, n1, n2 in corners(solid):
        if e.geom_type not in (GeomType.LINE, GeomType.CIRCLE):
            continue
        r = radius
        while r > SMALLEST and not fits(solid, e, m, n1, n2, r):
            r *= SHRINK
        if r > SMALLEST and (e.geom_type == GeomType.LINE or e.radius > 2 * r):
            try:
                past = [r if hull and e.geom_type == GeomType.LINE and not hull.is_inside(e.position_at(q) + e.tangent_at(q) * w * PROBE) else 0.0
                        for q, w in ((0, -1), (1, 1))]
                new = bar(e, m, n1, n2, r, past)
                bars.append(new & hull if any(past) else new)
                if e.geom_type == GeomType.LINE:
                    bars += around(solid, e, n1, n2, r)
            except Exception:  # noqa: BLE001 - a degenerate edge stays sharp; the corner check still reports it
                continue
    if bars:
        solid = joined(solid, bars)
    if keep:
        solid = solid.cut(*[to_solid(k) for k in keep])
    tidy = solid.clean()                          # merges the slivers the overlaps leave behind
    return tidy if tidy.is_valid and abs(tidy.volume - solid.volume) < PROBE else solid
