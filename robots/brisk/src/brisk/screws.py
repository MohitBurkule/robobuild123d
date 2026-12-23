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
    out["lid_side_r"] = ("M2x8", (P.BODY_X, *P.SIDE_SCREW), (-1, 0, 0), P.WALL + P.SLIDE, ["tub"], "lid", {})
    out["lid_side_l"] = ("M2x5", (-P.BODY_X, *P.SIDE_SCREW_L), (1, 0, 0), P.WALL + P.SLIDE, ["tub"], "insert_lid", {"into": "insert"})
    for k, size, x0, x1, yz, through in (("lid", "M2x16", P.KNUCKLES[0][1], P.KNUCKLES[1][0], P.A, ["lid", "link"]),
                                         ("link", "M2x10", P.LUG_R[1], P.LUG_A[0], P.B, ["bracket", "link"]),
                                         ("arm", "M2x10", P.LUG_A_THIN[1], P.LUG_E[0], P.D, ["bracket", "arm"])):
        out[f"pivot_{k}"] = (size, (x0, *yz), (-1, 0, 0), x0 - x1 - P.NUT_T - P.NUT_IN[k], through, f"nut_{k}", {"into": "nut", "far": x1})
    out["horn_screw"] = ("M2x10", (P.ARM_X[0], *P.C), (1, 0, 0), P.SERVO_FRONT_X - P.ARM_X[0], ["arm"], "servo",
                         {"cbore": 1.5, "into": "through"})
    return out


def cutters():
    """id -> (solid to cut, record)."""
    return {k: hole_tool(at=at, axis=axis, fastener=size, head="button", into=opt.get("into", "tapped"), grip=grip,
                         cbore=opt.get("cbore", 0.0), **({"side": "head"} if opt.get("into") == "through" else {}))
            for k, (size, at, axis, grip, _, _, opt) in table().items()}


def drill(shape, part):
    """Cut every screw that goes through or into `part` (a nut pocket or insert bore belongs to the part that holds it)."""
    cut = cutters()
    for k, (*_, through, into, opt) in table().items():
        if part in through or part == into or (part, into) == ("lid", "insert_lid"):
            tool = cut[k][0]
            if "far" in opt:                                   # a nut pocket ends at the lug's own outer face
                tool = tool & S.span(opt["far"] - 0.5, 60, -60, 60, 0, 60)
            shape -= tool
    return shape
