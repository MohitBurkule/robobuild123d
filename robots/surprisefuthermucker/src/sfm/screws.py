"""Every screw once: used to cut the holes in all parts it passes and to write spec `fasteners`."""
import math

from robot.cad.holes import hole_tool

from . import params as P

QUARTER = 90


def table():
    t = {}

    def add(id, at, axis, size, head, into, grip, through, thread, cbore=None, **kw):
        t[id] = dict(cbore=cbore, at=at, axis=axis, size=size, head=head, into=into, grip=grip, through=through, thread=thread, extra=kw)

    r = P.MOTOR_BC / 2
    for k in range(4):                          # diamond: front, top, rear, bottom, as in the photo
        a = P.rad(QUARTER * k)
        add(f"s_mot_{k}", (P.ARM_X1, P.AXIS_Y + r * math.cos(a), P.AXIS_Z + r * math.sin(a)), (-1, 0, 0), "M2x5", "csk", "tapped",
            P.SEAT_T, ["arm_r"], "wmotor_stator", lock="threadlock")
    r = P.BELL_BC / 2
    for k in (1, 3):                            # two of the bell's four holes, as in the photo
        a = P.rad(QUARTER * k)
        add(f"s_bell_{k}", (P.DISC_X1 - P.DISC_T, P.AXIS_Y + r * math.cos(a), P.AXIS_Z + r * math.sin(a)), (1, 0, 0), "M2x6", "button",
            "tapped", P.DISC_T, [f"plate_{i}" for i in range(P.PLATES)][::-1], "wmotor_can", lock="threadlock", cbore=P.BELL_SINK, access_before=["arm_l", "bearing"])
    for s, n in ((1, "r"), (-1, "l")):
        for k, y in enumerate(P.ARM_SCREW_Y):
            add(f"s_arm_{n}{k}", (s * P.ARM_SCREW_X, y, P.Z_BOT), (0, 0, 1), "M2x6", "csk", "insert", P.ARM_FOOT_Z - P.Z_BOT, ["chassis"],
                f"ins_arm_{n}{k}")
    for s, n in ((1, "r"), (-1, "l")):
        for k, (x, y) in enumerate(P.LID_SCREWS):
            add(f"s_lid_{n}{k}", (s * x, y, P.Z_TOP), (0, 0, -1), "M2x6", "button", "insert", P.LID_T, [f"lid_{n}"], f"ins_lid_{n}{k}")
    for k, s in enumerate((1, -1)):
        add(f"s_sw_{k}", (P.SWITCH_AT[0] + s * P.SWITCH_HOLE, P.SWITCH_AT[1], P.SWITCH_SEAT_Z + P.SWITCH_EAR_T), (0, 0, -1), "M2x4",
            "button", "insert", P.SWITCH_EAR_T, ["switch"], f"ins_sw_{k}", access_before=["lid_r"],
            axis_reason="the switch hangs between two posts by its two ears; the screws clamp the ears on the post tops, the body sides carry nothing")
    return t


def tool(f):
    return hole_tool(f["at"], f["axis"], f["size"], f["head"], f["into"], grip=f["grip"], fit="close" if f["cbore"] else "normal", cbore=f["cbore"])


def drill(solid, pid, hosts=()):
    """Cut every hole that belongs to part `pid` (its screws, and the bores of the inserts it hosts)."""
    for f in table().values():
        if pid in f["through"] or pid == f["thread"]:
            solid = solid - tool(f)[0]
        if f["thread"] in hosts:
            solid = solid - insert_bore(f)
    return solid


def rounded_end(c):
    import build123d as bd

    return bd.fillet(c.faces().sort_by(bd.Axis.Z)[-1].edges(), P.FILLET)


def insert_bore(f):
    """The insert's bore, run on past it so the screw tip has room."""
    import build123d as bd

    d = bd.Vector(*f["axis"])
    r = tool(f)[1].hole["insert_d"] / 2
    length = max(P.BORE_MIN, float(f["size"].split("x")[1]) - f["grip"] + P.BORE_PAST)
    return bd.Plane(origin=bd.Vector(*f["at"]) + d * (f["grip"] + length / 2), z_dir=d) * rounded_end(bd.Cylinder(r, length))
