"""Entry point of the spec's model parts: build(part="tub")."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.abspath(os.path.join(HERE, "..", "..", ".."))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from antic import parts  # noqa: E402


def build(part):
    return parts.make(part)
