"""Geometry entry point: spec.json shapes call build(part=...). Parts are drawn in robot coordinates with the arm down
(X robot right, Y forward, Z up, floor Z = 0); hub and tyre are drawn round their own axle."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from stackover import parts  # noqa: E402


def build(part="floor", **_kw):
    return parts.PARTS[part]()
