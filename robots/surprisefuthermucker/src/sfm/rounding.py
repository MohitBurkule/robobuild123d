"""Rounds the inside corners of printed parts."""
import os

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


GROW = 2 ** 0.5 - 1                     # a square corner clears a round of radius r once it stands GROW * r off the edge
REFUSED = []                            # inside corners the kernel would not round, for inspection


def _survives(body, r, edges):
    """Try the fillet in a child process first: on some corner sets the kernel does not refuse, it crashes."""
    pid = os.fork()
    if pid == 0:
        code = 1
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
            out = body.fillet(r, edges)
            code = 0 if out.is_valid and len(out.solids()) == 1 else 1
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

    def run(body, keys):
        now = [e for e in body.edges() if any(e.distance_to(bd.Vector(*k)) < EPS / 4 for k in keys)]
        if not now:
            return body
        if _survives(body, r, now):
            return body.fillet(r, now).solids()[0]
        if len(keys) == 1:
            REFUSED.append(keys[0])
            return body
        half = len(keys) // 2
        return run(run(body, keys[:half]), keys[half:])

    for upright in (True, False):       # wall corners first, then along the floors: the kernel copes better that way round
        free = [key(e) for e, _, _ in _corner_edges(solid, _probe(solid))
                if (abs((e % 0.5).Z) > 1 - EPS) == upright and not any(e.distance_to(c) < GROW * r for c in clear)]
        solid = run(solid, free)
    return solid
