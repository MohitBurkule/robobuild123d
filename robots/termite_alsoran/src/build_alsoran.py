"""Geometry entry point: spec.json shapes call build(part=...)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from alsoran import parts  # noqa: E402


def build(part="tub", **_kw):
    return parts.PARTS[part]()
