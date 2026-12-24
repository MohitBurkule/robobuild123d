"""Geometry entry point: spec.json shapes call build(part=...). Static parts are built in robot coordinates
(x robot's right, y forward, z up, z = 0 on the wheel axles); wheels and pads round their own middle."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from rammstein import parts  # noqa: E402


def build(part="core", **_kw):
    return parts.PARTS[part]()
