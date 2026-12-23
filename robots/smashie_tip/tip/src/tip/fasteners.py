"""Tip's screws: six up through the floor, two in the strap. The two hinge screws are parts of their own."""
from smashie import screws as S

from . import params as P

UP, DOWN = (0, 0, 1), (0, 0, -1)


def _screws():
    out = []
    for side, s in (("r", 1), ("l", -1)):
        for name, (x, y) in (("front", P.FRONT_SCREW), ("mid", P.MID_SCREW), ("rear", P.REAR_SCREW)):
            out.append(S.screw(f"f_floor_{name}_{side}", "M2x8", (s * x, y, P.CLEAR_Z), UP, ["floor"], "shell", P.PAD_T, cbore=P.SINK))
        x, y = P.REAR_SCREW
        out.append(S.screw(f"f_strap_{side}", "M2x8", (s * x, y, P.COVER_TOP + P.STRAP_T), DOWN, ["strap"], "shell", P.STRAP_T))
    return out


SCREWS = _screws()


def drill(part, solid):
    return S.drill(SCREWS, part, solid)


def spec_entries():
    return S.spec_entries(SCREWS)
