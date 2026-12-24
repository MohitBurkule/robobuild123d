"""Geometry entry point for spec.json: build(part=<id>) returns the part in world position, the rotor round its own axis."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build123d as bd  # noqa: E402
from rbbot import drive, fasteners, forks, params as P, tub, weapon  # noqa: E402
from robot.shapes import mirror_x  # noqa: E402

PARTS = {
    "tub": lambda: tub.tub() - forks.peg_holes("r") - forks.peg_holes("l"), "lid": tub.lid, "motor_mount": weapon.mount, "foam_block": weapon.foam_block,
    "eye_r": lambda: tub.eye("r", False), "eye_l": lambda: tub.eye("l", False),
    "ink_r": lambda: tub.eye("r", True), "ink_l": lambda: tub.eye("l", True),
    "hub_r": drive.hub, "hub_l": lambda: mirror_x(drive.hub()), "wheel_r": drive.tyre, "wheel_l": lambda: mirror_x(drive.tyre()),
    "fork_r": lambda: forks.at("r", forks.fork("r")), "fork_l": lambda: forks.at("l", forks.fork("l")),
    "tine_r": lambda: forks.at("r", forks.tine()), "tine_l": lambda: forks.at("l", forks.tine()),
}
ROTOR = {"weapon": weapon.bar, "bar_hub": weapon.bar_hub, "weapon_shaft": weapon.weapon_shaft}


def rotor_frame():
    """World frame of the rotor at rest: origin on the axis at the outside face of the bar, y along the bar."""
    return bd.Pos(0, P.AXIS_Y, P.AXIS_Z) * bd.Rot(P.BAR_DEG, 0, 0)


def build(part):
    if part in ROTOR:                 # holes are listed in world coordinates, the part is drawn on its axis
        at = rotor_frame()
        return at.inverse() * fasteners.drill(part, at * ROTOR[part]())
    return fasteners.drill(part, PARTS[part]())
