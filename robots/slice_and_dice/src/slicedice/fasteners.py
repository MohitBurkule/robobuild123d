"""Every screw once: the same record cuts the holes in the parts it crosses and writes the spec entry."""
from robot.cad import fastener_catalog as fc
from robot.cad.fastener_catalog import ScrewRow

from . import params as P
from .tub import CAP_T

DOWN, UP = (0, 0, -1), (0, 0, 1)
METAL = {"lock": "threadlock"}
ON_TOP = {"cbore": 0.0}      # cap heads stand on the plate, not in it


def screws(d):
    out = []
    for name, (x, y) in (("rear", P.REAR_SCREW), ("side", d.side_screw), ("front", P.FRONT_SCREW)):
        for s, tag in ((1, "r"), (-1, "l")):
            out.append(ScrewRow(f"f_plate_{name}_{tag}", "M2x8", (s * x, y, P.PLATE_TOP), DOWN, ["top_plate"], "tub", P.PLATE_T))
    cap = CAP_T if d.cap else 0.0
    grip = P.ARM_T + cap
    through = ["motor_cap", "top_plate"] if d.cap else ["top_plate"]
    for i, (x, y) in enumerate(P.ring(d, P.WM_PCD, 4)):
        out.append(ScrewRow(f"f_motor_{i}", "M2x5" if d.cap else "M2x4", (x, y, P.PLATE_TOP + cap), DOWN, through,
                            "weapon_motor_stator", grip, head="cap", opts=ON_TOP, extra=METAL))
    for i, (x, y) in enumerate(P.ring(d, P.BELL_PCD, 2, d.bar_deg + 90)):
        out.append(ScrewRow(f"f_bar_{i}", "M2x6", (x, y, P.HUB_Z), UP, ["bar_hub", "weapon"], "weapon_motor_can", P.HUB_T + P.BAR_T,
                            before=("tub",), extra={"rotates_with": "weapon", **METAL}))
    return out


def drill(d, part, solid):
    return fc.drill(solid, part, screws(d))


def spec_entries(d):
    return fc.spec_records(screws(d))
