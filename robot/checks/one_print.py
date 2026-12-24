"""Parts joined by `fused_with` are one print: colour areas of one body. A wall or a corner is judged on that whole body, because a
letter sunk 0.5 mm into a plate is neither a thin part nor a sharp notch: the plate goes on behind it and fills the corner.
`connection.fused_mismatch` proves that the parts really overlap and share the material."""

from __future__ import annotations

import numpy as np

NEAR_MM = 0.05     # a sample of the whole print lies on the part when it is this close to it


def joined(body, mates):
    """`body` and the bodies fused to it as one body."""
    from .. import geom
    from ..world import Body

    one = Body(body.id, body.kind, body.geom, np.eye(4), body.color)
    man = body.manifold
    for m in mates:
        man = man + m.manifold
    one._man, one._mesh = man, geom.from_manifold(man)
    return one


def mates(spec, world, pid):
    """Every other body printed in one piece with `pid`, directly or through another part."""
    links = [(q.id, q.fused_with) for q in getattr(spec, "parts", None) or () if q.fused_with]
    ids, todo = {pid}, [pid]
    while todo:
        x = todo.pop()
        for y in (d if c == x else c for c, d in links if x in (c, d)):
            if y not in ids:
                ids.add(y)
                todo.append(y)
    return [b for b in (world.body(i) for i in sorted(ids - {pid})) if b is not None and b.mesh is not None and len(b.mesh.faces)]


def whole(ctx, body):
    """The whole print `body` belongs to, or None when it is printed alone."""
    ms = mates(ctx.r.spec, ctx.world, body.id)
    return joined(body, ms) if ms else None


def on(body, points, near=NEAR_MM):
    """Which of these points lie on the surface of `body`."""
    from .. import meshq

    if not len(points):
        return np.zeros(0, bool)
    return np.asarray(meshq.closest(body.mesh, np.asarray(points, float))[1]) <= near
