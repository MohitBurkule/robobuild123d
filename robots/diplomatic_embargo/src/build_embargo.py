"""Shim for the spec's model references: `build(part=...)` returns one solid of Diplomatic Embargo (AWS 76 build)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from embargo.parts import build  # noqa: E402, F401
