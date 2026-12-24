"""Geometry entry point of Tip. Tip and Pit are built alike: the part functions are Pit's (../../tip_and_pit/src/tip_and_pit/parts.py),
loaded a second time as `tip.parts` with Tip's own params."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in (os.path.join(HERE, "..", "..", "tip_and_pit", "src"), HERE):
    if d not in sys.path:
        sys.path.insert(0, d)

import tip_and_pit.parts  # noqa: E402, F401 - names the shared file for the part cache
from tip import parts  # noqa: E402


def build(part="tub", **_kw):
    return parts.PARTS[part]()
