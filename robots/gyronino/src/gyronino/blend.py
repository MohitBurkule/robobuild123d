"""Rounds every inside corner of a printed part, curved ones included (method of robots/recycler/blend.py).

soften(solid, radius): all concave edges at once; a set that the kernel refuses is halved.
"""

from __future__ import annotations

from math import cos, pi, sin

import trimesh
from build123d import Vector
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN

from robot import geom

PROBE = 0.05        # mm, how far from the edge the material is sampled
SAMPLES = 24
UPRIGHT = 1.15      # upright corners are this much rounder
NUDGES = (1.0, 1.03, 1.06, 1.1, 1.15)
FULL_TURN = 0.61    # an edge with more than this share of material around it is an inside corner


def concave(solid, edge) -> bool:
    try:
        p, t = edge.position_at(0.5), edge.tangent_at(0.5)
    except Exception:  # noqa: BLE001 - degenerate seam
        return False
    u = t.cross(Vector(1, 0, 0) if abs(t.X) < 0.9 else Vector(0, 1, 0)).normalized()
    v = t.cross(u)
    cls = BRepClass3d_SolidClassifier(solid.wrapped)
    inside = 0
    for i in range(SAMPLES):
        a = 2 * pi * (i + 0.5) / SAMPLES
        q = p + u * (PROBE * cos(a)) + v * (PROBE * sin(a))
        cls.Perform(gp_Pnt(q.X, q.Y, q.Z), 1e-6)
        inside += cls.State() == TopAbs_IN
    return FULL_TURN < inside / SAMPLES < 0.99


def chains(edges):
    """Edges that share a corner, as lists of mid points (edges change identity after every fillet)."""
    todo, out = list(edges), []
    while todo:
        chain = [todo.pop()]
        ends = [chain[0].position_at(t) for t in (0, 1)]
        grown = True
        while grown:
            grown = False
            for e in list(todo):
                tips = [e.position_at(t) for t in (0, 1)]
                if any((a - b).length < 1e-3 for a in tips for b in ends):
                    chain.append(e)
                    ends += tips
                    todo.remove(e)
                    grown = True
        out.append([e.position_at(0.5) for e in chain])
    return sorted(out, key=len, reverse=True)


def attempt(solid, mids, radius):
    """The solid with the concave edges at `mids` filleted, or None when the kernel cannot do it."""
    edges = list(solid.edges())
    pick = []
    for at in mids:
        e = min(edges, key=lambda x: (x.position_at(0.5) - at).length)
        if (e.position_at(0.5) - at).length < 0.6 * radius and concave(solid, e):
            pick.append(e)
    if not pick:
        return None
    try:
        new = solid.fillet(radius, pick)
    except Exception:  # noqa: BLE001 - OCC refuses crowded corners
        return None
    ok = new.is_valid and len(new.solids()) == 1 and abs(new.volume - solid.volume) < 0.2 * solid.volume
    return new.solids()[0] if ok else None


def along(edge, axis="Z") -> bool:
    return all(abs(getattr(edge.tangent_at(t), axis)) > 0.99 for t in (0, 0.5))


def halving(solid, mids, radius):
    """Fillets the edges at `mids` together; a set the kernel refuses is halved until only the impossible edges are left out."""
    new = attempt(solid, mids, radius)
    if new is not None or len(mids) < 2:
        return new or solid
    cut = len(mids) // 2
    return halving(halving(solid, mids[:cut], radius), mids[cut:], radius)


def blend(solid, radius, axis):
    """All inside corners, those along `axis` first and a little rounder: three equal fillets meeting in a corner make a
    sphere patch that tessellates with open slivers."""
    for r, wanted in ((UPRIGHT * radius, lambda e: along(e, axis)), (radius, lambda e: True)):
        edges = [e for e in solid.edges() if wanted(e) and concave(solid, e)]
        if edges:
            for chain in chains(edges):  # edges that meet go together: half a closed loop cannot be rounded
                solid = halving(solid, chain, r)
    return solid


def watertight(solid) -> bool:
    return trimesh.Trimesh(*geom.tessellate(solid, geom.FINE), process=True).is_watertight


def soften(solid, radius, axis):
    """`blend` with the first radius that leaves a closed mesh: some leave zero-area slivers where fillets meet."""
    for grow in NUDGES:
        out = blend(solid, radius * grow, axis)
        if watertight(out):
            return out
    return solid
