"""Printed part with every inside corner rounded: builds the spec shape, then fills its concave edges.

A notch is where a print cracks. Edges are found by geometry (material on both sides of the corner), so new ribs and
bosses are covered without listing them. Each edge gets its own fillet bar and all bars are fused in one step, which
takes seconds where the kernel's own fillet needs minutes on a tub with a hundred edges."""

import math

from build123d import Axis, Edge, Face, GeomType, Solid, Vector, Wire
from robot.shapes import to_solid

PROBE = 0.03                  # step off an edge to see which side is solid, mm
ALONG = (0.04, 0.5, 0.96)      # where along an edge the faces are probed
NEAR = 0.3                    # share of the radius used to look round a wall end
SQUARE = 0.2                  # |cosine| up to which two faces count as square to each other
SHRINK = 0.75                 # next radius to try when a face is too narrow for the fillet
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


def profile(at, up, side, r):
    """Cross section of a fillet in the corner `at` between two walls that run along `up` and `side`."""
    a, b = at + up * r, at + side * r
    mid = b + up * r - (up + side) * (r / math.sqrt(2))
    low = at - (up + side) * PROBE                # overlap into both walls so the fuse is clean
    pts = [a, a - side * PROBE, low, b - up * PROBE, b]
    return Face(Wire([Edge.make_line(u, v) for u, v in zip(pts, pts[1:])] + [Edge.make_three_point_arc(b, mid, a)]))


def ball_corners(filled, r):
    """Three fillets of radius r that meet in an inside corner need a ball there: a cube minus a sphere."""
    ends = {}
    for e, n1, n2 in filled:
        for q in (0, 1):
            v = e.position_at(q)
            ends.setdefault(tuple(round(c, 2) for c in v), (v, []))[1].extend((n1, n2))
    for v, normals in ends.values():
        walls = []
        for n in normals:
            if all(abs(n.dot(w)) < SQUARE for w in walls):
                walls.append(n)
        if len(walls) != 3 or len(normals) != 6 or any(max(abs(c) for c in n) < 1 - PROBE for n in walls):
            continue
        out = walls[0] + walls[1] + walls[2]
        size, mid = r + PROBE, v + out * ((r - PROBE) / 2)
        cube = Solid.make_box(size, size, size).translate(mid - Vector(1, 1, 1) * (size / 2))
        yield cube - Solid.make_sphere(r).translate(v + out * r)


def bar(edge, m, n1, n2, r, past=(0.0, 0.0)):
    """Fillet bar along a straight or circular edge: the corner between the faces minus a cylinder of radius r."""
    if edge.geom_type == GeomType.LINE:           # `past`: run on beyond the start / end
        t = edge.tangent_at(0.5)
        shift = t * (-edge.length / 2 - past[0])
        path = t * (edge.length + sum(past))
    face = profile(m, n1, n2, r)
    if edge.geom_type == GeomType.LINE:
        return Solid.extrude(face.translate(shift), path)
    start, end = edge.position_at(0), edge.position_at(1)
    c = edge.arc_center
    axis = Axis(c, edge.normal())
    full = (end - start).length < PROBE
    turn = 360.0 if full else math.degrees(edge.length / edge.radius)
    return Solid.revolve(face if full else face.rotate(axis, -turn / 2), turn, axis)


def around(solid, edge, n1, n2, r):
    """Where a wall ends on a face that goes on, carry the fillet round the wall's outside corner, mitred."""
    out = []
    if abs(n1.dot(n2)) > PROBE:                   # a sloped wall gives an open sliver at the mitre
        return out
    for i, way in ((0, -1), (1, 1)):
        end, t = edge.position_at(i), edge.tangent_at(i) * way
        for up, side in ((n1, n2), (n2, n1)):
            near = r * NEAR
            open_ahead = not solid.is_inside(end + (t + up) * near) and not solid.is_inside(end + (t + up - side) * near)
            if open_ahead and solid.is_inside(end + t * (r - near) - up * PROBE):
                out.append(Solid.extrude(profile(end, up, side, r), t * r) & Solid.extrude(profile(end, up, t, r), side * r))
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


def build(shape, radius, keep=(), chains=False, balls=False, within=None):
    """`keep`: seats cut again afterwards. `chains`: let the kernel try first (cleaner; it crashes on the tub).
    `balls`: also round where three fillets meet. `within`: outer hull; bars that end on it run through and are trimmed to it."""
    hull = to_solid(within) if within else None
    solid = to_solid(shape)
    if chains:
        solid = chain_fillets(solid, radius)
    bars, filled = [], []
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
                    if r == radius:
                        filled.append((e, n1, n2))
                    bars += around(solid, e, n1, n2, r)
            except Exception:  # noqa: BLE001 - a degenerate edge stays sharp; the corner check still reports it
                continue
    if balls:
        bars += ball_corners(filled, radius)
    if bars:
        solid = joined(solid, bars)
    if keep:
        solid = solid.cut(*[to_solid(k) for k in keep])
    tidy = solid.clean()                          # merges the slivers the overlaps leave behind
    return tidy if tidy.is_valid and abs(tidy.volume - solid.volume) < PROBE else solid
