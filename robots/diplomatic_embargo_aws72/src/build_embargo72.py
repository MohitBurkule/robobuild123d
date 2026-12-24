"""Shim for the spec's model references. The solids both builds share live in ../../diplomatic_embargo/src/embargo."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "..", "..", "diplomatic_embargo", "src")
for d in (SHARED, HERE):
    if d not in sys.path:
        sys.path.insert(0, d)

from embargo72.parts import build  # noqa: E402, F401
