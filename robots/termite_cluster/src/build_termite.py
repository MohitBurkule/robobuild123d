"""Geometry entry point: spec.json shapes call build(part=...)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from termite import parts  # noqa: E402


def build(part="chassis", **_kw):
    return parts.PARTS[part]()
