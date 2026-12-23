"""One table of screws: cuts the holes in the parts and writes the spec's fastener records."""
from __future__ import annotations

from dataclasses import dataclass

from robot.cad.holes import hole

from . import params as P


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
    reason: str | None = None


def screws():
    out = []
    for i, (x, y) in enumerate(P.POSTS):
        out.append(Screw(f"s_lid_{i}", P.LID_SCREW, (x, y, P.TOP), (0, 0, -1), ("lid",), f"ins_{i}", "csk", "insert", P.SKIN, "ph1",
                         {"lid": 0.0}))
    for i, s in enumerate((-1, 1)):
        out.append(Screw(f"s_sw_{i}", P.SW_SCREW, (P.SW_X, P.MID_Y + s * P.SW_HOLE, P.BOTTOM), (0, 0, 1), ("tub", "switch"), f"nut_{i}",
                         "csk", "nut", P.SKIN + P.SW_FLANGE, "ph1", {"tub": 0.0}))
    for i, x in enumerate(P.FORK_XS):
        y, z = P.TIP_SCREW_AT
        out.append(Screw(f"s_tip_{i}", P.TIP_SCREW, (x - P.FORK_W / 2, y, z), (1, 0, 0), (f"fork_{i}",), f"tip_{i}", "button", "tapped",
                         (P.FORK_W - P.TIP_W) / 2, "hex1.3", {"fork": x, "fork_tip": x}))
    return out


def cut_holes(name, solid):
    import build123d as bd
    done = set()
    for s in screws():
        if name == "tub" and s.kind == "insert":
            solid, _ = hole(solid, (s.at[0], s.at[1], P.LID_Z), s.axis, s.size, s.head, "insert", side="thread")
        if name not in s.solids:
            continue
        kind = s.id.split("_")[1]
        if name in ("fork", "fork_tip") and kind in done:
            continue                           # the three forks are one part
        done.add(kind)
        at = (s.at[0] - s.solids[name], *s.at[1:])
        if name == "fork_tip":
            solid, _ = hole(solid, tuple(a + s.grip * d for a, d in zip(at, s.axis)), s.axis, s.size, s.head, "tapped", side="thread")
        elif kind == "tip":
            solid, _ = hole(solid, at, s.axis, s.size, s.head, "through", side="head", grip=s.grip)
        else:
            solid, _ = hole(solid, at, s.axis, s.size, s.head, "through", side="head", grip=s.grip)
    return solid


def records():
    import build123d as bd
    blank = bd.Solid.make_box(1, 1, 1)
    out = []
    for s in screws():
        _, rec = hole(blank, s.at, s.axis, s.size, s.head, s.kind, grip=s.grip)
        d = rec.to_spec(s.id, through=list(s.through), threads_into=s.into, tool=s.tool, removable=True)
        if s.reason:
            d["reason"] = s.reason
        out.append(d)
    return out
