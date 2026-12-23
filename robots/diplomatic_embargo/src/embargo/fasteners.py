"""Screws of the AWS 76 build."""
from __future__ import annotations

from . import params as P
from .screws import Screw


def screws():
    out = []
    for i, (x, y) in enumerate(P.POSTS):
        out.append(Screw(f"s_lid_{i}", P.LID_SCREW, (x, y, P.TOP), (0, 0, -1), ("lid",), f"ins_{i}", "csk", "insert", P.SKIN, "ph1",
                         {"lid": 0.0}))
    face = P.SW_Z - P.SW_FACE + P.SW_FLANGE
    for i, s in enumerate((-1, 1)):
        out.append(Screw(f"s_sw_{i}", P.SW_SCREW, (P.SW_X, P.MID_Y + s * P.SW_HOLE, face), (0, 0, -1), ("switch",), "tub", "button", "tapped",
                         P.SW_FLANGE, "hex1.3", {"tub": 0.0}, ("tub",)))
    for i, x in enumerate(P.FORK_XS):
        y, z = P.TIP_SCREW_AT
        out.append(Screw(f"s_tip_{i}", P.TIP_SCREW, (x - P.FORK_W / 2, y, z), (1, 0, 0), (f"fork_{i}",), f"tip_{i}", "button", "tapped",
                         (P.FORK_W - P.TIP_W) / 2, "hex1.3", {"fork": x, "fork_tip": x}, ("fork_tip",)))
    return out
