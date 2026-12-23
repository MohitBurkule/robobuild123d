"""Geometry entry point for spec.json: build(part=<id>, version=<build>) returns the part in world position, the rotor
round its own axis."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build123d as bd  # noqa: E402
from slicedice import drive, fasteners, params as P, tub, weapon  # noqa: E402

PARTS = {
    "tub": tub.tub, "top_plate": tub.top_plate, "motor_cap": tub.motor_cap,
    "eye_r": lambda d: tub.eye(d, 0, False), "eye_l": lambda d: tub.eye(d, 1, False),
    "pupil_r": lambda d: tub.eye(d, 0, True), "pupil_l": lambda d: tub.eye(d, 1, True),
    "foam_block": weapon.foam_block,
    "hub_r": drive.hub, "hub_l": drive.left(drive.hub), "wheel_r": drive.tyre, "wheel_l": drive.left(drive.tyre),
}
ROTOR = {"weapon": weapon.bar, "bar_hub": weapon.bar_hub, "weapon_shaft": weapon.weapon_shaft}


def rotor_frame(d):
    """World frame of the rotor at rest: origin on the axis at the underside of the bar, x along the bar."""
    return bd.Pos(*d.axis, P.BAR_Z) * bd.Rot(0, 0, d.bar_deg)


def build(part, version="aws72"):
    d = P.dims(version)
    if part in ROTOR:                 # holes are listed in world coordinates, the part is drawn on its axis
        at = rotor_frame(d)
        return at.inverse() * fasteners.drill(d, part, at * ROTOR[part](d))
    return fasteners.drill(d, part, PARTS[part](d))
