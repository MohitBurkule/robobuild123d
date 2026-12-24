"""Entry point of the spec's `model` parts: build(part=...)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
from queen_sarah_denning.parts import build  # noqa: E402,F401
