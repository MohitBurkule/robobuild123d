"""Geometry entry point: spec.json shapes call build(part=...). Everything except wheels and hubs is built in world
coordinates (X robot right, Y forward, Z up, floor Z = 0, middle axle at Y = 0)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from blue_terror import parts  # noqa: E402


def build(part="tub", **_kw):
    return parts.PARTS[part]()
