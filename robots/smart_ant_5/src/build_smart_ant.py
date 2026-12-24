"""Geometry entry point: spec.json shapes call build(part=...)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from smart_ant.parts import PARTS  # noqa: E402


def build(part="body", **_kw):
    return PARTS[part]()
