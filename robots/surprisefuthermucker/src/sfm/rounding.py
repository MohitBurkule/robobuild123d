"""Rounds the inside corners of printed parts by fusing quarter-round fillers in (the kernel's own fillet fails on whole
bodies). Same method as robots/auger_the_top/src/auger/geo.py."""
import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.collections import IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as EdgeFaces
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_IN
from OCP.TopExp import TopExp

EPS = 0.02                              # probe distance beside an edge


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)}: {[round(q.volume, 1) for q in s]}")
    return s[0]


def _probe(solid):
    """Fast point-in-part test: the kernel's classifier, loaded once."""
    classifier = BRepClass3d_SolidClassifier(solid.wrapped)

    def inside(p):
        classifier.Perform(p.to_pnt(), EPS / 10)
        return classifier.State() == TopAbs_IN
    return inside


def _corner_edges(solid, inside):
    """(edge, normals) where the part wraps round the edge by more than 180 deg: notches, not outer edges."""
    table = EdgeFaces()
    TopExp.MapShapesAndAncestors_s(solid.wrapped, TopAbs_EDGE, TopAbs_FACE, table)
    for i in range(1, table.Extent() + 1):
        faces = [bd.Face(f) for f in table.FindFromIndex(i)]
        edge = bd.Edge(table.FindKey(i))
        if len(faces) != 2 or edge.length < 2 * EPS:
            continue
        mid = edge.position_at(0.5)
        n1, n2 = (f.normal_at(mid) for f in faces)
        d = (n1 - n2) * EPS
        if d.length > EPS and inside(mid + d) and inside(mid - d):
            yield edge, n1, n2


def _cove(edge, n1, n2, r):
    """Quarter-round filler along a straight edge between two square faces."""
    a, b = edge.position_at(0), edge.position_at(1)
    plane = bd.Plane(origin=a, x_dir=n1, z_dir=(b - a))
    turn = 1 if plane.y_dir.dot(n2) > 0 else -1      # the box stops where the round runs out into each face
    square = bd.Solid.make_box(r, r, (b - a).length).moved(bd.Location((0, 0 if turn > 0 else -r, 0)))
    round_ = bd.Solid.make_cylinder(r, (b - a).length).moved(bd.Location((r, turn * r, 0)))
    return square.cut(round_).moved(plane.location).solids()


def round_inside(solid, r, wanted=lambda edge: True, clear=()):
    """Quarter-round of radius r in every straight square inside corner that `wanted` picks, except where it would
    grow into a body of `clear` (a bought part) or hang over the end of a narrow face."""
    fill, inside = [], _probe(solid)
    limits = [c.bounding_box() for c in clear]
    for edge, n1, n2 in _corner_edges(solid, inside):
        if edge.geom_type != bd.GeomType.LINE or abs(n1.dot(n2)) > EPS or not wanted(edge):
            continue
        a, b = edge.position_at(0), edge.position_at(1)
        near = [c for c, k in zip(clear, limits)
                if all(max(u, v) + r > lo and min(u, v) - r < hi for u, v, lo, hi in zip(a, b, k.min, k.max))]
        ends = [edge.position_at(t) for t in (0.1, 0.5, 0.9)]
        if not all(inside(p + n * r - m * EPS) for p in ends for n, m in ((n1, n2), (n2, n1))):
            continue
        pieces = _cove(edge, n1, n2, r)
        fill += [q for q in pieces if not any(q.distance_to(c) < EPS for c in near)]
    return one(solid.fuse(*fill)) if fill else solid
