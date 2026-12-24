"""One table of screws; every part cuts its own side of each hole from it."""

from robot.cad import fastener_catalog as fc
from robot.cad.fastener_catalog import ScrewRow as Screw

from . import params as P


def screws():
    out = [
        Screw(f"f_lid_{i}", P.SCREW, (x, y, P.TOP), (0, 0, -1), ("lid",), "tub", P.LID_T)
        for i, (x, y) in enumerate(P.LID_SCREWS)
    ]
    out += [
        Screw(
            f"f_module_{i}",
            P.MOD_SCREW,
            (x, P.WALL_Y, P.MOD_SZ),
            (0, -1, 0),
            ("module",),
            "tub",
            P.WALL_Y - P.BODY_Y1,
        )
        for i, x in enumerate(P.MOD_SCREWS)
    ]
    return out


def _cutter(s):
    return s.cutter(lap=P.LAP)


def cut(part_id, shape):
    return fc.drill(shape, part_id, screws(), passing=_cutter, threaded=_cutter)
