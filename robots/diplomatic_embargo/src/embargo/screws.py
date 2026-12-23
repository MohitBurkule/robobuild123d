"""Screw table entries: cut the holes in the parts and write the spec's fastener records from the same data."""
from __future__ import annotations

import math
from dataclasses import dataclass

import build123d as bd

from robot.cad.holes import hole

BORE_POINT = 40            # half angle, degrees
BALL_MIN_R = 1.0
TIP_FLAT = 0.2             # share of the radius left flat at the drill point


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple
    axis: tuple
    through: tuple          # spec ids
    into: str               # spec id
    head: str
    kind: str               # tapped | insert | nut
    grip: float
    tool: str
    solids: dict            # build name -> x of its frame, for parts drawn at x = 0
    taps: tuple = ()        # those of `solids` that carry the thread
    drill: float | None = None     # tap holes: drilled right through to this depth from the joint face
    reason: str | None = None

    @property
    def length(self):
        return float(self.size.split("x")[1])


def bore_end(at, axis, depth, r):
    """End of a blind bore without a sharp corner: a ball end for insert bores, a steep drill point for small tap holes."""
    if r >= BALL_MIN_R:
        return bd.Pos(*(bd.Vector(*at) + bd.Vector(*axis) * depth)) * bd.Sphere(r)
    h = r / math.tan(math.radians(BORE_POINT))
    mid = bd.Vector(*at) + bd.Vector(*axis) * (depth + h / 2)
    return bd.Plane(origin=mid, z_dir=axis).location * bd.Cone(r, r * TIP_FLAT, h)


def cut_holes(P, table, name, solid):
    for s in table:
        if name == "tub" and s.kind == "insert":
            face = tuple(a + s.grip * d for a, d in zip(s.at, s.axis))
            solid, rec = hole(solid, face, s.axis, s.size, s.head, "insert", side="thread")
            solid -= bore_end(face, s.axis, rec.hole["insert_depth"], rec.hole["insert_d"] / 2)
        if name not in s.solids:
            continue
        if name.startswith("fork") and s.solids[name] != min(t.solids[name] for t in table if name in t.solids):
            continue                           # the three forks are one part
        at = (s.at[0] - s.solids[name], *s.at[1:])
        if name in s.taps:
            face = tuple(a + s.grip * d for a, d in zip(at, s.axis))
            solid, rec = hole(solid, face, s.axis, s.size, s.head, "tapped", side="thread", engage=s.length - s.grip)
            depth, tap = rec.hole["thread_depth"], rec.hole["tap_d"] / 2
            if s.drill:
                solid -= bd.Plane(origin=face, z_dir=s.axis).location * bd.Pos(0, 0, s.drill / 2) * bd.Cylinder(tap, s.drill)
            else:
                solid -= bore_end(face, s.axis, depth, tap)
        else:
            solid, _ = hole(solid, at, s.axis, s.size, s.head, "through", side="head", grip=s.grip)
    return solid


def records(table):
    blank = bd.Solid.make_box(1, 1, 1)
    out = []
    for s in table:
        _, rec = hole(blank, s.at, s.axis, s.size, s.head, s.kind, grip=s.grip)
        d = rec.to_spec(s.id, through=list(s.through), threads_into=s.into, tool=s.tool, removable=True)
        if s.reason:
            d["reason"] = s.reason
        out.append(d)
    return out
