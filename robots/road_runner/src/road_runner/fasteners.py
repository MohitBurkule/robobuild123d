"""Every screw of Road Runner, one table for the holes and the spec."""
from robot.cad.fastener_catalog import ScrewRow

from . import params as P


def lid_screws():
    return [ScrewRow(f"s_lid_{i}", P.LID_SCREW, (x, y, P.TOP), (0, 0, -1), ("lid",), f"ins_lid_{i}", P.LID_T, "insert", tool="ph1")
            for i, (x, y) in enumerate(P.LID_SCREWS)]


def plate_screws():
    return [ScrewRow(f"s_plate_{i}", P.PLATE_SCREW, (x, P.PLATE_T, P.PLATE_SCREW_Z), (0, -1, 0), ("front_plate",), "tub", P.PLATE_T, tool="ph1")
            for i, x in enumerate(P.PLATE_SCREWS)]


def switch_screws():
    low = P.SW_SEAT - P.SWITCH.flange
    return [ScrewRow(f"s_sw_{i}", P.SW_SCREW, (P.SW_X, P.SW_Y + s * P.SWITCH.ear, low), (0, 0, 1), ("switch",), "lid", P.SWITCH.flange,
                     tool="ph1", before=("tub",)) for i, s in enumerate((-1, 1))]


def screws():
    return lid_screws() + plate_screws() + switch_screws()
