"""Entry point for the spec's `model` shapes: build(part=...)."""

import sys
from pathlib import Path

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from auger.make_spec import build, main, make_spec  # noqa: E402,F401

if __name__ == "__main__":
    main()
