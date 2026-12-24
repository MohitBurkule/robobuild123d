"""Every screw once: where its head sits, which way it points, what it clamps. Cutters and spec records come from here."""
import build123d as bd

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
        out[f"lid_{n}"] = ("M2x10", (s * P.LID_SCREW[0], P.LID_SCREW[1], P.LID_TOP), (0, 0, -1), P.LID_TOP - P.DECK_Z - P.FIT, ["lid"], "tub", {})
    out["lid_side_r"] = ("M2x8", (P.BODY_X, *P.SIDE_SCREW), (-1, 0, 0), P.WALL + P.ROOM / 2, ["tub"], "lid", {})
    out["horn_screw"] = ("M2x10", (P.ARM_X[0], *P.C), (1, 0, 0), P.SERVO_FRONT_X - P.ARM_X[0], ["arm"], "servo",
                         {"cbore": P.HORN_CBORE, "into": "through"})
    return out


def cutters():
    """id -> (solid to cut, record)."""
    return {k: hole_tool(at=at, axis=axis, fastener=size, head="button", into=opt.get("into", "tapped"), grip=grip,
                         cbore=opt.get("cbore", 0.0), **({"side": "head"} if opt.get("into") == "through" else {}))
            for k, (size, at, axis, grip, _, _, opt) in table().items()}


def bores(k, thread_x):
    """What pivot screw `k` needs: a running hole from its head to `thread_x`, a tapping hole beyond."""
    x0, length, yz, _ = P.PIVOTS[k]
    return S.rod_x(P.M2_RUN, thread_x, x0 + P.M2_HEAD_H + P.FIT, *yz) + S.rod_x(P.M2_PILOT, x0 - length - 1, thread_x, *yz)


def pivot(k):
    """Pivot screw as a solid: it is a hinge pin that rides with the part it is threaded into."""
    x0, length, yz, _ = P.PIVOTS[k]
    head = S.rod_x(P.M2_HEAD_R, x0, x0 + P.M2_HEAD_H, *yz)
    head = head.fillet(P.M2_HEAD_H / 2, [e for e in head.edges() if abs((e @ 0).X - x0 - P.M2_HEAD_H) < P.EPS])
    drive = bd.Pos(x0 + P.M2_HEAD_H, *yz) * (bd.Box(2 * P.CROSS_H, P.CROSS_W, P.CROSS_L) + bd.Box(2 * P.CROSS_H, P.CROSS_L, P.CROSS_W))
    return S.one(head + S.rod_x(P.M2_R, x0 - length, x0 + P.EPS, *yz) - drive)


def drill(shape, part):
    """Cut every screw that goes through or into `part`."""
    cut = cutters()
    for k, (*_, through, into, _) in table().items():
        if part in through or part == into:
            shape -= cut[k][0]
    return shape
