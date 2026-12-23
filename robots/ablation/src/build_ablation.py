"""Entry point for spec.json model references; run it to regenerate spec.json."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ablation.assembly import build, write_spec  # noqa: E402, F401

if __name__ == "__main__":
    write_spec(Path(__file__).resolve().parents[1] / "spec.json")
