"""Entry point the spec's model shapes call: build(part=...) -> build123d solid."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from delta_v.parts import build  # noqa: E402, F401

if __name__ == "__main__":
    from delta_v.make_spec import main

    main()
