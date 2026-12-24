"""One table for every screw; the same rows cut the holes and write the spec records."""

from __future__ import annotations

import math
from dataclasses import dataclass

import build123d as bd
import numpy as np

from robot.cad.holes import hole

from . import params as P


@dataclass(frozen=True)
class Screw:
    id: str
    size: str
    at: tuple          # head bearing face
    axis: tuple
    through: tuple
    into: str
    grip: float
    tool: str = "hex1.3"
    thread: str = "tapped"
    reason: str = ""
    before: tuple = ()  # parts fitted after this screw is driven


def _ring(r, n):
    return [(r * math.cos(math.radians(45 + 360 * i / n)), r * math.sin(math.radians(45 + 360 * i / n))) for i in range(n)]


def table():
    out = []
    for tag, s in (("l", -1), ("r", 1)):
        out += [Screw(f"f_lid_{tag}{i}", "M2x8", (s * x, y, P.Z_TOP), (0, 0, -1), (f"lid_{tag}",), "tub", P.LID_T)
                for i, (x, y) in enumerate(P.LID_SCREWS, 1)]
        x, z = P.PLOUGH_SCREW
        out.append(Screw(f"f_plough_{tag}", "M3x10", (s * x, P.plough_y(z), z), tuple(-v for v in P.PLOUGH_N), ("plough",), "tub", P.PLOUGH_T, "hex2"))
    x, y, z = P.SWITCH_AT
    out += [Screw(f"f_switch_{i}", "M2x6", (x, y + d, z + P.SWITCH_EAR_Z), (0, 0, -1), ("switch",), "tub", P.SWITCH_EAR_T,
                  reason="both ears lie flat on their posts under the heads; the side faces only locate the switch",
                  before=("lid_l", "link_tab"))
            for i, d in enumerate((-P.SWITCH_PITCH, P.SWITCH_PITCH), 1)]
    out += [Screw(f"f_stator_{i}", P.STATOR_LEN, (P.HEAD_X1, P.HUB_Y + a, P.HUB_Z + b), (-1, 0, 0), ("arm",), "wm_stator", P.CUP_FLOOR, thread="through")
            for i, (a, b) in enumerate(_ring(P.STATOR_BC_R, P.STATOR_SCREWS), 1)]
    out += [Screw(f"f_blade_{i}", P.BLADE_LEN, (P.BLADE_X0 - P.CAP_T, P.HUB_Y + a, P.HUB_Z + b), (1, 0, 0), ("blade_cap", "blade"), "wm_bell",
                  P.BLADE_T + P.CAP_T, thread="through") for i, (a, b) in enumerate(_ring(P.BELL_BC_R, P.BELL_SCREWS), 1)]
    return out


def cut(part_id, solid):
    for f in table():
        if part_id in f.through:
            solid, _ = hole(solid, at=f.at, axis=f.axis, fastener=f.size, head="button", into="through", side="head", grip=f.grip)
        elif part_id == f.into:
            at = tuple(np.asarray(f.at, float) + f.grip * np.asarray(f.axis, float))
            solid, _ = hole(solid, at=at, axis=f.axis, fastener=f.size, head="button", into=f.thread, side="thread",
                            engage=float(f.size.split("x")[1]) - f.grip + P.PILOT_SPARE)
    return solid


def records():
    out = []
    for f in table():
        _, rec = hole(bd.Solid.make_box(1, 1, 1), at=f.at, axis=f.axis, fastener=f.size, head="button", into=f.thread, grip=f.grip)
        why = {"reason": f.reason} if f.reason else {}
        if f.before:
            why["access_before"] = list(f.before)
        out.append({**rec.to_spec(f.id, through=list(f.through), threads_into=f.into, tool=f.tool, removable=True), **why})
    return out
