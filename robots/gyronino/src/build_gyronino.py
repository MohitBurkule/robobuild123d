"""GYROniNO geometry entry: spec.json names parts as {"type": "model", "file": "src/build_gyronino.py", "params": {"part": id}}."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from gyronino import build  # noqa: E402,F401
