"""Geometry entry point for spec.json: build(part="tub") returns that part's build123d solid."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nightwish.parts import PARTS  # noqa: E402


def build(part):
    return PARTS[part]()
