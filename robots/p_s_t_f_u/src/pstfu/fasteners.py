"""Every screw of P.S.T.F.U., one table for the holes and the spec."""
from robot.cad.fastener_catalog import ScrewRow

from . import params as P


def deck_screws():
    """The outer pair sits in the bridges, beside the cover; the others clamp deck and cover."""
    out = []
    for n, s in (("r", 1), ("l", -1)):
        for i, (x, y) in enumerate(P.SIDE_SCREWS):
            out.append((f"{n}{i}", s * x, y))
    out.append(("rear", *P.REAR_SCREW))
    return [ScrewRow(f"s_deck_{n}", P.DECK_SCREW, (x, y, P.DECK), (0, 0, -1), ("deck", "cover") if abs(x) < P.BODY_X else ("deck",), f"ins_deck_{n}",
                     P.DECK_T + P.COVER_T if abs(x) < P.BODY_X else P.DECK_T, "insert", tool="ph1") for n, x, y in out]


def plate_screws():
    axis = (0, *(-v for v in P.WEDGE.out))
    return [ScrewRow(f"s_plate_{i}", P.PLATE_SCREW, (x, *P.WEDGE.point(d, P.PLATE_T)), axis, ("wedge",), "tub", P.PLATE_T, tool="ph1")
            for i, (x, d) in enumerate(P.PLATE_SCREWS)]


def switch_screws():
    top = P.FLOOR_Z + P.SW_PAD_H + P.SWITCH.flange
    return [ScrewRow(f"s_sw_{i}", P.SW_SCREW, (P.SW_X + s * P.SWITCH.ear, P.SW_Y, top), (0, 0, -1), ("switch",), f"ins_sw_{i}", P.SWITCH.flange,
                     "insert", before=("cover", "deck")) for i, s in enumerate((-1, 1))]


def screws():
    return deck_screws() + plate_screws() + switch_screws()
