"""Screw table entries: cut the holes in the parts and write the spec's fastener records from the same data."""
from __future__ import annotations

from dataclasses import dataclass

import build123d as bd

from robot.cad.holes import hole

END_R = 1.05


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple
    axis: tuple
    through: tuple          # spec ids
    into: str               # spec id
    head: str
    kind: str
    grip: float
    tool: str
    solids: tuple           # build names that get the clearance hole
    csk_clear: float = 0.3
    access_before: tuple = ()      # parts fitted after this screw is driven


def rounded_end(at, axis, depth, r):
    """Extra cut below a blind bore that turns its sharp bottom corner into a round one."""
    k = min(END_R, r)
    end = bd.Cylinder(r, 2 * k)
    end = bd.fillet(end.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[-1], k)
    return bd.Plane(origin=bd.Vector(*at) + bd.Vector(*axis) * depth, z_dir=axis).location * end


def cut_holes(P, table, name, solid):
    """Cut the clearance holes of the parts a screw passes and, in the body, the bores of the heat-set inserts."""
    for s in table:
        if name == "body":
            face = tuple(a + s.grip * d for a, d in zip(s.at, s.axis))
            solid, rec = hole(solid, face, s.axis, s.size, s.head, "insert", side="thread")
            solid -= rounded_end(face, s.axis, rec.hole["insert_depth"], rec.hole["insert_d"] / 2)
        if name in s.solids:
            solid, _ = hole(solid, s.at, s.axis, s.size, s.head, "through", side="head", grip=s.grip, csk_clear=s.csk_clear)
    return solid


def records(table):
    blank = bd.Solid.make_box(1, 1, 1)
    out = []
    for s in table:
        _, rec = hole(blank, s.at, s.axis, s.size, s.head, s.kind, grip=s.grip, csk_clear=s.csk_clear)
        d = rec.to_spec(s.id, through=list(s.through), threads_into=s.into, tool=s.tool, removable=True)
        if s.access_before:
            d["access_before"] = list(s.access_before)
        out.append(d)
    return out
