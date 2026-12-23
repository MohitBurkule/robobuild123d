"""Every screw once: where its head sits, which way it points, what it clamps. Cutters and spec records come from here."""
from robot.cad.holes import hole_tool

from . import params as P
from . import shapes as S


def table():
    """id -> (size, surface point, direction, grip, through, into, tool options)."""
    out = {}
    for i, (x, v) in enumerate(P.PLATE_SCREWS):
        for n, s in (("r", 1), ("l", -1)):
            out[f"plate_{n}{i}"] = ("M2x8", S.plate_point(s * x, v), (0, -P.SIN, -P.COS), P.PLATE_T, ["flipper"], "bracket", {})
    for n, s in (("r", 1), ("l", -1)):
        out[f"lid_{n}"] = ("M2x8", (s * P.LID_SCREW[0], P.LID_SCREW[1], P.LID_TOP), (0, 0, -1), P.LID_T, ["lid"], "tub", {})
        out[f"lid_side_{n}"] = ("M2x6", (s * P.BODY_X, *P.SIDE_SCREW), (-s, 0, 0), P.WALL + P.SLIDE, ["tub"], "lid", {})
    out["pivot_lid"] = ("M2x16", (P.KNUCKLES[0][1], *P.A), (-1, 0, 0), P.KNUCKLES[0][1] - P.KNUCKLES[1][1], ["lid", "link"], "lid", {})
    out["pivot_link"] = ("M2x10", (P.LUG_R[1], *P.B), (-1, 0, 0), P.LUG_R[1] - P.LUG_A[1], ["bracket", "link"], "bracket", {})
    out["pivot_arm"] = ("M2x10", (P.LUG_A_THIN[1], *P.D), (-1, 0, 0), P.LUG_A_THIN[1] - P.LUG_E[1], ["bracket", "arm"], "bracket", {})
    out["horn_screw"] = ("M2x10", (P.ARM_X[0], *P.C), (1, 0, 0), P.SERVO_FRONT_X - P.ARM_X[0], ["arm"], "servo",
                         {"cbore": 1.5, "into": "through"})
    return out


def cutters():
    """id -> (solid to cut, record)."""
    return {k: hole_tool(at=at, axis=axis, fastener=size, head="button", into=opt.get("into", "tapped"), grip=grip,
                         cbore=opt.get("cbore", 0.0), **({"side": "head"} if opt.get("into") == "through" else {}))
            for k, (size, at, axis, grip, _, _, opt) in table().items()}


def drill(shape, part):
    """Cut every screw that goes through or into `part`."""
    cut = cutters()
    for k, (*_, through, into, _) in table().items():
        if part in through or part == into:
            shape -= cut[k][0]
    return shape
