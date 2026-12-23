"""Round the inside corners of a finished print."""
import math

import build123d as bd

EPS = 0.02
TURN = math.cos(math.radians(12))        # faces that turn less than this are one surface
RING = [math.radians(7 + 15 * k) for k in range(24)]
FULL = 0.6                               # share of a full turn filled with material at an inside corner


def inside(solid):
    """Edges with material on three sides."""
    owner, out = {}, []
    for f in solid.faces():
        for e in f.edges():
            owner.setdefault(tuple(round(c, 3) for c in (*(e @ 0.5), *(e @ 0.25 + e @ 0.75), e.length)), (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) != 2 or e.length < EPS:
            continue
        p = e @ 0.5
        n1, n2 = (f.normal_at(p) for f in faces)
        if n1.dot(n2) < TURN and solid.is_inside(p + n1 * EPS - n2 * EPS / 3) and solid.is_inside(p + n2 * EPS - n1 * EPS / 3):
            out.append(e)
    return out


def attempt(solid, mids, r):
    """`solid` with the inside edges at `mids` rounded, or None."""
    edges = solid.edges()
    pick = [min(edges, key=lambda e, m=m: (e @ 0.5 - m).length) for m in mids]
    pick = [e for e, m in zip(pick, mids) if (e @ 0.5 - m).length < r]
    try:
        new = solid.fillet(r, pick)
    except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
        return None
    return new.solids()[0] if new.is_valid and len(new.solids()) == 1 else None


def clusters(edges):
    """Mid points of edges that share an end point, one list per connected set."""
    groups = []
    for e in edges:
        ends = {tuple(round(c, 2) for c in e @ t) for t in (0, 1)}
        near = [g for g in groups if g[0] & ends]
        groups = [g for g in groups if not g[0] & ends]
        groups.append((ends.union(*(g[0] for g in near)), sum((g[1] for g in near), []) + [e @ 0.5]))
    return [g[1] for g in groups]


def soften(solid, r, rounds=3):
    """Each connected set of inside corners in one call; a refused set is split in two. Repeated, since corners change with
    their neighbours."""
    solid = bd.Solid(solid.wrapped)
    for _ in range(rounds):
        before, queue = solid, clusters(inside(solid))
        while queue:
            mids = queue.pop(0)
            new = attempt(solid, mids, r)
            if new is not None:
                solid = new
            elif len(mids) > 1:
                half = len(mids) // 2
                queue[:0] = [mids[:half], mids[half:]]
        if solid is before:
            break
    return solid


def soften_plan(sketch, r):
    """Flat outline in the XY plane with its inside corners rounded, holes included."""
    out = sketch
    for face in sketch.faces():
        notches = []
        for v in face.vertices():
            ring = [face.is_inside(bd.Vector(*v) + bd.Vector(math.cos(a), math.sin(a)) * EPS) for a in RING]
            if sum(ring) > len(ring) * FULL:
                notches.append(v)
        out = bd.fillet(notches, r) if notches else out
    return out
