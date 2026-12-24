"""Every screw once: used to cut the holes in all parts it passes and to write spec `fasteners`."""
import math

from robot.cad.holes import hole_tool

from . import params as P

SIDES = ((1, "r"), (-1, "l"))


def table():
    t = {}

    def add(id, at, axis, size, head, into, grip, through, thread, tool, cbore=0.0, **kw):
        t[id] = dict(at=at, axis=axis, size=size, head=head, into=into, grip=grip, through=through, thread=thread, tool=tool,
                     cbore=cbore, extra=kw)

    for s, n in SIDES:
        for k, y in enumerate(P.LID_SCREW_Y):
            add(f"s_lid_{n}{k}", (s * P.LID_SCREW_X, y, P.LID_TOP), (0, 0, -1), "M2x6" if k else "M2x8", "cap", "insert" if k else "tapped", P.LID_T,
                ["lid"], f"ins_lid_{n}{k}" if k else f"cheek_{n}", "hex1.5")
        for k, z in enumerate(P.POD_SCREW_Z):
            add(f"s_pod_{n}{k}", (s * P.CHEEK_IN, P.POD_SCREW_Y, z), (s, 0, 0), "M2x12", "button", "tapped",
                P.POD_X0 - P.CHEEK_IN, [f"cheek_{n}"], f"pod_{n}", "hex1.3", access_before=["beater"],
                lock="threadlock")
        y, z = P.POD_REAR_SCREW
        add(f"s_pod_{n}2", (s * P.IN_X, y, z), (s, 0, 0), "M2x8", "button", "tapped", P.POD_X0 - P.IN_X, ["body"],
            f"pod_{n}", "hex1.3", access_before=["lid", "battery"])
        for k, (y, z) in enumerate(P.TONGUE_SCREWS):
            add(f"s_cheek_{n}{k}", (s * P.BODY_X, y, z), (-s, 0, 0), "M2x6", "csk", "insert", P.TONGUE_WALL + P.GAP, ["body"],
                f"ins_cheek_{n}{k}", "hex1.3", access_before=[f"pod_{n}", f"wheel_{n}", f"hub_{n}"], lock="threadlock")
        for k in (1, -1):
            add(f"s_drive_{n}{'ab'[k < 0]}", (s * P.BODY_X, P.WHEEL_Y + k * P.MOTOR_SCREW_Y, P.WHEEL_R), (-s, 0, 0), "M1.6x3", "csk",
                "tapped", P.BODY_WALL + P.GAP, ["body"], f"drive_{n}", "hex0.9", access_before=[f"pod_{n}", f"wheel_{n}", f"hub_{n}"],
                lock="threadlock")
    for d, phase in P.BASE_BC:
        for k in (0, 180):
            a = P.rad(phase + k)
            add(f"s_wm_{int(d)}{'ab'[k > 0]}", (P.BODY_X, *motor_hole(d / 2, a)), (-1, 0, 0), "M2x8", "csk", "tapped",
                P.CHEEK_T + P.GAP, ["cheek_r"], "wmotor_stator", "hex1.3", access_before=["pod_r"], lock="threadlock")
    for k in (1, -1):
        add(f"s_bell_{'ab'[k < 0]}", P.rotor_point(P.BELL_TOP - P.GAP - P.WEB_T, 0, k * P.BELL_BC / 2), (1, 0, 0), "M2x5", "cap", "tapped",
            P.WEB_T + P.GAP, ["beater"], "wmotor_bell", "hex1.5", lock="threadlock",
            reason="the web is clamped flat on the bell's end face along the screws; the bars only pass beside the bell with 1.5 mm of air")
    return t


def motor_hole(r, a):
    return (P.AXIS_Y + r * math.cos(a), P.AXIS_Z + r * math.sin(a))


def tool(f):
    kw = {} if f["head"] == "csk" else {"cbore": f["cbore"]}
    return hole_tool(f["at"], f["axis"], f["size"], f["head"], f["into"], grip=f["grip"], **kw)


def thread_tool(f):
    """Only the tapped part of the hole, starting at the joint face."""
    size, length = f["size"].split("x")
    at = [a + d * f["grip"] for a, d in zip(f["at"], f["axis"])]
    return hole_tool(at, f["axis"], f["size"], f["head"], "tapped", side="thread", engage=f["cbore"] + float(length) - f["grip"])


def drill(solid, pid, host_inserts=()):
    for f in table().values():
        if pid == f["thread"]:
            solid = solid - thread_tool(f)[0]
        elif pid in f["through"] or f["thread"] in host_inserts:
            solid = solid - tool(f)[0]
    return solid
