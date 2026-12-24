"""Round the inside corners of printed parts, where a sharp notch would start a crack. One module for every robot.

    from robot.cad.rounding import at_mid, soften
    tub = soften(tub, P.FIL, at_mid(lambda p: p.Z > P.FLOOR_Z))

  soften(part, r, pick)      corners that touch are filleted together; a chain the kernel refuses is halved until only the
                             impossible edges stay sharp. The default choice.
  round_inside(part, r)      corners along the print axis first, then the rest; soften_closed() also tries slightly larger
                             radii until the mesh of the part closes.
  ease(solid, radii, pick)   edge by edge, each with the first of `radii` that gives a clean solid.
  ease_many(solid, radii)    the same for parts with a hundred corners: whole groups at once.
  blend(part, r, pick)       edge by edge, longest first, all corners looked up again after each fillet.
  rounded(cutter, r)         a pocket cutter with its own edges rounded.
  round_notches(sketch, r)   corners of a sketch, one by one; soften_plan(sketch, r) all of a face at once.

`pick(edge)` chooses the edges. Helpers that build one: `at_mid`, `somewhere`, `everywhere` (from a test on points),
`near` (within reach of some spots), `along` (straight edges parallel to an axis).
`checks` are extra tests `check(before, after)` a fillet has to pass beside being one valid solid: `closed_mesh()`,
`no_new_slivers`, `watertight`, `fills`, `steady`.

An inside corner is an edge whose two faces turn towards each other by more than `min_turn` degrees with material
between them.
"""

from __future__ import annotations

import math
from collections import Counter

import build123d as bd
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN

ROUND = True          # False turns soften() off for quick shape work
PROBE = 0.02          # mm, how far beside an edge the material is sampled
SAME = 0.02           # mm, two points this close are one
MOVED = 2.0           # mm, how far a neighbour's fillet may move the middle of an edge, see ease(together=True)
MIN_TURN = 17.5       # degrees, faces flatter than this to each other are not a corner
NOTCH_TURN = 44.0     # degrees, the same where shallow bends are to stay
CLOSED_TURN = 37.0    # degrees, the same in soften_closed()
BLEND_TURN = 25.0     # degrees, the same in blend()
UPRIGHT = 0.99        # |cos| of an edge that counts as parallel to an axis
STEEP = 0.95          # the same for the upright corners of ease()
UPRIGHT_R = 1.25      # upright corners rounder than the edges round their feet: equal radii meet in a degenerate patch
AXIS_R = 1.15         # the same in ease() and round_inside()
SAMPLES = 12          # steps along an edge for somewhere() and everywhere()
SLIVER = 0.06         # mm, an edge shorter than this is a leftover no slicer or mesher handles well
MAX_CHANGE = 0.2      # share of the volume a fillet may change, see steady()
NUDGES = 1.0, 1.03, 1.06, 1.1, 1.15   # factors on the radius soften_closed() goes through
EDGE_NUDGES = 1.0, 1.07, 1.2          # the same for a single edge in soften_strict()
SHIFT = 0.6           # share of r the middle of an edge may have moved in soften_closed()
NOTCH_FULL = 0.6      # share of a full turn filled with material at a corner soften_plan() rounds
RING, RING_R = 24, 0.05   # points on, and radius of, the ring round a sketch corner


# ---------------------------------------------------------------------------- which edges
def at_mid(where):
    """Edges whose middle satisfies `where(point)`."""
    return lambda e: where(e @ 0.5)


def somewhere(where):
    """Edges with at least one point that satisfies `where(point)`."""
    return lambda e: any(where(e @ (k / SAMPLES)) for k in range(SAMPLES + 1))


def everywhere(where):
    """Edges that satisfy `where(point)` all along."""
    return lambda e: all(where(e @ (k / SAMPLES)) for k in range(SAMPLES + 1))


def near(spots, reach):
    """Edges within `reach` of any (x, y, z) spot."""
    return lambda e: any(e.distance_to(bd.Vector(*s)) < reach for s in spots)


