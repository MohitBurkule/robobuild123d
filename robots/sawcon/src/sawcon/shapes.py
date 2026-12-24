"""Small shape helpers shared by the Sawcon parts."""

from __future__ import annotations

import math
from functools import partial

import build123d as bd
import numpy as np

from robot.shapes import convex, one, slab_x, solid_box as span, solid_rod_x as rod_x, solid_rod_z as rod_z  # noqa: F401

solid = partial(one, clean="last")


PROBE_R, PROBES, PROBE_PHASE = 0.05, 16, 0.1       # ring of points that tells an inside corner from an outside one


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


def rounded(solid, radius, skip_top=False):
    """A cutter with all its edges rounded, so the pocket it leaves has no sharp inside corner."""
    top = solid.bounding_box().max.Z
    edges = [e for e in solid.edges() if not (skip_top and min(v.Z for v in e.vertices()) > top - PROBE_R)]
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
