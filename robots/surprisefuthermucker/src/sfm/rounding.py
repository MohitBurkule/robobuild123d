"""Rounds the inside corners of printed parts."""
import os
import signal

import build123d as bd
import numpy as np
import trimesh
from OCP.BRep import BRep_Tool
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.collections import IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as EdgeFaces
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_IN, TopAbs_REVERSED
from OCP.TopExp import TopExp
from OCP.TopLoc import TopLoc_Location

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


GROW = 2 ** 0.5 - 1                     # a square corner clears a round of radius r once it stands GROW * r off the edge
STEP = 0.1                              # sampling along an edge
MESH, MESH_ANGLE = 0.02, 0.3            # mesh tolerances of the soundness test
PATIENCE = 60                           # seconds a kernel step may take
REFUSED = []                            # inside corners the kernel would not round, for inspection


def _cove(a, b, n1, n2, r):
    """Quarter-round filler from a to b along the corner of two square faces."""
    plane = bd.Plane(origin=a, x_dir=n1, z_dir=(b - a))
    turn = 1 if plane.y_dir.dot(n2) > 0 else -1      # the box stops where the round runs out into each face
    square = bd.Solid.make_box(r, r, (b - a).length).moved(bd.Location((0, 0 if turn > 0 else -r, 0)))
    round_ = bd.Solid.make_cylinder(r, (b - a).length).moved(bd.Location((r, turn * r, 0)))
    return square.cut(round_).moved(plane.location).solids()


def _held(edge, n1, n2, r, inside):
    """(a, b) of the longest stretch of the edge where both faces are wide enough to carry a round of radius r, or None."""
    best, run = [], []
    n = int(edge.length / STEP) + 4
    for i in range(n + 1):
        p = edge.position_at(min(max(i / n, EPS / edge.length), 1 - EPS / edge.length))      # just inside either end
        run = run + [i] if inside(p + n1 * r - n2 * EPS) and inside(p + n2 * r - n1 * EPS) else []
        best = max(best, run, key=len)
    return (edge.position_at(best[0] / n), edge.position_at(best[-1] / n)) if len(best) > 2 else None


def _filled(solid, k, r, clear):
    """Second way for a corner the kernel would not fillet: fuse a quarter-round filler in (as robots/auger_the_top does)."""
    inside = _probe(solid)
    for edge, n1, n2 in _corner_edges(solid, inside):
        if edge.distance_to(bd.Vector(*k)) > EPS / 4 or edge.geom_type != bd.GeomType.LINE or abs(n1.dot(n2)) > EPS:
            continue
        ends = _held(edge, n1, n2, r, inside)
        if ends:
            out = solid.fuse(*_cove(*ends, n1, n2, r)).clean()       # not in the child: booleans want the thread pool
            if _survives(lambda: out):
                return out.solids()[0]
    REFUSED.append(k)
    return solid


def _blocked(edge, n1, n2, r, clear):
    """True when the round would grow into one of the bodies in `clear`."""
    if edge.geom_type == bd.GeomType.LINE and abs(n1.dot(n2)) < EPS:
        return any(q.distance_to(c) < EPS for q in _cove(edge @ 0, edge @ 1, n1, n2, r) for c in clear)
    return any(edge.distance_to(c) < GROW * r for c in clear)


def _smooth(a, b):
    """True when two edges run into each other without a kink: a fillet on one then runs on along the other."""
    for s in (0, 1):
        for t in (0, 1):
            if (a @ s - b @ t).length < EPS / 4 and abs((a % s).dot(b % t)) > 1 - EPS / 10:
                return True
    return False


def _chained(edges, seeds):
    """The edges a fillet on any of `seeds` would run along."""
    reached, rest = list(seeds), [e for e in edges if e not in seeds]
    for a in reached:                                    # grows while it is walked
        hit = [b for b in rest if _smooth(a, b)]
        reached += hit
        rest = [b for b in rest if b not in hit]
    return reached


def _mesh(solid):
    """Mesh made on one thread: the kernel's thread pool does not live on in a forked child."""
    BRepMesh_IncrementalMesh(solid.wrapped, MESH, False, MESH_ANGLE, False)
    points, triangles = [], []
    for face in solid.faces():
        place = TopLoc_Location()
        part = BRep_Tool.Triangulation_s(face.wrapped, place)
        base = len(points) - 1                           # the kernel counts from 1
        move = place.Transformation()
        points += [part.Node(i).Transformed(move).Coord() for i in range(1, part.NbNodes() + 1)]
        corners = [part.Triangle(i).Get() for i in range(1, part.NbTriangles() + 1)]
        turn = -1 if face.wrapped.Orientation() == TopAbs_REVERSED else 1
        triangles += [[base + c for c in t][::turn] for t in corners]
    unique, index = np.unique(np.round(points, 4), axis=0, return_inverse=True)       # faces share their border points
    mesh = trimesh.Trimesh(unique, index.ravel()[np.array(triangles)], process=False)
    mesh.update_faces(mesh.nondegenerate_faces())
    return mesh


def _sound(shape):
    """One valid solid whose mesh is closed and holds the volume the kernel claims: `is_valid` alone lets broken ones by."""
    solids = shape.solids()
    if not shape.is_valid or len(solids) != 1:
        return False
    mesh = _mesh(solids[0])
    return mesh.is_watertight and abs(mesh.volume / solids[0].volume - 1) < EPS / 4


def _survives(make):
    """Try a kernel step in a child process first: on some corner sets it does not refuse, it crashes or hangs."""
    pid = os.fork()
    if pid == 0:
        code = 1
        try:
            signal.signal(signal.SIGALRM, signal.SIG_DFL)
            signal.alarm(PATIENCE)
            os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
            code = 0 if _sound(make()) else 1
        except Exception:  # noqa: BLE001 - kernel refusal
            pass
        finally:
            os._exit(code)
    return os.waitpid(pid, 0)[1] == 0


def round_inside(solid, r, clear=()):
    """Fillet every inside corner at r, except those a body of `clear` sits in. A set the kernel refuses is halved and
    tried again (method of robots/nightwish)."""
    def key(edge):
        return tuple(edge @ 0.5)

    def run(body, keys, refused):
        now = [e for e in body.edges() if any(e.distance_to(bd.Vector(*k)) < EPS / 4 for k in keys)]
        if not now:
            return body
        if _survives(lambda: body.fillet(r, now)):
            return body.fillet(r, now).solids()[0]
        if len(keys) == 1:
            refused.append(keys[0])
            return body
        half = len(keys) // 2
        return run(run(body, keys[:half], refused), keys[half:], refused)

    for upright in (True, False):       # wall corners first, then along the floors: the kernel copes better that way round
        corners = [c for c in _corner_edges(solid, _probe(solid)) if (abs((c[0] % 0.5).Z) > 1 - EPS) == upright]
        taken = [e for e, n1, n2 in corners if _blocked(e, n1, n2, r, clear)]
        chain = _chained([e for e, *_ in corners], taken)
        refused = [key(e) for e in chain if e not in taken]            # these get a filler, which stops where it should
        solid = run(solid, [key(e) for e, *_ in corners if e not in chain], refused)
        for k in refused:
            solid = _filled(solid, k, r, clear)
    return solid
