"""Small shape helpers shared by the Thwack Attack parts."""

from __future__ import annotations

import math

import build123d as bd
import numpy as np
from scipy.spatial import ConvexHull, HalfspaceIntersection


def span(x, y, z):
    """Box from (lo, hi) pairs."""
    (x0, x1), (y0, y1), (z0, z1) = (sorted(v) for v in (x, y, z))
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def rod_x(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return bd.Solid.make_cylinder(r, x1 - x0, bd.Plane(origin=(x0, y, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))


def rod_z(r, x, y, z0, z1):
    return bd.Solid.make_cylinder(r, z1 - z0, bd.Plane(origin=(x, y, z0)))


def slab_x(points, x0, x1, fillet=0.0):
    """Closed (y, z) outline extruded from x0 to x1, corners optionally rounded."""
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x0, y, z) for y, z in points], close=True))
    if fillet:
        face = face.fillet_2d(fillet, face.vertices())
    return bd.Solid.extrude(face, bd.Vector(x1 - x0, 0, 0))


PRESSURE_ANGLE = 20.0
ADDENDUM, DEDENDUM, BACKLASH = 0.8, 1.0, 0.18      # in modules; backlash in mm at the pitch circle
FAN_STEPS = 12
ROOT_BLEND = 1.2
PROBE_R, PROBES, PROBE_PHASE = 0.05, 16, 0.1       # ring of points that tells an inside corner from an outside one


def gear_x(x0, x1, y, z, teeth, m, phase_deg, bore=0.0, sector=None, root_r=None, blank=None):
    """Straight-flank spur gear about a +x axis at (y, z). `phase_deg` is the direction of one tooth in the y-z plane;
    `sector` = (a0, a1) keeps only the teeth between those directions, on a disc of `root_r`; `blank` = (x0, x1) is where that
    sector also carries a toothless rim."""
    rp = m * teeth / 2
    ra, rf = rp + ADDENDUM * m, rp - DEDENDUM * m
    half = math.pi / (2 * teeth) - BACKLASH / (2 * rp)
    slope = math.tan(math.radians(PRESSURE_ANGLE))
    at = lambda r, a: (y + r * math.cos(a), z + r * math.sin(a))  # noqa: E731
    w = lambda r: (rp * half - (r - rp) * slope) / r  # half tooth angle at radius r  # noqa: E731
    pts = []
    for k in range(teeth):
        a = math.radians(phase_deg) + 2 * math.pi * k / teeth
        pts += [at(rf, a - w(rf)), at(ra, a - w(ra)), at(ra, a + w(ra)), at(rf, a + w(rf))]
    g = slab_x(pts, x0, x1)
    if sector:
        a0, a1 = (math.radians(v) for v in sector)
        fan = [(y, z)] + [at(2 * ra, a0 + (a1 - a0) * i / FAN_STEPS) for i in range(FAN_STEPS + 1)]
        g = g & slab_x(fan, x0, x1)
        # rim under the teeth and the disc it grows from, their two inside corners rounded in plan
        b0 = blank[0] if blank else x0
        rim = solid((rod_x(rf + PROBE_R * 2, b0, x1, y, z) & slab_x(fan, b0, x1)) + rod_x(root_r, b0, x1, y, z))
        ends = [at(root_r, a) for a in (a0, a1)]
        rim = rim.fillet(ROOT_BLEND, [e for e in rim.edges() if min(math.dist((e.center().Y, e.center().Z), q) for q in ends) < PROBE_R])
        g = g + rim
    if bore:
        g = g - rod_x(bore, x0 - 1, x1 + 1, y, z)
    return solid(g)


def solid(s):
    """The one solid of a boolean result (loud when a part fell apart)."""
    out = s.solids()
    if len(out) != 1:
        raise ValueError(f"expected one solid, got {len(out)} (volumes {[round(o.volume, 2) for o in out]})")
    return out[0].clean()


def _poly(points):
    hull = ConvexHull(points)
    planes = {}
    for eq, tri in zip(hull.equations, hull.simplices):
        planes.setdefault(tuple(np.round(eq, 4)), set()).update(tri)
    faces = []
    for eq, ids in planes.items():
        n = np.array(eq[:3])
        P = points[sorted(ids)]
        c = P.mean(0)
        u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0])
        u /= np.linalg.norm(u)
        order = np.argsort(np.arctan2((P - c) @ np.cross(n, u), (P - c) @ u))
        faces.append(bd.Face(bd.Wire.make_polygon([bd.Vector(*p) for p in P[order]], close=True)))
    return bd.Solid(bd.Shell(faces))


