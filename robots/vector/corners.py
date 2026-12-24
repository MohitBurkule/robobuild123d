"""Round the inside corners of a finished print (same method as robots/dantomthor/src/dantomthor/corners.py)."""
import math

import build123d as bd
import trimesh

from robot import geom

EPS = 0.02
DIGITS = 3
NUDGES = 1.0, 1.07, 1.2
TURN = math.cos(math.radians(44))        # gentler bends than this are no notch
TURNS = 24
RING = [2 * math.pi * (k + 0.5) / TURNS for k in range(TURNS)]
FULL = 0.6                               # share of a full turn filled with material at an inside corner


def key(edge):
    """The same for one edge seen from either of its faces."""
    box = edge.bounding_box()
    return tuple(round(c, DIGITS) for c in (*(edge @ 0.5), *box.min, *box.max))


def inside(solid):
    """Edges with material on three sides."""
    owner, out = {}, []
    for f in solid.faces():
        for e in f.edges():
            owner.setdefault(key(e), (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) != 2 or e.length < EPS:
            continue
        p = e @ 0.5
        n1, n2 = (f.normal_at(p) for f in faces)
        turn = n1.dot(n2)
        # a point in front of one face and behind the other: solid only at an inside corner
        if turn < TURN and solid.is_inside(p + (n1 - n2 * (1 + turn) / 2) * EPS):
            out.append(e)
    return out


def closed(solid):
    """The mesh has no open slivers where roundings meet."""
    return trimesh.Trimesh(*geom.tessellate(solid, geom.FINE)).is_watertight


def attempt(solid, mids, r):
    """`solid` with the inside edges at `mids` rounded, or None. A single edge is also tried a little rounder."""
    edges = solid.edges()
    pick = [min(edges, key=lambda e, m=m: (e @ 0.5 - m).length) for m in mids]
    pick = [e for e, m in zip(pick, mids) if (e @ 0.5 - m).length < r]
    for grow in NUDGES if len(mids) == 1 else NUDGES[:1]:
        try:
            new = solid.fillet(r * grow, pick)
        except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
            continue
        if new.is_valid and len(new.solids()) == 1 and closed(new):
            return new.solids()[0]
    return None


def spot(point):
    return tuple(round(c, 1) for c in point)


def clusters(edges):
    """Mid points of edges that share an end point, one list per connected set."""
    groups = []
    for e in edges:
        ends = {tuple(round(c, 2) for c in e @ t) for t in (0, 1)}
        near = [g for g in groups if g[0] & ends]
        groups = [g for g in groups if not g[0] & ends]
        groups.append((ends.union(*(g[0] for g in near)), sum((g[1] for g in near), []) + [e @ 0.5]))
    return [g[1] for g in groups]


def soften(solid, r, where=None, rounds=3):
    """Each connected set of inside corners in one call; a refused set is split in two. Repeated, since corners change with
    their neighbours. `where` picks the edges."""
    solid, refused = bd.Solid(solid.wrapped), set()
    for _ in range(rounds):
        failed = set(refused)
        before, queue = solid, clusters([e for e in inside(solid) if where is None or where(e)])
        while queue:
            mids = queue.pop(0)
            if {spot(m) for m in mids} <= refused:
                continue
            new = attempt(solid, mids, r)
            if new is not None:
                solid = new
            elif len(mids) > 1:
                half = len(mids) // 2
                queue[:0] = [mids[:half], mids[half:]]
            else:
                failed.add(spot(mids[0]))
        refused = failed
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
