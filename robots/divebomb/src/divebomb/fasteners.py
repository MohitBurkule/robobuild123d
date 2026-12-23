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
    through: str
    into: str
    grip: float
    thread: str = "tapped"
    reason: str = ""


def _strip(tag, x, tip, k, ys):
    n = 1 / math.hypot(1, k)
    for i, (y, size) in enumerate(zip(ys, P.STRIP_SCREWS), 1):
        at = (x, y + P.STRIP_T * k * n, P.ramp(y, tip, k) + P.STRIP_T * n)
        yield Screw(f"f_fork_{tag}{i}", size, at, (0, -k * n, -n), f"strip_{tag}", "tub", P.STRIP_T)


def _ring(r, n, phase):
    return [(r * math.cos(math.radians(phase + 360 * i / n)), r * math.sin(math.radians(phase + 360 * i / n))) for i in range(n)]


def table():
    out = [Screw(f"f_plate_{i}", "M2x8", (x, y, P.Z_TOP), (0, 0, -1), "top_plate", "tub", P.PLATE_T)
           for i, (x, y) in enumerate(P.PLATE_SCREWS, 1)]
    mid = sum(P.SIDE_FORK_X) / 2
    out += _strip("l", -mid, P.SIDE_TIP_Y, P.SIDE_K, P.SIDE_SCREWS)
    out += _strip("r", mid, P.SIDE_TIP_Y, P.SIDE_K, P.SIDE_SCREWS)
    out += _strip("m", sum(P.MID_FORK_X) / 2, P.MID_TIP_Y, P.MID_K, P.MID_SCREWS)
    x, y, z = P.SWITCH_AT
    out += [Screw(f"f_switch_{i}", "M2x6", (x, y + d, z + P.SWITCH_EAR_Z), (0, 0, -1), "switch", "tub", P.SWITCH_EAR_T,
                  reason="both ears lie flat on their posts under the heads; the side faces only locate the switch")
            for i, d in enumerate((-P.SWITCH_PITCH, P.SWITCH_PITCH), 1)]
    out += [Screw(f"f_stator_{i}", P.STATOR_LEN, (P.ARM_X0, P.HEAD_Y + a, P.HEAD_Z + b), (1, 0, 0), "arm", "wm_stator",
                  P.STATOR_GRIP, "through") for i, (a, b) in enumerate(_ring(P.STATOR_BC_R, P.STATOR_SCREWS, P.SCREW_PHASE), 1)]
    out += [Screw(f"f_blade_{i}", P.BLADE_LEN, (P.BLADE_X1, P.HEAD_Y + a, P.HEAD_Z + b), (-1, 0, 0), "blade", "wm_bell",
                  P.BLADE_T, "through") for i, (a, b) in enumerate(_ring(P.BELL_BC_R, P.BELL_SCREWS, P.SCREW_PHASE), 1)]
    return out


def cut(part_id, solid):
    for f in table():
        if part_id == f.through:
            solid, _ = hole(solid, at=f.at, axis=f.axis, fastener=f.size, head="button", into="through", side="head")
        elif part_id == f.into:
            at = tuple(np.asarray(f.at, float) + f.grip * np.asarray(f.axis, float))
            solid, _ = hole(solid, at=at, axis=f.axis, fastener=f.size, head="button", into=f.thread, side="thread",
                            engage=P.PILOT_L if f.into == "tub" else float(f.size.split("x")[1]) - f.grip)
    return solid


def records():
    out = []
    for f in table():
        _, rec = hole(bd.Solid.make_box(1, 1, 1), at=f.at, axis=f.axis, fastener=f.size, head="button", into=f.thread, grip=f.grip)
        why = {"reason": f.reason} if f.reason else {}
        out.append({**rec.to_spec(f.id, through=[f.through], threads_into=f.into, tool="hex1.3", removable=True), **why})
    return out
