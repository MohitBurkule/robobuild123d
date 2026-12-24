"""Entry point for the Dragoon spec.json `model` shapes. `python3 src/build_dragoon.py` rewrites spec.json."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from dragoon.make_spec import build, main, make_spec  # noqa: E402, F401

if __name__ == "__main__":
    main()