def hull(points, wall=0.0, open_down=0.0):
    """Convex solid through the points; with `wall`, the cavity left inside that wall, running `open_down` mm out of
    the bottom instead (so the pocket prints and drains open)."""
    points = np.asarray(points, float)
    if not wall:
        return _poly(points)
    eq = ConvexHull(points).equations.copy()
    down = eq[:, 2] < -0.99
    eq[:, 3] += np.where(down, -open_down, wall)
    inside = points.mean(0) + [0, 0, 0]
    return _poly(HalfspaceIntersection(np.unique(np.round(eq, 6), axis=0), inside).intersections)


def blend(part, radius, where):
    """Fillet every inside edge whose centre satisfies `where`, one at a time (each cut renames the others)."""
    done = set()
    while True:
        for e in sorted(part.edges(), key=lambda q: -q.length):
            c = e.center()
            key = (round(c.X, 1), round(c.Y, 1), round(c.Z, 1))
            if key in done or e.length < radius or not where(c):
                continue
            done.add(key)
            if not _inside_corner(part, e):
                continue
            try:
                new = part.fillet(radius, [e])
            except Exception:  # noqa: BLE001  the kernel refuses some short edges; the corner check still sees them
                continue
            if new.is_valid and len(new.solids()) == 1:
                part = new.solids()[0]
                break
        else:
            return part


def rounded(solid, radius, skip_top=False, floor_only=False):
    """A cutter with all its edges rounded, so the pocket it leaves has no sharp inside corner."""
    top = solid.bounding_box().max.Z
    low = solid.bounding_box().min.Z
    edges = [e for e in solid.edges() if (not floor_only or max(v.Z for v in e.vertices()) < low + PROBE_R) and not (skip_top and min(v.Z for v in e.vertices()) > top - PROBE_R)]
    try:
        return solid.fillet(radius, edges)
    except ValueError:                       # one awkward edge spoils the set: round the ones that work
        for c in [e.center() for e in edges]:
            e = min(solid.edges(), key=lambda q: (q.center() - c).length)
            try:
                new = solid.fillet(radius, [e])
            except ValueError:
                continue
            if new.is_valid:
                solid = new
        return solid


def _inside_corner(part, edge):
    """More than half of a small ring round the edge is material."""
    p, t = edge @ 0.5, edge % 0.5
    n = t.cross(bd.Vector(0, 0, 1) if abs(t.Z) < abs(t.X) + abs(t.Y) else bd.Vector(1, 0, 0)).normalized()
    b = t.cross(n)
    ring = PROBE_PHASE + 2 * math.pi * np.arange(PROBES) / PROBES
    return 2 * sum(part.is_inside(p + n * (PROBE_R * math.cos(a)) + b * (PROBE_R * math.sin(a))) for a in ring) > PROBES + 2


def round_inside_corners(plate, radius):
    """Round every inside corner of a flat z-extruded plate (a laser or router leaves one anyway)."""
    done = set()
    while True:
        todo = None
        for e in plate.edges().filter_by(bd.Axis.Z).filter_by(bd.GeomType.LINE):
            c = e.center()
            key = (round(c.X, 2), round(c.Y, 2))
            ring = [bd.Vector(c.X + PROBE_R * math.cos(a), c.Y + PROBE_R * math.sin(a), c.Z)
                    for a in PROBE_PHASE + 2 * math.pi * np.arange(PROBES) / PROBES]
            if key not in done and sum(plate.is_inside(q) for q in ring) * 4 == 3 * PROBES:
                todo = (key, e)
                break
        if todo is None:
            return plate
        done.add(todo[0])
        plate = plate.fillet(radius, [todo[1]])


def floor_round(tool, radius):
    """An x-extruded cutter with its inner (+x) end rounded, so the pocket floor meets the walls in a blend."""
    end = tool.bounding_box().max.X
    edges = [e for e in tool.edges() if min(v.X for v in e.vertices()) > end - PROBE_R]
    try:
        return tool.fillet(radius, edges)
    except ValueError:
        return tool
