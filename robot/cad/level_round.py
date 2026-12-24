"""Rounds the upright inside corners of a body made of upright walls, posts and pockets, level by level in the plan.

A tub with many posts of different heights has corners where the kernel's 3D fillets fail or eat a wall. Its plan has none of
that trouble: every level between two heights is cut, its plan grown and shrunk by the radius (a closing), and the levels are
stacked again. Gaps narrower than twice the radius fill up. Sides must be upright; slopes belong in a later cut.
"""
import itertools
import math

import build123d as bd
from shapely import set_precision
from shapely.geometry import Polygon
from shapely.ops import unary_union

from robot.cad.rounding import closed_mesh

NUDGES = 1.0, 1.01, 1.03, 1.06     # factors on the radius: some fuses fail at one radius and hold at the next
GRID = 1e-6          # mm, plan points are kept on this grid, so that walls of two levels fall on each other
ARC_STEP = 3.0       # degrees between the samples of a curved edge
CHORD = 1.2 * (1 - math.cos(math.radians(ARC_STEP / 2)))     # share of the radius: points this near to a circle belong to it
SLIVER = 0.06        # mm, a line shorter than this is given to its neighbour
MAX_BEND = 8.0       # degrees between two pieces of an arc
LONGER = 1.2         # an arc's samples are at most this much farther apart than the next ones
MIN_ARC = 4          # points that make an arc
SPECK = 0.004        # share of the radius squared; smaller fills are leftovers of the sampling
REACHES = 1e-3, 1e-4      # mm, within this the fuse takes two faces for one; the first that closes the mesh is used
PLACES = 3           # digits of the centre and radius of an arc that was drawn
SAME = 1e-4          # mm, a corner of one level this near to one of another level is that corner
LOST = 1e-3          # share of the volume a good stack may lose; a failed fuse drops whole levels without a word
JOIN = 1e-3          # mm, plan points nearer than this are one


def heights(body):
    """The heights at which flat level faces of the body lie."""
    zs = sorted(f.center().Z for f in body.faces() if f.geom_type == bd.GeomType.PLANE and abs(f.normal_at().Z) > 1 - GRID)
    return [z for k, z in enumerate(zs) if not k or z - zs[k - 1] > JOIN]


def _ring(wire):
    pts = []
    for e in wire.order_edges():
        turn = 0.0 if e.geom_type == bd.GeomType.LINE else e.length / max(e.radius if e.geom_type == bd.GeomType.CIRCLE else 1.0, GRID)
        n = max(1, math.ceil(math.degrees(turn) / ARC_STEP))
        pts += [((e @ (k / n)).X, (e @ (k / n)).Y) for k in range(n)]
    return pts


def plan(body, z):
    """Shapely plan of the body at height z."""
    cut = bd.section(body, section_by=bd.Plane.XY.offset(z))
    return unary_union([Polygon(_ring(f.outer_wire()), [_ring(w) for w in f.inner_wires()]).buffer(0) for f in cut.faces()])


def closed(shape, r):
    """The plan with its inside corners rounded to r."""
    segs = math.ceil(90 / ARC_STEP)
    grown = shape.buffer(r, quad_segs=segs).buffer(-r, quad_segs=segs).difference(shape)
    fillets = [p for p in getattr(grown, "geoms", [grown]) if p.area > SPECK * r * r]
    return set_precision(unary_union([shape, *fillets]), GRID)


def _circle(a, b, c):
    (ax, ay), (bx, by), (cx, cy) = a, b, c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < GRID:
        return None
    p, q, s = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    x, y = (p * (by - cy) + q * (cy - ay) + s * (ay - by)) / d, (p * (cx - bx) + q * (ax - cx) + s * (bx - ax)) / d
    return x, y, math.dist((x, y), a)


def _bend(a, b, c):
    u, v = math.atan2(b[1] - a[1], b[0] - a[0]), math.atan2(c[1] - b[1], c[0] - b[0])
    return math.degrees((v - u + math.pi) % (2 * math.pi) - math.pi)


def _arc_end(pts, i):
    """Index of the last point of the arc that starts at point i, or i + 1 when a straight line does.

    The samples of an arc are equally far apart, only the first and the last may be nearer."""
    if i + MIN_ARC > len(pts):
        return i + 1
    circle, way, step = _circle(*pts[i:i + 3]), _bend(*pts[i:i + 3]), LONGER * math.dist(pts[i + 1], pts[i + 2])
    if circle is None or not GRID < abs(way) < MAX_BEND or math.dist(pts[i], pts[i + 1]) > step:
        return i + 1
    x, y, r = circle
    j = i + 2
    while j + 1 < len(pts) and math.dist(pts[j], pts[j + 1]) < step and abs(math.dist(pts[j + 1], (x, y)) - r) < CHORD * r \
            and 0 < _bend(*pts[j - 1:j + 2]) * way < MAX_BEND ** 2:
        j += 1
    return j if j - i + 1 >= MIN_ARC else i + 1


