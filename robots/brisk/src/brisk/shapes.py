"""Small solid helpers shared by the Brisk part files."""
import math

import build123d as bd

from . import params as P


def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def side(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def plan(points, z0, z1):
    """Extrude an (x, y) outline along Z."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def front(points, y0, y1):
    """Extrude an (x, z) outline along Y."""
    face = bd.Plane.XZ * bd.make_face(bd.Polyline(*points, close=True))
    return bd.Pos(0, y1, 0) * bd.extrude(face, y1 - y0)


def bar(p, rp, q, rq, x0, x1):
    """Link plate between two round ends, p and q as (y, z)."""
    d = math.dist(p, q)
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    b = math.acos((rp - rq) / d)
    pts = [(c[0] + r * math.cos(a + s * b), c[1] + r * math.sin(a + s * b)) for s, c, r in ((1, p, rp), (1, q, rq), (-1, q, rq), (-1, p, rp))]
    return side(pts, x0, x1) + rod_x(rp, x0, x1, *p) + rod_x(rq, x0, x1, *q)


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def slope():
    """Plate frame: x = -X, y up the slope from the front edge, z out of the top face."""
    return bd.Plane(origin=(0, P.PLATE_FRONT, 0), x_dir=(-1, 0, 0), z_dir=(0, P.SIN, P.COS))


def on_plate(x0, x1, v0, v1, w0, w1):
    """Box in plate terms: robot X, distance up the slope, height over the top face."""
    return slope() * span(-x1, -x0, v0, v1, w0, w1)


def plate_point(x, v, w=0.0):
    p = slope().from_local_coords(bd.Vector(-x, v, w))
    return p.X, p.Y, p.Z


PROBE, SAME, PARALLEL = 0.02, 0.9, 0.95      # test step, how far an edge middle may move in a blend, cosine of "one flat face"


def concave(solid):
    """Straight inside edges: the solid fills 270 degrees round them."""
    out, owner = [], {}
    for f in solid.faces():
        for e in f.edges():
            key = tuple(round(c, 3) for c in (*(e @ 0.5), *e.bounding_box().size, e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    for e, faces in owner.values():
        if len(faces) != 2 or e.geom_type != bd.GeomType.LINE:
            continue
        p = e @ 0.5
        n1, n2 = (f.normal_at(p) for f in faces)
        if abs(n1.dot(n2)) < PARALLEL and solid.is_inside(p + n1 * PROBE - n2 * PROBE / 3):
            out.append(e)
    return out


def upright(e):
    return abs(e.tangent_at(0.5).Z) > PARALLEL


def chains(edges):
    """Middles of the edges, one list per connected run: a run is blended in one go."""
    runs = []
    for e in edges:
        ends = {tuple(round(c, 2) for c in e @ t) for t in (0, 1)}
        touching = [r for r in runs if r[0] & ends]
        runs = [r for r in runs if not r[0] & ends]
        runs.append((ends.union(*(r[0] for r in touching)), [e @ 0.5] + [m for r in touching for m in r[1]]))
    return [r[1] for r in runs]


def blend(solid, r, runs):
    """Fillet runs of edges given by their middles. Returns (solid, middles the kernel refused); a refused run is halved."""
    todo, refused = list(runs), []
    while todo:
        part = todo.pop()
        pool = solid.edges().filter_by(bd.GeomType.LINE)
        edges = [e for e in pool if any((e @ 0.5 - m).length < SAME for m in part)]
        if not edges:
            continue
        try:
            trial = solid.fillet(r, edges)
            if not trial.is_valid or len(trial.solids()) != 1:
                raise ValueError("bad blend")
            solid = trial.solids()[0]
        except Exception:  # noqa: BLE001 - kernel errors have no common type
            if len(part) > 1:
                todo += [part[len(part) // 2:], part[:len(part) // 2]]
            else:
                refused += part
    return solid, refused


def soften(shape, tight=lambda p: False):
    """Round the inside edges, upright ones first. Edges where `tight(middle)` holds, or that refuse, get the small radius."""
    solid, small = one(shape), []
    level = (P.BLEND, lambda e: not upright(e))
    for r, pick in ((P.BLEND_UP, upright), level, level):         # twice: a blend next door can move an edge away from its old middle
        edges = [e for e in concave(solid) if pick(e)]
        small += [e @ 0.5 for e in edges if tight(e @ 0.5)]
        solid, refused = blend(solid, r, chains([e for e in edges if not tight(e @ 0.5)]))
        solid, refused = blend(solid, r - P.BLEND_SLACK, [refused])
        small += refused
    return blend(solid, P.BLEND_MIN, [small])[0] if small else solid
