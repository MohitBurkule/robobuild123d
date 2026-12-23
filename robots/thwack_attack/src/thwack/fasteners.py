"""One table for every screw; the same rows cut the holes and write the spec records."""

from __future__ import annotations

import math
from dataclasses import dataclass

import build123d as bd
import numpy as np

from robot.cad.holes import hole

from . import params as P, weapon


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


def _ring(r, n, phase=45.0):
    return [(r * math.cos(math.radians(phase + 360 * i / n)), r * math.sin(math.radians(phase + 360 * i / n))) for i in range(n)]


def table():
    down, out = (0, 0, -1), []
    for tag, rows in (("l", P.LID_SCREWS_L), ("r", P.LID_SCREWS_R)):
        out += [Screw(f"f_lid_{tag}{i}", "M2x8", (x, y, P.Z_TOP), down, (f"lid_{tag}",), "tub", P.LID_T) for i, (x, y) in enumerate(rows, 1)]
    for tag, s in (("l", -1), ("r", 1)):
        out += [Screw(f"f_side_{tag}{i}", "M2x12", (s * P.PLATE_X[1], y, P.POST_Z), (-s, 0, 0), (f"side_{tag}",), "tub", P.PLATE_X[1] - P.POST_X1)
                for i, y in enumerate(P.POST_Y, 1)]
        out += [Screw(f"f_fork_{tag}{i}", "M2x8", (s * P.FORK_X[1], y, z), (-s, 0, 0), (f"fork_{tag}",), "tub", P.FORK_T) for i, (y, z) in enumerate(P.FORK_SCREWS, 1)]
        out += [Screw(f"f_wedge_{tag}{i}", "M2x8", (s * x, *P.on_plate(d)), (0, P.WP_DZ, -P.WP_DY), ("wedge",), "tub", P.WP_T) for i, (x, d) in enumerate(P.WP_SCREWS, 1)]
    x, y, z = P.SWITCH_AT
    out += [Screw(f"f_switch_{i}", "M2x6", (x + s * P.SWITCH_PITCH, y, z + P.SWITCH_EAR_Z), down, ("switch",), "tub", P.SWITCH_EAR_T,
                  reason="both ears lie flat on their posts under the heads; the side faces only locate the switch") for i, s in enumerate(P.SIDES, 1)]
    left = (-1, 0, 0)
    out += [Screw(f"f_hammer_{i}", "M2x6", (P.HP_X[1], *P.stow(*q)), left, ("hammer",), "arm", P.HP_T) for i, q in enumerate(P.HP_SCREWS, 1)]
    hy, hz = P.HEAD_S
    out += [Screw(f"f_stator_{i}", "M2x4", (P.HP_X[1], hy + a, hz + b), left, ("hammer",), "wm_stator", P.HP_T, "through") for i, (a, b) in enumerate(_ring(P.STATOR_BC_R, 4), 1)]
    face = P.BLADE_X0 - P.CAP_T
    out += [Screw(f"f_bell_{i}", "M2x6", (face, hy + a, hz + b), (1, 0, 0), ("cap", "blade"), "wm_bell", P.CAP_T + P.BLADE_T, "through")
            for i, (a, b) in enumerate(_ring(P.BELL_BC_R, 2), 1)]
    out += [Screw(f"f_ear_{i}", "M2x6", (face, *P.stow(P.HEAD_Y + a, P.HEAD_Z + b)), (1, 0, 0), ("cap", "blade"), f"nut_{i}", P.CAP_T + P.BLADE_T, "nut")
            for i, (a, b) in enumerate(weapon.ears(), 1)]
    return out


def cut(part_id, solid):
    for f in table():
        if part_id in f.through:
            solid, _ = hole(solid, at=f.at, axis=f.axis, fastener=f.size, head="button", into="through", side="head")
        elif part_id == f.into:
            at = tuple(np.asarray(f.at, float) + f.grip * np.asarray(f.axis, float))
            solid, _ = hole(solid, at=at, axis=f.axis, fastener=f.size, head="button", into=f.thread, side="thread",
                            engage=float(f.size.split("x")[1]) - f.grip)
    return solid


def records():
    out = []
    for f in table():
        _, rec = hole(bd.Solid.make_box(1, 1, 1), at=f.at, axis=f.axis, fastener=f.size, head="button", into=f.thread, grip=f.grip)
        d = rec.to_spec(f.id, through=list(f.through), threads_into=f.into, tool="hex1.3", removable=True)
        if f.thread == "nut":
            d["hole"]["nut_fit"] = "surface"
        if f.reason:
            d["reason"] = f.reason
        out.append(d)
    return out
