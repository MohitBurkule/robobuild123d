"""Geometry entry point for spec.json: {"type": "model", "file": "src/build_unstoppable.py", "params": {"part": ...}}."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from unstoppable import params as P  # noqa: E402
from unstoppable.parts import PARTS  # noqa: E402


def build(part, build=P.MAIN):
    P.use(build)
    s = PARTS[part]()
    sol = s.solids()
    if len(sol) != 1:
        raise ValueError(f"{part}: {len(sol)} solids, volumes {[round(x.volume, 1) for x in sol]}")
    return sol[0]
