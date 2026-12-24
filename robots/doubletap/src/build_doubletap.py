"""Geometry entry point: spec.json shapes call build(part=...). Everything but the wheels is drawn in world coordinates at rest."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from doubletap import parts  # noqa: E402


def build(part="tub", **_kw):
    return parts.PARTS[part]()
