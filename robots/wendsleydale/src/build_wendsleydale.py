"""Wendsleydale part entry point: `build(part=...)` returns one made part in the robot frame."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from wendsleydale import parts  # noqa: E402


def build(part="chassis", **_kw):
    return parts.PARTS[part]()
