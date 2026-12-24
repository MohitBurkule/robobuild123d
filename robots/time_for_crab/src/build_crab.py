"""Geometry entry point for spec.json: build(part=<id>) returns the part in world position."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from crab import drive, foam, gearbox, jaw, lid, screws, tub  # noqa: E402
from crab.shapes import mirror_x  # noqa: E402

PARTS = {
    "tub": tub.tub, "lid": lid.lid, "hatch": lid.hatch,
    "claw_r": jaw.claw_right, "claw_l": lambda: mirror_x(jaw.claw_right()),
    "tube_r": jaw.tube_right, "tube_l": jaw.tube_left, "leadscrew": jaw.leadscrew,
    "gearbox_body": gearbox.body, "gearbox_cover": gearbox.cover, "pinion": gearbox.pinion, "leadscrew_gear": gearbox.gear,
    "hub_r": drive.hub_right, "hub_l": drive.hub_left, "wheel_r": drive.tyre_right, "wheel_l": drive.tyre_left,
    "eye_clip_r": lambda: jaw.eye_clip("r"), "eye_clip_l": lambda: jaw.eye_clip("l"),
    "eye_r": lambda: jaw.eye("r"), "eye_l": lambda: jaw.eye("l"),
    "foam_block": foam.block,
}


def build(part):
    return screws.drill(part, PARTS[part]())