def _wire(ring, r, points, circles):
    pts = []
    for p in list(ring.simplify(10 * GRID).coords)[:-1]:
        if not pts or math.dist(p, pts[-1]) > JOIN:
            pts.append(p)
    bends = [abs(_bend(pts[k - 1], pts[k], pts[(k + 1) % len(pts)])) for k in range(len(pts))]
    first = max(range(len(pts)), key=bends.__getitem__)          # start at the sharpest corner, never inside an arc
    pts = [*pts[first:], *pts[:first + 1]]
    runs, i = [], 0
    while i < len(pts) - 1:
        j = _arc_end(pts, i)
        circle = None
        if j - i >= MIN_ARC:
            circle = _circle(*(pts[i + (j - i) * k // 4] for k in (1, 2, 3)))
            circle = circles(circle if abs(circle[2] - r) < JOIN else tuple(round(v, PLACES) for v in circle))
        elif j > i + 1:
            circle = _circle(pts[i], pts[i + 1], pts[j])
        runs.append((pts[i], circle and _put(circle, pts[(i + j) // 2]), pts[j], circle))
        i = j
    moved = {}
    for a, _, b, circle in sorted((run for run in runs if run[3]), key=lambda run: run[3][2]):
        moved |= {a: _put(circle, a), b: _put(circle, b)}      # a fillet meets the chord of a sampled arc: put the point on the arc
    runs = [[points(moved.get(a, a)), mid, points(moved.get(b, b)), circle[2] if circle else math.inf] for a, mid, b, circle in runs]
    return bd.Wire([bd.Edge.make_three_point_arc(a, mid, b) if mid else bd.Edge.make_line(a, b) for a, mid, b, _ in _no_slivers(runs, r)])


class Known(dict):
    """Gives back the first of all things (tuples of numbers) that lie within SAME of each other, so that levels share their corners."""

    def __call__(self, thing):
        cell = [math.floor(v / SAME) for v in thing]
        for key in itertools.product(*((c, c - 1, c + 1) for c in cell)):
            if key in self and max(abs(a - b) for a, b in zip(self[key], thing)) < SAME:
                return self[key]
        return self.setdefault(tuple(cell), thing)


def _put(circle, p):
    """The point of the circle nearest to p."""
    x, y, r = circle
    far = math.dist(p, (x, y))
    return round(x + (p[0] - x) * r / far, 4), round(y + (p[1] - y) * r / far, 4)


def _no_slivers(runs, r):
    """The runs (start, middle of an arc or None, end, radius) without lines too short to mesh: a fillet beside one reaches over it."""
    out = []
    for k, run in enumerate(runs):
        a, mid, b, _ = run
        after = runs[k + 1] if k + 1 < len(runs) else None
        if mid or math.dist(a, b) > SLIVER:
            out.append(run)
        elif after and (after[3] <= r + JOIN or math.dist(after[0], after[2]) < 4 * SLIVER):
            after[0] = a
        elif out and (out[-1][3] <= r + JOIN or math.dist(out[-1][0], a) < 4 * SLIVER or math.dist(a, b) < JOIN):
            out[-1][2] = b
        else:
            out.append(run)
    return out


def faces(shape, r, known=None):
    """Faces with true arcs from a shapely plan whose fillets have the radius r. `known`: the points and circles of the other levels."""
    known = known or (Known(), Known())
    return [bd.Face(_wire(p.exterior, r, *known), [_wire(h, r, *known) for h in p.interiors]) for p in getattr(shape, "geoms", [shape]) if p.area > JOIN]


def round_levels(body, r):
    """The body with every upright inside corner rounded to r."""
    for nudge in NUDGES:
        zs, known = heights(body), (Known(), Known())
        slabs = [bd.Pos(0, 0, z0) * bd.extrude(face, z1 - z0, dir=(0, 0, 1))
                 for z0, z1 in zip(zs, zs[1:]) for face in faces(closed(plan(body, (z0 + z1) / 2), nudge * r), nudge * r, known)]
        for reach in REACHES:
            solids = slabs[0].fuse(*slabs[1:], tol=reach).clean().solids()
            if len(solids) == 1 and solids[0].volume > (1 - LOST) * body.volume and closed_mesh()(body, solids[0]):
                return solids[0]
    raise ValueError("the levels do not stack to one closed solid")
