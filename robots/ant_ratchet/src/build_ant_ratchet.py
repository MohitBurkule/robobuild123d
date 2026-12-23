"""Geometry entry point for spec.json: build(part=<name>) returns one manufactured part of Ant Ratchet."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from ant_ratchet.parts import build  # noqa: E402,F401
