"""Every screw once: used to cut the holes in all parts it passes and to write spec `fasteners`."""
import math

from robot.cad import fastener_catalog as fc

from . import params as P

SIDES = ((1, "r"), (-1, "l"))


def table():
    t = {}

    def add(id, at, axis, size, head, into, grip, through, thread, **kw):
        opts = {"csk_clear": P.CSK_CLEAR} if head == "csk" else {"cbore": 0.0}
        t[id] = fc.ScrewRow(id, size, at, axis, through, thread, grip, into, head, opts=opts, extra=kw)

    nx, ny = P.corner_normal()
    for s, n in SIDES:
        for k, (x, y, host) in enumerate(P.LID_SCREWS):
            arm = host == "arm"
            add(f"s_lid_{n}{k}", (s * x, y, P.TOP), (0, 0, -1), "M2x8" if arm else "M2x6", "button", "tapped" if arm else "insert", P.LID_T + P.GAP,
                ["lid"], f"arm_{n}" if arm else f"ins_lid_{n}{k}")
        for k, (y, z) in enumerate(P.ARM_SCREWS):
            add(f"s_arm_{n}{k}", (s * P.corner_x(y), y, z), (s * nx, ny, 0), "M2x8", "csk", "insert", P.OUTER + P.GAP, ["body"],
                f"ins_arm_{n}{k}", lock="threadlock")
    m = P.MOTOR_SIDE
    for d, phase in P.BASE_BC:
        for k in (0, 180):
            a = P.rad(phase + k)
            add(f"s_wm_{int(d)}{'ab'[k > 0]}", (m * P.ARM_X1, P.AXIS_Y + d / 2 * math.cos(a), P.AXIS_Z + d / 2 * math.sin(a)), (-m, 0, 0),
                "M2x8", "csk", "tapped", P.ARM_X1 - P.ARM_X0 - P.MOTOR_SINK + P.GAP, [P.motor_arm()], "wmotor_stator", lock="threadlock")
    r = P.BELL_BC / 2 * math.sqrt(0.5)
    for k in (1, -1):
        add(f"s_bell_{'ab'[k < 0]}", (m * (P.BELL_TOP - P.GAP - P.WEB_T), P.AXIS_Y + k * r, P.AXIS_Z - m * k * r), (m, 0, 0), "M2x5", "cap",
            "tapped", P.WEB_T + P.GAP, ["rotor"], "wmotor_bell", lock="threadlock",
            reason="the web is clamped flat on the bell's end face along the screws; the teeth only pass beside the bell with air")
    return t


def _threaded(s):
    """Only the tapped part of the hole, starting just above the joint face, so no skin is left there."""
    start = s.grip - 2 * P.GAP
    return s.thread_cutter(start, engage=s.length - start)


def host(ins):
    """Part an insert sits in."""
    _, what, tail = ins.split("_")
    return "body" if what == "lid" else f"arm_{tail[0]}"


def drill(solid, pid):
    rows = table().values()
    return fc.drill(solid, pid, rows, [s.into for s in rows if s.thread == "insert" and host(s.into) == pid], threaded=_threaded)
