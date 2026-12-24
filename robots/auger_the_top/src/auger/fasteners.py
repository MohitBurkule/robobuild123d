"""One table of every screw; the same table drills the parts and writes the spec's fastener records."""

from robot.cad import fastener_catalog as fc
from robot.cad.fastener_catalog import ScrewRow as Screw

from . import params as P


def table():
    out = []
    for sx, s in ((1, "r"), (-1, "l")):
        for n, (x, y) in enumerate(P.DECK_SCREWS):
            out.append(Screw(f"f_deck_{s}{n}", "M2x8", (sx * x, y, P.Z_DECK), (0, 0, -1), ("deck",), "tub", P.DECK))
        for n, fx in enumerate(P.FORK_X):
            half = P.BOSS_W / 2
            # the outer bolt goes in through the end cap, the inner one from the middle, as on the real robot
            face = 1 if n == 0 else -1
            out.append(Screw(f"f_fork_{s}{n}", "M2x16", (sx * (fx + face * half), P.BOSS_Y, P.BOSS_Z), (-sx * face, 0, 0),
                             ("tub", f"fork_{s}{n}"), f"nut_{s}{n}", P.BOSS_W, "through"))
        for n, (r, h) in enumerate(P.HEAD_SCREWS):
            out.append(Screw(f"f_head_{s}{n}", "M2x8", (sx * (P.ARM_IN + P.ARM_T), P.PIVOT_Y + r, P.PIVOT_Z + h), (-sx, 0, 0),
                             (f"arm_{s}",), "head",
                             P.ARM_T - P.HEAD_SEAT))
        out.append(Screw(f"f_sw_{s}", "M2x6", (sx * P.SWITCH_SCREW_X, P.Y_REAR - P.SWITCH_FLANGE, P.SWITCH_Z), (0, 1, 0), ("switch",), "tub",
                         P.SWITCH_FLANGE, reason="Clamps the ears flat on the rear wall; the body only passes through a hole with clearance"))
        out.append(Screw(f"f_servo_{s}", "M2x8", (P.EAR_X - P.EAR_T / 2, P.SERVO_Y + sx * P.EAR_PITCH / 2, P.PIVOT_Z),
                         (1, 0, 0), ("servo",), "deck", P.EAR_T,
                         reason="Servo hangs in its ears: these screws only stop it sliding out, the pocket walls carry the arm torque"))
    for n, d in enumerate(P.HORN_SCREWS):
        at = (-(P.ARM_IN + P.ARM_T), P.PIVOT_Y + d * P.HORN_DIR[0], P.PIVOT_Z + d * P.HORN_DIR[1])
        out.append(Screw(f"f_horn_{n}", "M2x6", at, (1, 0, 0), ("arm_l",), "horn", P.ARM_T))
    for n, (dx, dy) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        out.append(Screw(f"f_motor_{n}", "M2x6", (dx * P.STATOR_PCR, P.MOTOR_Y + dy * P.STATOR_PCR, P.HEAD_BOT_Z + P.HEAD_T),
                         (0, 0, -1), ("head",), "motor", P.HEAD_T, "through"))
    return out


def drill(pid, solid):
    return fc.drill(solid, pid, table(), passing=Screw.head_cutter, threaded=lambda s: s.thread_cutter(engage=s.length))


def records():
    return fc.spec_records(table())
