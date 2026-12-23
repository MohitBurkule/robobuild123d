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


def concave(solid, eps=0.02):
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
        if abs(n1.dot(n2)) < 0.95 and solid.is_inside(p + n1 * eps - n2 * eps / 3):
            out.append(e)
    return out


def soften(shape, upright=P.BLEND_UP, rest=P.BLEND):
    """Fillet the inside edges, upright ones first. A set the kernel refuses is halved until only the bad edges are left sharp."""
    solid = one(shape)
    for r, pick in ((upright, lambda e: abs(e.tangent_at(0.5).Z) > 0.99), (rest, lambda e: True)):
        todo = [[e @ 0.5 for e in concave(solid) if pick(e)]]
        while todo:
            mids = todo.pop()
            pool = solid.edges().filter_by(bd.GeomType.LINE)
            edges = [e for e in pool if any((e @ 0.5 - m).length < 0.9 for m in mids)] if mids else []
            if not edges:
                continue
            try:
                trial = solid.fillet(r, edges)
                if not trial.is_valid or len(trial.solids()) != 1:
                    raise ValueError("bad blend")
                solid = trial.solids()[0]
            except Exception:  # noqa: BLE001 - kernel errors have no common type
                if len(mids) > 1:
                    todo += [mids[len(mids) // 2:], mids[:len(mids) // 2]]
    return solid
