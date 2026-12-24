"""Screw table entries: cut the holes in the parts and write the spec's fastener records from the same data."""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

import build123d as bd

from robot.cad import fastener_catalog as fc

BORE_POINT = 40            # half angle, degrees
BALL_MIN_R = 1.0
TIP_FLAT = 0.2             # share of the radius left flat at the drill point


@dataclass(frozen=True)
class Screw(fc.ScrewRow):
    solids: Mapping = field(default_factory=dict)  # build name -> x of its frame, for parts drawn at x = 0
    taps: tuple = ()               # those of `solids` that carry the thread
    drill: float | None = None     # tap holes: drilled right through to this depth from the joint face


def bore_end(at, axis, depth, r):
    """End of a blind bore without a sharp corner: a ball end for insert bores, a steep drill point for small tap holes."""
    if r >= BALL_MIN_R:
        return bd.Pos(*(bd.Vector(*at) + bd.Vector(*axis) * depth)) * bd.Sphere(r)
    h = r / math.tan(math.radians(BORE_POINT))
    mid = bd.Vector(*at) + bd.Vector(*axis) * (depth + h / 2)
    return bd.Plane(origin=mid, z_dir=axis).location * bd.Cone(r, r * TIP_FLAT, h)


def _insert_bore(s):
    bore = s.record().hole
    return [s.thread_cutter(engage=s.length), bore_end(s.point(s.grip), s.axis, bore["insert_depth"], bore["insert_d"] / 2)]


def _tap_bore(s):
    bore, face = s.record().hole, s.point(s.grip)
    if s.drill:
        end = bd.Plane(origin=face, z_dir=s.axis).location * bd.Pos(0, 0, s.drill / 2) * bd.Cylinder(bore["tap_d"] / 2, s.drill)
    else:
        end = bore_end(face, s.axis, bore["thread_depth"], bore["tap_d"] / 2)
    return [s.thread_cutter(), end]


def cut_holes(table, name, solid):
    for s in table:
        if name == "tub" and s.thread == "insert":
            solid = solid - _insert_bore(s)
        if name not in s.solids:
            continue
        if name.startswith("fork") and s.solids[name] != min(t.solids[name] for t in table if name in t.solids):
            continue                           # the three forks are one part
        s = replace(s, at=(s.at[0] - s.solids[name], *s.at[1:]))
        solid = solid - (_tap_bore(s) if name in s.taps else s.head_cutter(s.grip))
    return solid
