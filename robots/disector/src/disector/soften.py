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
ROUNDS = 1
SHORTEST = 0.4      # left-over slivers of corners are not worth a fillet
BATCH = 8           # fillets between two checks of the mesh
MAX_CHANGE = 0.02   # one chain never changes the volume by more than this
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
        count.update(tuple(sorted(e)) for e in ((a, b), (b, c), (c, a)))
    return all(n == 2 for n in count.values())


def _fillet(solid, edges, r):
    try:
        out = solid.fillet(r, edges)
    except Exception:  # OCC raises many kinds of errors for a fillet that does not fit
        return None
    return out if out.is_valid and abs(out.volume - solid.volume) < MAX_CHANGE * solid.volume else None


def _chains(corners):
    """Midpoints grouped into sets of edges that touch each other: these must be rounded together."""
    groups = []
    for edge, p in corners:
        ends = [edge @ 0, edge @ 1]
        touching = [g for g in groups if any((a - b).length < EPS for a in ends for b in g[1])]
        merged = ([p] + [q for g in touching for q in g[0]], ends + [q for g in touching for q in g[1]])
        groups = [g for g in groups if g not in touching] + [merged]
    return [mids for mids, _ in groups]


def _key(p, radius):
    return round(p.X, 2), round(p.Y, 2), round(p.Z, 2), radius


def _round(solid, queue, refused, batch):
    """Fillet the chains [(midpoints, radius)] of `queue`; one that fails is halved until single edges are left.
    The mesh is checked once per `batch` fillets; a batch that breaks it is done again one by one."""
    done, good, tried = 0, solid, []
    while queue or tried:
        if tried and (len(tried) == batch or not queue):
            if _closed(solid):
                good, tried = solid, []
            elif batch > 1:
                solid, n = _round(good, tried, refused, 1)
                done, good, tried = done - len(tried) + n, solid, []
            else:
                refused.update(_key(p, tried[0][1]) for p in tried[0][0])
                solid, done, tried = good, done - 1, []
            continue
        mids, radius = queue.pop()
        edges = [e for e in solid.edges() if any((e @ 0.5 - q).length < EPS for q in mids)]
        out = _fillet(solid, edges, radius) if edges else None
        if out is not None:
            solid, done, tried = out, done + 1, tried + [(mids, radius)]
        elif len(mids) > 1 and edges:
            half = len(mids) // 2
            queue += [(mids[:half], radius), (mids[half:], radius)]
        elif edges:
            refused.add(_key(mids[0], radius))
            if DEBUG:
                print("sharp", [tuple(round(v, 1) for v in q) for q in mids])
    return solid, done


def _pass(solid, r, upright_r, wanted, refused):
    """One round over all inside corners; returns the solid and how many chains took their fillet.
    `refused` remembers single edges the kernel turned down, so later rounds skip them."""
    corners = [c for c in concave_edges(solid) if c[0].length > SHORTEST and wanted(c[0]) and _key(c[1], r) not in refused]
    upright = [c for c in corners if abs((c[0] % 0.5).Z) > UPRIGHT]
    # upright corners first, then the edges that run round their feet
    feet = [c for c in corners if all(c is not u for u in upright)]
    solid, a = _round(solid, [(mids, upright_r) for mids in _chains(upright)], refused, BATCH)
    solid, b = _round(solid, [(mids, r) for mids in _chains(feet)], refused, BATCH)
    return solid, a + b


def soften(part, r, wanted=lambda edge: True):
    """Fillet every concave edge that is wanted, chain by chain; what cannot take r stays sharp.
    A fillet trims its neighbours, so edges it moved are picked up in another round."""
    solid = max(part.solids(), key=lambda s: s.volume)
    if __import__('os').path.exists('/tmp/w/SHARP'): return bd.Part([solid])  # TEMP
    import time; t0=time.time()  # TEMP
    upright_r, refused = r * UPRIGHT_R, set()
    for _ in range(ROUNDS):
        solid, done = _pass(solid, r, upright_r, wanted, refused)
        print('round',done,len(refused),round(time.time()-t0),flush=True)  # TEMP
        if not done:
            break
        upright_r = r
    return bd.Part([solid])
