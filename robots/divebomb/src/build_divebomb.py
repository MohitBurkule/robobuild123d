"""Thin shim: spec.json model references call `build(part=...)`; run it to regenerate spec.json."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from divebomb.make_spec import build, main, make_spec  # noqa: E402, F401

if __name__ == "__main__":
    main()
