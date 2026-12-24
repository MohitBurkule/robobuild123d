"""Geometry entry point of robots/my_first_bot/spec*.json: build(part=...) returns one solid in its own print frame."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from firstbot.parts import PARTS, local  # noqa: E402


def build(part="tub", **_kw):
    if part not in PARTS:
        raise KeyError(f"unknown My First Bot part `{part}`; one of {sorted(PARTS)}")
    return local(part)
