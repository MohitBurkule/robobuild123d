"""Every screw of Bzwroink, one table for the holes and the spec."""
from __future__ import annotations

import math

from . import params as P
from .screws import Screw

CSK = {"csk_clear": P.CSK_CLEAR}


def screws():
    out = []
    for i, (x, y) in enumerate(P.POSTS):
        out.append(Screw(f"s_belly_{i}", P.BELLY_SCREW, (x, y, P.BOTTOM), (0, 0, 1), ("belly",), f"ins_belly_{i}", P.BELLY_T, "insert", "csk",
                         solids=("belly",), opts=CSK))
    a = math.radians(P.RAMP_A)
    for i, (x, y) in enumerate(P.PLATE_SCREWS):
        out.append(Screw(f"s_plate_{i}", P.PLATE_SCREW, (x, y, P.ramp_z(y)), (0, -math.sin(a), -math.cos(a)), ("plate",), f"ins_plate_{i}", P.PLATE_T,
                         "insert", "csk", solids=("plate",), opts=CSK))
    face = P.SW_Z + P.SW_FACE - P.SW_FLANGE
    for i, s in enumerate((-1, 1)):
        out.append(Screw(f"s_sw_{i}", P.SW_SCREW, (P.SW_X, s * P.SW_EAR, face), (0, 0, 1), ("switch",), f"ins_sw_{i}", P.SW_FLANGE, "insert",
                         before=("belly",)))
    return out
