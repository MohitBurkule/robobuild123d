"""Every screw once: used to cut the holes in all parts it passes and to write spec `fasteners`."""
import math

from robot.cad import fastener_catalog as fc

from . import params as P

SIDES = ((1, "r"), (-1, "l"))
NUT_HEAD_CLEAR = 0.01               # screws with a nut lie on the outside: nothing to clear above their heads
INSERT_HOST = "tub"                 # all inserts sit in the pillars of the front wall


def table():
    t = {}

    def add(id, at, axis, size, head, into, grip, through, thread, **kw):
        opts = {"cbore": 0.0, "head_clear": NUT_HEAD_CLEAR} if into == "nut" else {"cbore": 0.0}
        t[id] = fc.ScrewRow(id, size, at, axis, through, thread, grip, into, head, opts=opts, extra=kw)

    nx, nz = P.guard_normal()
    for s, n in SIDES:
        for k, (x, y) in enumerate(P.PLATE_SCREWS):
            grip = P.POST_GRIP + P.GAP + P.PLATE_T
            add(f"s_plate_{n}{k}", (s * x, y, P.TUB_TOP - P.POST_GRIP), (0, 0, 1), "M2x8", "cap", "nut", grip, ["tub", "plate"], f"nut_{n}{k}")
        for e, y in (("f", P.BAR_FRONT_Y + P.LUG_L / 2), ("b", P.BAR_REAR_Y - P.LUG_L / 2)):
            for k, z in enumerate(P.LUG_Z):
                add(f"s_guard_{n}{e}{k}", (s * P.guard_x(z), y, z), (-s * nx, 0, -nz), "M2x6", "button", "tapped", P.GUARD_T + P.GUARD_GAP, ["guard"], "tub",
                    axis_reason="the skirt's sides lie flat on the lug faces, square to this screw; its rear panel only stands near the tub's rear wall")
        add(f"s_lip_{n}", (s * P.LIP_SCREW[0], P.GUARD_FRONT_Y, P.LIP_SCREW[1]), (0, -1, 0), "M2x6", "button", "tapped", P.GUARD_T + P.GUARD_GAP, ["guard"], f"arm_{n}")
        for k, (y, z) in enumerate(P.ARM_WALL_SCREWS):
            add(f"s_arm_{n}{k}", (s * P.TUB_X, y, z), (-s, 0, 0), "M2x8", "button", "insert", P.ARM_T + P.GAP, [f"arm_{n}"], f"ins_{n}{k}",
                access_before=["guard"], lock="threadlock")
        for k in (1, -1):
            add(f"s_drive_{n}{'ab'[k < 0]}", (s * (P.TUB_X + P.MOTOR_PLINTH_T), P.WHEEL_Y + k * P.MOTOR_SCREW_Y, P.WHEEL_R), (-s, 0, 0), "M1.6x3", "csk", "tapped",
                P.MOTOR_PLINTH_T + P.TUB_WALL + P.GAP, ["tub"], f"drive_{n}", access_before=["guard", f"wheel_{n}", f"hub_{n}"], lock="threadlock")
        for k, (y, z) in enumerate(P.SPIKE_SCREWS):
            add(f"s_spike_{n}{k}", (s * P.TUB_X, y, z), (-s, 0, 0), "M2x8", "button", "nut", P.ARM_T + P.GAP + P.SPIKE_T, [f"arm_{n}", f"spike_{n}"], f"nut_spike_{n}{k}",
                access_before=["guard"], lock="threadlock")
    for d, phase in P.WMOTOR_BC:
        for k in (0, 180):
            a = P.rad(phase + k + P.WMOTOR_TURN)
            at = (P.TUB_X, P.AXIS_Y + d / 2 * math.cos(a), P.AXIS_Z + d / 2 * math.sin(a))
            add(f"s_wm_{int(d)}{'ab'[k > 0]}", at, (-1, 0, 0), "M2x8", "button", "tapped", P.ARM_T + P.MOTOR_PAD_T + P.GAP, ["arm_r"], "wmotor_stator", access_before=["guard"],
                lock="threadlock")
    for k, (y, z) in enumerate(tie_spots()):
        add(f"s_tie{k}", (P.FLANGE_X0, y, z), (1, 0, 0), P.TIE, "cap", "tapped", P.WMOTOR_X - P.WMOTOR_HALF - P.FLANGE_X0, ["axle", "cup", "ring_l", "drum", "ring_r"], "wmotor_bell", access_before=["arm_l", "bearing"], lock="threadlock")
    return t


def tie_spots(centre=(P.AXIS_Y, P.AXIS_Z)):
    r = P.BELL_BC / 2
    return [(centre[0] + r * math.cos(P.rad(a)), centre[1] + r * math.sin(P.rad(a))) for a in P.BELL_HOLES]


def _passing(s):
    return s.head_cutter() if s.thread == "nut" else s.cutter()


def drill(solid, pid):
    rows = table().values()
    hosted = [s.into for s in rows if s.thread == "insert"] if pid == INSERT_HOST else ()
    return fc.drill(solid, pid, rows, hosted, passing=_passing)
