"""One table for every screw; the same rows cut the holes and write the spec records."""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd
import numpy as np

from robot.cad.holes import hole

from . import params as P
from .shapes import ring

BLADE_FRAME = np.array([P.DISC_X1, P.HEAD_Y, P.HEAD_Z])
FRAMES = {"clamp": BLADE_FRAME, "blade": BLADE_FRAME}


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

    @property
    def length(self):
        return float(self.size.split("x")[1])


def table():
    out = [Screw(f"f_lid_{i}", "M2x8", (x, y, P.Z_LID), (0, 0, -1), ("lid",), "tub", P.LID_T) for i, (x, y) in enumerate(P.LID_SCREWS, 1)]
    x, y, z = P.SWITCH_AT
    out += [Screw(f"f_switch_{i}", "M2x6", (x, y + d, z + P.SWITCH_TOP), (0, 0, -1), ("switch",), "lid", P.SWITCH_TOP - P.SWITCH_UNDER,
                  reason="both ears lie flat on their posts under the heads") for i, d in enumerate((-P.SWITCH_EAR, P.SWITCH_EAR), 1)]
    for s, v in (("l", -1), ("r", 1)):
        out += [Screw(f"f_jaw_{s}{i}", "M2x8", (v * jx, P.JAW_FRONT_T, jz), (0, -1, 0), ("jaw",), "tub", P.JAW_FRONT_T)
                for i, (jx, jz) in enumerate(P.JAW_SCREWS, 1)]
        out.append(Screw(f"f_fork_{s}", "M2x12", (v * (P.JAW_HALF - P.FORK_HEAD_SINK), *P.FORK_SCREW), (-v, 0, 0), ("jaw", f"fork_{s}"), "jaw", P.JAW_HALF - P.FORK_HEAD_SINK - P.FORK_X0,
                         reason="clamps the fork tail between the side wall and the block inside the jaw; the slot keeps it from turning"))
    ear = P.SERVO_X + P.SERVO_EAR_Z1
    out += [Screw(f"f_servo_{i}", "M2x8", (ear, P.SERVO_Y + d, P.PIVOT_Z), (-1, 0, 0), ("servo",), "tub", P.SERVO_EAR_Z1 - P.SERVO_EAR_Z0,
                  reason="servo ears clamp on their posts along the output axis") for i, d in enumerate((-P.SERVO_EAR_HOLE, P.SERVO_EAR_HOLE), 1)]
    out += [Screw(f"f_stator_{i}", "M2x8", (P.HEAD_X1, P.HEAD_Y + a, P.HEAD_Z + b), (-1, 0, 0), ("arm",), "wm_stator", P.HEAD_X1 - P.HEAD_X0, "through")
            for i, (a, b) in enumerate(ring(P.STATOR_BC_R, 4, 45.0), 1)]
    out += [Screw(f"f_blade_{i}", "M2x6", (P.CLAMP_X0, P.HEAD_Y + a, P.HEAD_Z + b), (1, 0, 0), ("clamp", "blade"), "wm_bell", P.DISC_X1 - P.CLAMP_X0, "through")
            for i, (a, b) in enumerate(ring(P.BELL_BC_R, 2, P.SCREW_PHASE), 1)]      # four M2 heads would overlap on this bell's 5 mm circle
    return out


def cut(part, s):
    off = FRAMES.get(part, np.zeros(3))
    for f in table():
        ax = np.asarray(f.axis, float)
        at = np.asarray(f.at, float) - off
        if part in f.through:
            s, _ = hole(s, at=tuple(at), axis=f.axis, fastener=f.size, head="button", into="through", side="head", grip=f.grip + (0 if part == f.into else 2))
        if part == f.into:
            s, _ = hole(s, at=tuple(at + f.grip * ax), axis=f.axis, fastener=f.size, head="button", into=f.thread, side="thread",
                        engage=f.length - f.grip + 0.5)
    return s


def records():
    out = []
    for f in table():
        _, rec = hole(bd.Solid.make_box(1, 1, 1), at=f.at, axis=f.axis, fastener=f.size, head="button", into=f.thread, grip=f.grip)
        why = {"reason": f.reason} if f.reason else {}
        out.append({**rec.to_spec(f.id, through=list(f.through), threads_into=f.into, tool="hex1.3", removable=True), **why})
    return out
