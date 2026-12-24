"""Limpet XXT model file: spec.json draws every manufactured part with build(part=...).

The tub is built in the robot's frame (X forward, the flipper end, Y left, Z up, floor Z = 0), every other part in its own;
the spec places them.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (HERE.parents[2], HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from limpet_xxt import chassis as C, params, parts as P  # noqa: E402

PARTS = {
    "tub": C.tub, "lid": C.lid, "side_r": P.side_plate_right, "side_l": P.side_plate_left, "flipper": P.flipper,
    "hinge_block": P.hinge_block, "horn": P.horn, "drive_pin": P.drive_pin, "hinge_pin": P.hinge_pin,
    **dict.fromkeys(("wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"), P.wheel),
}


def build(part="tub"):
    if problems := params.check():
        raise ValueError("; ".join(problems))
    return PARTS[part]()
