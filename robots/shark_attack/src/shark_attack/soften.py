"""Round the concave corners of printed parts that sit in a load path."""
from collections import Counter

import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN

DEBUG = False       # print what stays sharp
EPS = 0.02          # probe distance beside an edge
MESH_TOL = 0.05
UPRIGHT = 0.99
UPRIGHT_R = 1.25    # upright corners rounder than the feet: equal radii meet in a degenerate patch
RETRY = (1.0, 1.35, 0.95)   # radii tried again for corners that failed, last one first
MIN_SINE = 0.3      # faces flatter than this to each other are not a corner


def concave_edges(solid):
    """[(edge, midpoint)] of the inside corners of a solid."""
    sides = {}
    for face in solid.faces():
        for edge in face.edges():
            sides.setdefault(hash(edge), (edge, []))[1].append(face)
    probe = BRepClass3d_SolidClassifier(solid.wrapped)
    out = []
    for edge, faces in sides.values():
        if len(faces) != 2:
            continue
        p = edge @ 0.5
        a, b = (f.normal_at(p) for f in faces)
        if a.cross(b).length < MIN_SINE:
            continue
        probe.Perform((p + (a - b).normalized() * EPS).to_pnt(), EPS / 100)
        if probe.State() == TopAbs_IN:
            out.append((edge, p))
    return out


def _closed(solid):
    """The solid's mesh has every edge shared by exactly two triangles."""
    points, faces = solid.tessellate(MESH_TOL)
    index = {}
    ids = [index.setdefault(tuple(round(v, 5) for v in p), len(index)) for p in points]
    count = Counter()
    for f in faces:
        a, b, c = (ids[i] for i in f)
        if len({a, b, c}) < 3:       # collapsed to a line at the pole of a patch
            continue
        count.update(tuple(sorted(e)) for e in ((a, b), (b, c), (c, a)))
    return all(n == 2 for n in count.values())


def _fillet(solid, edges, r):
    try:
        out = solid.fillet(r, edges)
        return out if out.is_valid and out.volume > 0 and _closed(out) else None
    except Exception:  # OCC raises many kinds of errors for a fillet that does not fit
        return None


def _chains(corners):
    """Midpoints grouped into sets of edges that touch each other: these must be rounded together."""
    groups = []
    for edge, p in corners:
        ends = [edge @ 0, edge @ 1]
        touching = [g for g in groups if any((a - b).length < EPS for a in ends for b in g[1])]
        merged = ([p] + [q for g in touching for q in g[0]], ends + [q for g in touching for q in g[1]])
        groups = [g for g in groups if g not in touching] + [merged]
    return [mids for mids, _ in groups]


def soften(part, r, wanted=lambda p: True):
    """Fillet every concave edge whose midpoint is wanted, chain by chain; what cannot take r stays sharp."""
    solid = max(part.solids(), key=lambda s: s.volume)
    corners = [c for c in concave_edges(solid) if wanted(c[1])]
    upright = [c for c in corners if abs((c[0] % 0.5).Z) > UPRIGHT]
    # upright corners first, then the edges that run round their feet
    feet = [c for c in corners if all(c is not u for u in upright)]
    queue = [(mids, r) for mids in _chains(feet)] + [(mids, r * UPRIGHT_R) for mids in _chains(upright)]
    failed, second = [], False
    while queue or (failed and not second):
        if not queue:       # corners that did not fit at first may do so beside the finished ones
            queue, failed, second = [(m, q * f) for m, q in failed for f in RETRY], [], True
        mids, radius = queue.pop()
        edges = [e for e, p in concave_edges(solid) if any((p - q).length < EPS for q in mids)]
        out = _fillet(solid, edges, radius) if edges else None
        if out is not None:
            solid = out
        elif len(mids) > 1 and edges:
            half = len(mids) // 2
            queue += [(mids[:half], radius), (mids[half:], radius)]
        elif edges:
            failed.append((mids, radius))
            if DEBUG and second:
                print("sharp", radius, [tuple(round(v, 1) for v in q) for q in mids])
    return bd.Part([solid])
