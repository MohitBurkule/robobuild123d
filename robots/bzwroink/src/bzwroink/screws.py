"""Screw table entries: cut the holes in the parts and write the spec's fastener records from the same data."""
from __future__ import annotations

from dataclasses import dataclass

import build123d as bd

from robot.cad import fastener_catalog as fc

END_R = 1.05


@dataclass(frozen=True)
class Screw(fc.ScrewRow):
    solids: tuple = ()      # build names that get the clearance hole


def rounded_end(at, axis, depth, r):
    """Extra cut below a blind bore that turns its sharp bottom corner into a round one."""
    k = min(END_R, r)
    end = bd.Cylinder(r, 2 * k)
    end = bd.fillet(end.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[-1], k)
    return bd.Plane(origin=bd.Vector(*at) + bd.Vector(*axis) * depth, z_dir=axis).location * end


def _insert_bore(s):
    bore = s.record().hole
    return [s.thread_cutter(engage=s.length), rounded_end(s.point(s.grip), s.axis, bore["insert_depth"], bore["insert_d"] / 2)]


def cut_holes(table, name, solid):
    """Cut the clearance holes of the parts a screw passes and, in the body, the bores of the heat-set inserts."""
    for s in table:
        if name == "body":
            solid = solid - _insert_bore(s)
        if name in s.solids:
            solid = solid - s.head_cutter(s.grip)
    return solid
