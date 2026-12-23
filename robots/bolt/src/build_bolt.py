"""Geometry entry point: spec.json parts call build(part="<name>")."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from bolt.parts import PARTS  # noqa: E402


def build(part="tub"):
    return PARTS[part]()
