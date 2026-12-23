"""Small build123d helpers shared by the part modules."""

import build123d as bd
from OCP.collections import IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as EdgeFaces
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_IN
from OCP.TopExp import TopExp

EPS = 0.02                              # probe distance beside an edge
SINK = 0.05                             # how deep a filler reaches into the walls it joins


def box(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box from its bounds (either order)."""
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def span(mid, width):
    """(low, high) of a width centred on mid."""
    return mid - width / 2, mid + width / 2


def cyl(r, length, at, axis):
    return bd.Solid.make_cylinder(r, length, bd.Plane(origin=at, z_dir=axis))


def cyl_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return cyl(r, x1 - x0, (x0, y, z), (1, 0, 0))


def _inside_corners(face, points):
    """Vertices of `face` where the outline turns against its winding."""
    n = len(points)
    turn = []
    for i, (y, z) in enumerate(points):
        (ay, az), (by, bz) = points[i - 1], points[(i + 1) % n]
        turn.append((y - ay) * (bz - z) - (z - az) * (by - y))
    area = sum(points[i - 1][0] * points[i][1] - points[i][0] * points[i - 1][1] for i in range(n))
    inner = [points[i] for i in range(n) if turn[i] * area < -1e-9]
    return [v for v in face.vertices() if any(abs(v.Y - y) + abs(v.Z - z) < 1e-6 for y, z in inner)]


def slab_x(points, x0, x1, fillet=0.0, inside_only=False):
    """(y, z) outline extruded from x0 to x1, its corners (or just the inside ones) rounded by `fillet`."""
    x0, x1 = sorted((x0, x1))
    face = bd.make_face(bd.Polyline(*[(0.0, y, z) for y, z in points], close=True)).faces()[0]
    if fillet:
        face = face.fillet_2d(fillet, _inside_corners(face, points) if inside_only else face.vertices())
    if face.normal_at().X < 0:
        face = -face
    return bd.Solid.extrude(face, bd.Vector(x1 - x0, 0, 0)).moved(bd.Location((x0, 0, 0)))


def stadium_x(y0, y1, z, r, x0, x1):
    """Rounded bar in the YZ plane between two end centres."""
    return cyl_x(r, x0, x1, y0, z).fuse(cyl_x(r, x0, x1, y1, z), box(x0, x1, y0, y1, z - r, z + r)).clean()


def mirrored(solid):
    return solid.mirror(bd.Plane.YZ)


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
    square = bd.Solid.make_box(r + SINK, r + SINK, (b - a).length).moved(bd.Location((-SINK, -SINK if turn > 0 else -r, 0)))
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
        fill += [q for q in pieces if not any(q.distance_to(c) < SINK for c in near)]
    return one(solid.fuse(*fill)) if fill else solid
