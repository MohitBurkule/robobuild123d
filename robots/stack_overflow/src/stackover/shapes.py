"""Drawing helpers for the Stack Overflow parts."""
import math

import build123d as bd

from . import params as P


def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits, in any order."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def rod_along(r, start, direction, length):
    return bd.extrude(bd.Plane(start, z_dir=direction) * bd.Circle(r), length)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    face = bd.make_face(bd.Polyline(*points, close=True)) if isinstance(points, (list, tuple)) else points
    return bd.Pos(min(x0, x1), 0, 0) * bd.extrude(bd.Plane.YZ * face, abs(x1 - x0), dir=(1, 0, 0))


def plan(points, z0, z1, r=0.0):
    """Extrude an (x, y) outline up, corners rounded by r."""
    face = bd.make_face(bd.Polyline(*points, close=True))
    if r:
        face = bd.fillet(face.vertices(), r)
    return bd.Pos(0, 0, z0) * bd.extrude(face, z1 - z0, dir=(0, 0, 1))


def left(part):
    return lambda: one(bd.mirror(part(), bd.Plane.YZ))


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a finished part."""
    s = shape.solids()
    if len(s) != 1:
        raise ValueError(f"part came out as {len(s)} solids: {[(round(k.volume, 2), k.center()) for k in s]}")
    return s[0]


def pit(x0, x1, y0, y1, z0, z1, r=P.SOFT_R):
    """Box-shaped hollow with all its edges rounded: what it leaves behind has round inside corners."""
    box = span(x0, x1, y0, y1, z0, z1)
    return bd.fillet(box.edges(), r)


def hollow(outline, x0, x1, r=P.SOFT_R):
    """Hollow with a (y, z) outline along X, all its edges rounded."""
    face = bd.make_face(bd.Polyline(*outline, close=True)) if isinstance(outline, list) else outline
    body = side_profile(one_face(bd.fillet(face.vertices(), r)), x0, x1)
    ends = body.faces().filter_by(bd.Axis.X)
    return bd.fillet(ends.edges(), 0.85 * r)


def one_face(shape):
    """The single face of a flat outline."""
    f = shape.faces()
    if len(f) != 1:
        raise ValueError(f"outline came out as {len(f)} faces")
    return f[0]


PROBE = 0.03                         # how far off an edge the solid is tested
FLAT = 0.94                          # cosine of the turn that still counts as smooth
KEY_DIGITS = 3


def concave(solid):
    """Straight inside edges: solid on both sides of the corner."""
    owner = {}
    for f in solid.faces():
        for e in f.edges():
            owner.setdefault(tuple(round(c, KEY_DIGITS) for c in (*(e @ 0.5), e.length)), (e, []))[1].append(f)
    out = []
    for e, faces in owner.values():
        if len(faces) == 2 and e.geom_type == bd.GeomType.LINE:
            p = e @ 0.5
            n1, n2 = (f.normal_at(p) for f in faces)
            if n1.dot(n2) < FLAT and solid.is_inside(p + (n1 - n2 / 2) * PROBE):
                out.append(e)
    return out


def soften(solid, r=P.SOFT_R, want=lambda e: True):
    """Round the inside corners, all at once where the kernel can, else in ever smaller groups."""
    solid = one(solid.clean())
    todo = [(e @ 0.5, e % 0.5) for e in concave(solid) if want(e)]
    todo.sort(key=lambda q: (-round(abs(q[1].Z)), q[0].X, q[0].Y, q[0].Z))

    def run(group):
        nonlocal solid
        edges = solid.edges().filter_by(bd.GeomType.LINE)
        picked = []
        for mid, along in group:
            near = [e for e in edges if abs((e % 0.5).dot(along)) > 0.99 and (e @ 0.5 - mid).length < 2 * r]
            if near:
                picked.append(min(near, key=lambda e: (e @ 0.5 - mid).length))
        if not picked:
            return
        try:
            new = solid.fillet(r, picked)
            if new.is_valid and len(new.solids()) == 1:
                solid = new.solids()[0]
                return
        except Exception:  # noqa: BLE001  the kernel raises its own bare errors on a crowded corner
            pass
        if len(group) > 1:
            run(group[:len(group) // 2])
            run(group[len(group) // 2:])

    run(todo)
    return solid


# ------------------------------------------------------------------------------------------------ folded sheet
class Sheet:
    """A flat face of folded sheet: origin, unit vectors along the fold (e), outward from it (o) and the outer normal (n)."""

    def __init__(self, origin, e, o):
        self.p, self.e, self.o = bd.Vector(*origin), bd.Vector(*e).normalized(), bd.Vector(*o).normalized()
        self.n = self.o.cross(self.e)
        self.n = self.n if self.n.Z > 0 else -self.n

    def at(self, u, v, depth=0.0):
        return self.p + self.e * u + self.o * v - self.n * depth

    def uv(self, q):
        d = bd.Vector(*q) - self.p
        return d.dot(self.e), d.dot(self.o)

    def flat(self, outline):
        face = bd.make_face(bd.Polyline(*[self.at(u, v) for u, v in outline], close=True))
        return bd.extrude(face, P.WEDGE_T, dir=-self.n)

    def fold(self, u0, u1, v, angle):
        """Bend at v = const between u0 and u1, turning the sheet away from its outer side; returns (bend solid, next face)."""
        ri, t = P.BEND_R, P.WEDGE_T
        centre = self.at(u0, v, t + ri)

        def ray(r, a):
            return centre + self.n * (r * math.cos(a)) + self.o * (r * math.sin(a))

        ro, half = ri + t, angle / 2
        rim = [bd.ThreePointArc(ray(ro, 0), ray(ro, half), ray(ro, angle)), bd.Line(ray(ro, angle), ray(ri, angle)),
               bd.ThreePointArc(ray(ri, angle), ray(ri, half), ray(ri, 0)), bd.Line(ray(ri, 0), ray(ro, 0))]
        bend = bd.extrude(bd.make_face(rim), u1 - u0, dir=self.e)
        origin = ray(ro, angle) - self.e * u0
        return bend, Sheet(origin, self.e, self.o * math.cos(angle) - self.n * math.sin(angle))
