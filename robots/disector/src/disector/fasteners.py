"""One table for every screw; the same rows cut the holes and write the spec records."""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd
import numpy as np

from robot.cad.holes import hole

from . import params as P
from .shapes import SIDES, on_slope, ring

HEAD = np.array([P.DISC_X0, P.HEAD_Y, P.HEAD_Z])
FRAMES = {"clamp": HEAD, "saw": HEAD}
SIDE_NAME = {-1: "l", 1: "r"}
DOWN = (0, 0, -1)
INTO_SLOPE = (0, -P.SL_Z, -P.SL_Y)


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple          # head bearing face, world
    axis: tuple
    through: tuple
    into: str
    grip: float
    thread: str = "tapped"
    reason: str = ""
    sunk: float = 0.0  # head seat below the surface

    @property
    def length(self):
        return float(self.size.split("x")[1])


def _top_screws():
    z = P.Z_TOP + P.STRIP_T
    for v in SIDES:
        for i, x in enumerate(P.STRIP_SCREWS, 1):
            yield Screw(f"f_strip_{SIDE_NAME[v]}{i}", "M2x8", (v * x, P.STRIP_SCREW_Y, z), DOWN, ("strip", "deck"), "tub", P.STRIP_T + P.SKIN)
        ear = z + P.SWITCH_TOP - P.SWITCH_UNDER + P.SWITCH_PLATE_T
        yield Screw(f"f_switch_{SIDE_NAME[v]}", "M2x10", (P.SWITCH_X + v * P.SWITCH_EAR, P.SWITCH_Y, ear), DOWN, ("switch_plate", "switch", "strip", "deck"), "tub",
                    ear - P.Z_DECK, reason="clamps the blue plate, the switch ear, the strip and the deck on one boss")
    for i, (x, y) in enumerate(P.COVER_SCREWS, 1):
        yield Screw(f"f_cover_{i}", "M2x8", (x, y, P.Z_TOP), DOWN, ("deck", "cover"), "tub", P.SKIN + P.COVER_FLANGE)
    for v in SIDES:
        yield Screw(f"f_back_{SIDE_NAME[v]}", "M2x8", (v * P.BACK_SCREW_X, P.BACK_SCREW_Y, P.BACK_SCREW_Z), (0, 1, 0), ("back",), "tub", P.BACK_BLOCK_Y[0] - P.BACK_SCREW_Y, sunk=P.BACK_SCREW_SUNK)
    for i, (x, z) in enumerate(P.BACK_LOW, 1):
        yield Screw(f"f_backlow_{i}", "M2x10", (x, P.BACK_LOW_Y, z), (0, 1, 0), ("back",), "tub", P.PILLAR_Y[0] - P.BACK_LOW_Y)


def _front_screws(v):
    s = SIDE_NAME[v]
    for i, (x, d) in enumerate(P.SHEET_SCREWS, 1):
        yield Screw(f"f_sheet_{s}{i}", "M2x6", on_slope(v * x, d), INTO_SLOPE, ("sheet",), "tub", P.SHEET_T)
    for i, (x, d) in enumerate(P.MOUNT_SCREWS, 1):
        yield Screw(f"f_mount_{s}{i}", "M2x10", on_slope(v * (P.MOUNT_X + x), d, P.MOUNT_T), INTO_SLOPE, (f"mount_{s}",), "tub", P.MOUNT_T + P.SHEET_T)
    for i, (x, d) in enumerate(P.FIN_SCREWS, 1):
        yield Screw(f"f_fin_{s}{i}", "M2x10", on_slope(v * x, d, P.FIN_PAD_T), INTO_SLOPE, (f"fin_{s}",), "tub", P.FIN_PAD_T + P.SHEET_T)
    h = P.CLEVIS_HALF
    yield Screw(f"f_hinge_{s}", "M2x12", (v * (P.MOUNT_X - h), P.HINGE_Y, P.HINGE_Z), (v, 0, 0), (f"mount_{s}",), f"mount_{s}", h + P.FORK_T / 2 + P.FORK_GAP,
                reason="hinge bolt: the fork turns on it, the outer cheek holds the thread")


def _side_screws(v):
    s, x = SIDE_NAME[v], P.HALF_W
    spots = P.PLATE_SCREWS + [P.PLATE_REAR_SCREW]
    for i, (y, z) in enumerate(spots, 1):
        yield Screw(f"f_plate_{s}{i}", "M2x6", (v * x, y, z), (-v, 0, 0), (f"plate_{s}",), "tub", P.PLATE_T)
    for i, (y, z) in enumerate(P.GUARD_SCREWS, 1):
        yield Screw(f"f_guard_{s}{i}", "M2x8", (v * (x + P.GUARD_T), y, z), (-v, 0, 0), (f"guard_{s}", f"plate_{s}"), "tub", P.PLATE_T + P.GUARD_T)


def _saw_screws():
    for i, (a, b) in enumerate(ring(P.STATOR_BC_R, 4, P.STATOR_PHASE), 1):
        yield Screw(f"f_stator_{i}", "M2x6", (P.ARM_X0, P.HEAD_Y + a, P.HEAD_Z + b), (1, 0, 0), ("arm",), "wm_stator", P.ARM_X1 - P.ARM_X0, "through")
    face = P.DISC_X1 + P.CLAMP_T
    for i, (a, b) in enumerate(ring(P.BELL_BC_R, 2, P.BELL_PHASE), 1):      # as in the photo; four M2 heads would overlap on this bell's 5 mm circle
        yield Screw(f"f_saw_{i}", "M2x6", (face, P.HEAD_Y + a, P.HEAD_Z + b), (-1, 0, 0), ("clamp", "saw"), "wm_bell", face - P.DISC_X0, "through")


def table():
    out = [*_top_screws(), *_saw_screws()]
    for v in SIDES:
        out += [*_front_screws(v), *_side_screws(v)]
    return out


def near_screw(part, reach):
    """Test for edges that run within `reach` of a screw of this part."""
    lines = [bd.Edge.make_line(f.at, tuple(np.asarray(f.at, float) + f.length * np.asarray(f.axis, float))) for f in table() if part in f.through or part == f.into]
    return lambda edge: any(edge.distance_to(line) < reach for line in lines)


def cut(part, s):
    off = FRAMES.get(part, np.zeros(3))
    for f in table():
        at = np.asarray(f.at, float) - off
        kw = {"axis": f.axis, "fastener": f.size, "head": "button"}
        if part in f.through:
            s, _ = hole(s, at=tuple(at - f.sunk * np.asarray(f.axis, float)), cbore=f.sunk, into="through", side="head", grip=f.sunk + f.grip + (0 if part == f.into else P.OVER), **kw)
        if part == f.into:
            s, _ = hole(s, at=tuple(at + f.grip * np.asarray(f.axis, float)), into=f.thread, side="thread", engage=f.length - f.grip, **kw)
    return s


def records():
    out = []
    for f in table():
        _, rec = hole(bd.Solid.make_box(1, 1, 1), at=tuple(np.asarray(f.at, float) - f.sunk * np.asarray(f.axis, float)), cbore=f.sunk, axis=f.axis, fastener=f.size, head="button", into=f.thread, grip=f.sunk + f.grip)
        why = {"reason": f.reason} if f.reason else {}
        out.append({**rec.to_spec(f.id, through=list(f.through), threads_into=f.into, tool="hex1.3", removable=True), **why})
    return out
