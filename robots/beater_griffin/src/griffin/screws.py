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
            add(f"s_lid_{n}{k}", (s * P.LID_SCREW_X, y, P.LID_TOP), (0, 0, -1), "M2x6", "cap", "insert", P.LID_T, ["lid"],
                f"ins_lid_{n}{k}", "hex1.5")
        for k, z in enumerate(P.POD_SCREW_Z):
            add(f"s_pod_{n}{k}", (s * P.CHEEK_IN, P.POD_SCREW_Y, z), (s, 0, 0), "M2x8", "button", "insert",
                P.POD_X0 - P.CHEEK_IN, ["body"], f"ins_pod_{n}{k}", "hex1.3", cbore=P.POD_CBORE, access_before=["beater"],
                lock="threadlock")
        y, z = P.POD_REAR_SCREW
        add(f"s_pod_{n}2", (s * P.IN_X, y, z), (s, 0, 0), "M2x5", "button", "insert", P.POD_X0 - P.IN_X, ["body"],
            f"ins_pod_{n}2", "hex1.3", access_before=["lid", "battery"])
        for k in (1, -1):
            add(f"s_drive_{n}{'ab'[k < 0]}", (s * P.BODY_X, P.WHEEL_Y + k * P.MOTOR_SCREW_Y, P.WHEEL_R), (-s, 0, 0), "M1.6x3", "csk",
                "tapped", P.BODY_WALL + P.GAP, ["body"], f"drive_{n}", "hex0.9", access_before=[f"tyre_{n}", f"hub_{n}"],
                lock="threadlock")
    for d, phase in P.BASE_BC:
        for k in (0, 180):
            a = P.rad(phase + k)
            add(f"s_wm_{int(d)}{'ab'[k > 0]}", (P.BODY_X, *motor_hole(d / 2, a)), (-1, 0, 0), "M2x8", "csk", "tapped",
                P.BODY_X - P.CHEEK_IN + P.GAP, ["body"], "wmotor_stator", "hex1.3", access_before=["pod_r"], lock="threadlock")
    for k in (1, -1):
        add(f"s_bell_{'ab'[k < 0]}", P.rotor_point(P.BELL_TOP - P.GAP - P.WEB_T, 0, k * P.BELL_BC / 2), (1, 0, 0), "M2x5", "cap", "tapped",
            P.WEB_T + P.GAP, ["beater"], "wmotor_bell", "hex1.5", lock="threadlock")
    return t


def motor_hole(r, a):
    return (P.AXIS_Y + r * math.cos(a), P.AXIS_Z + r * math.sin(a))


def tool(f):
    kw = {} if f["head"] == "csk" else {"cbore": f["cbore"]}
    return hole_tool(f["at"], f["axis"], f["size"], f["head"], f["into"], grip=f["grip"], **kw)


def drill(solid, pid, host_inserts=()):
    for f in table().values():
        if pid in f["through"] or pid == f["thread"] or f["thread"] in host_inserts:
            solid = solid - tool(f)[0]
    return solid
