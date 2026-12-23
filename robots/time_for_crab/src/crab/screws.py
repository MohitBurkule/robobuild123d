"""Every screw once: the same record cuts the holes in the parts it crosses and writes the spec entry."""
from robot.cad.holes import hole_tool

from . import params as P

DOWN, FORWARD, RIGHT = (0, 0, -1), (0, 1, 0), (1, 0, 0)
HEX = {"M1.6": "hex1.5", "M2": "hex1.5", "M3": "hex2.5"}
SIDES = (("r", 1), ("l", -1))


def _screw(sid, size, at, axis, through, into, grip, head="cap", mode="tapped", tool=None, extra=None, **kw):
    return dict(id=sid, size=size, at=at, axis=axis, through=through, into=into, grip=grip, head=head, mode=mode,
                tool=tool or HEX[size.split("x")[0]], extra=extra or {}, kw=kw)


def _all():
    out = []
    for n, s in SIDES:
        out.append(_screw(f"f_pivot_{n}", "M3x20", (s * P.PIVOT[0], P.PIVOT[1], P.LID_TOP), DOWN, ["lid", "tub"], f"nut_pivot_{n}",
                          P.LID_TOP - P.BELLY_Z - 2.0, mode="nut", nut="thin", tool="slotted",
                          extra={"rotates_with": "fixed"}))
        out.append(_screw(f"f_rear_{n}", "M2x8", (s * P.REAR_SCREW[0], P.REAR_SCREW[1], P.LID_TOP), DOWN, ["lid"], "tub",
                          P.LID_TOP - P.REAR_JOINT, cbore=P.LID_TOP - P.REAR_SEAT, cbore_clear=P.REAR_HOLE_CLEAR))
        out.append(_screw(f"f_clamp_{n}", "M3x8", (s * P.CLAMP[0], P.CLAMP[1], P.ARM_TOP), DOWN, [f"claw_{n}"], f"tube_{n}",
                          P.ARM_TOP - P.TUBE_Z - P.TUBE_R, head="button", tool="hex2", extra={"lock": "threadlock"}))
        out.append(_screw(f"f_switch_{n}", "M2x6", (s * P.SWITCH_HOLE, P.REAR_Y, P.SWITCH_Z), FORWARD, ["tub", "switch"],
                          f"nut_switch_{n}", P.WALL + 0.5, head="button", mode="through", tool="hex1.3"))
    out.append(_screw("f_hatch", "M2x8", (0, P.HATCH_SCREW_Y, P.LID_TOP), DOWN, ["hatch"], "lid", P.HATCH_T, head="button",
                      cbore=0.0, tool="hex1.3"))
    for i, (y, z) in enumerate(P.BOX_SCREWS):
        out.append(_screw(f"f_box_{i}", "M2x8", (P.COVER_X0, y, z), RIGHT, ["gearbox_cover"], "gearbox_body", P.COVER_X1 - P.COVER_X0,
                          head="button", cbore=P.BOX_SCREW_SINK, tool="hex1.3"))
    for i, s in enumerate((-1, 1)):
        out.append(_screw(f"f_motor_{i}", "M1.6x4", (P.MOTOR_FACE_X - P.FACE_WALL, P.CLAW_MOTOR_Y, P.CLAW_MOTOR_Z + s * P.MOTOR_SCREW), RIGHT,
                          ["gearbox_body"], "claw_motor", P.FACE_WALL, head="csk", tool="hex0.9", sink=0.1,
                          extra={"access_before": ["pinion", "leadscrew_gear", "leadscrew", "gearbox_cover"], "lock": "threadlock",
                                 "reason": "the gearmotor has threads only in its gearbox face, so its screws run along its shaft"}))
    return out


SCREWS = _all()


def _tool(s):
    return hole_tool(s["at"], s["axis"], s["size"], head=s["head"], into=s["mode"], grip=s["grip"], **s["kw"])


def _thread(s):
    """The threaded half alone, from the joint face down."""
    rec = _tool(s)[1]
    face = [p + a * s["grip"] for p, a in zip(s["at"], s["axis"])]
    engage = s["kw"].get("cbore", 0.0) + rec.hole["length"] - s["grip"]
    return hole_tool(face, s["axis"], s["size"], head=s["head"], into="tapped", side="thread", engage=engage)


def drill(part, solid):
    for s in SCREWS:
        if part in s["through"]:
            solid = solid - _tool(s)[0]
        elif part == s["into"]:
            solid = solid - _thread(s)[0]
    return solid


def spec_entries():
    return [_tool(s)[1].to_spec(s["id"], through=s["through"], threads_into=s["into"], tool=s["tool"], removable=True, **s["extra"])
            for s in SCREWS]