def along(axis="Z", where=None, straight=True):
    """Edges parallel to the axis "X", "Y" or "Z" (and whose middle satisfies `where(point)`). With `straight=False` also
    curves that run along the axis at their start and middle, such as a full circle."""
    def pick(e):
        parallel = all(abs(getattr(e % t, axis)) > UPRIGHT for t in (0, 0.5))
        return parallel and (not straight or e.geom_type == bd.GeomType.LINE) and (where is None or where(e @ 0.5))
    return pick


def _upright(edge):
    return abs((edge % 0.5).Z) > UPRIGHT


def inside_edges(solid, pick=None, min_turn=MIN_TURN):
    """The edges of `solid` that are inside corners and that `pick` accepts."""
    sides = {}
    for face in solid.faces():
        for edge in face.edges():
            sides.setdefault(hash(edge), (edge, []))[1].append(face)
    probe, out = BRepClass3d_SolidClassifier(solid.wrapped), []
    for edge, faces in sides.values():
        if len(faces) != 2 or not (pick is None or pick(edge)):
            continue
        p = edge @ 0.5
        a, b = (f.normal_at(p) for f in faces)
        if a.get_angle(b) < min_turn:
            continue
        probe.Perform((p + (a - b).normalized() * PROBE).to_pnt(), PROBE / 100)
        if probe.State() == TopAbs_IN:
            out.append(edge)
    return out


def chains(edges, newest_first=True):
    """Middles of the edges, grouped by shared ends: corners that meet only round together. Points, not edges, because
    every fillet gives the edges beside it a new identity. `newest_first`: the edge found last leads its chain."""
    groups = []
    for edge in edges:
        ends = [edge @ 0, edge @ 1]
        touching = [g for g in groups if any((a - b).length < SAME for a in ends for b in g[1])]
        mids = [q for g in touching for q in g[0]]
        merged = ([edge @ 0.5, *mids] if newest_first else [*mids, edge @ 0.5], ends + [q for g in touching for q in g[1]])
        groups = [g for g in groups if g not in touching] + [merged]
    return [mids for mids, _ in groups]


# ---------------------------------------------------------------------------- one fillet, checked
def closed_mesh(tolerance=0.05, angle=0.1, poles_ok=False):
    """Check: every edge of the triangle mesh is shared by exactly two triangles (OCC can call an open fillet valid).
    `poles_ok` forgives triangles collapsed to a line at the pole of a patch."""
    def check(_, solid):
        points, triangles = solid.tessellate(tolerance, angle)
        index, count = {}, Counter()
        ids = [index.setdefault(tuple(round(v, 5) for v in p), len(index)) for p in points]
        for t in triangles:
            a, b, c = (ids[i] for i in t)
            if poles_ok and len({a, b, c}) < 3:
                continue
            count.update(tuple(sorted(e)) for e in ((a, b), (b, c), (c, a)))
        return all(n == 2 for n in count.values())
    return check


def combined(body, tool, cut=False, reaches=(0.0, 1e-5, 1e-4, 1e-3), poles_ok=False):
    """body + tool, or body - tool with `cut`. Faces that nearly lie on each other can leave an open mesh or nothing at all: then the
    boolean is done again and takes faces within the next of `reaches` for one. The plain result if none closes. `poles_ok` as in closed_mesh, for tools with ball corners."""
    check, first = closed_mesh(poles_ok=poles_ok), None
    for reach in reaches:
        operation = BRepAlgoAPI_Cut() if cut else BRepAlgoAPI_Fuse()
        operation.SetFuzzyValue(reach)
        new = body._bool_op([body], tool.solids(), operation).clean()       # cut() of build123d takes no tolerance
        first = first or new
        if len(new.solids()) == 1 and check(body, new.solids()[0]) and sound(new.solids()[0]):
            return new.solids()[0]
    return first


def sound(solid, share=1e-3):
    """Whether the kernel's volume is that of the mesh; a face lost or counted twice shows here, not in is_valid."""
    points, triangles = solid.tessellate(0.02, 0.1)
    mesh = sum(points[a].dot(points[b].cross(points[c])) for a, b, c in triangles) / 6
    return abs(mesh - solid.volume) < share * solid.volume


