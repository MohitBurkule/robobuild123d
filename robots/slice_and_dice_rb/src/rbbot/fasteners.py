"""Every screw once: the same record cuts the holes in the parts it crosses and writes the spec entry."""
from robot.cad import fastener_catalog as fc
from robot.cad.fastener_catalog import ScrewRow

from . import params as P

DOWN, BACK, RIGHT, LEFT = (0, 0, -1), (0, -1, 0), (1, 0, 0), (-1, 0, 0)
METAL = {"lock": "threadlock"}
ON_TOP = {"cbore": 0.0}      # heads stand on the part, not in it


def screws():
    out = []
    for name, (x, y) in zip(("front", "mid"), P.LID_SCREWS):
        for s, tag in ((1, "r"), (-1, "l")):
            out.append(ScrewRow(f"f_lid_{name}_{tag}", "M2x6", (s * x, y, P.TOP), DOWN, ["lid"], "tub", P.LID_T))
    for i, (y, z) in enumerate(P.ring(P.WM_PCD, P.WM_BOLTS, P.MOUNT_DEG)):
        out.append(ScrewRow(f"f_motor_{i}", "M2x5", (P.MOUNT_X, y, z), RIGHT, ["motor_mount"], "weapon_motor_stator", P.MOUNT_T,
                            head="cap", opts=ON_TOP, before=("tub",), extra=METAL))
    for i, (y, z) in enumerate(P.ring(P.BELL_PCD, 2, P.BAR_DEG)):
        out.append(ScrewRow(f"f_bar_{i}", "M2x6", (P.HUB_X, y, z), LEFT, ["bar_hub", "weapon"], "weapon_motor_can", P.HUB_T + P.BAR_T,
                            before=("tub",), extra={"rotates_with": "weapon", **METAL}))
    for i, (x, y) in enumerate(P.FOOT_SCREWS):
        out.append(ScrewRow(f"f_mount_{i}", "M2x8", (x, y, P.FOOT_Z + P.FOOT_T), DOWN, ["motor_mount"], "tub", P.FOOT_T, before=("lid",)))
    for side, s in (("r", -1), ("l", 1)):
        x, y, z = P.FORK_X[side] + s * P.FORK_SCREW_U, P.HALF_D + P.FLANGE_T, P.FORK_SCREW_Z
        out.append(ScrewRow(f"f_fork_{side}", "M2x8", (x, y, z), BACK, [f"fork_{side}"], "tub", P.FLANGE_T))
        out.append(ScrewRow(f"f_tine_{side}", "M2x10", (P.FORK_X[side] - P.FORK_W / 2, *P.TINE_PIN), RIGHT, [f"fork_{side}", f"tine_{side}"],
                            f"fork_{side}", P.FORK_W / 2 + P.TINE_U + P.TINE_T / 2 + P.SNUG / 2))
    return out


def drill(part, solid):
    return fc.drill(solid, part, screws())


def spec_entries():
    return fc.spec_records(screws())
