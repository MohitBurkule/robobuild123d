"""Screw table entries: cut the holes in the parts and write the spec's fastener records from the same data."""
from __future__ import annotations

from dataclasses import dataclass

from robot.cad.holes import hole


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
    reason: str | None = None


def cut_holes(P, table, name, solid):
    for s in table:
        if name == "tub" and s.kind == "insert":
            solid, _ = hole(solid, (s.at[0], s.at[1], P.LID_Z), s.axis, s.size, s.head, "insert", side="thread")
        if name not in s.solids:
            continue
        if name.startswith("fork") and s.solids[name] != min(t.solids[name] for t in table if name in t.solids):
            continue                           # the three forks are one part
        at = (s.at[0] - s.solids[name], *s.at[1:])
        if name in s.taps:
            solid, _ = hole(solid, tuple(a + s.grip * d for a, d in zip(at, s.axis)), s.axis, s.size, s.head, "tapped", side="thread")
        else:
            solid, _ = hole(solid, at, s.axis, s.size, s.head, "through", side="head", grip=s.grip)
    return solid


def records(table):
    import build123d as bd
    blank = bd.Solid.make_box(1, 1, 1)
    out = []
    for s in table:
        _, rec = hole(blank, s.at, s.axis, s.size, s.head, s.kind, grip=s.grip)
        d = rec.to_spec(s.id, through=list(s.through), threads_into=s.into, tool=s.tool, removable=True)
        if s.reason:
            d["reason"] = s.reason
        out.append(d)
    return out
