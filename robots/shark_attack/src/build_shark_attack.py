"""Geometry entry point of robots/shark_attack/spec.json: build(part=...) returns one solid in world coordinates at rest."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from shark_attack.parts import PARTS  # noqa: E402


def build(part="tub", **_kw):
    if part not in PARTS:
        raise KeyError(f"unknown Shark Attack part `{part}`; one of {sorted(PARTS)}")
    return PARTS[part]()
