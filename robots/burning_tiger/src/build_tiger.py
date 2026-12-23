"""Geometry entry point for spec.json: `{"type": "model", "file": "src/build_tiger.py", "params": {"part": ..., "rev": ...}}`.
`rev` is the hash of the source files, so the part cache follows edits in src/tiger/."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from tiger.parts import PARTS  # noqa: E402


def build(part, rev=None):
    s = PARTS[part]()
    solids = s.solids()
    return solids[0] if len(solids) == 1 else s
