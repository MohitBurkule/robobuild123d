"""Every screw once: the same record cuts the holes in the parts it crosses and writes the spec entry."""
import math

from robot.cad.holes import hole_tool

from . import params as P

DOWN, RIGHT, LEFT = (0, 0, -1), (1, 0, 0), (-1, 0, 0)
HEX = "hex1.3"
HEAD_SINK = 1.6


def _ring(pcd, n, phase):
    r = pcd / 2
    return [(P.AXIS_Y + r * math.cos(a), P.AXIS_Z + r * math.sin(a))
            for a in (math.radians(phase + 360 * i / n) for i in range(n))]


def _screws():
    out = []

    def add(sid, size, at, axis, through, into, grip, cbore=0.0, **extra):
        out.append(dict(id=sid, size=size, at=at, axis=axis, through=through, into=into, grip=grip, cbore=cbore, extra=extra))

    plate = [("corner_r", P.CORNER_SCREW), ("step_r", P.STEP_SCREW), ("deck", P.DECK_SCREW), ("rear", P.REAR_SCREW)]
    plate += [(n[:-1] + "l", (-x, y)) for n, (x, y) in plate[:2]]
    for name, (x, y) in plate:
        add(f"f_plate_{name}", "M2x6", (x, y, P.PLATE_TOP), DOWN, ["top_plate"], "tub", P.PLATE_T)
    for i, (x, y) in enumerate(P.BLOCK_SCREWS):
        add(f"f_block_{i}", "M2x8", (x, y, P.PLATE_TOP + P.BB_FOOT_T), DOWN, ["bearing_block", "top_plate"], "tub",
            P.PLATE_T + P.BB_FOOT_T)
    add("f_bracket_pillar", "M2x16", (P.PILLAR_X, P.PILLAR_Y, P.PLATE_TOP + P.PILLAR_H), DOWN, ["motor_bracket", "top_plate"],
        "tub", P.PLATE_T + P.PILLAR_H)
    add("f_bracket_lug", "M2x8", (P.LUG_X, P.LUG_Y, P.PLATE_TOP + P.LUG_T), DOWN, ["motor_bracket", "top_plate"], "tub",
        P.PLATE_T + P.LUG_T)
    metal = {"lock": "threadlock"}
    for i, (y, z) in enumerate(_ring(P.WM_BASE_PCD, 4, 45)[1:3]):        # the two holes behind the pillar
        add(f"f_motor_{i}", "M2x5", (P.BR_X0, y, z), RIGHT, ["motor_bracket"], "weapon_motor_stator", P.WM_BASE_X - P.BR_X0,
            cbore=P.WM_BASE_X - P.BR_X0 - P.MOTOR_GRIP, **metal)
    later = ["bearing_block", "bearing_carrier", "weapon_bearing"]
    face = P.DISC_T / 2 + P.COLLAR_T
    for i, (y, z) in enumerate(_ring(P.HUB_PCD, 2, 45)):
        add(f"f_disc_{i}", "M2x4", (face, y, z), LEFT, ["disc_collar", "weapon"], "disc_hub", P.COLLAR_T + P.PILOT_SHY,
            cbore=HEAD_SINK, access_before=later, rotates_with="weapon", **metal)
    return out


SCREWS = _screws()


def _tool(s):
    return hole_tool(s["at"], s["axis"], s["size"], head="button", into="tapped", grip=s["grip"], cbore=s["cbore"])


def _thread(s):
    """The threaded half alone, from the joint face down."""
    rec = _tool(s)[1]
    face = [p + a * s["grip"] for p, a in zip(s["at"], s["axis"])]
    engage = s["cbore"] + rec.hole["length"] - s["grip"]
    return hole_tool(face, s["axis"], s["size"], head="button", into="tapped", side="thread", engage=engage)


def drill(part, solid):
    """Cut every hole that crosses `part`."""
    for s in SCREWS:
        if part in s["through"]:
            solid = solid - _tool(s)[0]
        elif part == s["into"]:
            solid = solid - _thread(s)[0]
    return solid


def spec_entries():
    return [_tool(s)[1].to_spec(s["id"], through=s["through"], threads_into=s["into"], tool=HEX, removable=True, **s["extra"])
            for s in SCREWS]
