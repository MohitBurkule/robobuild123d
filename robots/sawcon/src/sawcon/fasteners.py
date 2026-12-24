"""One table for every screw; the same rows cut the holes and write the spec records."""

from __future__ import annotations

from robot.cad import fastener_catalog as fc
from robot.cad.fastener_catalog import ScrewRow as Screw

from . import params as P

RING_PHASE = 45.0


def table():
    out = []
    for tag, s in (("l", -1), ("r", 1)):
        out += [Screw(f"f_lid_{tag}{i}", "M2x8", (s * x, y, P.Z_TOP), (0, 0, -1), (f"lid_{tag}",), "tub", P.LID_T)
                for i, (x, y) in enumerate(P.LID_SCREWS, 1)]
        x, z = P.PLOUGH_SCREW
        out.append(Screw(f"f_plough_{tag}", "M3x10", (s * x, P.plough_y(z), z), tuple(-v for v in P.PLOUGH_N), ("plough",), "tub", P.PLOUGH_T))
    x, y, z = P.SWITCH_AT
    out += [Screw(f"f_switch_{i}", "M2x6", (x, y + d, z + P.SWITCH_EAR_Z), (0, 0, -1), ("switch",), "tub", P.SWITCH_EAR_T,
                  reason="both ears lie flat on their posts under the heads; the side faces only locate the switch",
                  before=("lid_l", "link_tab"))
            for i, d in enumerate((-P.SWITCH_PITCH, P.SWITCH_PITCH), 1)]
    out += [Screw(f"f_stator_{i}", P.STATOR_LEN, (P.HEAD_X1, P.HUB_Y + a, P.HUB_Z + b), (-1, 0, 0), ("arm",), "wm_stator", P.CUP_FLOOR, thread="through")
            for i, (a, b) in enumerate(fc.bolt_circle(P.STATOR_BC_R, P.STATOR_SCREWS, RING_PHASE), 1)]
    out += [Screw(f"f_blade_{i}", P.BLADE_LEN, (P.BLADE_X0 - P.CAP_T, P.HUB_Y + a, P.HUB_Z + b), (1, 0, 0), ("blade_cap", "blade"), "wm_bell",
                  P.BLADE_T + P.CAP_T, thread="through") for i, (a, b) in enumerate(fc.bolt_circle(P.BELL_BC_R, P.BELL_SCREWS, RING_PHASE), 1)]
    return out


def _head(s):
    return s.head_cutter(s.grip)


def _thread(s):
    return s.thread_cutter(engage=s.length - s.grip + P.PILOT_SPARE)


def cut(part_id, solid):
    return fc.drill(solid, part_id, table(), passing=_head, threaded=_thread)


def records():
    return fc.spec_records(table())
