"""Blend every inside corner of a printed part, curved ones included (post roots, boss roots, web ends).

`build(radius, shape=...)` takes a spec shape and fillets its concave edges, largest radius first where the full one does not
fit. `round_inside` in robot/shapes.py does the same for straight edges along one axis only.
`build(radius, box=[x, y, z])` is a centred box with every edge round, used to cut pockets and channels.
"""

from __future__ import annotations

from math import cos, pi, sin
from pathlib import Path

import trimesh
from build123d import Pos, Solid, Vector
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN

from robot import geom, shapes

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


def blend(solid, radius, axis="Z"):
    """All inside corners at once; if the kernel refuses, chain by chain, then edge by edge, keeping what works.

    Corners along `axis` (upright by default) go first and a little rounder: three equal fillets meeting in a corner make a sphere patch that
    tessellates with open slivers.
    """
    everything = lambda c: [[p for chain in c for p in chain]]  # noqa: E731
    single = lambda c: [[p] for chain in c for p in chain]  # noqa: E731
    for r, wanted in ((UPRIGHT * radius, lambda e: along(e, axis)), (radius, lambda e: True)):
        for split in (everything, lambda c: c, single):
            edges = [e for e in solid.edges() if wanted(e) and concave(solid, e)]
            if not edges:
                break
            for mids in split(chains(edges)):
                solid = attempt(solid, mids, r) or solid
    return solid


def rounded_box(size, radius):
    """Box with every edge round, upright edges a little more (see blend)."""
    box = Solid.make_box(*size)
    box = box.fillet(UPRIGHT * radius, [e for e in box.edges() if along(e)])
    top = size[2]
    return box.fillet(radius, [e for e in box.edges() if min(abs(e.position_at(0.5).Z), abs(e.position_at(0.5).Z - top)) < 1e-6])


def watertight(solid) -> bool:
    return trimesh.Trimesh(*geom.tessellate(solid, geom.FINE), process=True).is_watertight


def build(radius, shape=None, box=None, axis="Z"):
    if box is not None:
        return Pos(-box[0] / 2, -box[1] / 2, -box[2] / 2) * rounded_box(box, radius)
    solid = shapes.to_solid(shape, Path(__file__).resolve().parent)
    solids = solid.solids()
    start = solids[0] if len(solids) == 1 else solid
    for grow in NUDGES:         # some radii leave zero-area slivers where fillets meet; the next one up does not
        out = blend(start, radius * grow, axis)
        if watertight(out):
            break
    return out