def watertight(_, solid):
    """Check: the verifier's own mesh of the solid is closed."""
    import trimesh  # noqa: PLC0415 - heavy imports, only for robots that ask for it

    from robot import geom  # noqa: PLC0415

    return trimesh.Trimesh(*geom.tessellate(solid, geom.FINE)).is_watertight


def no_new_slivers(before, after):
    """Check: the fillet leaves no tiny edges that were not there."""
    return _slivers(after) <= _slivers(before)


def _slivers(solid):
    return sum(e.length < SLIVER for e in solid.edges())


def fills(before, after):
    """Check: filling a corner adds material; a result that lost some is broken, valid or not."""
    return after.volume > before.volume


def no_points(_, solid, least=1e-5):
    """Check: no edge has shrunk to a point; the kernel cannot measure along such an edge afterwards."""
    return min(e.length for e in solid.edges()) > least


def steady(before, after):
    """Check: a fillet is a small change; the kernel can swallow a boss and call the result valid."""
    return abs(after.volume - before.volume) < MAX_CHANGE * before.volume


def fillet_at(solid, mids, r, reach=SAME, checks=()):
    """`solid` with the edges whose middles are nearest to `mids` (and within `reach`) filleted, or None if that fails."""
    edges = [(e, e @ 0.5) for e in solid.edges()]
    picked = set()
    for m in mids:
        gap, i = min((((p - m).length, i) for i, (_, p) in enumerate(edges)))
        if gap < reach:
            picked.add(i)
    if not picked:
        return None
    try:
        new = solid.fillet(r, [edges[i][0] for i in sorted(picked)])
        if not new.is_valid or len(new.solids()) != 1:
            return None
        new = new.solids()[0]
        return new if new.volume > 0 and all(check(solid, new) for check in checks) else None
    except Exception:  # noqa: BLE001 - OCC raises many kinds of errors for a fillet that does not fit
        return None


def _halving(solid, groups, latest_first=False, nudges=(1.0,), **how):
    """Fillet each (mids, r) group; halve a refused one, try a single edge with r times each of `nudges`.
    -> solid, number of fillets made, refused [(mid, r)]."""
    queue, done, refused = list(groups), 0, []
    while queue:
        mids, r = queue.pop(0)
        tries = (fillet_at(solid, mids, r * f, **how) for f in (nudges if len(mids) == 1 else (1.0,)))
        new = next((s for s in tries if s is not None), None)
        if new is not None:
            solid, done = new, done + 1
        elif len(mids) > 1:
            half = len(mids) // 2
            halves = [(mids[:half], r), (mids[half:], r)]
            queue[:0] = halves[::-1] if latest_first else halves
        else:
            refused.append((mids[0], r))
    return solid, done, refused


def _key(mid, r):
    return *(round(v, 2) for v in mid), round(r, 6)


# ---------------------------------------------------------------------------- solids
def soften(part, r, pick=None, *, upright=UPRIGHT_R, refind=False, passes=1, shrink=0.0, nudges=(1.0,), retry=(), order="last",
           min_turn=MIN_TURN, reach=SAME, checks=(closed_mesh(),)):
    """Fillet every picked inside corner of the largest solid, chain by chain; what cannot take the radius stays sharp.

    upright        upright corners go first, with this times the radius; None treats all corners alike
    refind         look up the other corners again once the upright ones are round (they got shorter)
    passes         repeat, for corners a neighbour's fillet has moved; each pass `shrink` (a share of r) smaller
    nudges         factors on the radius tried on a single edge
    retry          factors on the radius tried at the end of a pass on single edges that refused
    order          of the chains: "last" found first, "first" found first, or "longest" first
    """
    solid = max(part.solids(), key=lambda s: s.volume)
    if not ROUND:
        return bd.Part([solid])
    if upright is None:
        stages = [[(lambda e: True, 1.0)]]
    else:
        stages = [[(_upright, upright)], [(lambda e: not _upright(e), 1.0)]]
        stages = stages if refind else [stages[0] + stages[1]]
    how, known = {"reach": reach, "checks": checks}, set()
    for k in range(passes):
        made = 0
        for stage in stages:
            corners, groups = inside_edges(solid, pick, min_turn), []
            for kind, factor in stage:
                radius = r * factor * (1 - k * shrink)
                found = chains([e for e in corners if kind(e)], order != "first")
                found = [mids for mids in found if any(_key(m, radius) not in known for m in mids)]
                if order == "longest":
                    found.sort(key=len, reverse=True)
                elif order == "last":
                    found.reverse()
                groups += [(mids, radius) for mids in found]
            solid, done, refused = _halving(solid, groups, order == "last", nudges, **how)
            made += done
            for mid, radius in reversed(refused):
                again = (fillet_at(solid, [mid], radius * f, **how) for f in retry)
                new = next((s for s in again if s is not None), None)
                if new is None:
                    known.add(_key(mid, radius))
                else:
                    solid, made = new, made + 1
        if not made and not shrink:
            break
    return bd.Part([solid])


