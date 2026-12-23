"""Rounds the inside corners of a printed part near its screws, curved ones too: a sharp one there is where a print cracks."""
import math
from collections import Counter

import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN

PROBE, SAMPLES = 0.05, 72    # ring round an edge where the material is sampled
INSIDE = (0.63, 0.99)        # share of material round an inside corner
UPRIGHT = 1.15               # upright corners are rounder: three equal fillets meet in a patch that does not close
AGAIN = 1.06                 # second try with a slightly different radius, now that the neighbours are done
SHORTEST = 0.05              # mm, edges below this are left alone
SAME = 1e-3                  # mm, two edge ends this close are one corner
SLOP = 1e-4                  # mm3
MESH_MM, MESH_RAD = 0.02, 0.2


def soften(part, segments, r, reach, keep=None, holes=()):
    """Fillet every inside corner closer than `reach` to a screw axis. What the kernel refuses, or what would grow into
    the neighbour `keep`, or spoil the `holes` cut afterwards, is left sharp."""
    solid = part.solids()[0] if len(part.solids()) == 1 else part
    base = 0.0 if keep is None else _overlap(solid, keep)

    def drilled(s):
        for h in holes:
            s = s - h
        return s.solids()[0] if len(s.solids()) == 1 else s

    def fine(s):
        return _sound(s) and (keep is None or _overlap(s, keep) <= base + SLOP)

    out = _rounded(solid, segments, r, reach, fine)
    if not _sound(drilled(out)):
        out = _rounded(solid, segments, r, reach, lambda s: fine(s) and _sound(drilled(s)))
    return bd.Part() + out


def _rounded(solid, segments, r, reach, fine):
    for radius, wanted in ((UPRIGHT * r, _upright), (r, lambda e: True), (AGAIN * r, lambda e: True)):
        edges = [e for e in solid.edges() if wanted(e) and e.length > SHORTEST and _near(e, segments, reach) and _concave(solid, e)]
        solid = _blend(solid, _chains(edges), radius, fine)
    return solid


def _chains(edges):
    """Mid points of the edges, grouped by shared ends (edges change identity after every fillet)."""
    todo, out = list(edges), []
    while todo:
        chain, i = [todo.pop(0)], 0
        while i < len(chain):
            ends = chain[i] @ 0, chain[i] @ 1
            near = [e for e in todo if any((e @ t - p).length < SAME for t in (0, 1) for p in ends)]
            chain += near
            todo = [e for e in todo if e not in near]
            i += 1
        out.append([e @ 0.5 for e in chain])
    return sorted(out, key=len, reverse=True)


def _blend(solid, queue, r, fine):
    """One fillet call per chain; when it fails, halve the chain and keep what works."""
    while queue:
        group = queue.pop(0)
        new = _fillet(solid, group, r)
        if new is not None and fine(new):
            solid = new
        elif len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
    return solid


def _fillet(solid, mids, r):
    edges, pick = list(solid.edges()), []
    for at in mids:
        e = min(edges, key=lambda x: (x @ 0.5 - at).length)
        if (e @ 0.5 - at).length < r / 2 and _concave(solid, e) and all(not e.is_same(p) for p in pick):
            pick.append(e)
    if not pick:
        return None
    try:
        new = solid.fillet(r, pick)
    except Exception:  # noqa: BLE001 - the kernel refuses crowded corners with all sorts of errors
        return None
    return new.solids()[0] if len(new.solids()) == 1 else None


def _concave(solid, edge):
    p, t = edge @ 0.5, edge % 0.5
    u = t.cross(bd.Vector(1, 0, 0) if abs(t.X) < 0.9 else bd.Vector(0, 1, 0)).normalized()
    v = t.cross(u)
    probe, inside = BRepClass3d_SolidClassifier(solid.wrapped), 0
    for i in range(SAMPLES):
        a = 2 * math.pi * (i + 0.5) / SAMPLES
        q = p + u * (PROBE * math.cos(a)) + v * (PROBE * math.sin(a))
        probe.Perform(gp_Pnt(q.X, q.Y, q.Z), 1e-6)
        inside += probe.State() == TopAbs_IN
    return INSIDE[0] < inside / SAMPLES < INSIDE[1]


def _upright(edge):
    return all(abs((edge % t).Z) > 0.99 for t in (0, 0.5))


def _near(edge, segments, reach):
    return any(edge.distance_to(s) < reach for s in segments)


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
