"""Geometry entry point: spec.json shapes call build(part=...)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from boss_baby import parts  # noqa: E402


def build(part="chassis", **_kw):
    return parts.PARTS[part]()
