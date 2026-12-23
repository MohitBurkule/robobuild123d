"""Geometry entry point: spec.json shapes call build(part=...). Chassis parts are in world coordinates (X robot right,
Y forward, Z up, floor Z = 0); flipper parts in the flipper frame (hinge axis = X, plate level); wheels in the axle frame."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from ftl import parts  # noqa: E402


def build(part="chassis", **_kw):
    return parts.PARTS[part]()
