"""Geometry entry point for spec.json: `{"type": "model", "file": "src/build_plast.py", "params": {"part": ...}}`."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from plast.parts import PARTS  # noqa: E402


def build(part):
    s = PARTS[part]()
    solids = s.solids()
    return solids[0] if len(solids) == 1 else s
