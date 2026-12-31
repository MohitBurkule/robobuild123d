"""Geometry entry point for spec.json: build(part=<id>) returns the printed tub or its lid in world position."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from grandmaster import tub  # noqa: E402

PARTS = {"chassis": tub.tub, "lid": tub.lid}


def build(part):
    return PARTS[part]()
