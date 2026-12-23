"""Geometry entry point for spec.json: {"type": "model", "file": "src/build_sfm.py", "params": {"part": ...}}."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from sfm.parts import PARTS  # noqa: E402


def build(part):
    solids = PARTS[part]().clean().solids()
    if len(solids) != 1:
        raise ValueError(f"{part}: {len(solids)} solids, volumes {[round(s.volume, 1) for s in solids]}")
    return solids[0]
