"""Geometry entry point of robots/th_under_er/spec.json: build(part=..., side=..., holes=...) returns one solid."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (str(HERE.parents[2]), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from th_under_er.parts import build  # noqa: E402,F401
