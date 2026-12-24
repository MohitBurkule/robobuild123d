"""Geometry entry point of Tip. Tip and Pit are built alike: the part functions are Pit's (../../tip_and_pit/src/tip_and_pit/parts.py),
loaded a second time as `tip.parts` with Tip's own params."""
import os
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:        # never run: the part cache reads imports from the source, this one makes it watch Pit's files
    import robots.tip_and_pit.src.tip_and_pit.parts  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
for d in (os.path.join(HERE, "..", "..", "tip_and_pit", "src"), HERE):
    if d not in sys.path:
        sys.path.insert(0, d)

from tip import parts  # noqa: E402


def build(part="tub", **_kw):
    return parts.PARTS[part]()
