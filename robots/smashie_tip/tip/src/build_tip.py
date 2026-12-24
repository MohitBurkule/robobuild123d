"""Geometry entry point for spec.json: build(part=<id>) returns the part in world position."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.abspath(os.path.join(HERE, "..", "..", "src"))      # Smashie's drawing helpers
ROOT = os.path.abspath(os.path.join(SHARED, "..", "..", ".."))
for _p in (ROOT, SHARED, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from tip import fasteners, moving, shell  # noqa: E402

PARTS = {
    "shell": shell.shell, "floor": shell.floor, "strap": shell.strap, "label": shell.label, "plate": moving.plate, "horn": moving.horn, "hinge_r": moving.hinge_right, "hinge_l": moving.hinge_left,
     "foam_block": moving.foam_block,
    "hub_r": moving.hub_right, "hub_l": moving.hub_left, "wheel_r": moving.tyre_right, "wheel_l": moving.tyre_left,
}


def build(part):
    return fasteners.drill(part, PARTS[part]())
