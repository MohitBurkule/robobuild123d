"""Tip's screws: six up through the floor, two in the strap. The two hinge screws are parts of their own."""
from robot.cad import fastener_catalog as fc

from . import params as P

UP, FORWARD = (0, 0, 1), (0, 1, 0)


def _screws():
    out = [fc.ScrewRow(f"f_floor_{name}", "M2x8", (*at, P.CLEAR_Z), UP, ["floor"], "shell", P.PAD_T, opts={"cbore": P.SINK})
           for name, at in P.FLOOR_SCREWS.items()]
    x = P.REAR_SCREW[0]
    return out + [fc.ScrewRow(f"f_strap_{side}", "M2x8", (s * x, P.REAR_Y - P.STRAP_T, P.STRAP_Z), FORWARD, ["strap"], "shell", P.STRAP_T)
                  for side, s in (("r", 1), ("l", -1))]


SCREWS = _screws()


def drill(part, solid):
    return fc.drill(solid, part, SCREWS)


def spec_entries():
    return fc.spec_records(SCREWS)
