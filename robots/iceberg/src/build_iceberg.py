"""Iceberg model file: `build(part=...)` for the verifier. `python3 robots/iceberg/make_spec.py` writes spec.json."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from iceberg import parts as M  # noqa: E402
from iceberg.screws import drill  # noqa: E402
from iceberg.shapes import flip, one  # noqa: E402

CENTRE = {"deck": M.deck, "floor": M.floor, "frame": M.frame, "rod": M.spacer}
ROTOR = {"disc": M.disc, "cup": M.cup, "ring": M.ring, "weapon_shaft": M.shaft, "bearing": M.bearing}
SIDED = {"guard": M.guard, "clip": M.clip, "fork": M.fork, "belt": M.belt}
TURNED = {"tyre": M.tyre, "star": M.star, "pulleyf": lambda: M.pulley(False), "pulleyr": lambda: M.pulley(True)}


def build(part):
    if part in ROTOR:
        return one(ROTOR[part]())
    if part in CENTRE:
        return one(drill(part, CENTRE[part]()))
    kind, side = part.split("_")
    s = 1 if side == "r" else -1
    if kind == "pod":
        return one(drill(part, M.pod(s)))
    if kind in TURNED:
        return one(flip(TURNED[kind](), s))
    return one(drill(part, flip(SIDED[kind](), s)))
