"""Every screw once: the same record cuts the holes in the parts it crosses and writes the spec entry."""
from . import params as P
from . import screws as S
from .tub import CAP_T

DOWN, UP = (0, 0, -1), (0, 0, 1)
METAL = {"lock": "threadlock"}


def screws(d):
    out = []
    for name, (x, y) in (("rear", P.REAR_SCREW), ("side", d.side_screw), ("front", P.FRONT_SCREW)):
        for s, tag in ((1, "r"), (-1, "l")):
            out.append(S.screw(f"f_plate_{name}_{tag}", "M2x8", (s * x, y, P.PLATE_TOP), DOWN, ["top_plate"], "tub", P.PLATE_T))
    cap = CAP_T if d.cap else 0.0
    grip = P.ARM_T + cap
    through = ["motor_cap", "top_plate"] if d.cap else ["top_plate"]
    for i, (x, y) in enumerate(P.ring(d, P.WM_PCD, 4)):
        out.append(S.screw(f"f_motor_{i}", "M2x5" if d.cap else "M2x4", (x, y, P.PLATE_TOP + cap), DOWN, through,
                           "weapon_motor_stator", grip, head="cap", **METAL))
    for i, (x, y) in enumerate(P.ring(d, P.BELL_PCD, 2, d.bar_deg + 90)):
        out.append(S.screw(f"f_bar_{i}", "M2x6", (x, y, P.HUB_Z), UP, ["bar_hub", "weapon"], "weapon_motor_can", P.HUB_T + P.BAR_T,
                           rotates_with="weapon", access_before=["tub"], **METAL))
    return out


def drill(d, part, solid):
    return S.drill(screws(d), part, solid)


def spec_entries(d):
    return S.spec_entries(screws(d))
