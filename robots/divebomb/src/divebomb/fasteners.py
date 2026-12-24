"""One table for every screw; the same rows cut the holes and write the spec records."""

from __future__ import annotations

import math

from robot.cad import fastener_catalog as fc
from robot.cad.fastener_catalog import ScrewRow as Screw

from . import params as P


def _strip(tag, x, tip, k, ys):
    n = 1 / math.hypot(1, k)
    for i, (y, size) in enumerate(zip(ys, P.STRIP_SCREWS), 1):
        at = (x, y + P.STRIP_T * k * n, P.ramp(y, tip, k) + P.STRIP_T * n)
        yield Screw(f"f_fork_{tag}{i}", size, at, (0, -k * n, -n), (f"strip_{tag}",), "tub", P.STRIP_T)


def table():
    out = [Screw(f"f_plate_{i}", "M2x8", (x, y, P.Z_TOP), (0, 0, -1), ("top_plate",), "tub", P.PLATE_T)
           for i, (x, y) in enumerate(P.PLATE_SCREWS, 1)]
    mid = sum(P.SIDE_FORK_X) / 2
    out += _strip("l", -mid, P.SIDE_TIP_Y, P.SIDE_K, P.SIDE_SCREWS)
    out += _strip("r", mid, P.SIDE_TIP_Y, P.SIDE_K, P.SIDE_SCREWS)
    out += _strip("m", sum(P.MID_FORK_X) / 2, P.MID_TIP_Y, P.MID_K, P.MID_SCREWS)
    x, y, z = P.SWITCH_AT
    out += [Screw(f"f_switch_{i}", "M2x6", (x, y + d, z + P.SWITCH_EAR_Z), (0, 0, -1), ("switch",), "tub", P.SWITCH_EAR_T,
                  reason="both ears lie flat on their posts under the heads; the side faces only locate the switch")
            for i, d in enumerate((-P.SWITCH_PITCH, P.SWITCH_PITCH), 1)]
    out += [Screw(f"f_stator_{i}", P.STATOR_LEN, (P.ARM_X0, P.HEAD_Y + a, P.HEAD_Z + b), (1, 0, 0), ("arm",), "wm_stator",
                  P.STATOR_GRIP, "through") for i, (a, b) in enumerate(fc.bolt_circle(P.STATOR_BC_R, P.STATOR_SCREWS, P.SCREW_PHASE), 1)]
    out += [Screw(f"f_blade_{i}", P.BLADE_LEN, (P.BLADE_X1, P.HEAD_Y + a, P.HEAD_Z + b), (-1, 0, 0), ("blade",), "wm_bell",
                  P.BLADE_T, "through") for i, (a, b) in enumerate(fc.bolt_circle(P.BELL_BC_R, P.BELL_SCREWS, P.SCREW_PHASE), 1)]
    return out


def _thread(s):
    return s.thread_cutter(engage=P.PILOT_L if s.into == "tub" else None)


def cut(part_id, solid):
    return fc.drill(solid, part_id, table(), passing=Screw.head_cutter, threaded=_thread)


def records():
    return fc.spec_records(table())
