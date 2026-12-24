"""Geometry entry point: spec.json shapes call build(part=...). Static parts are built in world coordinates at rest
(X robot right, Y forward with the drum axle at Y = 0, Z up, floor Z = 0); drum and wheel parts in their own axis frame."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from tritongue import parts  # noqa: E402


def build(part="shell", **_kw):
    return parts.PARTS[part]()
