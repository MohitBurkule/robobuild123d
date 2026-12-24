"""Stagnant geometry entry point: spec.json calls build(part="<name>") for every made part."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from stagnant.parts import PARTS  # noqa: E402


def build(part="tub", **_kw):
    return PARTS[part]()
