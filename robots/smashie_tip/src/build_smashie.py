"""Geometry entry point for spec.json: build(part=<id>) returns the part in world position."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build123d as bd  # noqa: E402
from smashie import params as P  # noqa: E402
from smashie import drive, fasteners, tub, weapon  # noqa: E402

PARTS = {
    "tub": tub.tub, "top_plate": tub.top_plate,
    "motor_bracket": weapon.motor_bracket, "bearing_block": weapon.bearing_block,
    "bearing_carrier": weapon.bearing_carrier,
    "foam_block": weapon.foam_block,
    "weapon": weapon.disc, "disc_hub": weapon.disc_hub, "disc_collar": weapon.disc_collar,
    "weapon_shaft": weapon.weapon_shaft,
    "hub_r": drive.hub_right, "hub_l": drive.hub_left, "wheel_r": drive.tyre_right, "wheel_l": drive.tyre_left,
}


ROTOR = ("weapon", "disc_hub", "disc_collar", "weapon_shaft")   # drawn round the spin axis, placed by the spec


def build(part):
    solid = fasteners.drill(part, PARTS[part]())
    return bd.Pos(*(-c for c in P.AXIS)) * solid if part in ROTOR else solid
