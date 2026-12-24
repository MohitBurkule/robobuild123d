"""Every screw once: used to cut the holes in all parts it passes and to write spec `fasteners`."""
import math

from robot.cad.holes import hole_tool

from . import params as P

SIDES = ((1, "r"), (-1, "l"))


def table():
    t = {}

    def add(id, at, axis, size, head, into, grip, through, thread, tool, **kw):
        t[id] = dict(at=at, axis=axis, size=size, head=head, into=into, grip=grip, through=through, thread=thread, tool=tool, extra=kw)

    nx, ny = P.corner_normal()
    for s, n in SIDES:
        for k, (x, y, host) in enumerate(P.LID_SCREWS):
            arm = host == "arm"
            add(f"s_lid_{n}{k}", (s * x, y, P.TOP), (0, 0, -1), "M2x8" if arm else "M2x6", "button", "tapped" if arm else "insert", P.LID_T + P.GAP,
                ["lid"], f"arm_{n}" if arm else f"ins_lid_{n}{k}", "hex1.3")
        x = P.corner_x(P.ARM_SCREW_Y)
        for k, z in enumerate(P.ARM_SCREW_Z):
            add(f"s_arm_{n}{k}", (s * x, P.ARM_SCREW_Y, z), (s * nx, ny, 0), "M2x8", "csk", "insert", P.OUTER + P.GAP, ["body"],
                f"ins_arm_{n}{k}", "hex1.3", lock="threadlock")
    for d, phase in P.BASE_BC:
        for k in (0, 180):
            a = P.rad(phase + k)
            add(f"s_wm_{int(d)}{'ab'[k > 0]}", (P.ARM_X1, P.AXIS_Y + d / 2 * math.cos(a), P.AXIS_Z + d / 2 * math.sin(a)), (-1, 0, 0),
                "M2x8", "csk", "tapped", P.ARM_X1 - P.ARM_X0 - P.MOTOR_SINK + P.GAP, ["arm_r"], "wmotor_stator", "hex1.3", lock="threadlock")
    r = P.BELL_BC / 2 * math.sqrt(0.5)
    for k in (1, -1):
        add(f"s_bell_{'ab'[k < 0]}", (P.BELL_TOP - P.GAP - P.WEB_T, P.AXIS_Y + k * r, P.AXIS_Z - k * r), (1, 0, 0), "M2x5", "cap",
            "tapped", P.WEB_T + P.GAP, ["rotor"], "wmotor_bell", "hex1.5", lock="threadlock",
            reason="the web is clamped flat on the bell's end face along the screws; the teeth only pass beside the bell with air")
    return t


def tool(f):
    return hole_tool(f["at"], f["axis"], f["size"], f["head"], f["into"], grip=f["grip"], **({"csk_clear": P.CSK_CLEAR} if f["head"] == "csk" else {"cbore": 0.0}))


def thread_tool(f):
    """Only the tapped part of the hole, starting just above the joint face, so no skin is left there."""
    size, length = f["size"].split("x")
    start = f["grip"] - 2 * P.GAP
    at = [a + d * start for a, d in zip(f["at"], f["axis"])]
    return hole_tool(at, f["axis"], f["size"], f["head"], "tapped", side="thread", engage=float(length) - start)


def host(ins):
    """Part an insert sits in."""
    _, what, tail = ins.split("_")
    return "body" if what == "lid" else f"arm_{tail[0]}"


def drill(solid, pid):
    for f in table().values():
        if pid == f["thread"]:
            solid = solid - thread_tool(f)[0]
        elif pid in f["through"] or (f["into"] == "insert" and host(f["thread"]) == pid):
            solid = solid - tool(f)[0]
    return solid
