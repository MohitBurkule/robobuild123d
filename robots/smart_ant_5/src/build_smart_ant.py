"""Geometry entry point: spec.json shapes call build(part=...)."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[i]) for i in (0, 3)]      # the package, and robot.*
from smart_ant.parts import PARTS  # noqa: E402


def build(part="body", **_kw):
    return PARTS[part]()
