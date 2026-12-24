"""Geometry entry point: spec.json shapes call build(part=...). Parts are built in world coordinates at rest
(X robot right, Y forward, Z up, wheel axle on the X axis), so the spec places them at the origin."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from tip_and_pit import parts  # noqa: E402


def build(part="tub", **_kw):
    return parts.PARTS[part]()