def soften_chains(solid, r, pick=None, **options):
    """soften() without a pass of its own for the upright corners: every chain in turn, the longest first."""
    options = {"order": "longest", "checks": (), **options}
    return soften(solid, r, pick, upright=None, **options)


def soften_strict(solid, r, pick=None):
    """soften_chains() that keeps the verifier's mesh closed and looks three times; single edges are also tried rounder."""
    return _one(soften_chains(solid, r, pick, order="first", passes=3, nudges=EDGE_NUDGES, min_turn=NOTCH_TURN, reach=r,
                              checks=(watertight,)))


def round_inside(solid, r, *, r_along=None, axis="Z", where=None, straight=True, **options):
    """The inside corners along `axis` with `r_along` (default: a little rounder than r), then all that are left with `r`:
    three equal fillets would meet in a sphere patch. `where(point)` picks, `straight` as in along(); `options` go to
    soften()."""
    solid = soften_chains(solid, r_along or r * AXIS_R, along(axis, where, straight), **options)
    return soften_chains(solid, r, at_mid(where) if where else None, **options)


def soften_closed(solid, r, axis="Z", *, passes=1, nudges=NUDGES):
    """round_inside() with the first radius near `r` that leaves the whole part with a closed mesh; else the part as it was."""
    for nudge in nudges:
        out = round_inside(solid, r * nudge, axis=axis, straight=False, passes=passes, min_turn=CLOSED_TURN,
                           reach=SHIFT * r * nudge, checks=(steady,))
        if watertight(solid, out):
            return _one(out)
    return solid


def ease(solid, radii, pick=None, *, together=False, upright=None, passes=1, min_turn=MIN_TURN, checks=()):
    """Fillet the picked inside corners one by one, each with the first of `radii` that works; the rest stay sharp.

    together   first try all of them in one fillet, for corners that meet; then an edge shortened by its neighbour's fillet
               still counts as the same edge
    upright    upright corners go first, with this times the radius
    passes     repeat while something changes, for corners a neighbour's fillet has moved
    """
    solid = _one(solid)
    how = {"reach": MOVED if together else SAME, "checks": checks}
    for _ in range(passes):
        start, edges = solid, inside_edges(solid, pick, min_turn)
        if together:
            for r in radii:
                new = fillet_at(solid, [e @ 0.5 for e in edges], r, **how)
                if new is not None:
                    return new
        if upright:
            edges.sort(key=lambda e: -abs((e % 0.5).Z))
        for edge in edges:
            if not together and edge not in solid.edges():
                continue        # changed by a neighbour's fillet: the next pass looks at it again
            mid, factor = edge @ 0.5, upright if upright and abs((edge % 0.5).Z) > STEEP else 1.0
            tries = (fillet_at(solid, [mid], r * factor, **how) for r in radii)
            solid = next((s for s in tries if s is not None), solid)
        if solid is start:
            break
    return solid


def ease_many(solid, radii, pick=None, *, min_turn=MIN_TURN, reach=SAME, checks=()):
    """ease() for parts with a hundred corners: all at once, a refused group halved, then the next radius on what is left."""
    solid = _one(solid)
    for r in radii:
        edges = sorted(inside_edges(solid, pick, min_turn), key=lambda e: -abs((e % 0.5).Z))
        solid = _halving(solid, [([e @ 0.5 for e in edges], r)] if edges else [], reach=reach, checks=checks)[0]
    return solid


