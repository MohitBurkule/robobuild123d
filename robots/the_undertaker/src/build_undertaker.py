"""Geometry entry point: the shapes in spec.json call build(part=...)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (str(HERE.parents[2]), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from the_undertaker import parts  # noqa: E402


def build(part="shell", **kw):
    return parts.build(part, **kw)
