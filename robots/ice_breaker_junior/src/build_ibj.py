"""Geometry entry for spec.json: {"type": "model", "file": "src/build_ibj.py", "params": {"part": "<name>"}}."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from ibj import PARTS, build  # noqa: E402,F401