def coves(solid, r, pick=None, *, min_turn=MIN_TURN, checks=()):
    """Fill the straight inside corners between flat faces that no fillet would round, each with a bar of the same section."""
    for edge in inside_edges(_one(solid), pick, min_turn):
        faces = [f for f in solid.faces() if any(edge.is_same(e) for e in f.edges())]
        if edge.geom_type != bd.GeomType.LINE or len(faces) != 2 or any(f.geom_type != bd.GeomType.PLANE for f in faces):
            continue
        p, along = edge @ 0, edge % 0
        a, b = (f.normal_at(edge @ 0.5) for f in faces)
        turn = math.radians(a.get_angle(b))
        way = (a + b).normalized()                                      # from the corner to the middle of the arc
        foot, high = r * math.tan(turn / 2), r / math.cos(turn / 2)
        sides = [(n - m * a.dot(b)).normalized() * foot for n, m in ((a, b), (b, a))]
        arc = bd.ThreePointArc(p + sides[0], p + way * (high - r), p + sides[1])
        root = p - way * PROBE
        bar = bd.make_face([arc, bd.Line(arc @ 1, root), bd.Line(root, arc @ 0)])
        new = solid + bd.extrude(bar, edge.length, dir=along)
        if len(new.solids()) == 1 and all(check(solid, new.solids()[0]) for check in checks):
            solid = new.solids()[0]
    return solid


def blend(part, r, pick=None, *, min_turn=BLEND_TURN, checks=()):
    """Fillet the picked inside corners longer than `r` one at a time, longest first, looking again after each."""
    part, tried = _one(part), set()
    while True:
        edges = [e for e in inside_edges(part, pick, min_turn) if e.length >= r and _key(e @ 0.5, r) not in tried]
        for edge in sorted(edges, key=lambda e: -e.length):
            tried.add(_key(edge @ 0.5, r))
            new = fillet_at(part, [edge @ 0.5], r, checks=checks)
            if new is not None:
                part = new
                break
        else:
            return part


def rounded(cutter, r, *, skip_top=False, floor_only=False):
    """A cutter with its edges rounded, so the pocket it leaves has no sharp inside corner. `skip_top` leaves the edges of
    its top face, `floor_only` rounds those of its bottom face alone. If one edge spoils the set, those that work."""
    box = cutter.bounding_box()

    def wanted(e):
        z = [v.Z for v in e.vertices()]
        return not (floor_only and max(z) >= box.min.Z + SAME) and not (skip_top and min(z) > box.max.Z - SAME)
    edges = [e for e in cutter.edges() if wanted(e)]
    try:
        return cutter.fillet(r, edges)
    except ValueError:
        for mid in [e @ 0.5 for e in edges]:
            cutter = fillet_at(cutter, [mid], r, reach=math.inf) or cutter
        return cutter


def _one(shape):
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"a printed part must be one solid, got {len(solids)}")
    return solids[0]


# ---------------------------------------------------------------------------- sketches
def _is_notch(sketch, vertex, full=0.5):
    """More than the share `full` of a small ring round the corner is material."""
    ring = [bd.Vector(vertex) + bd.Vector(RING_R, 0).rotate(bd.Axis.Z, 360 * i / RING) for i in range(RING)]
    return sum(any(f.is_inside(q) for f in sketch.faces()) for q in ring) > RING * full


def round_notches(sketch, r, notch=True):
    """Round the inside corners of a sketch (or, with notch=False, its outside corners); a corner too tight for r stays."""
    for p in [bd.Vector(v) for v in sketch.vertices() if _is_notch(sketch, v) == notch]:
        v = min(sketch.vertices(), key=lambda v: (bd.Vector(v) - p).length)
        try:
            out = bd.fillet([v], r)
        except Exception:  # noqa: BLE001 - neighbour corner too close
            continue
        sketch = out if out.area > 0 else sketch
    return sketch


def soften_plan(sketch, r):
    """The inside corners of every face of a sketch rounded in one go, holes included."""
    for face in sketch.faces():
        notches = [v for v in face.vertices() if _is_notch(face, v, NOTCH_FULL)]
        sketch = bd.fillet(notches, r) if notches else sketch
    return sketch
