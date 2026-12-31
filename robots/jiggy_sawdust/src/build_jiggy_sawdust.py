"""Geometry entry point: spec.json shapes call build(part=...). Every part except the wheels is built in world
coordinates with the blades parked (X robot right, Y forward, Z up, floor Z = 0), so the spec places it at the origin."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from jiggy_sawdust import chassis, parts  # noqa: E402


def build(part="tub", **_kw):
    return {**parts.PARTS, **chassis.PARTS}[part]()
