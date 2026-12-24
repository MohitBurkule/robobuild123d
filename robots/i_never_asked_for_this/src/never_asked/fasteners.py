"""Every screw of I Never Asked For This, one table for the holes and the spec."""
from robot.cad.fastener_catalog import ScrewRow

from . import params as P


def lid_screws():
    return [ScrewRow(f"s_lid_{n}{i}", P.LID_SCREW, (s * x, y, P.STRIP_TOP), (0, 0, -1), (f"guard_{n}", "lid"), f"ins_lid_{n}{i}",
                     P.STRIP_T + P.LID_T, "insert", tool="ph1") for n, s in (("r", 1), ("l", -1)) for i, (x, y) in enumerate(P.LOBES)]


def plate_screws():
    axis = (0, *(-v for v in P.WEDGE.out))
    return [ScrewRow(f"s_plate_{n}{i}", P.PLATE_SCREW, (s * P.PLATE_X, *P.WEDGE.point(d, P.PLATE_T)), axis, ("wedge",), "tub", P.PLATE_T, tool="ph1")
            for n, s in (("r", 1), ("l", -1)) for i, d in enumerate(P.PLATE_S)]


def switch_screws():
    top = P.FLOOR_Z + P.SW_PAD_H + P.SWITCH.flange
    return [ScrewRow(f"s_sw_{i}", P.SW_SCREW, (P.SW_X + s * P.SWITCH.ear, P.SW_Y, top), (0, 0, -1), ("switch",), f"ins_sw_{i}", P.SWITCH.flange,
                     "insert", before=("lid", "guard_r", "guard_l")) for i, s in enumerate((-1, 1))]


def screws():
    return lid_screws() + plate_screws() + switch_screws()
