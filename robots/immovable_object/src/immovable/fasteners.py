"""One table of screws; every part cuts its own side of each hole from it."""

from functools import partial

import build123d as bd

from robot.cad import fastener_catalog as fc

from . import params as P

Screw = partial(fc.ScrewRow, thread="insert")


def face_y(z):
    """Where the plough face is at height z on the centre line."""
    curve = bd.Spline(*P.FACE)
    level = bd.Line((P.PL_Y0, z), (P.LIP_Y, z))
    return round((curve & level).vertices()[0].X, 3)


def screws():
    down, back = (0, 0, -1), (0, -1, 0)
    out = [
        Screw(f"f_lid_{i}", "M2x6", (x, y, P.LID_TOP), down, ("lid",), "tub", P.LID_T)
        for i, (x, y) in enumerate(P.LID_SCREWS)
    ]
    ear_top = P.SW_Z + P.SW_FLANGE_Z + P.SW_FLANGE_T
    out += [
        Screw(
            f"f_switch_{i}",
            f"M2x{P.SW_SCREW_L:.0f}",
            (P.SW_XY[0] + s * P.SW_EAR_X, P.SW_XY[1], ear_top),
            down,
            ("switch", "switch_pad"),
            "lid",
            ear_top - P.LID_TOP,
            thread="tapped",
            reason="clamps the switch ears flat on the pad; the window only clears the switch body",
        )
        for i, s in enumerate((-1, 1))
    ]
    for i, z in enumerate(P.PL_SCREW_Z):
        depth = face_y(z) - P.PL_Y0
        out.append(
            Screw(
                f"f_plough_{i}",
                P.PL_SCREW,
                (0, face_y(z), z),
                back,
                ("plough",),
                "tub",
                depth,
                head="cap",
                opts={"cbore": depth - P.PL_SCREW_GRIP},
            )
        )
    out += [
        Screw(
            f"f_tongue_{i}",
            "M2x8",
            (s * P.TONGUE_X, P.TONGUE_Y, P.BODY_Z0),
            (0, 0, 1),
            ("tub",),
            "plough",
            P.TONGUE_T,
            opts={"cbore": P.TONGUE_CBORE},
            reason="comes up from below: the photos show no other screw in the "
            "face, and at 90 deg to the face screws it stops the plough peeling off",
        )
        for i, s in enumerate((-1, 1))
    ]
    return out


def _cutter(s):
    return s.cutter(lap=P.LAP if s.thread == "tapped" else 0.0)


def cut(part_id, shape):
    return fc.drill(shape, part_id, screws(), passing=_cutter, threaded=_cutter)
