"""Geometry entry point: spec.json shapes call build(part=...). Every part is built in world coordinates at rest."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from stronghold import parts  # noqa: E402


def build(part="chassis", **kw):
    return parts.build(part, **kw)
