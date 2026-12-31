"""Tub and lid for spec.json: {"type": "model", "file": "src/build_recycler.py", "params": {"part": "chassis"}}."""

import sys
from pathlib import Path

for _p in (str(Path(__file__).resolve().parents[3]), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from recycler import PARTS, build  # noqa: E402,F401
