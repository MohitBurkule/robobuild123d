"""Screws of the AWS 72 build."""
from __future__ import annotations

from embargo.screws import Screw

from . import params as P


def screws():
    out = []
    for i, (x, y) in enumerate(P.POSTS):
        out.append(Screw(f"s_lid_{i}", P.LID_SCREW, (x, y, P.TOP), (0, 0, -1), ("lid",), f"ins_{i}", "csk", "insert", P.SKIN, "ph1",
                         {"lid": 0.0}))
    face = P.SW_Z - P.SW_FACE + P.SW_FLANGE
    for i, s in enumerate((-1, 1)):
        out.append(Screw(f"s_sw_{i}", P.SW_SCREW, (P.SW_X, P.MID_Y + s * P.SW_HOLE, face), (0, 0, -1), ("switch",), f"ins_sw_{i}", "button", "insert",
                         P.SW_FLANGE, "hex1.3", {}))
    axis = (0, -P.OUT[0], -P.OUT[1])
    for i, (x, s) in enumerate(P.PLATE_SCREWS):
        at = (x, s * P.DOWN[0] + P.PLATE_T * P.OUT[0], P.TOP + s * P.DOWN[1] + P.PLATE_T * P.OUT[1])
        out.append(Screw(f"s_plate_{i}", P.PLATE_SCREW, at, axis, ("plate",), "tub", "button", "tapped", P.PLATE_T, "ph1",
                         {"plate": 0.0, "tub": 0.0}, ("tub",), P.PLATE_DRILL))
    return out
